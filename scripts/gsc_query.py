#!/usr/bin/env python3
"""
Query Google Search Console Search Analytics API (Tier 1 — OAuth2).

Returns clicks, impressions, CTR, and average position grouped by query,
page, country, or device. Complements gsc_export.py (URL Inspection) with
performance data.

Sign in once with  python3 scripts/google_auth.py login  (a browser opens; read-only
access). A service account (GOOGLE_APPLICATION_CREDENTIALS) or a saved token
(GSC_CREDENTIALS) also works; see google_auth.py for the order.

Usage:
    python scripts/gsc_query.py https://example.com/ --days 28 --json
    python scripts/gsc_query.py sc-domain:example.com --top-queries 20 --json
    python scripts/gsc_query.py https://example.com/ --query "keyword" --json
    python scripts/gsc_query.py https://example.com/ --top-pages 10 --json
    python scripts/gsc_query.py https://example.com/ --dimension country --json
    python scripts/gsc_query.py sc-domain:example.com --top-pages 10 --keep-fragments --json
    python scripts/gsc_query.py sc-domain:example.com --generative-ai --top-pages 20 --json
    python scripts/gsc_query.py sc-domain:example.com --generative-ai --search-type discover --dimension date --json
    python scripts/gsc_query.py sc-domain:example.com --by-search-type --json
    python scripts/gsc_query.py sc-domain:example.com --countries gbr,irl --devices mobile --top-pages 20 --json
    python scripts/gsc_query.py "sc-creator-profile:youtube.com/@example" --dimension date --json

--generative-ai sends scope=generativeAi (Search Analytics API, December 9, 2026): clicks,
impressions and CTR from AI Overviews, AI Mode and Discover's AI features, matching the
Search Console generative AI performance reports. Data starts May 18, 2026. There is no
position and no query dimension; dimensions are page, country, device and date, for the
web, webMultimodal and discover search types. A property with no AI impressions in the
window returns no rows.

Page rows are merged by page before they are returned. Search Console reports
jump links and sitelinks as their own URLs (/guide#faq, /guide#pricing), so a
long post with a table of contents is split across many rows and any one row
undercounts the page. Rows whose URLs differ only by fragment, query string,
trailing slash or host case are summed (gsc_insights.page_key), position is
re-weighted by impressions and CTR recomputed. --keep-fragments returns the
raw rows instead.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, timedelta

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)

from gsc_insights import page_key  # noqa: E402  stdlib-only; the one page-identity rule
from gsc_insights import fetch_totals, resolve_end, settled_probe  # noqa: E402  settled day and totals

PAGE_SUM_LIMIT = (
    "Page rows merged across fragment URLs are an upper bound for the page: when one result "
    "shows both /guide and /guide#faq, Search Console counts an impression at each URL."
)
PROPERTY_LIMIT = (
    "Figures from a domain property (sc-domain:) and a URL-prefix property never add; "
    "quote the property with every number."
)

SCOPES = ["https://www.googleapis.com/auth/webmasters.readonly"]
API_MAX_ROWS = 25000  # rowLimit ceiling of one Search Analytics request
# --top-pages / --top-queries page through the API up to this many rows: the API
# orders rows by clicks, so the top N by impressions can sit far below the first N.
TOP_N_MAX_ROWS = 100_000
GSC_API_BASE = "https://www.googleapis.com/webmasters/v3"

SEARCH_TYPES = ["web", "image", "video", "news", "discover", "googleNews", "webMultimodal"]
# scope=generativeAi (added to the API December 9, 2026). Google: "average position and
# query-level breakdowns aren't included"; dimensions and filters match the reports.
GENERATIVE_AI_SEARCH_TYPES = ("web", "webMultimodal", "discover")
GENERATIVE_AI_DIMENSIONS = ("page", "country", "device", "date")
GENERATIVE_AI_FROM = date(2026, 5, 18)
GENERATIVE_AI_LIMIT = (
    "Generative AI scope: clicks, impressions and CTR from AI Overviews, AI Mode and Discover's AI "
    "features. No position and no queries. These are a subset of the same search type's totals, "
    "not extra traffic: never add them to the ordinary figures."
)

PLATFORM_LIMIT = (
    "Platform property (sc-creator-profile:): a verified YouTube, Instagram, TikTok or X profile, not a "
    "website. Data starts on the day the profile was verified; never add it to a site property's figures."
)

# filterLists (Search Analytics API): exact-match lists, only for these two dimensions.
FILTER_LIST_DEVICES = ("DESKTOP", "MOBILE", "TABLET")

INSTALL_MSG = (
    "Install the Google libraries once:\n"
    "  python3 scripts/google_auth.py setup"
)


def _load_credentials():
    """Credentials from google_auth.py: service account, GSC_CREDENTIALS, or the saved login."""
    import google_auth
    try:
        return google_auth.load_credentials(SCOPES)[0]
    except google_auth.AuthError as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)


def _build_service(creds):
    """Build the Search Console API service client."""
    try:
        from googleapiclient.discovery import build
    except ImportError:
        print(json.dumps({"error": INSTALL_MSG}))
        sys.exit(1)
    return build("searchconsole", "v1", credentials=creds)


def query_search_analytics(
    service,
    site_url: str,
    start_date: str,
    end_date: str,
    dimensions: list[str],
    query_filter: str | None = None,
    row_limit: int = 1000,
    start_row: int = 0,
    extra: dict | None = None,
) -> dict:
    """
    Query the GSC Search Analytics API.

    Returns raw API response dict with rows of clicks, impressions, ctr, position.
    extra adds body fields such as type and scope.
    """
    body: dict = {
        "startDate": start_date,
        "endDate": end_date,
        "dimensions": dimensions,
        "rowLimit": min(row_limit, API_MAX_ROWS),
        **(extra or {}),
    }
    if start_row:
        body["startRow"] = start_row

    if query_filter:
        body["dimensionFilterGroups"] = [{
            "filters": [{
                "dimension": "query",
                "operator": "contains",
                "expression": query_filter,
            }]
        }]

    try:
        response = (
            service.searchanalytics()
            .query(siteUrl=site_url, body=body)
            .execute()
        )
        return response
    except Exception as e:
        return {"error": str(e)}


def fetch_all_rows(service, site_url: str, start_date: str, end_date: str, dimensions: list[str],
                   query_filter: str | None = None, max_rows: int | None = None,
                   extra: dict | None = None) -> tuple[dict, bool]:
    """Page through Search Analytics (startRow) until the rows run out or max_rows is reached.

    Returns ({"rows": [...]} or {"error": ...}, truncated).
    """
    max_rows = max_rows or TOP_N_MAX_ROWS
    rows: list = []
    while len(rows) < max_rows:
        page_size = min(API_MAX_ROWS, max_rows - len(rows))
        raw = query_search_analytics(service, site_url, start_date, end_date, dimensions,
                                     query_filter=query_filter, row_limit=page_size, start_row=len(rows),
                                     extra=extra)
        if "error" in raw:
            return raw, False
        batch = raw.get("rows", [])
        rows.extend(batch)
        if len(batch) < page_size:
            return {"rows": rows}, False
    return {"rows": rows}, True


def date_window(days: int, end_date: str | None = None, start_date: str | None = None,
                today: date | None = None) -> tuple[date, date]:
    """(start, end) of an inclusive window of `days` days; the API counts both end dates."""
    end = (today or date.today()) - timedelta(days=3)
    if end_date:
        end = date.fromisoformat(end_date)
    start = end - timedelta(days=days - 1)
    if start_date:
        start = date.fromisoformat(start_date)
    return start, end


def format_rows(raw_response: dict, dimensions: list[str]) -> list[dict]:
    """Convert API response rows into flat dicts."""
    rows = raw_response.get("rows", [])
    result = []
    for row in rows:
        keys = row.get("keys", [])
        entry: dict = {}
        for i, dim in enumerate(dimensions):
            entry[dim] = keys[i] if i < len(keys) else ""
        entry["clicks"] = row.get("clicks", 0)
        entry["impressions"] = row.get("impressions", 0)
        entry["ctr"] = round(row.get("ctr", 0), 4)
        # Generative AI and Discover rows carry no position: leave it out rather than report 0.
        if "position" in row:
            entry["position"] = round(row["position"], 1)
        result.append(entry)
    return result


def property_type(site_url: str) -> str:
    """'domain' for sc-domain:, 'platform' for sc-creator-profile: (a social profile), 'url_prefix' otherwise."""
    s = str(site_url).strip().lower()
    if s.startswith("sc-domain:"):
        return "domain"
    if s.startswith("sc-creator-profile:"):
        return "platform"
    return "url_prefix"


def parse_filter_lists(countries: str | None, devices: str | None) -> tuple[list, str | None]:
    """The API's filterLists for --countries / --devices, or an error message.

    Countries are ISO 3166-1 alpha-3 codes (gbr, usa), as Search Console returns them.
    """
    lists = []
    if countries:
        codes = [c.strip().lower() for c in countries.split(",") if c.strip()]
        bad = [c for c in codes if len(c) != 3 or not c.isalpha()]
        if bad or not codes:
            return [], f"--countries takes ISO 3166-1 alpha-3 codes such as gbr,usa; not {', '.join(bad) or countries!r}."
        lists.append({"dimension": "country", "expressions": codes})
    if devices:
        names = [d.strip().upper() for d in devices.split(",") if d.strip()]
        bad = [d for d in names if d not in FILTER_LIST_DEVICES]
        if bad or not names:
            return [], f"--devices takes {', '.join(d.lower() for d in FILTER_LIST_DEVICES)}; not {', '.join(bad) or devices!r}."
        lists.append({"dimension": "device", "expressions": names})
    return lists, None


def filter_groups(query_filter: str | None, filter_lists: list) -> list | None:
    """One dimensionFilterGroup holding the query filter and any filter lists (all must match)."""
    group: dict = {}
    if query_filter:
        group["filters"] = [{"dimension": "query", "operator": "contains", "expression": query_filter}]
    if filter_lists:
        group["filterLists"] = filter_lists
    return [group] if group else None


def search_type_totals(service, site_url: str, bounds: tuple, base_extra: dict) -> list[dict]:
    """Clicks and impressions per search type for one window, and the generative AI subset where
    the API serves it. Each type is counted apart: they never add up to a site total."""
    out = []
    for search_type in SEARCH_TYPES:
        extra = {**base_extra, "type": search_type}
        entry = {"search_type": search_type, **fetch_totals(service, site_url, bounds, "byProperty", extra=extra)}
        if search_type in GENERATIVE_AI_SEARCH_TYPES and "clicks" in entry and bounds[1] >= GENERATIVE_AI_FROM:
            ai = fetch_totals(service, site_url, bounds, "byProperty", extra={**extra, "scope": "generativeAi"})
            if "clicks" in ai:
                entry["generative_ai"] = {"clicks": ai["clicks"], "impressions": ai["impressions"]}
        out.append(entry)
    return out


def merge_page_rows(rows: list[dict], dimensions: list[str]) -> tuple[list[dict], dict]:
    """Sum rows whose page differs only by fragment, query, trailing slash or host case.

    Other dimensions stay part of the key, so query x page rows merge per query.
    Returns (rows, stats); a merged row carries "merged_urls" with every spelling
    it absorbed, and keeps the shortest spelling as "page".
    """
    stats = {"rows_in": len(rows), "rows_out": len(rows), "merged_rows": 0}
    if "page" not in dimensions:
        return rows, stats
    has_position = any("position" in r for r in rows)
    others = [d for d in dimensions if d != "page"]
    slots: dict = {}
    for row in rows:
        key = tuple(str(row.get(d, "")) for d in others) + (page_key(row.get("page", "")),)
        slot = slots.get(key)
        if slot is None:
            slot = slots[key] = {**row, "clicks": 0, "impressions": 0, "_pos": 0.0, "_urls": []}
        impressions = row.get("impressions", 0) or 0
        slot["clicks"] += row.get("clicks", 0) or 0
        slot["impressions"] += impressions
        slot["_pos"] += (row.get("position", 0) or 0) * impressions
        slot["_urls"].append(row.get("page", ""))
        if len(str(row.get("page", ""))) < len(str(slot["page"])):
            slot["page"] = row.get("page", "")
    out = []
    for slot in slots.values():
        urls = slot.pop("_urls")
        pos = slot.pop("_pos")
        impressions = slot["impressions"]
        slot["ctr"] = round(slot["clicks"] / impressions, 4) if impressions else 0.0
        if has_position:
            slot["position"] = round(pos / impressions, 1) if impressions else 0.0
        if len(urls) > 1:
            slot["merged_urls"] = urls
        out.append(slot)
    stats["rows_out"] = len(out)
    stats["merged_rows"] = len(rows) - len(out)
    return out, stats


def print_human(result: dict) -> None:
    """Print GSC query results in a human-readable table."""
    if "error" in result:
        print(f"Error: {result['error']}")
        sys.exit(1)

    print(f"Search Console — {result['site_url']}")
    print(f"Date range: {result['start_date']} to {result['end_date']}")
    scope = " (generative AI features only)" if result.get("scope") == "generativeAi" else ""
    print(f"Search type: {result.get('search_type', 'web')}{scope}")
    for w in result.get("warnings") or []:
        print(f"Warning: {w['code']}: {w['message']}")
    print(f"Dimensions: {', '.join(result['dimensions'])}")
    norm = result.get("page_normalization") or {}
    if norm.get("applied"):
        print(f"Page rows merged: {norm['rows_in']} rows -> {norm['rows_out']} pages "
              f"({norm['merged_rows']} fragment/variant rows folded in)")
    print("=" * 70)

    rows = result.get("rows", [])
    if not rows:
        print("No data returned for this query.")
        return

    dims = result["dimensions"]
    header_parts = [f"{'  '.join(d.upper() for d in dims):<50}", "Clicks", "Impr", "CTR", "Pos"]
    print(f"{'  '.join(header_parts)}")
    print("-" * 70)

    for row in rows[:50]:
        dim_values = "  ".join(str(row.get(d, ""))[:25] for d in dims)
        clicks = row.get("clicks", 0)
        impressions = row.get("impressions", 0)
        ctr = row.get("ctr", 0)
        position = f"{row['position']:>5.1f}" if "position" in row else f"{'-':>5}"
        print(f"{dim_values:<50} {clicks:>6} {impressions:>6} {ctr:>6.1%} {position}")

    if len(rows) > 50:
        print(f"\n... and {len(rows) - 50} more rows (use --json for full data)")

    totals = result.get("totals") or {}
    if "clicks" in totals:
        ctr = totals["clicks"] / totals["impressions"] if totals["impressions"] else 0
        print(f"\nTotals for the window: {totals['clicks']:,} clicks, {totals['impressions']:,} impressions, {ctr:.1%} CTR")
        listed = (result.get("coverage") or {}).get("listed_rows") or {}
        if listed.get("clicks_share") is not None:
            print(f"Rows listed carry {listed['clicks_share']:.0%} of those clicks.")
    else:
        total_clicks = sum(r.get("clicks", 0) for r in rows)
        total_impressions = sum(r.get("impressions", 0) for r in rows)
        print(f"\nSum of listed rows (not the window total): {total_clicks:,} clicks, {total_impressions:,} impressions")


def main():
    parser = argparse.ArgumentParser(
        description="Query Google Search Console Search Analytics (Tier 1 — OAuth2 required)"
    )
    parser.add_argument(
        "site_url",
        help=('GSC property URL, e.g. "https://example.com/", "sc-domain:example.com", or a platform '
              'property as sites.list spells it, e.g. "sc-creator-profile:youtube.com/@example"'),
    )
    parser.add_argument(
        "--days", "-d", type=int, default=28,
        help="Number of days to query, end date included (default: 28)",
    )
    parser.add_argument(
        "--start-date",
        help="Start date (YYYY-MM-DD). Overrides --days.",
    )
    parser.add_argument(
        "--end-date",
        help=("End date (YYYY-MM-DD). Defaults to the last day Search Console has finished "
              "processing (3 days ago if that cannot be read)."),
    )
    parser.add_argument(
        "--query", "-q",
        help="Filter results to queries containing this string",
    )
    parser.add_argument(
        "--dimension",
        # Full set the Search Analytics API accepts. searchAppearance and hour
        # were missing, which made the documented "group by searchAppearance"
        # workflow in references/schema-types.md impossible to actually run.
        choices=["query", "page", "country", "device", "date", "searchAppearance", "hour"],
        default="query",
        help=(
            "Primary dimension to group by (default: query). "
            "'searchAppearance' lists the rich-result types a property appears as — "
            "the only way to check whether a given appearance type still returns data."
        ),
    )
    parser.add_argument(
        "--top-pages", type=int,
        help=("Shortcut: top N pages by impressions (sets --dimension page; reads every row, "
              f"up to {TOP_N_MAX_ROWS:,}, then sorts by impressions)"),
    )
    parser.add_argument(
        "--top-queries", type=int,
        help=("Shortcut: top N queries by impressions (sets --dimension query; reads every row, "
              f"up to {TOP_N_MAX_ROWS:,}, then sorts by impressions)"),
    )
    parser.add_argument(
        "--limit", type=int, default=1000,
        help="Max rows to return (default: 1000, API max: 25000)",
    )
    parser.add_argument(
        "--search-type", choices=SEARCH_TYPES, default="web",
        help="Search type to read (default: web). webMultimodal is Lens, Circle to Search and image uploads.",
    )
    parser.add_argument(
        "--generative-ai", action="store_true",
        help=("Only traffic from generative AI features (scope=generativeAi): AI Overviews and AI Mode "
              "for web/webMultimodal, AI features in Discover for discover. Clicks, impressions and CTR; "
              "no position or queries; data from 2026-05-18."),
    )
    parser.add_argument(
        "--countries",
        help="Only these countries: comma-separated ISO 3166-1 alpha-3 codes, e.g. gbr,irl (API filterLists)",
    )
    parser.add_argument(
        "--devices",
        help="Only these devices: comma-separated desktop, mobile, tablet (API filterLists)",
    )
    parser.add_argument(
        "--by-search-type", action="store_true",
        help=("Window totals for every search type (web, image, video, news, discover, googleNews, "
              "webMultimodal), with the generative AI subset where the API serves it. One request per type."),
    )
    parser.add_argument(
        "--keep-fragments", action="store_true",
        help="Return raw page rows; do not merge /page#fragment and other spellings of one page",
    )
    parser.add_argument(
        "--json", "-j", action="store_true",
        help="Output as JSON",
    )
    args = parser.parse_args()


    dimension = args.dimension
    row_limit = args.limit
    top_n = None

    if args.top_pages:
        dimension = "page"
        top_n = args.top_pages
    elif args.top_queries:
        dimension = "query"
        top_n = args.top_queries
    # --top-pages / --top-queries read every row (up to TOP_N_MAX_ROWS), merge, then keep
    # the N with most impressions: the API returns rows in click order, so the top N by
    # impressions and a top page's fragment rows can sit far below the first N rows.

    def fail(problem: str) -> None:
        print(json.dumps({"error": problem}) if args.json else f"Error: {problem}")
        sys.exit(2)

    filter_lists, problem = parse_filter_lists(args.countries, args.devices)
    if problem:
        fail(problem)
    if args.by_search_type and (args.generative_ai or args.search_type != "web" or args.top_pages or args.top_queries):
        fail("--by-search-type reads every search type and both scopes; drop --generative-ai, --search-type "
             "and --top-pages/--top-queries.")
    groups = filter_groups(args.query, filter_lists)

    extra: dict = {}
    if groups:
        extra["dimensionFilterGroups"] = groups
    if args.search_type != "web":
        extra["type"] = args.search_type
    if args.generative_ai:
        problem = None
        if args.search_type not in GENERATIVE_AI_SEARCH_TYPES:
            problem = (f"--generative-ai works with --search-type {', '.join(GENERATIVE_AI_SEARCH_TYPES)}, "
                       f"not {args.search_type}.")
        elif dimension not in GENERATIVE_AI_DIMENSIONS:
            problem = (f"--generative-ai has no {dimension} breakdown: Google keeps AI queries private. "
                       f"Use --dimension {', '.join(GENERATIVE_AI_DIMENSIONS)}; for the themes behind AI "
                       "impressions, read the Generative AI card in Search Console's Insights report.")
        elif args.query:
            problem = "--generative-ai cannot filter by query: the API returns no query data for this scope."
        if problem:
            fail(problem)
        extra["scope"] = "generativeAi"

    creds = _load_credentials()
    service = _build_service(creds)
    # Default end: the last settled day. A "final" read of a day Search Console has
    # not finished returns nothing for it, so a fixed today-3 end can silently read low.
    settled = settled_probe(service, args.site_url)
    end_day, warnings = resolve_end(settled, args.end_date)
    start, end = date_window(args.days, end_day.isoformat(), args.start_date)
    if args.generative_ai and start < GENERATIVE_AI_FROM:
        warnings = list(warnings) + [{
            "code": "generative_ai_before_data_start",
            "message": (f"Generative AI data starts {GENERATIVE_AI_FROM.isoformat()}; days before it read as zero, "
                        "not as a rise from nothing."),
        }]

    limits = [PROPERTY_LIMIT]
    if property_type(args.site_url) == "platform":
        limits.append(PLATFORM_LIMIT)

    if args.by_search_type:
        by_type = search_type_totals(service, args.site_url, (start, end), extra)
        failed = [t for t in by_type if "clicks" not in t]
        if len(failed) == len(by_type):
            fail(f"Search Console returned no totals: {failed[0].get('reason')}")
        result = {"site_url": args.site_url, "property_type": property_type(args.site_url),
                  "start_date": start.isoformat(), "end_date": end.isoformat(), "settled": settled,
                  "warnings": warnings, "filter_lists": filter_lists, "by_search_type": by_type,
                  "limits": limits + ["Each search type is counted apart; they never add up to one site total. "
                                      "generative_ai is a subset of its own search type's figures."]}
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"Search Console — {args.site_url}\nDate range: {result['start_date']} to {result['end_date']}")
            for t in by_type:
                if "clicks" not in t:
                    print(f"  {t['search_type']:<14} not measured ({t.get('reason')})")
                    continue
                ai = t.get("generative_ai")
                ai_text = f"   AI features: {ai['clicks']:,} clicks, {ai['impressions']:,} impr" if ai else ""
                print(f"  {t['search_type']:<14} {t['clicks']:>9,} clicks {t['impressions']:>11,} impr{ai_text}")
            for note in result["limits"]:
                print(f"Note: {note}")
        return

    if top_n:
        raw, truncated = fetch_all_rows(service, args.site_url, start.isoformat(), end.isoformat(),
                                        [dimension], extra=extra)
    else:
        raw = query_search_analytics(
            service=service,
            site_url=args.site_url,
            start_date=start.isoformat(),
            end_date=end.isoformat(),
            dimensions=[dimension],
            row_limit=row_limit,
            extra=extra,
        )
        truncated = None

    if "error" in raw:
        import google_auth
        if google_auth.is_sign_in_error(raw["error"]):
            raw["error"] = (f"Google rejected the saved sign-in ({raw['error']}). Sign in again:\n  "
                            f"python3 {os.path.join(SCRIPT_DIR, 'google_auth.py')} login")
        if args.json:
            print(json.dumps({"error": raw["error"]}))
        else:
            print(f"Error: {raw['error']}")
        sys.exit(1)

    rows = format_rows(raw, [dimension])
    # Totals with the same window, filter and aggregation as the rows: the figures to quote,
    # and the denominator that says how much of the traffic the rows carry.
    totals = fetch_totals(service, args.site_url, (start, end), "byPage" if dimension == "page" else "byProperty",
                          extra=extra)
    if truncated is None:
        truncated = len(rows) >= min(row_limit, API_MAX_ROWS)
    if args.generative_ai:
        limits.insert(0, GENERATIVE_AI_LIMIT)
        if not rows:
            limits.append("No rows: the property had no generative AI impressions in this window, or the "
                          "report is not available for it yet. That is not the same as measured zero visibility.")
    normalization = {"applied": False}
    if dimension == "page" and not args.keep_fragments:
        rows, stats = merge_page_rows(rows, [dimension])
        normalization = {"applied": True, **stats}
        limits.insert(0, PAGE_SUM_LIMIT)
    fetched = {"clicks": sum(r.get("clicks", 0) for r in rows), "impressions": sum(r.get("impressions", 0) for r in rows)}
    if top_n:
        rows = sorted(rows, key=lambda r: r.get("impressions", 0), reverse=True)[:top_n]
    coverage = {"status": "not measured", "reason": totals.get("reason")}
    if "clicks" in totals:
        listed = {"clicks": sum(r.get("clicks", 0) for r in rows), "impressions": sum(r.get("impressions", 0) for r in rows)}
        share = lambda part, whole: round(part / whole, 4) if whole else None  # noqa: E731
        coverage = {"basis": f"rows against a {totals['aggregation']} total with the same window and filter",
                    "fetched_rows": {**fetched, "clicks_share": share(fetched["clicks"], totals["clicks"]),
                                     "impressions_share": share(fetched["impressions"], totals["impressions"])},
                    "listed_rows": {**listed, "clicks_share": share(listed["clicks"], totals["clicks"]),
                                    "impressions_share": share(listed["impressions"], totals["impressions"])}}
        fetched_share = coverage["fetched_rows"]["clicks_share"]
        if dimension in ("query", "page") and fetched_share is not None and fetched_share < 0.9:
            limits.append(f"The {dimension} rows carry {coverage['fetched_rows']['clicks_share']:.0%} of the window's clicks; "
                          "quote totals, not summed rows.")

    result = {
        "site_url": args.site_url,
        "property_type": property_type(args.site_url),
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "search_type": args.search_type,
        "scope": "generativeAi" if args.generative_ai else "all",
        "filter_lists": filter_lists,
        "dimensions": [dimension],
        "settled": settled,
        "warnings": warnings,
        "totals": totals,
        "coverage": coverage,
        "row_count": len(rows),
        "truncated": truncated,
        "page_normalization": normalization,
        "limits": limits,
        "rows": rows,
    }

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print_human(result)


if __name__ == "__main__":
    main()
