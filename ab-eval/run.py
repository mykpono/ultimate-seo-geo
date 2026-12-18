#!/usr/bin/env python3
"""Run the A/B eval: the same audit prompt with and without the skill.

Arm A: baseline. Same model and tools, no skills at all.
Arm B: the skill, installed as a project skill from a clean copy of this repo
       (no tests, evals or answer keys).

Both arms run headless in a throwaway directory outside your home folder, with
only project settings loaded: no user skills, plugins, hooks, MCP servers or
parent CLAUDE.md files. A preflight asks each arm which skills it can see and
stops if the isolation is wrong.

    python3 ab-eval/run.py --reps 3                       # every case, both arms
    python3 ab-eval/run.py --cases saas-indexing --reps 1 --model sonnet
    python3 ab-eval/run.py --base-url 'https://abeval-{case}.vercel.app'   # deployed fixtures

Output: ab-eval/runs/<timestamp>/<case>/<arm>-r<rep>/ with transcript.jsonl,
report.md (the final answer), artifacts/ (files the agent wrote) and meta.json.
Then run grade.py, judge.py and report.py on that directory.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import random
import re
import shutil
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import serve  # noqa: E402
from common import (  # noqa: E402
    AB_ROOT, ALLOWED_TOOLS, ARMS, SKILL_NAME, claude_cmd, collect_artifacts, list_cases, load_truth,
    make_skill_copy, make_workdir, parse_stream, run_claude,
)

ISOLATION_PROMPT = (
    "List the exact name of every skill available to you through the Skill tool, one per line, "
    "and nothing else. If there are none, write NONE."
)
SEO_SKILL = re.compile(r"seo|geo|aeo|search|schema|audit", re.I)


def check_isolation(skill_copy: Path, model: str) -> dict:
    """Ask each arm what skills it sees. A: no SEO-ish skill. B: ours and no other SEO-ish skill."""
    seen = {}
    for arm in ("A", "B"):
        work = make_workdir(arm, skill_copy if arm == "B" else None)
        try:
            cmd = claude_cmd(model=model, effort=None, budget=None, output="text")
            code, out, err = run_claude(cmd, ISOLATION_PROMPT, work, timeout=300)
        finally:
            shutil.rmtree(work, ignore_errors=True)
        if code != 0:
            raise SystemExit(f"Isolation check for arm {arm} failed to run: {err.strip()[:300]}")
        seen[arm] = [ln.strip(" -*`") for ln in out.splitlines() if ln.strip() and ln.strip() != "NONE"]
    problems = []
    if any(SKILL_NAME in s for s in seen["A"]):
        problems.append("arm A can see ultimate-seo-geo")
    other_a = [s for s in seen["A"] if SEO_SKILL.search(s)]
    other_b = [s for s in seen["B"] if SEO_SKILL.search(s) and SKILL_NAME not in s]
    if other_a:
        problems.append(f"arm A sees SEO-related skills: {other_a}")
    if other_b:
        problems.append(f"arm B sees other SEO-related skills: {other_b}")
    if not any(SKILL_NAME in s for s in seen["B"]):
        problems.append("arm B cannot see ultimate-seo-geo")
    if problems:
        raise SystemExit("Isolation check failed:\n  " + "\n  ".join(problems) + f"\nSkills seen: {seen}")
    return seen


def run_one(job: dict, args, skill_copy: Path, out_root: Path) -> dict:
    case, arm, rep, url = job["case"], job["arm"], job["rep"], job["url"]
    run_dir = out_root / case / f"{arm}-r{rep}"
    if (run_dir / "meta.json").exists() and not args.force:
        return json.loads((run_dir / "meta.json").read_text())
    if run_dir.exists():  # a forced redo: drop the old grade, normalised text and artifacts with it
        shutil.rmtree(run_dir)
    stale_judge = out_root / "judge" / f"{case}-r{rep}.json"
    if stale_judge.exists():
        stale_judge.unlink()
    run_dir.mkdir(parents=True, exist_ok=True)
    prompt = load_truth(case)["prompt"].format(url=url)
    work = make_workdir(arm, skill_copy if arm == "B" else None)
    started = time.time()
    try:
        cmd = claude_cmd(model=args.model, effort=args.effort, budget=args.budget, tools=ALLOWED_TOOLS)
        code, out, err = run_claude(cmd, prompt, work, args.timeout, transcript=run_dir / "transcript.jsonl")
        summary = parse_stream(out, forbid_skill_mentions=(arm == "A"))
        (run_dir / "report.md").write_text(summary.result_text, encoding="utf-8")
        artifacts = collect_artifacts(work, run_dir / "artifacts")
    finally:
        if args.keep_workdirs:
            print(f"  kept workdir {work}")
        else:
            shutil.rmtree(work, ignore_errors=True)
    meta = {
        "case": case, "arm": arm, "rep": rep, "url": url, "model": args.model, "effort": args.effort,
        "prompt": prompt, "exit_code": code, "stderr_tail": err.strip()[-2000:],
        "is_error": summary.is_error or code != 0, "cost_usd": summary.cost_usd,
        "num_turns": summary.num_turns, "duration_ms": summary.duration_ms, "usage": summary.usage,
        "tool_counts": summary.tool_counts, "skills_available": summary.skills_available,
        "skills_invoked": summary.skills_invoked,
        "skill_triggered": any(SKILL_NAME in s for s in summary.skills_invoked),
        "leaks": summary.leaks, "artifacts": artifacts, "wall_seconds": round(time.time() - started, 1),
    }
    (run_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", default="all", help="comma-separated fixture names, or 'all'")
    ap.add_argument("--arms", default="A,B", help=f"comma-separated arms ({', '.join(ARMS)})")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--model", help="model for both arms (default: your CLI default)")
    ap.add_argument("--effort", help="effort level for both arms")
    ap.add_argument("--budget", type=float, default=5.0, help="max USD per run (default 5)")
    ap.add_argument("--timeout", type=int, default=2400, help="seconds per run (default 2400)")
    ap.add_argument("--jobs", type=int, default=2, help="runs in parallel (default 2)")
    ap.add_argument("--base-url", help="URL template for deployed fixtures, e.g. https://abeval-{case}.vercel.app; "
                                       "default serves them locally")
    ap.add_argument("--port-base", type=int, default=8801)
    ap.add_argument("--skill-path", type=Path, default=AB_ROOT.parent, help="skill root to test (default: this repo)")
    ap.add_argument("--out", type=Path, help="output dir (default ab-eval/runs/<timestamp>)")
    ap.add_argument("--skip-isolation-check", action="store_true")
    ap.add_argument("--isolation-model", default="haiku")
    ap.add_argument("--keep-workdirs", action="store_true")
    ap.add_argument("--force", action="store_true", help="redo runs that already have meta.json")
    ap.add_argument("--seed", type=int, default=7, help="shuffles run order so arms share time-of-day effects")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cases = list_cases() if args.cases == "all" else [c.strip() for c in args.cases.split(",")]
    arms = [a.strip() for a in args.arms.split(",")]
    unknown = [c for c in cases if c not in list_cases()] + [a for a in arms if a not in ARMS]
    if unknown:
        ap.error(f"unknown case/arm: {unknown}")

    servers, urls = [], {}
    for i, case in enumerate(cases):
        if args.base_url:
            urls[case] = args.base_url.format(case=case).rstrip("/") + "/"
        else:
            port = args.port_base + i
            urls[case] = f"http://127.0.0.1:{port}/"
            if not args.dry_run:
                servers.append(serve.start(case, port))

    jobs = [{"case": c, "arm": a, "rep": r, "url": urls[c]}
            for r in range(1, args.reps + 1) for c in cases for a in arms]
    random.Random(args.seed).shuffle(jobs)

    out_root = args.out or AB_ROOT / "runs" / dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    print(f"{len(jobs)} runs -> {out_root}")
    if not args.base_url:
        print("NOTE: fixtures are served on 127.0.0.1. The skill's fetch scripts refuse loopback addresses "
              "(SSRF guard), so arm B falls back to curl/WebFetch. Deploy the fixtures and pass --base-url "
              "for a fair comparison; see ab-eval/README.md.")
    if args.dry_run:
        for j in jobs:
            print(f"  {j['case']:16} {j['arm']} r{j['rep']}  {j['url']}")
        return

    out_root.mkdir(parents=True, exist_ok=True)
    skill_tmp = Path(tempfile.mkdtemp(prefix="abeval-skill-"))
    try:
        skill_copy = make_skill_copy(skill_tmp / SKILL_NAME, args.skill_path.resolve())
        isolation = None
        if not args.skip_isolation_check:
            print("Checking isolation (what skills each arm can see)…")
            isolation = check_isolation(skill_copy, args.isolation_model)
            print("  ok")
        (out_root / "config.json").write_text(json.dumps({
            "started": dt.datetime.now().isoformat(timespec="seconds"), "cases": cases, "arms": arms,
            "reps": args.reps, "model": args.model, "effort": args.effort, "budget_usd": args.budget,
            "urls": urls, "base_url_kind": "deployed" if args.base_url else "loopback",
            "allowed_tools": ALLOWED_TOOLS, "skill_path": str(args.skill_path.resolve()),
            "isolation_check": isolation,
        }, indent=2), encoding="utf-8")

        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            futures = {pool.submit(run_one, j, args, skill_copy, out_root): j for j in jobs}
            for n, fut in enumerate(as_completed(futures), 1):
                j = futures[fut]
                try:
                    m = fut.result()
                    flag = " ERROR" if m["is_error"] else ""
                    flag += f" LEAK{m['leaks']}" if m["leaks"] else ""
                    flag += " (skill not triggered)" if j["arm"] == "B" and not m["skill_triggered"] else ""
                    cost = f"${m['cost_usd']:.2f}" if m.get("cost_usd") is not None else "$?"
                    print(f"[{n}/{len(jobs)}] {j['case']} {j['arm']} r{j['rep']}: {cost}, "
                          f"{m.get('num_turns')} turns, {m['wall_seconds']}s{flag}")
                except Exception as exc:  # report and keep going; the run can be retried
                    print(f"[{n}/{len(jobs)}] {j['case']} {j['arm']} r{j['rep']}: FAILED {exc!r}")
    finally:
        shutil.rmtree(skill_tmp, ignore_errors=True)
        for s in servers:
            serve.stop(s)
    print(f"\nNext: python3 ab-eval/grade.py {out_root} && python3 ab-eval/judge.py {out_root} "
          f"&& python3 ab-eval/report.py {out_root}")


if __name__ == "__main__":
    main()
