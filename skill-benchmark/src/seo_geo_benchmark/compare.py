"""Skill vs no skill on the benchmark's question set, through the `claude` CLI.

Arm A is plain Claude with a one-line system prompt. Arm B gets the skill's
SKILL.md as its system prompt and, unless files are turned off, read-only
access to a copy of the skill's SKILL.md and references/ folder, so a skill
that keeps its knowledge in reference files can open them the way it does in
real use. Neither arm can run scripts or reach the web.

Every answer is graded blind by the judge (it sees "assistant" for both arms),
plus the artifact check on the prompts that ask for a file.
"""
from __future__ import annotations

import json
import random
import shutil
import statistics as st
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from seo_geo_benchmark import cases as K
from seo_geo_benchmark import judge as J
from seo_geo_benchmark.claude_cli import READ_ONLY_TOOLS, CliResult, run_claude
from seo_geo_benchmark.config import ModelSpec
from seo_geo_benchmark.prompts_parse import load_layer4_prompts
from seo_geo_benchmark.validators import artifact_adjustment

PLAIN_SYSTEM = "You are a helpful assistant."
FILES_NOTE = (
    "\n\n---\nSession note: this skill's SKILL.md and references/ folder are in the "
    "current working directory and you can open them with Read, Glob and Grep. "
    "Scripts cannot be run and the web cannot be reached in this session."
)
CRITERIA = ("accuracy", "completeness", "actionability", "format_fit", "geo_awareness")


def resolve_skill(skill: Path) -> tuple[Path, Path | None]:
    """Return (SKILL.md path, skill folder or None when only a file was given)."""
    if skill.is_dir():
        md = skill / "SKILL.md"
        if not md.exists():
            raise FileNotFoundError(f"no SKILL.md in {skill}")
        return md, skill
    return skill, None


def stage_skill_files(skill_dir: Path) -> Path:
    """Copy SKILL.md and references/ to a clean folder outside any project."""
    work = Path(tempfile.mkdtemp(prefix="seo-geo-bench-skill-"))
    shutil.copy2(skill_dir / "SKILL.md", work / "SKILL.md")
    refs = skill_dir / "references"
    if refs.is_dir():
        shutil.copytree(refs, work / "references")
    return work


