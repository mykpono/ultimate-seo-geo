#!/usr/bin/env python3
"""
Page checks on a sample of the site's pages, not only the audited URL.

The report's page-level checks (headings, image alt text, JSON-LD) read one page.
A fault in the product, article or service template is then invisible when the
homepage is clean. This script takes up to --per-type pages of each page type
found by a site_graph.py crawl (--max-pages in all), fetches each, and checks:

- the HTML: more than one H1, more than one rel=canonical, images with no alt;
- the JSON-LD against Google's rules: Offer price that is not a number,
  aggregateRating from zero reviews, self-serving review stars on the site's own
  business;
- the JSON-LD against the page it sits on: InStock while the page says sold out,
  a schema price no visible price matches, FAQ answers the page does not show.

Findings name every page they were seen on. The sampled URLs are listed
(``sample``) so an agent can open them and judge what no rule can.

Usage:
    python page_sample.py https://example.com --graph graph.json --json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import faq_parity  # noqa: E402
import jsonld  # noqa: E402
import site_graph  # noqa: E402

DEFAULT_PER_TYPE = 3
DEFAULT_MAX_PAGES = 15
MAX_URLS = 10

SOLD_OUT_RE = re.compile(r"\b(sold out|out of stock|currently unavailable|no longer available|back in stock soon)\b", re.I)
IN_STOCK_VALUES = ("instock", "instoreonly", "onlineonly", "limitedavailability", "preorder", "presale")
# Visible prices: a currency sign or code next to a number.
VISIBLE_PRICE_RE = re.compile(
    r"(?:[$£€¥₹]|\b(?:USD|EUR|GBP|CAD|AUD)\s?)\s?(\d{1,3}(?:[,\s]\d{3})*(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)"
    r"|(\d+(?:[.,]\d{1,2})?)\s?(?:[€£]|\b(?:USD|EUR|GBP)\b)")
NUMERIC_PRICE_RE = re.compile(r"^\s*\d+(?:\.\d+)?\s*$")
# Google shows review stars for these; on an Organization or LocalBusiness about
# the site's own business they are self-serving and never shown.
SELF_SERVING_TYPES = ("Organization", "Corporation", "LocalBusiness")


# ---------------------------------------------------------------------------
# Sampling (pure)
# ---------------------------------------------------------------------------

def pick_pages(graph: dict, site_url: str, per_type: int = DEFAULT_PER_TYPE,
               max_pages: int = DEFAULT_MAX_PAGES) -> list:
    """[(url, page_type)]: the audited URL, then up to per_type pages of each page type.

    Types are visited largest first, one page per type per round, so a cap cuts
    pages from every type evenly. Pages that redirect, did not answer 200 or
    carry noindex are left out.
    """
    from page_type_classifier import classify_page

    home_key = site_graph.page_key(site_url)
    home_type, groups = None, {}
    for key, page in ((graph or {}).get("pages") or {}).items():
        if not isinstance(page, dict) or not page.get("url"):
            continue
        label = (classify_page(page) or {}).get("label") or "generic"
        if key == home_key or site_graph.page_key(page["url"]) == home_key:
            home_type = label
            continue
        robots = f"{page.get('robots_meta') or ''} {page.get('x_robots_tag') or ''}".lower()
        if page.get("status") != 200 or page.get("redirected") or "noindex" in robots:
            continue
        groups.setdefault(label, []).append(page)
    for members in groups.values():
        members.sort(key=lambda p: p["url"])
    order = sorted(groups, key=lambda label: (label == "generic", -len(groups[label]), label))
    sample = [(site_url, home_type)]
    for round_ in range(max(0, per_type)):
        for label in order:
            if len(sample) >= max(1, max_pages):
                return sample
            if round_ < len(groups[label]):
                sample.append((groups[label][round_]["url"], label))
    return sample


# ---------------------------------------------------------------------------
# Checks on one page (pure)
# ---------------------------------------------------------------------------

def _fault(code, severity, finding, fix, evidence):
    return {"code": code, "severity": severity, "finding": finding, "fix": fix, "evidence": evidence}


def _values(value) -> list:
    return value if isinstance(value, list) else [value] if value is not None else []


def _offers(node: dict) -> list:
    out = []
    for offer in _values(node.get("offers")):
        if isinstance(offer, dict):
            out.append(offer)
            out.extend(o for o in _values(offer.get("offers")) if isinstance(o, dict))
    return out


def _price_numbers(text: str) -> set:
    found = set()
    for m in VISIBLE_PRICE_RE.finditer(text):
        raw = (m.group(1) or m.group(2) or "").replace(",", "").replace(" ", "")
        try:
            found.add(round(float(raw), 2))
        except ValueError:
            pass
    return found


def _schema_nodes(html: str) -> list:
    out = []
    for block in jsonld.script_blocks(html):
        try:
            out.extend(jsonld.nodes(json.loads(block)))
        except (json.JSONDecodeError, TypeError):
            continue
    return out


def html_faults(html: str, url: str) -> list:
    """Headings, canonicals and image alt text in the raw HTML."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    faults = []
    h1s = [h.get_text(" ", strip=True) for h in soup.find_all("h1")]
    if len(h1s) > 1:
        faults.append(_fault("multiple_h1", "low", "More than one H1 on the page",
                             "Keep one H1 that names the page's topic; make the others H2.",
                             " | ".join(h1s[:3])))
    canon = [link.get("href") for link in soup.find_all("link", href=True)
             if "canonical" in [r.lower() for r in (link.get("rel") or [])]]
    if len(set(canon)) > 1:
        faults.append(_fault("conflicting_canonicals", "medium", "More than one rel=canonical, pointing at different URLs",
                             "Keep exactly one canonical tag; Google may ignore conflicting ones.",
                             ", ".join(canon[:3])))
    no_alt = [img.get("src") or "(no src)" for img in soup.find_all("img") if img.get("alt") is None]
    if no_alt:
        faults.append(_fault("images_without_alt", "low", f"{len(no_alt)} image(s) with no alt attribute",
                             "Add alt text that describes each image; use alt=\"\" only for decoration.",
                             ", ".join(no_alt[:3])))
    return faults


