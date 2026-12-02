#!/usr/bin/env python3
"""
Fetch Core Web Vitals and performance data from Google PageSpeed Insights API.

Uses the free PSI API v5 (no API key required, rate-limited).

One call reads three Lighthouse categories: performance (the score and Core
Web Vitals), accessibility and best-practices. The last two come back as
"accessibility" and "best_practices" blocks, each with the failing audits, how
many audits were measured and how many had no data, and findings. Pass
--categories performance to request performance only.

Usage:
    python pagespeed.py https://example.com
    python pagespeed.py https://example.com --strategy mobile
    python pagespeed.py https://example.com --categories performance --json
"""

import argparse
import json
import os
import re
import sys
import time

try:
    import requests
except ImportError:
    print("Error: requests library required. Install with: pip install requests")
    sys.exit(1)


PSI_API = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
# Read when --api-key is not passed. Never printed.
API_KEY_ENV = "PAGESPEED_API_KEY"

# Current CWV thresholds (as of 2026)
CWV_THRESHOLDS = {
    "LCP": {"good": 2500, "poor": 4000, "unit": "ms", "label": "Largest Contentful Paint"},
    "INP": {"good": 200, "poor": 500, "unit": "ms", "label": "Interaction to Next Paint"},
    "CLS": {"good": 0.1, "poor": 0.25, "unit": "", "label": "Cumulative Layout Shift"},
    "FCP": {"good": 1800, "poor": 3000, "unit": "ms", "label": "First Contentful Paint"},
    "TTFB": {"good": 800, "poor": 1800, "unit": "ms", "label": "Time to First Byte"},
}

# Lighthouse lab metrics shown beside the Core Web Vitals. Lab-only: they have no
# field equivalent, and FID is never read (INP replaced it in March 2024).
LAB_EXTRA_METRICS = {
    "total-blocking-time": ("TBT", "Total Blocking Time", "ms"),
    "speed-index": ("SI", "Speed Index", "ms"),
    "interactive": ("TTI", "Time to Interactive", "ms"),
}

# Lighthouse categories read in one call, and their key in this script's output.
CATEGORIES = ("performance", "accessibility", "best-practices")
CATEGORY_KEYS = {"performance": "performance_audits", "accessibility": "accessibility",
                 "best-practices": "best_practices"}
# How Lighthouse marks an audit that produced no result for this page.
_NO_DATA_MODES = ("notApplicable", "error")
_SKIPPED_MODES = ("manual", "informative")
# Accessibility audits that name a control: what AI agents and screen readers read.
NAME_AUDITS = {"button-name", "link-name", "input-button-name", "label", "select-name",
               "aria-command-name", "aria-input-field-name", "aria-toggle-field-name",
               "aria-meter-name", "aria-progressbar-name", "aria-tooltip-name", "image-alt",
               "input-image-alt", "svg-img-alt", "object-alt", "frame-title"}
# Best-practices audits about the visitor's trust and the page's health.
BEST_PRACTICE_SEVERITY = {"is-on-https": "high", "geolocation-on-start": "medium",
                          "notification-on-start": "medium", "deprecations": "low",
                          "errors-in-console": "low", "inspector-issues": "low",
                          "image-aspect-ratio": "low", "image-size-responsive": "low",
                          "valid-source-maps": "info", "csp-xss": "info", "third-party-cookies": "low",
                          "paste-preventing-inputs": "medium", "doctype": "medium", "charset": "medium"}


# Lighthouse ends most audit descriptions with its own documentation link:
# "... [Learn more about X](https://developer.chrome.com/...)."
_LEARN_MORE_LINK = re.compile(r"\[[^\]]*\]\((https://[^)\s]+)\)")


def learn_more_link(description: str) -> str:
    """The documentation link in a Lighthouse audit description (the last one), else ""."""
    links = _LEARN_MORE_LINK.findall(description or "")
    return links[-1] if links else ""


_MARKDOWN_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
DESCRIPTION_MAX = 240


