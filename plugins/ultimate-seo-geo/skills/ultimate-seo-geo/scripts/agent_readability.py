#!/usr/bin/env python3
"""Readable by AI agents: buttons, links and form fields with no accessible name.

AI agents that browse for a user (ChatGPT agent, Claude in Chrome, Gemini in
Chrome, Copilot actions) read the accessibility tree, as a screen reader does.
A button that is only an icon, a link wrapping an unlabelled SVG, or a field
with no label is a control the agent cannot identify, so it cannot search,
book, buy or sign up on the user's behalf. The same defect fails WCAG 4.1.2
(Name, Role, Value) for people using screen readers.

Usage:
    python agent_readability.py https://example.com --json
    python agent_readability.py page.html
    python agent_readability.py page.html --url https://example.com --json
    python agent_readability.py page.html --graph site_graph.json --json

With --graph (a site_graph.py output) the unnamed-control counts of every
crawled page are read as well, and a defect on nearly every page is reported as
site-wide: it lives in a shared layout (header, footer, cookie banner), so one
fix clears every page.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SITEWIDE_SHARE = 0.8
SITEWIDE_MIN_PAGES = 3
KINDS = ("button", "field", "link")
_NOUNS = {"button": ("button", "buttons"), "field": ("form field", "form fields"), "link": ("link", "links")}
# Buttons and fields are what an agent acts with; an unnamed link is a lesser loss.
_SEVERITY = {"button": "medium", "field": "medium", "link": "low"}
_FIX = {
    "button": "Give each button a name: visible text, or aria-label on icon-only buttons (e.g. aria-label=\"Search\"). "
              "For <input type=image>, set alt.",
    "field": "Label each field: a <label for=\"id\"> (or a wrapping <label>), or aria-label when no visible label fits.",
    "link": "Give each link a name: visible text, alt on a linked image, or aria-label on icon-only links.",
}


def page_controls(html: str) -> list[dict]:
    """Unnamed buttons, links and fields in one HTML document."""
    from bs4 import BeautifulSoup
    from site_graph import unnamed_controls

    return unnamed_controls(BeautifulSoup(html or "", "html.parser"))


def _count(items: list) -> dict:
    counts = {k: 0 for k in KINDS}
    for item in items:
        counts[item["kind"]] = counts.get(item["kind"], 0) + 1
    return counts


def analyze(html: str | None, url: str | None = None, graph_pages: list | None = None) -> dict:
    """{"measured", "source", "pages_checked", "counts", "pages_affected", "examples", "issues"}.

    The homepage HTML gives excerpts; graph pages, when present, give the
    per-page counts that decide how widespread each defect is.
    """
    controls = page_controls(html) if html else []
    pages = [p for p in (graph_pages or []) if isinstance(p, dict) and isinstance(p.get("unnamed_controls"), dict)]
    source = "site_graph" if pages else "homepage"
    if not pages and html is None:
        return {"measured": False, "error": "No page could be read.", "issues": []}

    if pages:
        population = [(p.get("final_url") or p.get("url"), p["unnamed_controls"]) for p in pages]
    else:
        population = [(url, _count(controls))]
    checked = len(population)
    totals = {k: sum(c.get(k, 0) for _u, c in population) for k in KINDS}
    affected = {k: [u for u, c in population if c.get(k)] for k in KINDS}
    examples = {k: [c["excerpt"] for c in controls if c["kind"] == k][:5] for k in KINDS}

    issues = []
    for kind in KINDS:
        if not totals[kind]:
            continue
        n_pages = len(affected[kind])
        noun = _NOUNS[kind][0 if totals[kind] == 1 else 1]
        scope = "sitewide" if checked >= SITEWIDE_MIN_PAGES and n_pages / checked >= SITEWIDE_SHARE else None
        where = f" on {n_pages} of {checked} pages checked" if checked > 1 else ""
        evidence = f"{totals[kind]} {noun} with no accessible name{where}."
        if examples[kind]:
            evidence += " For example: " + " | ".join(examples[kind][:2])
        issue = {
            "code": f"agent_readability.unnamed-{kind}",
            "severity": _SEVERITY[kind],
            "finding": f"{totals[kind]} {noun} AI agents and screen readers cannot identify{where}",
            "evidence": evidence[:600],
            "impact": ("Browsing agents and screen readers read controls by their accessible name; an unnamed "
                       f"{_NOUNS[kind][0]} is one they cannot pick, so tasks that need it fail. It also fails WCAG 4.1.2."),
            "fix": _FIX[kind],
            # Raw HTML only: a stylesheet can hide an element and a script can name it.
            "confidence": "Likely",
            "falsifiability": "Wrong if the browser's accessibility tree (DevTools > Accessibility) shows a non-empty "
                              "name for these elements (set by script after load), or the element is hidden by CSS.",
            "leading_indicator": "Lighthouse accessibility audits button-name, link-name and label pass on re-run.",
            "lane": "Auto",
            "pages_affected": n_pages,
            "pages_checked": checked,
            "tags": ["geo", "accessibility", "ai-agents"],
        }
        if examples[kind] and len(examples[kind]) == 1:
            issue["excerpt"] = examples[kind][0]
        if scope:
            issue["scope"] = scope
        urls = [u for u in affected[kind] if u]
        if pages and urls:
            issue["urls"] = urls[:5]
        elif url:
            issue["url"] = url
        issues.append(issue)

    return {
        "measured": True,
        "source": source,
        "pages_checked": checked,
        "counts": totals,
        "pages_affected": {k: len(v) for k, v in affected.items()},
        "examples": examples,
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Find buttons, links and form fields AI agents cannot identify.")
    parser.add_argument("html_file", help="Saved HTML of the page, or its http(s) URL to fetch "
                                          "(the homepage when used with --graph)")
    parser.add_argument("--url", help="The page's URL, for examples in the findings")
    parser.add_argument("--graph", help="site_graph.py JSON: count unnamed controls on every crawled page")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()

    if args.html_file.startswith(("http://", "https://")):
        from fetch_page import fetch_page

        fetched = fetch_page(args.html_file, timeout=20)
        if fetched.get("error"):
            print(json.dumps({"error": fetched["error"], "measured": False}) if args.json else f"Error: {fetched['error']}")
            return 1
        html = fetched.get("content", "")
        args.url = args.url or args.html_file
    else:
        try:
            with open(args.html_file, encoding="utf-8", errors="ignore") as fh:
                html = fh.read()
        except OSError as exc:
            print(json.dumps({"error": f"{exc}. Pass saved HTML or an http(s) URL.", "measured": False})
                  if args.json else f"Error: {exc}. Pass saved HTML or an http(s) URL.")
            return 1
    graph_pages = None
    if args.graph:
        from site_graph import load_graph

        try:
            graph_pages = list((load_graph(args.graph).get("pages") or {}).values())
        except (OSError, ValueError) as exc:
            parser.error(f"--graph: cannot read {args.graph}: {exc}")

    result = analyze(html, args.url, graph_pages)
    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    print(f"Readable by AI agents ({result['pages_checked']} page(s) from {result['source']})")
    if not result["issues"]:
        print("  ✅ Every button, link and form field has an accessible name.")
    for issue in result["issues"]:
        print(f"  [{issue['severity']}] {issue['finding']}")
        print(f"      {issue['evidence']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