def run_compare(
    *,
    skill: Path,
    out: Path,
    reps: int = 3,
    model: str = "sonnet",
    judge_model: str = "sonnet",
    jobs: int = 4,
    files: bool = True,
    only: list[int] | None = None,
    suite: str = "all",
    log=print,
) -> float:
    """suite: "questions" (judged prompts), "cases" (fix-the-file, scored by code) or "all"."""
    if suite not in ("all", "questions", "cases"):
        raise ValueError(f"unknown suite: {suite}")
    skill_md, skill_dir = resolve_skill(skill)
    skill_text = skill_md.read_text(encoding="utf-8")
    use_files = files and skill_dir is not None
    skill_cwd = stage_skill_files(skill_dir) if use_files else None
    plain_cwd = Path(tempfile.mkdtemp(prefix="seo-geo-bench-plain-"))

    prompts = [p for p in load_layer4_prompts() if not only or p.index in only]
    if suite == "cases":
        prompts = []
    case_list = K.CASES if suite in ("all", "cases") and not only else []
    costs: list[float] = []
    out.mkdir(parents=True, exist_ok=True)
    (out / "config.json").write_text(json.dumps({
        "skill": str(skill), "skill_files_readable": use_files, "reps": reps,
        "model": model, "judge_model": judge_model, "prompts": [p.index for p in prompts],
        "cases": [c.id for c in case_list],
    }, indent=2))

    def answer(arm: str, user: str) -> CliResult:
        if arm == "A":
            return run_claude(PLAIN_SYSTEM, user, model, cwd=plain_cwd)
        if use_files:
            return run_claude(skill_text + FILES_NOTE, user, model, cwd=skill_cwd,
                              tools=READ_ONLY_TOOLS)
        return run_claude(skill_text, user, model, cwd=plain_cwd)

    # The judge goes through the CLI too, so no API key is needed.
    def judge_call(provider, spec, system, user, **_kw):
        r = run_claude(system, user, judge_model, cwd=plain_cwd)
        costs.append(r.cost_usd)
        return r.text

    J.complete_message = judge_call

    def one(arm: str, tp, rep: int) -> dict[str, Any]:
        path = out / arm / f"p{tp.index:02d}_r{rep}.json"
        if path.exists():
            return json.loads(path.read_text())
        r = answer(arm, tp.user_message)
        costs.append(r.cost_usd)
        scores = J.judge_l4_output(
            plugin_name="assistant", prompt_index=tp.index, prompt_title=tp.title,
            user_message=tp.user_message, model_answer=r.text,
            test_prompts_excerpt=J.extract_prompt_section_md(tp.index)[:20000],
            judge_provider="claude_cli",
            judge_spec=ModelSpec(provider="claude_cli", model=judge_model),
        )
        sub = J.l4_subtotal(scores)
        adj, note = artifact_adjustment(tp.index, r.text)
        pts, cap = J.score_answer(scores, adj, tp.geo_relevant)
        cell = {
            "arm": arm, "prompt": tp.index, "title": tp.title, "rep": rep, "answer": r.text,
            "judge": scores, "subtotal": sub, "artifact_delta": adj, "artifact_note": note,
            "total": pts, "max": cap, "answer_cost": r.cost_usd, "turns": r.turns,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(cell, indent=2, ensure_ascii=False))
        return cell

    def one_case(arm: str, case: K.Case, rep: int) -> dict[str, Any]:
        path = out / "cases" / arm / f"{case.id}_r{rep}.json"
        if path.exists():
            return json.loads(path.read_text())
        r = answer(arm, case.prompt)
        costs.append(r.cost_usd)
        checks = case.check(r.text)
        cell = {
            "arm": arm, "case": case.id, "title": case.title, "rep": rep, "answer": r.text,
            "checks": checks, "passed": sum(checks.values()), "of": len(checks),
            "total": round(K.score(checks), 1), "answer_cost": r.cost_usd, "turns": r.turns,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(cell, indent=2, ensure_ascii=False))
        return cell

    todo = [(one, a, tp, r, f"p{tp.index}")
            for a in "AB" for tp in prompts for r in range(1, reps + 1)]
    todo += [(one_case, a, c, r, c.id)
             for a in "AB" for c in case_list for r in range(1, reps + 1)]
    random.Random(7).shuffle(todo)
    failed = 0
    with ThreadPoolExecutor(jobs) as ex:
        futs = {ex.submit(fn, a, item, r): (a, r, name) for fn, a, item, r, name in todo}
        for f in as_completed(futs):
            a, r, name = futs[f]
            try:
                log(f"done {a} {name} r{r} -> {f.result()['total']}")
            except Exception as e:  # noqa: BLE001 - one bad cell must not stop the run
                failed += 1
                log(f"FAIL {a} {name} r{r}: {e}")
    total = sum(costs)
    (out / "summary_costs.json").write_text(
        json.dumps({"cost_usd_this_run": total, "failed_cells": failed})
    )
    return total


def bootstrap_ci(diffs: list[float], n: int = 10000, seed: int = 7) -> tuple[float, float]:
    """95% interval for the mean of per-prompt differences, resampling prompts."""
    if len(diffs) < 2:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    k = len(diffs)
    means = sorted(sum(rng.choices(diffs, k=k)) / k for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n) - 1]


def summarize(out: Path) -> str:
    """Markdown summary of a compare run; also written to <out>/results.md."""
    parts = [t for t in (_summarize_questions(out), _summarize_cases(out)) if t]
    if not parts:
        raise FileNotFoundError(f"no result cells under {out}")
    text = "\n".join(parts)
    (out / "results.md").write_text(text, encoding="utf-8")
    return text


