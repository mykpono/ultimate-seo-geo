#!/usr/bin/env python3
"""Re-check a report's findings against the live site before it is published.

A finding can be true when it was read and wrong by the time the reader checks
it: a page was rewritten and its word count moved, a defect was fixed, a URL
was never given so nobody can find the page. This script re-reads the evidence
and says, finding by finding, whether it still holds.

Input is either:

  * a generate_report.py --json summary. By default the audit is run again at
    the same scope (quick or full, polite when the first run was) and findings
    are matched by key: a finding whose key is gone, from a check that ran
    again, does not hold; one whose key is back with different wording
    (usually a number) has changed. --against reads a summary you already ran
    instead of running a new one.
  * a render_report.py source (the JSON the client report is built from).
    Its findings are re-checked through their examples.

Both kinds: every example with a url and an excerpt is fetched again (one
request at a time) and the excerpt looked for on the page, and examples read
more than --max-age-days ago are listed as stale.

Verdicts: holds · changed (same problem, different wording or numbers: correct
the report copy) · does_not_hold (gone on the rerun, or its excerpt is no longer
on the page) · unreachable (the example URL did not answer) · not_rechecked (no
example to fetch and no rerun of its check; that is not a pass).

Exit codes: 0 every re-checked finding holds · 1 a finding changed or does not
hold · 3 nothing could be re-checked · 2 bad input.

    python3 finding_reprobe.py summary.json
    python3 finding_reprobe.py summary.json --against fresh-summary.json --json
    python3 finding_reprobe.py report-source.json --max-age-days 3
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from fetch_page import fetch_page  # noqa: E402

EXIT_OK, EXIT_CHANGED, EXIT_BAD_INPUT, EXIT_INCONCLUSIVE = 0, 1, 2, 3
DEFAULT_MAX_AGE_DAYS = 7
DEFAULT_DELAY = 1.0
POLITE_DELAY = 2.0
RERUN_TIMEOUT = 1800
VERDICTS = ("does_not_hold", "changed", "unreachable", "not_rechecked", "holds")

_TAG_RE = re.compile(r"<(script|style|noscript)\b.*?</\1>|<[^>]+>", re.S | re.I)


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or not isinstance(data.get("findings"), list):
        raise ValueError(f"{path} has no findings list: expected a generate_report.py --json summary "
                         "or a render_report.py source")
    return data


def input_kind(data: dict) -> str:
    """summary (generate_report.py --json) or source (render_report.py)."""
    return "summary" if "schema_version" in data and "categories" in data else "source"


def base_url(data: dict) -> str:
    url = data.get("url") if input_kind(data) == "summary" else (data.get("meta") or {}).get("site")
    return str(url or "").rstrip("/")


def _norm(text: str) -> str:
    return " ".join(html_lib.unescape(text or "").split()).lower()


def excerpt_on_page(excerpt: str, content: str) -> bool:
    """Whether the quoted text is on the page, in the markup or the visible text.

    Whitespace and case are ignored, and a trailing ellipsis (an excerpt cut to
    length) is dropped: the claim is that the words are there, not the layout.
    """
    needle = _norm(excerpt).rstrip("…").rstrip(".").strip()
    if not needle:
        return False
    return needle in _norm(content) or needle in _norm(_TAG_RE.sub(" ", content or ""))


def _parse_time(value) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip().replace("Z", "+00:00")
    try:
        when = datetime.fromisoformat(text)
    except ValueError:
        try:
            when = datetime.strptime(text[:10], "%Y-%m-%d")
        except ValueError:
            return None
    if when.tzinfo is None:
        when = when.astimezone()  # a naive time is the machine's local time, as generate_report writes it
    return when


def age_days(fetched_at, now: datetime) -> float | None:
    when = _parse_time(fetched_at)
    return None if when is None else max(0.0, (now - when).total_seconds() / 86400)


def resolve(url: str, site: str) -> str | None:
    if not isinstance(url, str) or not url.strip():
        return None
    url = url.strip()
    if url.startswith(("http://", "https://")):
        return url
    if url.startswith("/") and site.startswith(("http://", "https://")):
        return site + url
    return None


# --- the rerun ---------------------------------------------------------------------


def finding_key(finding: dict, legacy: bool = False) -> str:
    import generate_report as gr
    return gr._finding_key(finding, legacy)


def rerun_args(summary: dict, out_path: str, polite: bool, delay: float | None) -> list:
    args = [summary["url"], "--json", out_path, "--format", "none"]
    if summary.get("scope") == "quick":
        args.append("--quick")
    if delay is not None:
        args += ["--delay", str(delay)]
    elif polite or summary.get("polite"):
        args.append("--polite")
    return args


def run_audit(summary: dict, polite: bool, delay: float | None) -> dict:
    """Run the audit again at the scope of the summary; its new summary."""
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "summary.json")
        cmd = [sys.executable, os.path.join(SCRIPT_DIR, "generate_report.py"), *rerun_args(summary, out, polite, delay)]
        print("Re-running the audit: generate_report.py " + " ".join(cmd[2:]), file=sys.stderr, flush=True)
        subprocess.run(cmd, stdout=subprocess.DEVNULL, timeout=RERUN_TIMEOUT)
        if not os.path.exists(out):
            raise RuntimeError("the re-run wrote no summary; run generate_report.py by hand to see why")
        return load(out)


def compare_rerun(before: dict, after: dict) -> tuple[dict, list]:
    """{earlier finding id: {result, now?}} and the findings only the rerun has.

    Matched by key, as --previous does: IDs are renumbered every run and
    wording carries counts. A finding whose check was unmeasured on the rerun
    (throttled, errored, skipped) is not_rechecked, never gone.
    """
    earlier = [f for f in before.get("findings") or [] if isinstance(f, dict)]
    legacy = any(not f.get("key") for f in earlier)
    current = {finding_key(f, legacy): f for f in after.get("findings") or [] if isinstance(f, dict)}
    ran = after.get("sections_run")
    ran = set(ran) if isinstance(ran, list) else None
    unmeasured = set(after.get("unmeasured") or []) | set(after.get("throttled") or [])
    results, matched = {}, set()
    for f in earlier:
        key = finding_key(f, legacy)
        now = current.get(key)
        if now is not None:
            matched.add(key)
            same = now.get("finding") == f.get("finding")
            results[f.get("id")] = {"result": "holds" if same else "changed",
                                    **({} if same else {"now": now.get("finding")})}
        elif f.get("section") not in unmeasured and (ran is None or f.get("section") in ran):
            results[f.get("id")] = {"result": "gone"}
        else:
            results[f.get("id")] = {"result": "not_rechecked"}
    new = [{"id": f.get("id"), "section": f.get("section"), "finding": f.get("finding")}
           for k, f in current.items() if k not in matched]
    return results, new


# --- the excerpt pass --------------------------------------------------------------


def fetch_all(urls: list, delay: float, fetch=fetch_page) -> dict:
    """{url: {"status", "content"} or {"error"}}, one request at a time."""
    pages = {}
    for n, url in enumerate(urls):
        if n and delay:
            time.sleep(delay)
        got = fetch(url, timeout=20)
        status = got.get("status_code")
        if got.get("error") or not isinstance(status, int):
            pages[url] = {"error": got.get("error") or "no response"}
        elif status >= 400:
            pages[url] = {"error": f"HTTP {status}", "status": status}
        else:
            pages[url] = {"status": status, "content": got.get("content") or ""}
    return pages


def check_examples(finding: dict, site: str, pages: dict, now: datetime, max_age: float) -> list:
    out = []
    for ex in finding.get("examples") or []:
        if not isinstance(ex, dict):
            continue
        url = resolve(ex.get("url"), site)
        entry = {"url": url or ex.get("url"), "fetched_at": ex.get("fetched_at")}
        days = age_days(ex.get("fetched_at"), now)
        if days is not None:
            entry["age_days"] = round(days, 1)
            entry["stale"] = days > max_age
        if url is None:
            entry["result"] = "no_url"
        elif not ex.get("excerpt"):
            entry["result"] = "no_excerpt"
        elif url not in pages:
            entry["result"] = "not_fetched"
        elif "error" in pages[url]:
            entry["result"], entry["error"] = "unreachable", pages[url]["error"]
        else:
            entry["result"] = "found" if excerpt_on_page(ex["excerpt"], pages[url]["content"]) else "missing"
        out.append(entry)
    return out


def verdict(rerun: dict | None, examples: list, not_a_page: bool = False) -> tuple[str, str]:
    """One verdict and its reason, from the rerun and the excerpt checks."""
    results = {e["result"] for e in examples}
    if rerun and rerun["result"] == "gone":
        return "does_not_hold", "its check ran again and no longer raises it"
    if "missing" in results:
        missing = next(e["url"] for e in examples if e["result"] == "missing")
        return "does_not_hold", f"the quoted text is no longer on {missing}"
    if rerun and rerun["result"] == "changed":
        return "changed", f"now reads: {rerun['now']}"
    if "unreachable" in results and not (rerun and rerun["result"] == "holds") and "found" not in results:
        bad = next(e for e in examples if e["result"] == "unreachable")
        return "unreachable", f"{bad['url']}: {bad.get('error')}"
    if (rerun and rerun["result"] == "holds") or "found" in results:
        how = [x for x in ("its check raised it again" if rerun and rerun["result"] == "holds" else "",
                           "the quoted text is still on the page" if "found" in results else "") if x]
        return "holds", " and ".join(how)
    if not examples and not_a_page and not rerun:
        return "not_rechecked", "not about a page (examples: []): re-read it at its source"
    if not examples:
        return "not_rechecked", "no example URL to re-check" + (" and its check was not re-run" if not rerun else
                                                                ("; its check was unmeasured on the re-run"
                                                                 if rerun["result"] == "not_rechecked" else ""))
    return "not_rechecked", ("its check was unmeasured on the re-run" if rerun and rerun["result"] == "not_rechecked"
                             else "its examples quote no text to look for")


def reprobe(data: dict, against: dict | None = None, rerun: bool = True, polite: bool = False,
            delay: float | None = None, max_age: float = DEFAULT_MAX_AGE_DAYS, fetch=fetch_page,
            now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    kind = input_kind(data)
    site = base_url(data)
    findings = [f for f in data["findings"] if isinstance(f, dict)]

    rerun_results, new, rerun_info = {}, [], None
    if kind == "summary" and (against is not None or rerun):
        after = against if against is not None else run_audit(data, polite, delay)
        rerun_results, new = compare_rerun(data, after)
        rerun_info = {"timestamp": after.get("timestamp"), "scope": after.get("scope"),
                      "throttled": after.get("throttled") or [], "unmeasured": after.get("unmeasured") or []}

    wanted = []
    for f in findings:
        for ex in f.get("examples") or []:
            url = resolve(ex.get("url"), site) if isinstance(ex, dict) and ex.get("excerpt") else None
            if url and url not in wanted:
                wanted.append(url)
    wait = delay if delay is not None else (POLITE_DELAY if polite or data.get("polite") else DEFAULT_DELAY)
    pages = fetch_all(wanted, wait, fetch) if wanted else {}

    rows = []
    for f in findings:
        if kind == "source" and f.get("kind") == "keep" and not f.get("examples"):
            continue
        examples = check_examples(f, site, pages, now, max_age)
        result = rerun_results.get(f.get("id"))
        v, why = verdict(result, examples, not_a_page=f.get("examples") == [])
        rows.append({"id": f.get("id"), "finding": f.get("finding") or f.get("title"), "verdict": v, "why": why,
                     **({"rerun": result["result"]} if result else {}), "examples": examples})
    counts = {v: sum(1 for r in rows if r["verdict"] == v) for v in VERDICTS}
    stale = [{"id": r["id"], "url": e["url"], "age_days": e["age_days"]}
             for r in rows for e in r["examples"] if e.get("stale")]
    return {"kind": kind, "site": site, "rechecked_at": now.astimezone().isoformat(timespec="seconds"),
            "max_age_days": max_age, "rerun": rerun_info, "counts": counts, "findings": rows,
            "new_findings": new, "stale_examples": stale}


def exit_code(result: dict) -> int:
    counts = result["counts"]
    if counts["does_not_hold"] or counts["changed"]:
        return EXIT_CHANGED
    if not counts["holds"]:
        return EXIT_INCONCLUSIVE
    return EXIT_OK


LABEL = {"holds": "holds", "changed": "CHANGED", "does_not_hold": "DOES NOT HOLD",
         "unreachable": "unreachable", "not_rechecked": "not re-checked"}


def to_markdown(result: dict) -> str:
    c = result["counts"]
    lines = [f"# Finding re-check: {result['site'] or 'report'}", "",
             f"Re-checked {result['rechecked_at']} · {len(result['findings'])} findings: "
             f"{c['holds']} hold, {c['changed']} changed, {c['does_not_hold']} do not hold, "
             f"{c['unreachable']} unreachable, {c['not_rechecked']} not re-checked."]
    if result["rerun"]:
        r = result["rerun"]
        lines.append(f"Audit re-run {r['timestamp']} ({r['scope']})."
                     + (f" Throttled on the re-run (not re-checked): {', '.join(r['throttled'])}." if r["throttled"] else ""))
    if c["does_not_hold"] or c["changed"]:
        lines.append("Correct or drop the findings marked CHANGED or DOES NOT HOLD before the report goes out.")
    lines += ["", "| ID | Verdict | Finding | Why |", "|---|---|---|---|"]
    order = {v: n for n, v in enumerate(VERDICTS)}
    for r in sorted(result["findings"], key=lambda r: (order[r["verdict"]], str(r["id"]))):
        text = str(r["finding"] or "").replace("|", "\\|")
        lines.append(f"| {r['id']} | {LABEL[r['verdict']]} | {text[:120]} | {r['why'].replace('|', '/')} |")
    if result["stale_examples"]:
        lines += ["", f"Examples read more than {result['max_age_days']:g} days ago (re-read before quoting their numbers):"]
        lines += [f"- {s['id']}: {s['url']} ({s['age_days']:g} days)" for s in result["stale_examples"]]
    if result["new_findings"]:
        lines += ["", "New on the re-run (not in the report yet):"]
        lines += [f"- {n['section']}: {n['finding']}" for n in result["new_findings"]]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("input", help="generate_report.py --json summary, or a render_report.py source")
    parser.add_argument("--against", help="A summary already re-run on the same site; skips running the audit again")
    parser.add_argument("--no-rerun", action="store_true", help="Do not re-run the audit; only re-fetch example excerpts")
    parser.add_argument("--polite", action="store_true", help="For sites that rate-limit: polite re-run, 2 s between fetches")
    parser.add_argument("--delay", type=float, help="Seconds between requests (0-30); implies --polite")
    parser.add_argument("--max-age-days", type=float, default=DEFAULT_MAX_AGE_DAYS,
                        help=f"List examples read longer ago than this (default {DEFAULT_MAX_AGE_DAYS})")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of Markdown")
    parser.add_argument("--output", help="Also write the result (Markdown, or JSON with --json) to this path")
    args = parser.parse_args(argv)
    if args.delay is not None and not 0 <= args.delay <= 30:
        parser.error("--delay must be from 0 to 30 seconds")
    try:
        data = load(args.input)
        against = load(args.against) if args.against else None
        if input_kind(data) == "summary" and not data.get("url"):
            raise ValueError("the summary names no url to re-check")
        result = reprobe(data, against=against, rerun=not args.no_rerun, polite=args.polite or args.delay is not None,
                         delay=args.delay, max_age=args.max_age_days)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"error": str(exc)}) if args.json else f"error: {exc}", file=sys.stderr)
        return EXIT_BAD_INPUT
    text = json.dumps(result, indent=2) if args.json else to_markdown(result)
    print(text)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text + ("\n" if args.json else ""))
    return exit_code(result)


if __name__ == "__main__":
    sys.exit(main())
