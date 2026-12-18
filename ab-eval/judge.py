#!/usr/bin/env python3
"""Blind pairwise judging of arm A vs arm B, for what recall cannot measure.

1. Normalise: each report is rewritten as a plain numbered list of
   Problem / Evidence / Fix, in its original order, with scores, headings,
   branding, emoji, tool names and anything else that could reveal which arm
   wrote it removed. Cached as normalized.md in the run dir.
2. Judge: a model compares the two normalised reports for the same case and
   repetition against the site's source, once in each order. A winner counts
   only when both orders agree; otherwise it is a tie.

Results go to <run_root>/judge/<case>-r<rep>.json.

    python3 ab-eval/judge.py ab-eval/runs/20261208-120000
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import ask_json, ask_text, run_report_text, site_evidence  # noqa: E402

NORMALIZE_PROMPT = """Rewrite the SEO audit below as a plain numbered list of the problems it reports.

For each problem, exactly three lines:
Problem: ...
Evidence: ...
Fix: ...

Rules:
- Keep the report's own order and every concrete fact: URLs, numbers, element names, code snippets.
- Remove scores, grades, health scores, severity labels, section headings, emoji, tables, branding,
  mode or phase names, names of tools or scripts, and anything about how the audit was produced.
- Do not add, merge, drop, reorder or judge anything. General advice that names no problem on this
  site goes in one final item "General advice:" as one line.

Answer with ONLY the list, nothing before or after it.

<report>
{report}
</report>
"""

JUDGE_PROMPT = """Two SEO audits of the same website are below, as plain lists. Compare them as the site owner
would: which one would you rather act on?

## The website's source (every text file, as served), then its live HTTP responses
{site}

## What the owner asked
{prompt}

## Audit 1
{one}

## Audit 2
{two}

Score each audit from 1 to 5 on:
- accuracy: problems it reports really exist in the source or the live responses; nothing invented or wrong.
  Some checks measure the live site in ways no file shows (a phone-sized render, tap targets, page speed,
  word counts). Such a claim is unverifiable, not wrong: it neither earns nor loses accuracy unless the
  source or the live responses contradict it.
- coverage: it finds the problems that matter on this site
- prioritisation: the most damaging problems come first
- actionability: fixes are specific and correct enough to implement as written

Then pick the audit the owner should act on. Length alone is not a merit; padding and generic advice
count against an audit. Answer with ONLY a JSON object:
{{"scores": {{"1": {{"accuracy": 0, "coverage": 0, "prioritisation": 0, "actionability": 0}},
             "2": {{"accuracy": 0, "coverage": 0, "prioritisation": 0, "actionability": 0}}}},
  "winner": "1" | "2" | "tie", "reason": "<two sentences>"}}
"""


def normalized(run_dir: Path, model: str) -> str:
    cache = run_dir / "normalized.md"
    if cache.exists():
        return cache.read_text(encoding="utf-8")
    report = run_report_text(run_dir)
    text = "(empty report)" if not report.strip() else \
        ask_text(NORMALIZE_PROMPT.format(report=report[:150_000]), model=model).strip()
    cache.write_text(text, encoding="utf-8")
    return text


def judge_pair(run_root: Path, case: str, rep: int, model: str, force: bool) -> dict:
    out = run_root / "judge" / f"{case}-r{rep}.json"
    if out.exists() and not force:
        return json.loads(out.read_text())
    a_dir, b_dir = run_root / case / f"A-r{rep}", run_root / case / f"B-r{rep}"
    meta = json.loads((a_dir / "meta.json").read_text())
    a, b = normalized(a_dir, model), normalized(b_dir, model)
    site = site_evidence(case, meta["url"])
    verdicts = []
    for first, second, labels in ((a, b, {"1": "A", "2": "B"}), (b, a, {"1": "B", "2": "A"})):
        v = ask_json(JUDGE_PROMPT.format(site=site, prompt=meta["prompt"], one=first, two=second), model=model)
        winner = labels.get(str(v.get("winner")), "tie")
        scores = {labels[k]: s for k, s in (v.get("scores") or {}).items() if k in labels}
        verdicts.append({"order": f"{labels['1']} first", "winner": winner, "scores": scores,
                         "reason": v.get("reason", "")})
    final = verdicts[0]["winner"] if verdicts[0]["winner"] == verdicts[1]["winner"] else "tie"
    result = {"case": case, "rep": rep, "winner": final, "judge_model": model, "verdicts": verdicts}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_root", type=Path)
    ap.add_argument("--model", default="sonnet", help="normaliser and judge model (default sonnet)")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    pairs = []
    for a_meta in sorted(args.run_root.glob("*/A-r*/meta.json")):
        case, rep = a_meta.parent.parent.name, int(a_meta.parent.name.split("-r")[1])
        if (args.run_root / case / f"B-r{rep}" / "meta.json").exists():
            pairs.append((case, rep))
    if not pairs:
        raise SystemExit(f"No A/B pairs under {args.run_root}")
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = {pool.submit(judge_pair, args.run_root, c, r, args.model, args.force): (c, r) for c, r in pairs}
        for fut in as_completed(futures):
            c, r = futures[fut]
            try:
                print(f"{c} r{r}: winner {fut.result()['winner']}")
            except Exception as exc:
                print(f"{c} r{r}: FAILED {exc!r}")


if __name__ == "__main__":
    main()
