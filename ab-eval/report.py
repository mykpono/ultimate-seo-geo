#!/usr/bin/env python3
"""Summarise a graded (and optionally judged) A/B eval run as report.md.

    python3 ab-eval/report.py ab-eval/runs/20261208-120000

Headline numbers are paired: each (case, repetition) gives one A run and one B
run, and the 95% intervals come from bootstrapping those pairs.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import load_truth  # noqa: E402


def load_runs(root: Path) -> list[dict]:
    runs = []
    for meta_path in sorted(root.glob("*/*/meta.json")):
        meta = json.loads(meta_path.read_text())
        grade_path = meta_path.parent / "grade.json"
        meta["grade"] = json.loads(grade_path.read_text()) if grade_path.exists() else None
        runs.append(meta)
    return runs


def mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.fmean(xs) if xs else None


def bootstrap_ci(diffs: list[float], n: int = 10_000, seed: int = 1) -> tuple[float, float]:
    if len(diffs) < 2:
        return (float("nan"), float("nan"))
    rnd = random.Random(seed)
    means = sorted(statistics.fmean(rnd.choices(diffs, k=len(diffs))) for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n) - 1]


def pct(x):
    return "–" if x is None else f"{x:.0%}"


def num(x, fmt="{:.2f}"):
    return "–" if x is None else fmt.format(x)


def arm_row(arm: str, runs: list[dict]) -> str:
    g = [r["grade"] for r in runs if r["grade"]]
    decoys = sum(x["decoys_flagged"] for x in g)
    decoy_total = sum(x["decoy_count"] for x in g)
    triggered = mean([1.0 if r["skill_triggered"] else 0.0 for r in runs]) if arm == "B" else None
    return (f"| {arm} | {len(runs)} | {pct(mean([x['recall'] for x in g]))} "
            f"| {pct(mean([x['weighted_recall'] for x in g]))} "
            f"| {decoys}/{decoy_total} | {num(mean([x['extra_incorrect'] for x in g]), '{:.1f}')} "
            f"| {num(mean([x['extra_correct'] for x in g]), '{:.1f}')} "
            f"| ${num(mean([r['cost_usd'] for r in runs]))} | {num(mean([r['num_turns'] for r in runs]), '{:.0f}')} "
            f"| {num(mean([r['wall_seconds'] / 60 for r in runs]), '{:.1f}')} "
            f"| {pct(triggered) if arm == 'B' else 'n/a'} "
            f"| {sum(1 for r in runs if r['is_error'])} | {sum(1 for r in runs if r['leaks'])} |")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_root", type=Path)
    ap.add_argument("--out", type=Path, help="default <run_root>/report.md")
    args = ap.parse_args()
    root = args.run_root
    cfg_path = root / "config.json"
    cfg = json.loads(cfg_path.read_text()) if cfg_path.exists() else {}
    runs = load_runs(root)
    if not runs:
        raise SystemExit(f"No runs under {root}")
    ungraded = [r for r in runs if not r["grade"]]
    by_arm = {a: [r for r in runs if r["arm"] == a] for a in sorted({r["arm"] for r in runs})}
    key = {(r["case"], r["rep"], r["arm"]): r for r in runs}
    pairs = [(key[(c, rep, "A")], key[(c, rep, "B")]) for (c, rep, arm) in key
             if arm == "A" and (c, rep, "B") in key and key[(c, rep, "A")]["grade"] and key[(c, rep, "B")]["grade"]]

    L = [f"# A/B eval: ultimate-seo-geo vs no skill", ""]
    L.append(f"Run: `{root.name}` · model: {cfg.get('model') or 'CLI default'} · effort: "
             f"{cfg.get('effort') or 'default'} · reps: {cfg.get('reps', '?')} · cases: {len({r['case'] for r in runs})}")
    if cfg.get("base_url_kind") == "loopback":
        L += ["", "> **Fixtures were served on 127.0.0.1.** The skill's fetch scripts refuse loopback addresses, "
                  "so arm B ran without most of its scripts. Treat these numbers as a lower bound for the skill; "
                  "re-run against deployed fixtures (`--base-url`) for the real comparison."]
    if ungraded:
        L += ["", f"> {len(ungraded)} run(s) have no grade.json yet and are left out of the scores."]
    L += ["", "## Summary by arm", "",
          "| Arm | Runs | Recall | Weighted recall | Decoys flagged | Wrong extra findings / run "
          "| Correct extra findings / run | Cost / run | Turns | Minutes | Skill triggered | Errors | Leaks |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    L += [arm_row(a, rs) for a, rs in by_arm.items()]
    L += ["", "Recall: share of planted issues found. Weighted recall: critical 4, high 3, medium 2, low 1. "
              "Decoys: correct things the report called a problem. Extra findings: other problems the report "
              "raised, checked against the site source."]

    if pairs:
        L += ["", "## Paired difference (B − A)", "", "| Metric | Mean | 95% CI | Pairs |", "|---|---|---|---|"]
        for label, f in [("Recall", lambda g, r: g["recall"]),
                         ("Weighted recall", lambda g, r: g["weighted_recall"]),
                         ("Decoys flagged", lambda g, r: g["decoys_flagged"]),
                         ("Wrong extra findings", lambda g, r: g["extra_incorrect"]),
                         ("Cost (USD)", lambda g, r: r["cost_usd"] or 0.0)]:
            diffs = [f(b["grade"], b) - f(a["grade"], a) for a, b in pairs]
            lo, hi = bootstrap_ci(diffs)
            is_pct = label.startswith(("Recall", "Weighted"))
            fmt = (lambda x: f"{x:+.0%}") if is_pct else (lambda x: f"{x:+.2f}")
            ci = "needs 2+ pairs" if len(diffs) < 2 else f"{fmt(lo)} to {fmt(hi)}"
            L.append(f"| {label} | {fmt(statistics.fmean(diffs))} | {ci} | {len(diffs)} |")
        wins = sum(1 for a, b in pairs if b["grade"]["recall"] > a["grade"]["recall"])
        losses = sum(1 for a, b in pairs if b["grade"]["recall"] < a["grade"]["recall"])
        L.append(f"\nRecall per pair: B higher in {wins}, A higher in {losses}, equal in {len(pairs) - wins - losses}.")

    judge_files = sorted((root / "judge").glob("*.json")) if (root / "judge").is_dir() else []
    if judge_files:
        verdicts = [json.loads(p.read_text()) for p in judge_files]
        w = {k: sum(1 for v in verdicts if v["winner"] == k) for k in ("A", "B", "tie")}
        L += ["", "## Blind pairwise judge", "",
              f"B preferred in {w['B']}, A preferred in {w['A']}, tie in {w['tie']} of {len(verdicts)} pairs "
              "(a win counts only when the judge picks the same report in both orders).", "",
              "| Criterion | A mean | B mean |", "|---|---|---|"]
        for crit in ("accuracy", "coverage", "prioritisation", "actionability"):
            vals = {arm: [s[arm][crit] for v in verdicts for d in v["verdicts"]
                          for s in [d["scores"]] if arm in s and crit in s[arm]] for arm in ("A", "B")}
            L.append(f"| {crit} | {num(mean(vals['A']), '{:.2f}')} | {num(mean(vals['B']), '{:.2f}')} |")

    cases = sorted({r["case"] for r in runs})
    difficulty = {c: load_truth(c).get("difficulty", "basic") for c in cases}
    levels = sorted(set(difficulty.values()))
    if len(levels) > 1:
        L += ["", "## Recall by difficulty", "", "| Difficulty | " + " | ".join(by_arm) + " |",
              "|---|" + "---|" * len(by_arm)]
        for lvl in levels:
            cells = [pct(mean([r["grade"]["recall"] for r in by_arm[a]
                               if difficulty[r["case"]] == lvl and r["grade"]])) for a in by_arm]
            L.append(f"| {lvl} | " + " | ".join(cells) + " |")
        L.append("\nBasic cases plant problems visible in one page's HTML. Hard cases hide them in HTTP headers, "
                 "Google's structured-data rules, JavaScript or old URLs, which is where a specialist skill "
                 "should pull ahead.")

    L += ["", "## Recall by case", "", "| Case | Difficulty | " + " | ".join(by_arm) + " |",
          "|---|---|" + "---|" * len(by_arm)]
    for c in cases:
        cells = [pct(mean([r["grade"]["recall"] for r in by_arm[a] if r["case"] == c and r["grade"]])) for a in by_arm]
        L.append(f"| {c} | {difficulty[c]} | " + " | ".join(cells) + " |")

    L += ["", "## Each planted issue: how often it was found", "",
          "| Case | Issue | Severity | " + " | ".join(by_arm) + " |", "|---|---|---|" + "---|" * len(by_arm)]
    for c in cases:
        truth = load_truth(c)
        for it in truth["issues"]:
            cells = []
            for a in by_arm:
                hits = [i["found"] for r in by_arm[a] if r["case"] == c and r["grade"]
                        for i in r["grade"]["issues"] if i["id"] == it["id"]]
                cells.append(f"{sum(hits)}/{len(hits)}" if hits else "–")
            L.append(f"| {c} | {it['title']} | {it['severity']} | " + " | ".join(cells) + " |")

    L += ["", "## Decoys wrongly flagged", "", "| Case | Decoy | " + " | ".join(by_arm) + " |",
          "|---|---|" + "---|" * len(by_arm)]
    for c in cases:
        for d in load_truth(c)["decoys"]:
            cells = []
            for a in by_arm:
                hits = [x["flagged"] for r in by_arm[a] if r["case"] == c and r["grade"]
                        for x in r["grade"]["decoys"] if x["id"] == d["id"]]
                cells.append(f"{sum(hits)}/{len(hits)}" if hits else "–")
            L.append(f"| {c} | {d['title']} | " + " | ".join(cells) + " |")

    flagged = [r for r in runs if r["leaks"] or r["is_error"] or (r["arm"] == "B" and not r["skill_triggered"])]
    if flagged:
        L += ["", "## Runs to check", ""]
        for r in flagged:
            notes = []
            if r["is_error"]:
                notes.append(f"error (exit {r['exit_code']})")
            if r["leaks"]:
                notes.append(f"touched {r['leaks']}")
            if r["arm"] == "B" and not r["skill_triggered"]:
                notes.append("skill never invoked")
            L.append(f"- `{r['case']}/{r['arm']}-r{r['rep']}`: " + "; ".join(notes))

    out = args.out or root / "report.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