def plain_description(description: str, limit: int = DESCRIPTION_MAX) -> str:
    """An audit description as plain text: Markdown links reduced to their text, cut at a word.

    The link itself is kept apart in "learn_more". Cutting the raw text at a fixed
    length left half a link ("[Learn more](https://deve") in the report.
    """
    text = _MARKDOWN_LINK.sub(lambda m: m.group(1), description or "")
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:.(") + "…"


# Performance audits Lighthouse keeps for its own bookkeeping and does not show in its
# report: raw metrics, screenshots, and audits an insight replaced (max-potential-fid,
# redirects, server-response-time). Listing them made a retired metric a failing audit.
_HIDDEN_GROUP = "hidden"
# Savings a performance audit estimates, in milliseconds. CLS savings are a unitless
# score, not time, so they are left out.
_SAVINGS_METRICS = ("FCP", "LCP", "TBT", "INP")


def audit_savings_ms(audit: dict) -> int:
    """The time one performance audit says fixing it would save, 0 when it gives none.

    Older audits state it as details.overallSavingsMs; the insight audits that
    replaced them state it per metric in metricSavings.
    """
    stated = (audit.get("details") or {}).get("overallSavingsMs")
    per_metric = [v for k, v in (audit.get("metricSavings") or {}).items()
                  if k in _SAVINGS_METRICS and isinstance(v, (int, float))]
    values = [v for v in [stated] + per_metric if isinstance(v, (int, float))]
    return int(round(max(values))) if values else 0


def _item_count(audit: dict):
    items = ((audit or {}).get("details") or {}).get("items")
    return len(items) if isinstance(items, list) else None


def page_facts(audits: dict) -> dict:
    """Counts Lighthouse reports without scoring them: {requests, long_tasks, third_parties,
    layout_shifts, total_bytes}, each present only when the response carries it.

    These come from informative audits, which have no pass or fail and so never
    appear among the failing audits.
    """
    facts = {}
    for key, audit_id in (("requests", "network-requests"), ("long_tasks", "long-tasks"),
                          ("third_parties", "third-parties-insight"), ("layout_shifts", "layout-shifts")):
        count = _item_count(audits.get(audit_id))
        if count is not None:
            facts[key] = count
    weight = (audits.get("total-byte-weight") or {}).get("numericValue")
    if isinstance(weight, (int, float)):
        facts["total_bytes"] = int(weight)
    return facts


def summarize_category(lighthouse: dict, category: str) -> dict:
    """{score, total, measured, no_data, passed, failing: [...]} for one Lighthouse category.

    total counts the category's scored audits (manual and informative ones are
    left out); measured is total minus the audits with no data (not applicable
    to the page, or errored). failing lists audits scoring under 0.9, with how
    many elements each flagged, worst first, and for accessibility the
    category weight Lighthouse gives the audit.
    """
    cat = (lighthouse.get("categories") or {}).get(category) or {}
    audits = lighthouse.get("audits") or {}
    out = {"score": None, "total": 0, "measured": 0, "no_data": 0, "passed": 0, "failing": []}
    if not cat:
        return out
    if cat.get("score") is not None:
        out["score"] = int(round(cat["score"] * 100))
    for ref in cat.get("auditRefs") or []:
        audit_id = ref.get("id")
        audit = audits.get(audit_id) or {}
        mode = audit.get("scoreDisplayMode")
        if not audit or mode in _SKIPPED_MODES:
            continue
        if category == "performance" and ref.get("group") in ("metrics", _HIDDEN_GROUP):
            continue  # the metrics are read separately; hidden audits are not shown by Lighthouse either
        out["total"] += 1
        score = audit.get("score")
        if mode in _NO_DATA_MODES or score is None:
            out["no_data"] += 1
            continue
        out["measured"] += 1
        if score >= 0.9:
            out["passed"] += 1
            continue
        items = (audit.get("details") or {}).get("items")
        out["failing"].append({
            "id": audit_id,
            "title": audit.get("title", audit_id),
            "score": int(round(score * 100)),
            "display": audit.get("displayValue", ""),
            "items": len(items) if isinstance(items, list) else None,
            "weight": ref.get("weight", 0),
            "savings_ms": audit_savings_ms(audit) if category == "performance" else None,
            "description": plain_description(audit.get("description")),
            # Read from the full description: the link sits at its end, past the cut above.
            "learn_more": learn_more_link(audit.get("description")),
        })
    out["failing"].sort(key=lambda a: (-(a["weight"] or 0), a["score"]))
    return out


def _accessibility_issues(summary: dict, url: str) -> list:
    issues = []
    for audit in summary["failing"]:
        names = audit["id"] in NAME_AUDITS
        count = f" ({audit['items']} element{'s' if audit['items'] != 1 else ''})" if audit.get("items") else ""
        issues.append({
            "code": f"accessibility.{audit['id']}",
            "severity": "medium" if (audit.get("weight") or 0) >= 7 else "low",
            "finding": f"Accessibility: {audit['title']}{count}",
            "evidence": f"Lighthouse audit {audit['id']} scored {audit['score']}/100 on {url}" + (
                f"; {audit['display']}" if audit.get("display") else "") + ".",
            "impact": ("Screen readers and browsing AI agents cannot identify these elements, so people and agents "
                       "cannot use them." if names else
                       "People using assistive technology, keyboards or zoom cannot use this part of the page; "
                       "WCAG failures are also a legal exposure in many markets."),
            "fix": f"Fix the elements Lighthouse lists under {audit['id']} (PageSpeed Insights > Accessibility).",
            "confidence": "Confirmed",
            "falsifiability": f"Wrong if Lighthouse's {audit['id']} audit passes on a re-run of the same page.",
            "leading_indicator": "Lighthouse accessibility score on the next run.",
            "lane": "Auto",
            "url": url,
            "learn_more": audit.get("learn_more") or "",
            "tags": ["accessibility"] + (["ai-agents"] if names else []),
        })
    return issues


def _best_practice_issues(summary: dict, url: str) -> list:
    issues = []
    for audit in summary["failing"]:
        severity = BEST_PRACTICE_SEVERITY.get(audit["id"], "low")
        count = f" ({audit['items']} item{'s' if audit['items'] != 1 else ''})" if audit.get("items") else ""
        issues.append({
            "code": f"best_practices.{audit['id']}",
            "severity": severity,
            "finding": f"Best practices: {audit['title']}{count}",
            "evidence": f"Lighthouse audit {audit['id']} scored {audit['score']}/100 on {url}" + (
                f"; {audit['display']}" if audit.get("display") else "") + ".",
            "impact": "Browser warnings, deprecated APIs and permission prompts on load cost visitor trust and can "
                      "break the page in future browser releases.",
            "fix": f"Fix what Lighthouse lists under {audit['id']} (PageSpeed Insights > Best practices).",
            "confidence": "Confirmed",
            "falsifiability": f"Wrong if Lighthouse's {audit['id']} audit passes on a re-run of the same page.",
            "leading_indicator": "Lighthouse best-practices score on the next run.",
            "lane": "Assisted",
            "url": url,
            "learn_more": audit.get("learn_more") or "",
            "tags": ["best-practices"],
        })
    return issues


# Mapping from PSI API field names to our labels
PSI_METRIC_MAP = {
    "LARGEST_CONTENTFUL_PAINT_MS": "LCP",
    "INTERACTION_TO_NEXT_PAINT": "INP",
    "CUMULATIVE_LAYOUT_SHIFT_SCORE": "CLS",
    "FIRST_CONTENTFUL_PAINT_MS": "FCP",
    "EXPERIMENTAL_TIME_TO_FIRST_BYTE": "TTFB",
}


def get_pagespeed(url: str, strategy: str = "mobile", api_key: str = None, categories=CATEGORIES) -> dict:
    """
    Fetch PageSpeed Insights data for a URL.

    Args:
        url: URL to analyze
        strategy: 'mobile' or 'desktop'
        api_key: Optional Google API key for higher rate limits

    Returns:
        Dictionary with CWV metrics, performance score, and opportunities
    """
    result = {
        "url": url,
        "strategy": strategy,
        "performance_score": None,
        "metrics": {},
        "opportunities": [],
        "diagnostics": [],
        "field_data_available": False,
        "error": None,
    }

    categories = [c for c in CATEGORIES if c in (categories or ())] or ["performance"]
    if "performance" not in categories:
        categories.insert(0, "performance")
    params = {
        "url": url,
        "strategy": strategy,
        "category": categories,
    }
    # The key comes from --api-key or the PAGESPEED_API_KEY environment variable, so a
    # generate_report.py run (which passes no key) is not held to the shared public quota.
    api_key = api_key or os.environ.get(API_KEY_ENV) or None
    if api_key:
        params["key"] = api_key

    data = None
    max_retries = 3
    for attempt in range(max_retries):
        try:
            resp = requests.get(PSI_API, params=params, timeout=60)

            if resp.status_code == 429:
                if attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 3  # Simple backoff: 3s, 6s
                    print(f"  [pagespeed] Rate limited by API. Retrying in {wait_time}s...", file=sys.stderr)
                    time.sleep(wait_time)
                    continue
                else:
                    result["error"] = ("Rate limited by Google API. Wait a few minutes." if api_key else
                                       f"Rate limited by Google API. Wait a few minutes or set {API_KEY_ENV}.")
                    return result

            if resp.status_code != 200:
                result["error"] = f"API error: HTTP {resp.status_code}"
                return result

            data = resp.json()
            break  # Success — process data after the loop

        except requests.exceptions.Timeout:
            if attempt < max_retries - 1:
                print(f"  [pagespeed] Timeout. Retrying...", file=sys.stderr)
                time.sleep(2)
                continue
            result["error"] = "API request timed out (60s) — try again later"
            return result
        except requests.exceptions.RequestException as e:
            # requests puts the full request URL, key included, in its error text.
            message = str(e).replace(api_key, "REDACTED") if api_key else str(e)
            result["error"] = f"Request failed: {message}"
            return result
        except (KeyError, ValueError, json.JSONDecodeError) as e:
            result["error"] = f"Failed to parse API response: {e}"
            return result

    if data is None:
        if not result["error"]:
            result["error"] = "All retries exhausted without a successful response."
        return result

    return parse_response(data, result, categories)


def parse_response(data: dict, result: dict, requested=CATEGORIES) -> dict:
    """Fill result from one PSI v5 response (split out so tests can drive it offline)."""
    # Extract performance score
    lighthouse = data.get("lighthouseResult", {})
    categories = lighthouse.get("categories", {})
    perf = categories.get("performance", {})
    result["performance_score"] = int((perf.get("score", 0) or 0) * 100)

    # Extract CrUX field data (real user metrics from Chrome UX Report)
    loading = data.get("loadingExperience", {})
    crux_metrics = loading.get("metrics", {})

    if crux_metrics:
        result["field_data_available"] = True
        for api_name, label in PSI_METRIC_MAP.items():
            metric_data = crux_metrics.get(api_name)
            if metric_data:
                percentile = metric_data.get("percentile")
                category = metric_data.get("category", "").lower()
                distributions = metric_data.get("distributions", [])

                thresholds = CWV_THRESHOLDS.get(label, {})
                # The CrUX CLS percentile arrives multiplied by 100 (5 means 0.05);
                # every other threshold and the lab value use the real score.
                if label == "CLS" and isinstance(percentile, (int, float)):
                    percentile = round(percentile / 100, 3)
                entry = {
                    "value": percentile,
                    "unit": thresholds.get("unit", ""),
                    "label": thresholds.get("label", label),
                    "rating": category,
                    "source": "field",
                }
                # Include distribution buckets (good / needs-improvement / poor %)
                if len(distributions) == 3:
                    entry["distribution"] = {
                        "good": round(distributions[0].get("proportion", 0) * 100, 1),
                        "needs_improvement": round(distributions[1].get("proportion", 0) * 100, 1),
                        "poor": round(distributions[2].get("proportion", 0) * 100, 1),
                    }
                result["metrics"][label] = entry

    # Fall back to Lighthouse lab data if no field data
    if not result["field_data_available"]:
        audits = lighthouse.get("audits", {})
        lab_map = {
            "largest-contentful-paint": "LCP",
            "interaction-to-next-paint": "INP",
            "cumulative-layout-shift": "CLS",
            "first-contentful-paint": "FCP",
            "server-response-time": "TTFB",
        }
        for audit_id, label in lab_map.items():
            audit = audits.get(audit_id, {})
            if audit and audit.get("numericValue") is not None:
                value = audit["numericValue"]
                thresholds = CWV_THRESHOLDS.get(label, {})

                good = thresholds.get("good", float("inf"))
                poor = thresholds.get("poor", float("inf"))
                if value <= good:
                    rating = "good"
                elif value <= poor:
                    rating = "needs-improvement"
                else:
                    rating = "poor"

                if label == "CLS":
                    value = round(value, 3)
                else:
                    value = round(value)

                result["metrics"][label] = {
                    "value": value,
                    "unit": thresholds.get("unit", ""),
                    "label": thresholds.get("label", label),
                    "rating": rating,
                    "source": "lab",
                }

    # Extract opportunities: every performance audit that estimates a time saving.
    audits = lighthouse.get("audits", {})
    not_shown = {ref.get("id") for ref in perf.get("auditRefs") or []
                 if ref.get("group") in ("metrics", _HIDDEN_GROUP)}
    for audit_id, audit in audits.items():
        if audit_id in not_shown or audit.get("scoreDisplayMode") in _SKIPPED_MODES:
            continue  # an informative audit repeats the saving of the scored audit beside it
        savings = audit_savings_ms(audit)
        if savings > 100:
            result["opportunities"].append({
                "id": audit_id,
                "title": audit.get("title", audit_id),
                "savings_ms": savings,
                "description": plain_description(audit.get("description"), 200),
                "learn_more": learn_more_link(audit.get("description")),
            })

    result["opportunities"].sort(key=lambda x: x["savings_ms"], reverse=True)
    result["page_facts"] = page_facts(audits)

    # Lab-only metrics beside the vitals (never FID).
    result["lab_metrics"] = {}
    for audit_id, (label, name, unit) in LAB_EXTRA_METRICS.items():
        audit = audits.get(audit_id) or {}
        if audit.get("numericValue") is not None:
            result["lab_metrics"][label] = {"value": round(audit["numericValue"]), "unit": unit, "label": name,
                                            "score": int(round((audit.get("score") or 0) * 100)),
                                            "source": "lab"}

    # Every scored audit of each category: measured, no data, failing.
    url = result.get("url") or ""
    result["performance_audits"] = summarize_category(lighthouse, "performance")
    result["category_scores"] = {"performance": result["performance_score"]}
    if "accessibility" in requested:
        a11y = summarize_category(lighthouse, "accessibility")
        a11y["issues"] = _accessibility_issues(a11y, url) if a11y["score"] is not None else []
        a11y["measured_category"] = a11y["score"] is not None
        result["accessibility"] = a11y
        result["category_scores"]["accessibility"] = a11y["score"]
    if "best-practices" in requested:
        bp = summarize_category(lighthouse, "best-practices")
        bp["issues"] = _best_practice_issues(bp, url) if bp["score"] is not None else []
        bp["measured_category"] = bp["score"] is not None
        result["best_practices"] = bp
        result["category_scores"]["best-practices"] = bp["score"]

    # Extract key diagnostics
    # Lighthouse 13 replaced most of these with insight audits; the old ids stay so a
    # response from an older Lighthouse still fills the list.
    diagnostic_ids = [
        "dom-size-insight", "total-byte-weight", "render-blocking-insight",
        "image-delivery-insight", "font-display-insight",
        "dom-size", "render-blocking-resources", "uses-responsive-images", "uses-webp-images", "font-display",
    ]
    for diag_id in diagnostic_ids:
        diag = audits.get(diag_id, {})
        if diag and diag.get("score") is not None and diag["score"] < 1:
            result["diagnostics"].append({
                "id": diag_id,
                "title": diag.get("title", diag_id),
                "score": round(diag["score"] * 100),
                "display": diag.get("displayValue", ""),
            })

    return result


def main():
    parser = argparse.ArgumentParser(description="Get Core Web Vitals from PageSpeed Insights")
    parser.add_argument("url", help="URL to analyze")
    parser.add_argument("--strategy", "-s", default="mobile",
                        choices=["mobile", "desktop"], help="Analysis strategy")
    parser.add_argument("--json", "-j", action="store_true", help="Output as JSON")
    parser.add_argument("--api-key", help=f"Google API key for higher rate limits (default: ${API_KEY_ENV})")
    parser.add_argument("--categories", default=",".join(CATEGORIES),
                        help="Comma-separated Lighthouse categories (default: performance,accessibility,best-practices)")

    args = parser.parse_args()
    wanted = [c.strip() for c in args.categories.split(",") if c.strip()]
    unknown = [c for c in wanted if c not in CATEGORIES]
    if unknown:
        parser.error(f"unknown categories: {', '.join(unknown)} (choose from {', '.join(CATEGORIES)})")
    result = get_pagespeed(args.url, strategy=args.strategy, api_key=args.api_key, categories=wanted)

    if args.json:
        print(json.dumps(result, indent=2))
        return

    if result["error"]:
        print(f"Error: {result['error']}")
        sys.exit(1)

    print(f"PageSpeed Insights — {result['url']}")
    print(f"Strategy: {result['strategy'].upper()}")
    print("=" * 50)

    score = result["performance_score"]
    if score >= 90:
        icon = "🟢"
    elif score >= 50:
        icon = "🟡"
    else:
        icon = "🔴"
    print(f"\nPerformance Score: {icon} {score}/100")

    data_source = "Field Data (CrUX)" if result["field_data_available"] else "Lab Data (Lighthouse)"
    print(f"Data Source: {data_source}")

    if result["metrics"]:
        print(f"\nCore Web Vitals:")
        for name, metric in result["metrics"].items():
            rating = metric["rating"]
            if "good" in rating.lower() or "fast" in rating.lower():
                icon = "✅"
            elif "poor" in rating.lower() or "slow" in rating.lower():
                icon = "🔴"
            else:
                icon = "⚠️"

            unit = metric["unit"]
            value = metric["value"]
            if unit == "ms" and value >= 1000:
                display = f"{value/1000:.1f}s"
            elif unit == "ms":
                display = f"{value}ms"
            else:
                display = str(value)

            # Show threshold comparison
            thresholds = CWV_THRESHOLDS.get(name, {})
            good = thresholds.get("good", "?")
            threshold_unit = thresholds.get("unit", "")
            threshold_str = f"(target: <{good}{threshold_unit})" if good != "?" else ""

            print(f"  {icon} {metric['label']}: {display} {threshold_str}")

    if result["opportunities"]:
        print(f"\nTop Opportunities:")
        for opp in result["opportunities"][:5]:
            savings = opp["savings_ms"]
            if savings >= 1000:
                display = f"{savings/1000:.1f}s"
            else:
                display = f"{savings}ms"
            print(f"  💡 {opp['title']} (save ~{display})")

    if result["diagnostics"]:
        print(f"\nDiagnostics:")
        for diag in result["diagnostics"]:
            print(f"  ⚠️ {diag['title']}: {diag['display']}")

    for key, title in (("accessibility", "Accessibility"), ("best_practices", "Best practices")):
        block = result.get(key)
        if not block or block.get("score") is None:
            continue
        print(f"\n{title}: {block['score']}/100 ({block['measured']} of {block['total']} audits measured, "
              f"{block['no_data']} no data)")
        for audit in block["failing"][:10]:
            print(f"  ⚠️ {audit['title']}" + (f" ({audit['items']})" if audit.get("items") else ""))


if __name__ == "__main__":
    main()