def schema_faults(html: str, url: str) -> list:
    """JSON-LD against Google's rules and against the visible page."""
    nodes = _schema_nodes(html)
    if not nodes:
        return []
    text = faq_parity.visible_text(html)
    sold_out = SOLD_OUT_RE.search(text)
    shown_prices = _price_numbers(text)
    faults = []
    for node in nodes:
        name = node.get("name") or (jsonld.type_names(node.get("@type")) or ["item"])[0]
        for offer in _offers(node):
            price = offer.get("price")
            if price is not None and not isinstance(price, (int, float)) and not NUMERIC_PRICE_RE.match(str(price)):
                faults.append(_fault(
                    "offer_price_not_numeric", "high", f"Offer price for {name} is not a number: {price!r}",
                    "Write price as a plain number (39.00) and put the currency in priceCurrency; "
                    "Google rejects the offer otherwise.", f'"price": {json.dumps(price)}'))
            avail = str(offer.get("availability") or "").rsplit("/", 1)[-1].lower()
            if sold_out and avail in IN_STOCK_VALUES:
                faults.append(_fault(
                    "availability_contradicts_page", "medium",
                    f"Schema says {name} is {offer.get('availability')} but the page says \"{sold_out.group(0)}\"",
                    "Make availability match the page (OutOfStock or SoldOut); a mismatch can cost the rich result.",
                    f'"availability": "{offer.get("availability")}"'))
            try:
                number = round(float(str(price).replace(",", "")), 2) if price is not None else None
            except ValueError:
                number = None
            if number is not None and shown_prices and number not in shown_prices:
                faults.append(_fault(
                    "price_contradicts_page", "medium",
                    f"Schema price for {name} ({price}) matches no price shown on the page",
                    "Make the structured-data price equal the price users see.",
                    f"schema {price}; page shows {', '.join(str(p) for p in sorted(shown_prices)[:4])}"))
        rating = node.get("aggregateRating")
        if isinstance(rating, dict):
            counts = [rating.get(k) for k in ("reviewCount", "ratingCount") if rating.get(k) is not None]
            if counts and all(str(c).strip() in ("0", "0.0") for c in counts):
                faults.append(_fault(
                    "rating_without_reviews", "medium",
                    f"{name} has a {rating.get('ratingValue')} rating from zero reviews",
                    "Remove aggregateRating until there are real reviews; a rating needs a count of at least 1.",
                    json.dumps(rating)[:200]))
            types = jsonld.type_names(node.get("@type"))
            if jsonld.is_local_business(node) or any(t in SELF_SERVING_TYPES for t in types):
                faults.append(_fault(
                    "self_serving_rating", "medium",
                    f"aggregateRating on the site's own business ({', '.join(types)}): self-serving review stars",
                    "Google shows no stars for reviews a business publishes about itself; remove it or "
                    "move ratings to the products or services reviewed.", json.dumps(rating)[:200]))
        if jsonld.is_type(node, "FAQPage"):
            missing = faq_parity.missing_answers(node, text)
            if missing:
                faults.append(_fault(
                    "faq_schema_not_on_page", "medium",
                    f"{len(missing)} FAQ answer(s) in the FAQPage schema are not on the page",
                    "Mark up only the questions and answers the page shows, word for word.",
                    "; ".join(missing[:3])))
    return faults


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------

