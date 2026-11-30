#!/usr/bin/env python3
"""Snippet controls: robots directives that keep a page's text out of snippets and AI answers.

A page can be crawlable and indexed and still never be quoted. Google reads
nosnippet, max-snippet and data-nosnippet for its search snippets and for AI
Overviews and AI Mode. Bing reads nosnippet for snippets, and NOARCHIVE and
NOCACHE for Copilot answers. These live in the robots meta tags, in the
X-Robots-Tag response header, or on elements (data-nosnippet), and are easy to
ship site-wide by accident from a layout or a CDN rule.

Usage:
    python snippet_controls.py https://example.com
    python snippet_controls.py https://example.com --graph site_graph.json --json
    python snippet_controls.py https://example.com --html page.html --json   # no fetch; header not measured

With --graph (a site_graph.py output) every crawled page is read, and a
directive found on nearly every page is reported as site-wide: set once in a
shared layout or a server/CDN header, so one fix clears every page.

noindex is listed in the evidence but raises no finding here: the on-page and
canonical checks own it.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# A directive on at least this share of the checked pages (and at least
# SITEWIDE_MIN_PAGES pages) is reported as site-wide.
SITEWIDE_SHARE = 0.8
SITEWIDE_MIN_PAGES = 3
# max-snippet below this many characters leaves too little text to quote.
SHORT_SNIPPET_CHARS = 50

# Directives that take an argument after a colon; anything else before a colon
# is a crawler name ("googlebot: nosnippet").
_ARG_DIRECTIVES = {"max-snippet", "max-image-preview", "max-video-preview", "unavailable_after"}
_AGENT_RE = re.compile(r"^\s*([a-z][a-z0-9_.-]*)\s*:\s*(.*)$", re.I)
# Agents whose directives reach search snippets and AI answers. googlebot-news
# applies to Google News only, so it is reported but scoped.
_AGENT_ENGINES = {"all": "Google and Bing", "robots": "Google and Bing", "googlebot": "Google",
                  "googlebot-news": "Google News", "bingbot": "Bing"}

# What each control does, the finding it raises and how sure that is.
CONTROLS = {
    "nosnippet": {
        "severity": "medium",
        "finding": "nosnippet keeps the page's text out of search snippets and AI answers",
        "impact": ("Google shows no text snippet and does not use the page's content in AI Overviews or AI Mode; "
                   "Bing shows no snippet. The page can rank and still never be quoted."),
        "fix": "Remove nosnippet from the robots meta tag or X-Robots-Tag header, or use data-nosnippet on the "
               "specific passages that must not be quoted.",
    },
    "max-snippet:0": {
        "severity": "medium",
        "finding": "max-snippet:0 keeps the page's text out of search snippets and AI answers",
        "impact": "Google reads max-snippet:0 as nosnippet: no text snippet, and no use of the page's text in AI Overviews or AI Mode.",
        "fix": "Remove max-snippet:0, or set max-snippet:-1 (no limit) or a length long enough to quote an answer.",
    },
    "max-snippet:short": {
        "severity": "low",
        "finding": "max-snippet allows fewer than 50 characters to be quoted",
        "impact": "A snippet this short cannot carry a self-contained answer, so AI Overviews and AI Mode can quote almost nothing.",
        "fix": "Raise max-snippet to -1 (no limit) or at least 160 characters, unless the limit is a licensing requirement.",
    },
    "noarchive": {
        "severity": "medium",
        "finding": "noarchive keeps the page out of Bing Copilot answers",
        "impact": ("Bing does not include NOARCHIVE pages in Copilot answers. Google no longer uses noarchive, so the "
                   "directive costs Bing visibility and gains nothing on Google."),
        "fix": "Remove noarchive unless keeping the page out of Copilot answers is intended.",
    },
    "nocache": {
        "severity": "low",
        "finding": "nocache limits Bing Copilot to the page's URL, title and snippet",
        "impact": "Bing Copilot can cite the page but not quote its content beyond the snippet.",
        "fix": "Remove nocache unless limiting Copilot to title and snippet is intended.",
    },
    "noai": {
        "severity": "info",
        "finding": "noai / noimageai are not standard robots directives",
        "impact": ("Google and Bing ignore them, so they neither protect content nor cost visibility. Opting out of AI "
                   "training is done in robots.txt (Google-Extended, GPTBot, CCBot), not in the robots meta tag."),
        "fix": "Drop noai/noimageai, or keep them knowing no major engine reads them; use robots.txt tokens for training opt-outs.",
    },
}
_DATA_NOSNIPPET = {
    "severity": "info",
    "finding": "data-nosnippet hides marked passages from snippets and AI answers",
    "impact": "Text inside data-nosnippet elements is not shown in Google snippets or used in AI Overviews and AI Mode; "
              "fine for boilerplate, a loss if it wraps the page's main answer.",
    "fix": "Check that data-nosnippet wraps only text that must not be quoted (legal notes, prices that change), "
           "never the answer the page exists to give.",
}


def parse_directives(value: str | None, source: str, default_agent: str = "all") -> list[dict]:
    """[{"source", "agent", "directive", "value"}] from one robots meta content or X-Robots-Tag value.

    A header may carry a crawler prefix ("googlebot: nosnippet, max-snippet:20");
    the prefix applies to the directives after it until the next prefix.
    """
    out = []
    agent = default_agent
    for raw in str(value or "").split(","):
        token = raw.strip().lower()
        if not token:
            continue
        m = _AGENT_RE.match(token)
        if m and m.group(1) not in _ARG_DIRECTIVES:
            agent, token = m.group(1), m.group(2).strip()
            if not token:
                continue
        directive, _, arg = token.partition(":")
        out.append({"source": source, "agent": agent, "directive": directive.strip(), "value": arg.strip() or None})
    return out


def page_directives(robots_metas: dict | None, x_robots_tag: str | None) -> list[dict]:
    """Every directive a page states, from its robots meta tags and X-Robots-Tag header."""
    found = []
    for name, content in (robots_metas or {}).items():
        agent = "all" if name == "robots" else name
        found += parse_directives(content, f"meta {name}", default_agent=agent)
    found += parse_directives(x_robots_tag, "X-Robots-Tag")
    return found


def classify(directives: list[dict]) -> dict:
    """{control: [directive, ...]} for the controls that limit snippets or AI answers.

    Controls are the keys of CONTROLS, plus "noindex" (evidence only).
    """
    hits: dict = {}

    def add(key, d):
        hits.setdefault(key, []).append(d)

    for d in directives:
        name = d["directive"]
        if name in ("noindex", "none"):
            add("noindex", d)
        if name in ("nosnippet", "none"):
            add("nosnippet", d)
        elif name == "max-snippet" and d.get("value") is not None:
            try:
                length = int(d["value"])
            except ValueError:
                continue
            if length == 0:
                add("max-snippet:0", d)
            elif 0 < length < SHORT_SNIPPET_CHARS:
                add("max-snippet:short", d)
        elif name in ("noarchive", "nocache"):
            add(name, d)
        elif name in ("noai", "noimageai"):
            add("noai", d)
    return hits


def _engines(directives: list[dict]) -> str:
    names = []
    for d in directives:
        engine = _AGENT_ENGINES.get(d["agent"], d["agent"])
        if engine not in names:
            names.append(engine)
    return ", ".join(names)


def _describe(directives: list[dict]) -> str:
    parts = []
    for d in directives:
        text = d["directive"] + (f":{d['value']}" if d.get("value") is not None else "")
        where = d["source"] if d["agent"] in ("all", "robots") or d["source"].startswith("meta ") else f"{d['source']} ({d['agent']})"
        parts.append(f"{text} in {where}")
    return "; ".join(dict.fromkeys(parts))


def html_facts(html: str) -> dict:
    """robots_metas and the data-nosnippet count of one HTML document."""
    from bs4 import BeautifulSoup
    from site_graph import ROBOTS_META_NAMES_RE

    soup = BeautifulSoup(html or "", "html.parser")
    metas = {}
    for tag in soup.find_all("meta", attrs={"name": ROBOTS_META_NAMES_RE}):
        name = str(tag.get("name") or "").strip().lower()
        content = (tag.get("content") or "").strip().lower()
        metas[name] = f"{metas[name]}, {content}" if name in metas else content
    return {"robots_metas": metas, "data_nosnippet": len(soup.find_all(attrs={"data-nosnippet": True}))}


def _issue(control: str, spec: dict, evidence: str, url: str | None, pages: list | None = None,
           affected: int = 1, checked: int = 1, scope: str | None = None) -> dict:
    sitewide = scope == "sitewide"
    finding = spec["finding"]
    if sitewide:
        finding += f" on {affected} of {checked} pages checked"
    elif checked > 1:
        finding += f" ({affected} of {checked} pages checked)"
    issue = {
        "code": f"ai_snippets.{control.replace(':', '-')}",
        "severity": spec["severity"],
        "finding": finding,
        "evidence": evidence,
        "impact": spec["impact"],
        "fix": spec["fix"],
        "confidence": "Confirmed",
        "falsifiability": "Wrong if the directive is absent from the page's robots meta tags and its X-Robots-Tag "
                          "header when re-fetched.",
        "leading_indicator": "Google Search Console impressions with a snippet, and AI Overview / AI Mode citations of the page, "
                             "over the 4-8 weeks after the change is recrawled.",
        "lane": "Assisted" if spec["severity"] != "info" else "Auto",
        "pages_affected": affected,
        "pages_checked": checked,
        "tags": ["geo", "snippet-controls"],
    }
    if scope:
        issue["scope"] = scope
    if pages:
        issue["urls"] = pages[:5]
    elif url:
        issue["url"] = url
    return issue


def analyze(url: str, homepage: dict | None, graph_pages: list | None = None) -> dict:
    """The snippet-controls result for a site.

    homepage: {"robots_metas", "x_robots_tag", "data_nosnippet", "header_measured"} for url.
    graph_pages: site_graph page records (robots_metas, x_robots_tag, data_nosnippet, url).
    When pages from the graph exist they are the population; else the homepage alone is.
    """
    pages = []
    for page in graph_pages or []:
        if not isinstance(page, dict) or "robots_metas" not in page:
            continue
        pages.append({"url": page.get("final_url") or page.get("url"), "robots_metas": page.get("robots_metas") or {},
                      "x_robots_tag": page.get("x_robots_tag"), "data_nosnippet": page.get("data_nosnippet") or 0})
    used_graph = bool(pages)
    if not used_graph and homepage is not None:
        pages = [{"url": url, **homepage}]

    result = {
        "url": url,
        "measured": bool(pages),
        "source": "site_graph" if used_graph else "homepage",
        "pages_checked": len(pages),
        "header_measured": used_graph or bool((homepage or {}).get("header_measured")),
        "controls": {},
        "issues": [],
    }
    if not pages:
        result["error"] = "No page could be read."
        return result

    per_control: dict = {}
    nosnippet_pages = []
    for page in pages:
        directives = page_directives(page.get("robots_metas"), page.get("x_robots_tag"))
        for control, found in classify(directives).items():
            per_control.setdefault(control, []).append((page["url"], found))
        if page.get("data_nosnippet"):
            nosnippet_pages.append((page["url"], page["data_nosnippet"]))

    checked = len(pages)
    for control, hits in per_control.items():
        affected = len(hits)
        found = [d for _url, ds in hits for d in ds]
        result["controls"][control] = {
            "pages": affected,
            "engines": _engines(found),
            "stated_as": _describe(found)[:300],
            "examples": [u for u, _ in hits[:5]],
        }
        if control not in CONTROLS:
            continue  # noindex: evidence only, owned by the on-page checks
        scope = "sitewide" if checked >= SITEWIDE_MIN_PAGES and affected / checked >= SITEWIDE_SHARE else None
        in_header = any(d["source"] == "X-Robots-Tag" for d in found)
        evidence = f"{_describe(found)[:240]} (applies to {_engines(found)})."
        if scope and in_header:
            evidence += " Sent as a response header, so it is set in the server or CDN configuration."
        result["issues"].append(_issue(control, CONTROLS[control], evidence, url,
                                       pages=[u for u, _ in hits], affected=affected, checked=checked, scope=scope))

    if nosnippet_pages:
        affected = len(nosnippet_pages)
        total = sum(n for _u, n in nosnippet_pages)
        scope = "sitewide" if checked >= SITEWIDE_MIN_PAGES and affected / checked >= SITEWIDE_SHARE else None
        result["controls"]["data-nosnippet"] = {"pages": affected, "elements": total,
                                                "examples": [u for u, _ in nosnippet_pages[:5]]}
        result["issues"].append(_issue("data-nosnippet", _DATA_NOSNIPPET,
                                       f"{total} element(s) marked data-nosnippet on {affected} page(s).", url,
                                       pages=[u for u, _ in nosnippet_pages], affected=affected, checked=checked,
                                       scope=scope))
    if not result["header_measured"]:
        result["notes"] = ["X-Robots-Tag not measured: the page was read from a file, not fetched."]
    return result


def fetch_homepage(url: str) -> dict:
    from site_graph import fetch_url

    res = fetch_url(url)
    if res.get("error") or not res.get("html"):
        raise RuntimeError(res.get("error") or f"empty body (HTTP {res.get('status')})")
    facts = html_facts(res["html"])
    return {**facts, "x_robots_tag": (res.get("headers") or {}).get("x-robots-tag"), "header_measured": True}


def main() -> int:
    parser = argparse.ArgumentParser(description="Find robots directives that keep pages out of snippets and AI answers.")
    parser.add_argument("url", help="Page or site URL")
    parser.add_argument("--graph", help="site_graph.py JSON: read every crawled page instead of the homepage only")
    parser.add_argument("--html", help="Read this HTML file instead of fetching url (the X-Robots-Tag header is then not measured)")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()

    graph_pages = None
    if args.graph:
        from site_graph import load_graph

        try:
            graph = load_graph(args.graph)
        except (OSError, ValueError) as exc:
            parser.error(f"--graph: cannot read {args.graph}: {exc}")
        graph_pages = list((graph.get("pages") or {}).values())

    homepage = None
    error = None
    if not graph_pages or not any(isinstance(p, dict) and "robots_metas" in p for p in graph_pages):
        try:
            if args.html:
                with open(args.html, encoding="utf-8", errors="ignore") as fh:
                    homepage = {**html_facts(fh.read()), "x_robots_tag": None, "header_measured": False}
            else:
                homepage = fetch_homepage(args.url)
        except (OSError, RuntimeError, ValueError) as exc:
            error = str(exc)

    result = analyze(args.url, homepage, graph_pages)
    if error and not result["measured"]:
        result["error"] = error
    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    if result.get("error"):
        print(f"Not measured: {result['error']}")
        return 0
    print(f"Snippet controls — {args.url} ({result['pages_checked']} page(s) from {result['source']})")
    if not result["issues"]:
        print("  ✅ No directive keeps the pages out of snippets or AI answers.")
    for issue in result["issues"]:
        print(f"  [{issue['severity']}] {issue['finding']}")
        print(f"      {issue['evidence']}")
    if "noindex" in result["controls"]:
        print(f"  ℹ️ noindex on {result['controls']['noindex']['pages']} page(s) (reported by the on-page checks).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
