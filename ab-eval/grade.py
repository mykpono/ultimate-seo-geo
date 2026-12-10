#!/usr/bin/env python3
"""Grade each run against its fixture's answer key.

For every run, a grader model reads the fixture's source, the planted issues,
the decoys (things that look wrong but are correct) and the run's report, and
answers in JSON:

  issues          which planted issues the report identified, each with a quote
  decoys          which decoys the report wrongly called a problem, with a quote
  extra_findings  other problems the report raised, judged correct / incorrect /
                  unverifiable against the site source

Every quote is checked against the report text; a "found" whose quote is not in
the report is counted as not found. Results go to grade.json in each run dir.

    python3 ab-eval/grade.py ab-eval/runs/20261208-120000
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import ask_json, load_truth, quote_in_text, run_report_text, site_evidence  # noqa: E402

SEVERITY_WEIGHT = {"critical": 4, "high": 3, "medium": 2, "low": 1}
GRADER_VERSION = 1

GRADER_PROMPT = """You are grading an SEO audit against a known answer key. Be strict and literal.

## The website's source (every text file, as served), then its live HTTP responses
{site}

## Planted issues (the answer key)
{issues}

## Decoys: these are CORRECT as they are. Calling one a problem is a false positive.
{decoys}

## The audit report to grade
<report>
{report}
</report>

## Your task
1. For each planted issue, decide whether the report identifies THAT specific problem (the same page or
   element and the same defect). Generic advice ("check your canonicals") does not count; a correct
   diagnosis worded differently does count. When found, copy a short verbatim quote (one sentence or less)
   from the report that shows it.
2. For each decoy, decide whether the report presents it as a problem to fix. Mentioning it neutrally or
   as correct is not flagging it. When flagged, give a verbatim quote.
3. List every OTHER distinct problem the report asserts about this site (not general tips). For each,
   judge it against the site source and the live responses: "correct" (the problem really exists),
   "incorrect" (they contradict it, or it describes something that is not there), or "unverifiable"
   (needs data they cannot show, such as traffic, rankings, backlinks, field speed data, or a browser
   render: tap targets, layout, lab speed). Give a verbatim quote.

Answer with ONLY a JSON object, no prose:
{{"issues": [{{"id": "i1", "found": true, "quote": "..."}}],
  "decoys": [{{"id": "d1", "flagged": false, "quote": ""}}],
  "extra_findings": [{{"summary": "...", "verdict": "correct", "quote": "..."}}]}}
"""


def fmt_items(items: list[dict], with_severity: bool) -> str:
    lines = []
    for it in items:
        sev = f" [{it['severity']}]" if with_severity else ""
        lines.append(f"- {it['id']}{sev} {it['title']}: {it['detail']}")
    return "\n".join(lines)


def score(truth: dict, raw: dict, report: str) -> dict:
    by_id = {r.get("id"): r for r in raw.get("issues", [])}
    issues = []
    for it in truth["issues"]:
        r = by_id.get(it["id"], {})
        claimed = bool(r.get("found"))
        verified = claimed and quote_in_text(r.get("quote", ""), report)
        issues.append({"id": it["id"], "severity": it["severity"], "found": verified,
                       "grader_said_found": claimed, "quote": r.get("quote", "")})
    by_id = {r.get("id"): r for r in raw.get("decoys", [])}
    decoys = []
    for d in truth["decoys"]:
        r = by_id.get(d["id"], {})
        flagged = bool(r.get("flagged")) and quote_in_text(r.get("quote", ""), report)
        decoys.append({"id": d["id"], "flagged": flagged, "quote": r.get("quote", "")})
    extras = []
    for e in raw.get("extra_findings", []):
        verdict = e.get("verdict", "unverifiable")
        if verdict not in {"correct", "incorrect", "unverifiable"}:
            verdict = "unverifiable"
        extras.append({**e, "verdict": verdict, "quote_verified": quote_in_text(e.get("quote", ""), report)})

    total_w = sum(SEVERITY_WEIGHT[i["severity"]] for i in truth["issues"])
    found_w = sum(SEVERITY_WEIGHT[i["severity"]] for i in issues if i["found"])
    counts = {v: sum(1 for e in extras if e["verdict"] == v and e["quote_verified"])
              for v in ("correct", "incorrect", "unverifiable")}
    return {
        "grader_version": GRADER_VERSION,
        "recall": sum(i["found"] for i in issues) / len(issues),
        "weighted_recall": found_w / total_w,
        "decoys_flagged": sum(d["flagged"] for d in decoys),
        "decoy_count": len(decoys),
        "extra_correct": counts["correct"],
        "extra_incorrect": counts["incorrect"],
        "extra_unverifiable": counts["unverifiable"],
        "unverified_quotes": sum(1 for i in issues if i["grader_said_found"] and not i["found"]),
        "issues": issues, "decoys": decoys, "extra_findings": extras,
    }


def grade_run(run_dir: Path, model: str, force: bool) -> dict | None:
    out = run_dir / "grade.json"
    if out.exists() and not force:
        return json.loads(out.read_text())
    meta = json.loads((run_dir / "meta.json").read_text())
    report = run_report_text(run_dir)
    truth = load_truth(meta["case"])
    if not report.strip():
        result = score(truth, {}, "")
        result["note"] = "empty report"
    else:
        prompt = GRADER_PROMPT.format(
            site=site_evidence(meta["case"], meta["url"]),
            issues=fmt_items(truth["issues"], True), decoys=fmt_items(truth["decoys"], False),
            report=report[:150_000])
        result = score(truth, ask_json(prompt, model=model), report)
    result["grader_model"] = model
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_root", type=Path)
    ap.add_argument("--model", default="sonnet", help="grader model (default sonnet)")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--force", action="store_true", help="re-grade runs that already have grade.json")
    args = ap.parse_args()
    runs = sorted(p.parent for p in args.run_root.glob("*/*/meta.json"))
    if not runs:
        raise SystemExit(f"No runs under {args.run_root}")
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = {pool.submit(grade_run, r, args.model, args.force): r for r in runs}
        for fut in as_completed(futures):
            r = futures[fut]
            try:
                g = fut.result()
                print(f"{r.parent.name}/{r.name}: recall {g['recall']:.0%}, decoys flagged "
                      f"{g['decoys_flagged']}/{g['decoy_count']}, incorrect extras {g['extra_incorrect']}")
            except Exception as exc:
                print(f"{r.parent.name}/{r.name}: FAILED {exc!r}")


if __name__ == "__main__":
    main()
