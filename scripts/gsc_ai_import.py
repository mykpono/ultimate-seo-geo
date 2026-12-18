#!/usr/bin/env python3
"""
Ingest a hand-exported Search Console "Search Generative AI" performance CSV.

PREFER THE API
--------------
Since December 9, 2026 the Search Analytics API returns this data directly:

    python scripts/gsc_query.py sc-domain:example.com --generative-ai --top-pages 20 --json

Use this script when the API is not an option: no Search Console sign-in on this
machine, or a CSV the user already exported from the Search Console interface. It
normalises the export into the same flat row shape `gsc_query.py:format_rows()`
produces, so it can flow into a report.

WHAT THE DATA CONTAINS
----------------------
The Search Generative AI performance reports (launched June 3, 2026) cover AI
Overviews, AI Mode and Discover's AI features, by page, country, device and date.
Impressions from the start; clicks and CTR since December 1, 2026, so exports made
before then have an impressions column only. There is no position and no query
data in any export. This script never derives a missing metric: an export without
a clicks column reports no clicks, and CTR is computed only from a clicks column.

Usage:
    python gsc_ai_import.py exported-ai-performance.csv
    python gsc_ai_import.py exported-ai-performance.csv --json
    python gsc_ai_import.py exported-ai-performance.csv --top 20
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path

# Search Console localises and varies its CSV headers by report tab. Map the ones
# we understand onto the dimension names gsc_query.py already emits.
DIMENSION_ALIASES = {
    "page": "page",
    "pages": "page",
    "url": "page",
    "top pages": "page",
    "landing page": "page",
    "country": "country",
    "countries": "country",
    "device": "device",
    "devices": "device",
    "date": "date",
    "dates": "date",
}

IMPRESSION_ALIASES = {"impressions", "impression", "total impressions"}
# In the reports since December 1, 2026. CTR is recomputed from clicks and impressions
# rather than parsed: the export formats it per locale ("3.4%", "3,4 %").
CLICK_ALIASES = {"clicks", "click", "total clicks"}
CTR_ALIASES = {"ctr", "average ctr"}

# Fields the report does not contain. If a CSV somehow carries them, they are not
# generative-AI metrics and must not be presented as such.
UNSUPPORTED_METRICS = {"position", "average position"}


def _normalise_header(name: str) -> str:
    return name.replace("﻿", "").strip().lower()


# Group separators Search Console uses across locales: space, no-break and thin spaces, apostrophes.
_GROUP_SPACES = re.compile(r"[\s\u00a0\u202f\u2009'\u2019]")


def _parse_impressions(raw: str) -> int | None:
    """Parse an impression count in any locale's format; None when it is not a number.

    Impressions are whole numbers, so one separator followed by exactly three digits
    ("1,234", "1.234", "1 234") is a thousands separator, never a decimal point.
    A blank cell is 0.
    """
    cleaned = _GROUP_SPACES.sub("", raw or "")
    if not cleaned:
        return 0
    if re.fullmatch(r"\d+", cleaned):
        return int(cleaned)
    if re.fullmatch(r"\d{1,3}([.,])\d{3}(?:\1\d{3})*", cleaned):
        return int(re.sub(r"[.,]", "", cleaned))
    grouped = re.fullmatch(r"(\d{1,3}(?:([.,])\d{3})*)([.,])(\d+)", cleaned)
    if grouped and grouped.group(2) and grouped.group(2) != grouped.group(3):
        # "1,234.0" or "1.234,0": group separator, then a different decimal mark.
        whole = re.sub(r"[.,]", "", grouped.group(1))
        return int(float(f"{whole}.{grouped.group(4)}"))
    if re.fullmatch(r"\d+[.,]\d+", cleaned):
        return int(float(cleaned.replace(",", ".")))
    return None


def import_ai_csv(path: str) -> dict:
    """Read an exported generative-AI performance CSV into normalised rows."""
    csv_path = Path(path)
    if not csv_path.is_file():
        return {"error": f"File not found: {path}"}

    try:
        text = csv_path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return {"error": f"Could not decode {path} as UTF-8. Re-export the CSV from Search Console."}

    reader = csv.reader(text.splitlines())
    try:
        header = next(reader)
    except StopIteration:
        return {"error": f"{path} is empty."}

    headers = [_normalise_header(h) for h in header]

    dimension_cols: list[tuple[int, str]] = []
    impression_col: int | None = None
    click_col: int | None = None
    ignored: list[str] = []

    for i, h in enumerate(headers):
        if h in DIMENSION_ALIASES:
            dimension_cols.append((i, DIMENSION_ALIASES[h]))
        elif h in IMPRESSION_ALIASES:
            impression_col = i
        elif h in CLICK_ALIASES:
            click_col = i
        elif h in CTR_ALIASES:
            continue  # recomputed from clicks and impressions
        elif h in UNSUPPORTED_METRICS:
            ignored.append(h)

    if impression_col is None:
        return {
            "error": (
                f"No impressions column found in {path}. Columns seen: {headers}. "
                "Export the Search Generative AI performance report from Search Console, "
                "not the standard Performance report."
            )
        }
    if not dimension_cols:
        return {
            "error": (
                f"No recognised dimension column (page, country, device, date) in {path}. "
                f"Columns seen: {headers}."
            )
        }

    dimensions = [name for _, name in dimension_cols]
    rows: list[dict] = []
    unparseable: list[dict] = []
    for line_no, record in enumerate(reader, start=2):
        if not record or all(not c.strip() for c in record):
            continue
        entry: dict = {}
        for idx, name in dimension_cols:
            entry[name] = record[idx].strip() if idx < len(record) else ""
        raw = record[impression_col] if impression_col < len(record) else ""
        impressions = _parse_impressions(raw)
        if impressions is None:
            # Left out of rows and totals, and reported: a zero would understate the report silently.
            unparseable.append({"line": line_no, "value": raw, **entry})
            continue
        entry["impressions"] = impressions
        if click_col is not None:
            clicks = _parse_impressions(record[click_col] if click_col < len(record) else "")
            if clicks is None:
                unparseable.append({"line": line_no, "value": record[click_col], "column": "clicks", **entry})
                continue
            entry["clicks"] = clicks
            entry["ctr"] = round(clicks / impressions, 4) if impressions else 0.0
        rows.append(entry)

    has_clicks = click_col is not None
    total_impressions = sum(r["impressions"] for r in rows)
    result = {
        "source_file": str(csv_path),
        "surface": "google_generative_ai",
        "dimensions": dimensions,
        "rows": rows,
        "total_impressions": total_impressions,
        "row_count": len(rows),
        "ignored_columns": ignored,
        "unparseable_impressions": {"count": len(unparseable), "rows": unparseable[:20]},
        "metrics_unavailable": (["position", "queries"] if has_clicks else ["clicks", "ctr", "position", "queries"]),
        "note": (
            ("Clicks, impressions and CTR from generative AI features. " if has_clicks else
             "Impressions only: this export has no clicks column (exports made before December 1, 2026 "
             "had none). Re-export, or use gsc_query.py --generative-ai, for clicks and CTR. ")
            + "The reports carry no position or query data; do not derive or estimate them. "
            "For the themes behind AI impressions, read the Generative AI card in Search Console's Insights report."
        ),
    }
    if has_clicks:
        result["total_clicks"] = sum(r["clicks"] for r in rows)
        result["ctr"] = round(result["total_clicks"] / total_impressions, 4) if total_impressions else 0.0
    return result


def print_human(result: dict, top: int) -> None:
    if "error" in result:
        print(f"Error: {result['error']}")
        sys.exit(1)

    print(f"Search Console — Generative AI performance (imported CSV)")
    print(f"Source: {result['source_file']}")
    print(f"Dimensions: {', '.join(result['dimensions'])}")
    print("=" * 70)

    bad = result.get("unparseable_impressions") or {}
    if bad.get("count"):
        examples = ", ".join(f"line {b['line']}: {b['value']!r}" for b in bad["rows"][:5])
        print(f"Warning: {bad['count']:,} rows have an impressions value that is not a number and are "
              f"left out of every total ({examples}).")

    rows = result["rows"]
    if not rows:
        print("No data rows found in the export.")
        return

    dims = result["dimensions"]
    ranked = sorted(rows, key=lambda r: r["impressions"], reverse=True)

    has_clicks = "total_clicks" in result
    head = f"{'Clicks':>8} {'Impressions':>12} {'CTR':>6}" if has_clicks else f"{'Impressions':>12}"
    print(f"{'  '.join(d.upper() for d in dims):<52} {head}")
    print("-" * 80)
    for row in ranked[:top]:
        dim_values = "  ".join(str(row.get(d, ""))[:25] for d in dims)
        if has_clicks:
            print(f"{dim_values:<52} {row['clicks']:>8,} {row['impressions']:>12,} {row['ctr']:>6.1%}")
        else:
            print(f"{dim_values:<52} {row['impressions']:>12,}")

    if len(ranked) > top:
        print(f"\n... and {len(ranked) - top:,} more rows (use --json for full data)")

    print(f"\nTotal impressions: {result['total_impressions']:,} across {result['row_count']:,} rows")
    if has_clicks:
        print(f"Total clicks: {result['total_clicks']:,} ({result['ctr']:.1%} CTR)")

    if result["ignored_columns"]:
        print(
            f"\nIgnored columns: {', '.join(result['ignored_columns'])} — these are not "
            "generative-AI metrics and were not imported."
        )

    print(f"\nNote: {result['note']}")


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Import a hand-exported Search Console Search Generative AI performance CSV. "
            "With a Search Console sign-in, prefer: gsc_query.py SITE --generative-ai"
        )
    )
    parser.add_argument("csv_path", help="Path to the CSV exported from Search Console")
    parser.add_argument("--json", "-j", action="store_true", help="Output as JSON")
    parser.add_argument("--top", type=int, default=25, help="Rows to show in table output (default 25)")

    args = parser.parse_args()
    result = import_ai_csv(args.csv_path)

    if args.json:
        print(json.dumps(result, indent=2))
        sys.exit(1 if "error" in result else 0)

    print_human(result, args.top)


if __name__ == "__main__":
    main()