def _summarize_cases(out: Path) -> str:
    cells = [json.loads(p.read_text()) for p in sorted(out.glob("cases/[AB]/c*_r*.json"))]
    if not cells:
        return ""
    # Re-run the checkers on the saved answers so a checker fix re-scores old runs.
    by_id = {c.id: c for c in K.CASES}
    sc: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    fails: dict[str, dict[str, dict[str, int]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(int)))
    extra: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    n_checks: dict[str, int] = {}
    titles: dict[str, str] = {}
    for c in cells:
        cid, arm = c["case"], c["arm"]
        checks = by_id[cid].check(c["answer"]) if cid in by_id else c["checks"]
        n_checks[cid], titles[cid] = len(checks), c["title"]
        sc[cid][arm].append(K.score(checks))
        for name, ok in checks.items():
            fails[cid][name][arm] += 0 if ok else 1
        extra[arm]["turns"].append(c.get("turns", 1))
        extra[arm]["cost_usd"].append(c.get("answer_cost", 0))
    both = [i for i in sorted(sc) if sc[i]["A"] and sc[i]["B"]]
    if not both:
        return ""
    lines = [
        "## Fix-the-file cases (scored by code, no judge)",
        "",
        "Score is the share of checks the returned file passes.",
        "",
        "| Case | Checks | No skill | Skill | Diff |", "|---|---|---|---|---|",
    ]
    for i in both:
        a, b = st.mean(sc[i]["A"]), st.mean(sc[i]["B"])
        lines.append(f"| {i} {titles[i]} | {n_checks[i]} | {a:.0f} | {b:.0f} | {b - a:+.0f} |")
    d = [st.mean(sc[i]["B"]) - st.mean(sc[i]["A"]) for i in both]
    lo, hi = bootstrap_ci(d)
    ma = st.mean(st.mean(sc[i]["A"]) for i in both)
    mb = st.mean(st.mean(sc[i]["B"]) for i in both)
    lines += [
        "",
        f"Mean over cases: no skill {ma:.1f}, skill {mb:.1f}, difference {st.mean(d):+.1f} "
        f"(95% interval {lo:+.1f} to {hi:+.1f}; only {len(both)} cases, so treat it as rough).",
        f"Answers: no skill {sum(len(sc[i]['A']) for i in both)}, "
        f"skill {sum(len(sc[i]['B']) for i in both)}. "
        f"Turns per answer: {st.mean(extra['A']['turns']):.1f} vs {st.mean(extra['B']['turns']):.1f}. "
        f"Cost per answer: ${st.mean(extra['A']['cost_usd']):.2f} vs "
        f"${st.mean(extra['B']['cost_usd']):.2f}.",
        "",
        "Checks failed at least once (failures out of answers given):",
        "",
        "| Case | Check | No skill | Skill |", "|---|---|---|---|",
    ]
    any_fail = False
    for i in both:
        for name, f in fails[i].items():
            if f["A"] or f["B"]:
                any_fail = True
                lines.append(f"| {i} | {name} | {f['A']}/{len(sc[i]['A'])} | "
                             f"{f['B']}/{len(sc[i]['B'])} |")
    if not any_fail:
        lines.append("| — | none | 0 | 0 |")
    return "\n".join(lines) + "\n"