def merge(pages: list) -> list:
    """One issue per fault code, naming every page it was seen on."""
    by_code: dict = {}
    for page in pages:
        for fault in page.get("findings") or []:
            entry = by_code.setdefault(fault["code"], {**fault, "urls": [], "evidence_by_url": {}})
            if page["url"] not in entry["urls"]:
                entry["urls"].append(page["url"])
                entry["evidence_by_url"][page["url"]] = fault["evidence"]
    issues = []
    for entry in by_code.values():
        n = len(entry["urls"])
        if n > 1:
            entry["finding"] = f"{entry['finding']} (on {n} sampled pages)"
        entry["pages_affected"] = n
        entry["urls"] = entry["urls"][:MAX_URLS]
        entry["evidence"] = f"{entry['urls'][0]}: {entry['evidence_by_url'][entry['urls'][0]]}"
        entry["confidence"] = "Confirmed"
        issues.append(entry)
    rank = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    return sorted(issues, key=lambda i: (rank.get(i["severity"], 5), -i["pages_affected"]))


def run(site_url: str, graph: dict | None, per_type: int, max_pages: int, delay: float = 0.0,
        fetch=site_graph.fetch_url) -> dict:
    sample = pick_pages(graph, site_url, per_type, max_pages) if graph else [(site_url, None)]
    pages = []
    for i, (url, label) in enumerate(sample):
        if i and delay:
            time.sleep(delay)
        res = fetch(url)
        page = {"url": url, "page_type": label, "findings": []}
        if res.get("status") != 200 or not res.get("html"):
            page["error"] = res.get("error") or f"HTTP {res.get('status')}"
        else:
            html = res["html"]
            # The audited URL's HTML checks already run in the report; its schema-vs-page checks do not.
            page["findings"] = (html_faults(html, url) if i else []) + schema_faults(html, url)
        pages.append(page)
    return {
        "url": site_url,
        "sample": [{"url": u, "page_type": t} for u, t in sample],
        "pages_checked": sum(1 for p in pages if "error" not in p),
        "pages": pages,
        "issues": merge(pages),
        "note": "Open the sampled pages yourself: rules catch format faults, not whether the markup tells the truth.",
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Page checks on one sample of pages per page type")
    ap.add_argument("url")
    ap.add_argument("--graph", help="site_graph.py output; without it only the URL is checked")
    ap.add_argument("--per-type", type=int, default=DEFAULT_PER_TYPE)
    ap.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES)
    ap.add_argument("--delay", type=float, default=0.0, help="seconds between page fetches")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    graph = None
    if args.graph:
        try:
            graph = site_graph.load_graph(args.graph)
        except (OSError, ValueError) as exc:
            print(json.dumps({"error": f"graph unreadable: {exc}", "url": args.url}))
            return 1
    result = run(args.url, graph, args.per_type, args.max_pages, args.delay)
    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    print(f"Sampled pages — {args.url} ({result['pages_checked']} checked)")
    for p in result["sample"]:
        print(f"  {p['page_type'] or '-':<16} {p['url']}")
    for issue in result["issues"]:
        print(f"[{issue['severity']}] {issue['finding']}\n    {', '.join(issue['urls'][:3])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