def _summarize_questions(out: Path) -> str:
    """Summary of the judged question set.

    Scores are recomputed from each answer's judge marks with the current rules
    (GEO awareness counted only where the prompts file marks it relevant), so a
    run made under older rules can be re-scored without calling the model again.
    """
    cells = [json.loads(p.read_text()) for p in sorted(out.glob("[AB]/p*_r*.json"))]
    if not cells:
        return ""
    geo_rel = {p.index: p.geo_relevant for p in load_layer4_prompts()}
    # per prompt, per arm: answer scores as a percentage of that prompt's maximum
    pct: dict[int, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    pct_all: dict[int, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    pct_nogeo: dict[int, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    caps: dict[int, int] = {}
    crit: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    art: dict[str, list[int]] = defaultdict(list)
    for c in cells:
        i, arm, adj = c["prompt"], c["arm"], int(c["artifact_delta"])
        pts, cap = J.score_answer(c["judge"], adj, geo_rel.get(i, True))
        caps[i] = cap
        pct[i][arm].append(100.0 * pts / cap)
        pct_all[i][arm].append(100.0 * J.score_answer(c["judge"], adj, True)[0] / 13)
        pct_nogeo[i][arm].append(100.0 * J.score_answer(c["judge"], adj, False)[0] / 11)
        for k in CRITERIA:
            crit[arm][k].append(int(c["judge"].get(k, 0)))
        crit[arm]["words"].append(len(c["answer"].split()))
        crit[arm]["turns"].append(c.get("turns", 1))
        crit[arm]["cost_usd"].append(c.get("answer_cost", 0))
        if c["artifact_note"] != "n/a":
            art[arm].append(adj)

    titles = {c["prompt"]: c["title"].split("—", 1)[-1].replace("🔧", "").strip() for c in cells}
    both = [i for i in sorted(pct) if pct[i]["A"] and pct[i]["B"]]

    def arm_mean(table, arm: str) -> float:
        return st.mean(st.mean(table[i][arm]) for i in both)

    def gap(table) -> tuple[float, float, float]:
        d = [st.mean(table[i]["B"]) - st.mean(table[i]["A"]) for i in both]
        lo, hi = bootstrap_ci(d)
        return st.mean(d), lo, hi

    lines = [
        "## Judged questions",
        "",
        "Scores are a percentage of each prompt's maximum (13 where GEO awareness counts, "
        "11 where it does not).",
        "",
        "| # | Prompt | Max | No skill | Skill | Diff |", "|---|---|---|---|---|---|",
    ]
    for i in both:
        a, b = st.mean(pct[i]["A"]), st.mean(pct[i]["B"])
        lines.append(f"| {i} | {titles[i]} | {caps[i]} | {a:.0f} | {b:.0f} | {b - a:+.0f} |")
    wins = sum(st.mean(pct[i]["B"]) > st.mean(pct[i]["A"]) for i in both)
    loss = sum(st.mean(pct[i]["B"]) < st.mean(pct[i]["A"]) for i in both)
    n_a = sum(len(pct[i]["A"]) for i in both)
    n_b = sum(len(pct[i]["B"]) for i in both)
    lines += [
        "",
        f"Answers: no skill {n_a}, skill {n_b}, over {len(both)} prompts. "
        f"Prompts: skill ahead {wins}, behind {loss}, tied {len(both) - wins - loss}.",
        "",
        "| Scoring | No skill | Skill | Skill minus no skill | 95% interval |",
        "|---|---|---|---|---|",
    ]
    for label, table in (
        ("**Headline: GEO awareness counted only where relevant**", pct),
        ("GEO awareness counted on every prompt (old method)", pct_all),
        ("GEO awareness left out everywhere", pct_nogeo),
    ):
        m, lo, hi = gap(table)
        lines.append(f"| {label} | {arm_mean(table, 'A'):.1f} | {arm_mean(table, 'B'):.1f} | "
                     f"{m:+.1f} | {lo:+.1f} to {hi:+.1f} |")
    lines += [
        "",
        "Each prompt weighs the same. The interval is a bootstrap over prompts (10,000 "
        "resamples): it says how much the gap could move with a different set of prompts "
        "of this kind. An interval that includes 0 means the gap is not established.",
        "",
        "| Measure (mean per answer) | No skill | Skill |", "|---|---|---|",
    ]
    for k in (*CRITERIA, "words", "turns", "cost_usd"):
        lines.append(f"| {k} | {st.mean(crit['A'][k]):.2f} | {st.mean(crit['B'][k]):.2f} |")
    if art["A"] or art["B"]:
        ok = {arm: f"{sum(d > 0 for d in art[arm])}/{len(art[arm])}" for arm in "AB"}
        lines.append(f"| artifact checks passed | {ok['A']} | {ok['B']} |")
    return "\n".join(lines) + "\n"
