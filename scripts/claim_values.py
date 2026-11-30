#!/usr/bin/env python3
"""Every value a site states for the same claim, page by page.

A site that says "1,000+ connectors" on its homepage, "1,383 sources" on
/integrations and "632" in a page title has no single answer, and AI search
quotes whichever page it read. This script reads the homepage, the pages it
links to (pricing, integrations, security, about and customer pages first) and
/llms.txt, and lists:

  * counts: "1,000+ connectors", "over 500 customers", grouped by what they
    count (integrations, customers, users, countries, languages, templates,
    reviews, partners, employees). A number counts as a claim when it carries a
    "+" or "over / more than", or sits in a title, heading, meta description or
    llms.txt. A family stated with more than one number is a finding.
  * compliance claims that conflict: SOC 2 Type I vs Type II, "SOC 2 certified" and "HIPAA
    certified" (neither is a certification), ISO 27001 certified vs aligned, two PCI DSS
    levels. Every wording found is listed.
  * prices: a price stated on another page that the pricing page does not state.
  * with --facts (the brand facts file citation_sampling.py reads): a
    "false_claims" phrase on the site's own pages, and prices that are not in
    the file's money facts.

Blog, news and press pages are skipped unless --include-blog: they carry dated
numbers by design. Single customer stories (/customers/<name>, /case-studies/...)
are always skipped: their numbers are the customer's. Every finding carries examples [{url, excerpt, fetched_at}],
so finding_reprobe.py can re-check it.

    python3 claim_values.py https://example.com
    python3 claim_values.py https://example.com --facts brand-facts.json --json
    python3 claim_values.py https://example.com --urls https://example.com/integrations --max-pages 60
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from fetch_page import fetch_page  # noqa: E402
from site_graph import is_page_url, page_key, same_site  # noqa: E402

DEFAULT_MAX_PAGES = 30
DEFAULT_DELAY = 0.5
POLITE_DELAY = 2.0
EXCERPT_RADIUS = 70
MAX_EXAMPLES = 5
# Pages most likely to state the claims, read first.
PRIORITY_RE = re.compile(r"pric|plan|integrat|connector|source|security|trust|complian|about|compan|customer|"
                         r"partner|platform|product|why|enterprise|mcp|faq", re.I)
SKIPPED_RE = re.compile(r"/(blog|news|press|posts?|articles?|changelog|stories|events?|webinars?|podcasts?)(/|$)", re.I)
# One customer's story: its numbers are the customer's. The /customers index page is still read.
STORY_PAGE_RE = re.compile(r"/(customers?|case-stud(?:y|ies)|success-stor(?:y|ies)|testimonials?|clients?)/[^/]+", re.I)

# What a count counts. The first word of each family is its label.
FAMILIES = {
    "integrations": ("connectors", "connector", "integrations", "integration", "data sources", "sources",
                     "connections", "data connectors"),
    "customers": ("customers", "clients", "companies", "brands", "businesses", "organizations", "organisations",
                  "teams", "enterprises", "agencies"),
    "users": ("users", "members", "marketers", "professionals"),
    "countries": ("countries", "markets"),
    "languages": ("languages",),
    "templates": ("templates",),
    "reviews": ("reviews", "ratings"),
    "partners": ("partners",),
    "employees": ("employees", "team members"),
}
_NOUN_TO_FAMILY = {noun: fam for fam, nouns in FAMILIES.items() for noun in nouns}
_NOUNS = sorted(_NOUN_TO_FAMILY, key=len, reverse=True)
COUNT_RE = re.compile(
    r"(?P<lead>\b(?:over|more than|upwards of|above|nearly|almost)\s+)?"
    r"(?P<num>(?<![\w.$€£])\d[\d,]*(?:\.\d+)?\s?[kK]?)(?P<plus>\+)?\s+"
    r"(?P<adj>(?:[A-Za-z][\w-]*\s+){0,2}?)"
    r"(?P<noun>" + "|".join(re.escape(n) for n in _NOUNS) + r")\b",
    re.I,
)
PRICE_RE = re.compile(r"(?P<cur>[$€£])\s?(?P<amt>\d[\d,]*(?:\.\d{1,2})?)(?:\s?(?P<k>[kK]))?(?![\d.,]*\s?(?:[MBmb]\b|million|billion))"
                      r"(?:\s*(?:/|per\s+)(?P<per>month|mo|year|yr|user|seat|annum))?", re.I)
COMPLIANCE = {
    "SOC 2": re.compile(r"\bSOC\s?2(?:\s*Type\s*(?P<type>II|2|I|1)\b)?(?:[\s-]+(?P<word>compliant|compliance|certified|"
                        r"certification|audited|attested|report|examined))?", re.I),
    "HIPAA": re.compile(r"\bHIPAA(?:[\s-]+(?P<word>compliant|compliance|certified|certification|ready|eligible))?", re.I),
    "ISO 27001": re.compile(r"\bISO(?:/IEC)?\s?27001(?:[\s-]+(?P<word>certified|certification|compliant|aligned))?", re.I),
    "GDPR": re.compile(r"\bGDPR(?:[\s-]+(?P<word>compliant|compliance|ready|certified))?", re.I),
    "PCI DSS": re.compile(r"\bPCI(?:[\s-]DSS)?(?:\s*Level\s*(?P<type>[1-4]))?(?:[\s-]+(?P<word>compliant|certified))?", re.I),
}
# A dollar amount is a price only beside a period or a pricing word: "saved $100K" and
# "a $5.6B valuation" are not prices.
PRICE_CONTEXT_RE = re.compile(r"(?:starts? at|starting at|pricing|priced at|plans? (?:start|from|cost)s?|"
                              r"(?:plan|tier|subscription|license)\W+(?:is|costs?|for)|costs?|billed)\W*(?:\w+\W+){0,2}$", re.I)
# Amounts that are results, not prices: "$500K/yr savings", "Estimated savings: $20,268/mo", "$205K of spend".
NOT_PRICE_RE = re.compile(r"\b(?:sav(?:e|ed|es|ing|ings)|spend|spent|revenue|pipeline|budget|ROI|CPL|CPA|CAC|"
                          r"cost[- ]per|raised|funding|valuation|earned|generated|worth)\b", re.I)
PER = {"month": "month", "mo": "month", "year": "year", "yr": "year", "annum": "year", "user": "user", "seat": "seat"}
LIST_CERTIFIED_RE = re.compile(r"(?:\s*(?:,|&|and)\s*[A-Z][\w/.-]*(?:\s[A-Z0-9][\w/.-]*){0,2}){1,4}\s+"
                               r"(?P<word>certified|certification)\b")
AICPA_RE = re.compile(r"\bAICPA[\s-]+certified\b", re.I)
# Certifications that do not exist: SOC 2 is an attestation report, HIPAA has no certifying body.
NOT_A_CERTIFICATION = {"SOC 2", "HIPAA"}
# A customer outcome ("Acme unified 200+ sources", "saved $100K", "for 13,000+ employees") is
# the customer's number, not the site's claim: skipped when its own sentence reads like one.
STORY_RE = re.compile(r"\b(?:unif(?:y|ied|ies)|sav(?:e|ed|es|ing)|cut|cutting|freed|frees|help(?:s|ed)?|builds?|built|"
                      r"reduc(?:e|ed|es)|grew|increas(?:e|ed|es)|migrat(?:e|ed|es)|replac(?:e|ed|es)|consolidat(?:e|ed|es)|"
                      r"case study|customer story)\b", re.I)
CLAIM_REGIONS = ("title", "meta", "heading", "llms.txt")


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def parse_number(text: str) -> float | None:
    raw = text.strip().replace(",", "").replace(" ", "")
    mult = 1000 if raw[-1:].lower() == "k" else 1
    try:
        return float(raw.rstrip("kK")) * mult
    except ValueError:
        return None


def show_number(value: float) -> str:
    return f"{int(value):,}" if value == int(value) else f"{value:,}"


def excerpt(text: str, start: int, end: int) -> str:
    a, b = max(0, start - EXCERPT_RADIUS), min(len(text), end + EXCERPT_RADIUS)
    cut = " ".join(text[a:b].split())
    return ("…" if a else "") + cut + ("…" if b < len(text) else "")


# --- page text by region -----------------------------------------------------------


def regions(html: str, url: str) -> list:
    """[(region, text)]: title, meta description, headings, then the body text."""
    if urlparse(url).path.rstrip("/").lower().endswith("llms.txt"):
        return [("llms.txt", html or "")]
    soup = BeautifulSoup(html or "", "html.parser")
    out = []
    if soup.title and soup.title.get_text(strip=True):
        out.append(("title", soup.title.get_text(" ", strip=True)))
    for meta in soup.find_all("meta"):
        name = (meta.get("name") or meta.get("property") or "").lower()
        if name in ("description", "og:description", "og:title", "twitter:description") and meta.get("content"):
            out.append(("meta", meta["content"]))
    for tag in soup(["script", "style", "noscript", "template", "svg"]):
        tag.decompose()
    for h in soup.find_all(["h1", "h2", "h3"]):
        text = h.get_text(" ", strip=True)
        if text:
            out.append(("heading", text))
            h.decompose()
    body = soup.body or soup
    out.append(("body", " ".join(body.get_text(" ", strip=True).split())))
    return out


def page_links(html: str, url: str, site_host: str) -> list:
    soup = BeautifulSoup(html or "", "html.parser")
    out = []
    for a in soup.find_all("a", href=True):
        full = urljoin(url, a["href"].strip()).split("#")[0]
        parsed = urlparse(full)
        if parsed.scheme in ("http", "https") and same_site(parsed.netloc, site_host) and is_page_url(full):
            out.append(full)
    return out


# --- extraction --------------------------------------------------------------------


def count_claims(region: str, text: str) -> list:
    out = []
    for m in COUNT_RE.finditer(text):
        value = parse_number(m.group("num"))
        if value is None or value < 3:
            continue
        plus = bool(m.group("plus")) or bool(m.group("lead"))
        if not plus and 1990 <= value <= 2100 and "," not in m.group("num"):
            continue  # "2025 connectors report": a year, not a count
        if not plus and region not in CLAIM_REGIONS:
            continue  # "12 customers joined last week" in body copy is not the site's claim
        if re.match(r"\s{0,3}[$€£]?\d", text[m.end():m.end() + 5]):
            continue  # a stat tile, "95+ Data sources 1,400+": the noun labels the number after it
        sentence = re.split(r"[.!?]\s", text[max(0, m.start() - 120):m.start()])[-1]
        if STORY_RE.search(sentence + " " + text[m.end():m.end() + 25]):
            continue
        noun = m.group("noun").lower()
        out.append({"family": _NOUN_TO_FAMILY[noun], "value": value, "plus": plus,
                    "text": " ".join(m.group(0).split()), "region": region,
                    "excerpt": excerpt(text, m.start(), m.end())})
    return out


def compliance_claims(region: str, text: str) -> list:
    out = []
    for standard, pattern in COMPLIANCE.items():
        for m in pattern.finditer(text):
            kind = (m.groupdict().get("type") or "").upper().replace("2", "II").replace("1", "I") if standard == "SOC 2" \
                else (m.groupdict().get("type") or "")
            word = (m.groupdict().get("word") or "").lower()
            if not word and standard in NOT_A_CERTIFICATION:
                # "SOC 2 Type II, GDPR & HIPAA certified": the word at the end of a list covers each item.
                tail = LIST_CERTIFIED_RE.match(text[m.end():m.end() + 60])
                word = tail.group("word").lower() if tail else ""
            wording = " ".join(x for x in (standard, f"Type {kind}" if standard == "SOC 2" and kind else
                                           (f"Level {kind}" if kind else ""), word) if x)
            out.append({"standard": standard, "type": kind or None, "word": word or None, "wording": wording,
                        "region": region, "excerpt": excerpt(text, m.start(), m.end())})
    for m in AICPA_RE.finditer(text):
        out.append({"standard": "SOC 2", "type": None, "word": "certified", "wording": "AICPA certified",
                    "region": region, "excerpt": excerpt(text, m.start(), m.end())})
    return out


def price_claims(region: str, text: str) -> list:
    out = []
    for m in PRICE_RE.finditer(text):
        amount = parse_number(m.group("amt") + (m.group("k") or ""))
        if amount is None:
            continue
        per = PER.get((m.group("per") or "").lower())
        if not per and not PRICE_CONTEXT_RE.search(text[max(0, m.start() - 40):m.start()]):
            continue
        if NOT_PRICE_RE.search(text[max(0, m.start() - 40):m.end() + 30]):
            continue
        out.append({"currency": m.group("cur"), "amount": amount, "per": per,
                    "text": " ".join(m.group(0).split()), "region": region,
                    "excerpt": excerpt(text, m.start(), m.end())})
    return out


# --- reading the site --------------------------------------------------------------


def choose_pages(home: str, links: list, extra: list, max_pages: int, include_blog: bool) -> list:
    """Homepage, llms.txt, any --urls, then linked pages: likely claim pages first."""
    site = f"{urlparse(home).scheme}://{urlparse(home).netloc}"
    ordered = [home, site + "/llms.txt", *extra]
    seen, keep = set(), []
    for url in ordered:
        if page_key(url) not in seen:
            seen.add(page_key(url))
            keep.append(url)
    linked = []
    for url in links:
        key = page_key(url)
        path = urlparse(url).path
        if key in seen or STORY_PAGE_RE.search(path) or (not include_blog and SKIPPED_RE.search(path)):
            continue
        seen.add(key)
        linked.append(url)
    linked.sort(key=lambda u: (0 if PRIORITY_RE.search(urlparse(u).path) else 1, len(urlparse(u).path)))
    return (keep + linked)[:max_pages]


def read_site(url: str, max_pages: int, delay: float, extra: list, include_blog: bool, fetch=None) -> dict:
    fetch = fetch or fetch_page
    host = urlparse(url).netloc
    first = fetch(url, timeout=20)
    if first.get("error") or not isinstance(first.get("status_code"), int) or first["status_code"] >= 400:
        raise RuntimeError(f"{url} did not answer: {first.get('error') or 'HTTP ' + str(first.get('status_code'))}")
    pages = {url: {"content": first.get("content") or "", "fetched_at": _now(), "status": first["status_code"]}}
    plan = choose_pages(url, page_links(first.get("content"), url, host), extra, max_pages, include_blog)
    skipped = []
    for target in plan[1:]:
        if delay:
            time.sleep(delay)
        got = fetch(target, timeout=20)
        status = got.get("status_code")
        if got.get("error") or not isinstance(status, int) or status >= 400:
            if not target.endswith("/llms.txt"):
                skipped.append({"url": target, "reason": got.get("error") or f"HTTP {status}"})
            continue
        pages[target] = {"content": got.get("content") or "", "fetched_at": _now(), "status": status}
    return {"pages": pages, "skipped": skipped}


# --- findings ----------------------------------------------------------------------


def _examples(hits: list) -> list:
    out, seen = [], set()
    for h in hits:
        if h["url"] in seen:
            continue
        seen.add(h["url"])
        out.append({"url": h["url"], "excerpt": h["excerpt"], "fetched_at": h["fetched_at"]})
        if len(out) == MAX_EXAMPLES:
            break
    return out


def _group(hits: list, key) -> dict:
    groups = {}
    for h in hits:
        groups.setdefault(key(h), []).append(h)
    return groups


def is_pricing_page(url: str) -> bool:
    return bool(re.search(r"pric|plans", urlparse(url).path, re.I))


def analyze(pages: dict, facts: dict | None = None) -> dict:
    counts, compliance, prices = [], [], []
    for url, page in pages.items():
        for region, text in regions(page["content"], url):
            stamp = {"url": url, "fetched_at": page["fetched_at"]}
            counts += [{**c, **stamp} for c in count_claims(region, text)]
            compliance += [{**c, **stamp} for c in compliance_claims(region, text)]
            prices += [{**c, **stamp} for c in price_claims(region, text)]
    issues = []

    families = []
    for family, hits in _group(counts, lambda h: h["family"]).items():
        values = []
        for value, vh in sorted(_group(hits, lambda h: h["value"]).items()):
            values.append({"value": value, "shown": show_number(value) + ("+" if any(h["plus"] for h in vh) else ""),
                           "pages": sorted({h["url"] for h in vh}), "examples": _examples(vh)})
        families.append({"family": family, "consistent": len(values) == 1, "values": values})
        if len(values) > 1:
            low, high = values[0]["value"], values[-1]["value"]
            spread = high / low if low else float("inf")
            stated = "; ".join(f"{v['shown']} ({len(v['pages'])} page{'s' if len(v['pages']) != 1 else ''})"
                               for v in values)
            issues.append({
                "finding": f"The site states {len(values)} different numbers of {family}: {stated}",
                "severity": "medium" if spread > 1.1 else "low",
                "type": f"claim-values-{family}",
                "impact": "AI answers and buyers quote whichever page they read, so the brand has no single answer.",
                "fix": f"Pick one {family} number, generate it from one source, and template it everywhere it appears "
                       "(including page titles and llms.txt).",
                # One page per stated number first, so the examples show the disagreement itself.
                "examples": _examples([next(h for h in hits if h["value"] == v["value"]) for v in values] + hits),
            })

    standards = []
    for standard, hits in _group(compliance, lambda h: h["standard"]).items():
        wordings = {w: sorted({h["url"] for h in wh}) for w, wh in _group(hits, lambda h: h["wording"]).items()}
        standards.append({"standard": standard, "wordings": wordings})
        types = {h["type"] for h in hits if h["type"]}
        if standard == "SOC 2" and {"I", "II"} <= types:
            issues.append({"finding": "The site says both SOC 2 Type I and SOC 2 Type II",
                           "severity": "medium", "type": "claim-values-soc2-type",
                           "impact": "A buyer's security review asks which report exists; two answers read as an error or an overstatement.",
                           "fix": "State the report the auditor issued, with the auditor's name and the period, on every page.",
                           "examples": _examples([h for h in hits if h["type"] in ("I", "II")])})
        certified = [h for h in hits if h["word"] in ("certified", "certification")]
        if standard in NOT_A_CERTIFICATION and certified:
            what = "SOC 2 is an attestation report by a CPA firm" if standard == "SOC 2" else "HIPAA has no certifying body"
            issues.append({"finding": f"The site calls itself {standard} certified, but {what}",
                           "severity": "medium", "type": f"claim-values-{standard.lower().replace(' ', '')}-certified",
                           "impact": "An overstated compliance claim is the kind of sentence a procurement team or a regulator quotes back.",
                           "fix": ("Say \"SOC 2 Type II report, examined by <auditor>\"" if standard == "SOC 2"
                                   else "Say what is true (for example, \"we sign BAAs\"), not \"HIPAA certified\""),
                           "examples": _examples(certified)})
        if standard == "ISO 27001":
            words = {h["word"] for h in hits if h["word"]}
            if words & {"certified", "certification"} and words & {"compliant", "aligned"}:
                issues.append({"finding": "ISO 27001 is called certified on some pages and compliant or aligned on others",
                               "severity": "medium", "type": "claim-values-iso27001-status",
                               "impact": "\"Aligned\" means no certificate; a buyer who reads both asks which is true.",
                               "fix": "State the certificate (body, number, scope) if one exists; otherwise drop \"certified\".",
                               "examples": _examples([h for h in hits if h["word"]])})
        if standard == "PCI DSS" and len(types) > 1:
            issues.append({"finding": "The site states different PCI DSS levels: " + ", ".join(f"Level {x}" for x in sorted(types)),
                           "severity": "medium", "type": "claim-values-pci-level",
                           "impact": "A merchant level is one fact; two read as an error.",
                           "fix": "State the level on the current Attestation of Compliance everywhere.",
                           "examples": _examples([h for h in hits if h["type"]])})

    priced = _group(prices, lambda h: (h["currency"], h["amount"]))
    on_pricing = {k for k, hs in priced.items() if any(is_pricing_page(h["url"]) for h in hs)}
    pricing_read = any(is_pricing_page(u) for u in pages)
    price_list = [{"price": f"{c}{show_number(a)}", "pages": sorted({h['url'] for h in hs}),
                   "on_pricing_page": (c, a) in on_pricing} for (c, a), hs in sorted(priced.items())]
    if pricing_read:
        stray = [hs for k, hs in priced.items() if k not in on_pricing]
        if stray:
            shown = ", ".join(sorted({f"{h[0]['currency']}{show_number(h[0]['amount'])}" for h in stray}))
            issues.append({"finding": f"Prices stated off the pricing page that the pricing page does not state: {shown}",
                           "severity": "medium", "type": "claim-values-stray-price",
                           "impact": "AI answers quote a stale or plan-less price as the price.",
                           "fix": "Remove the price or match it to a plan on the pricing page.",
                           "examples": _examples([h for hs in stray for h in hs])})

    if facts:
        all_text = [(url, page, region, text) for url, page in pages.items() for region, text in regions(page["content"], url)]
        for claim in facts.get("false_claims") or []:
            phrase = str(claim.get("phrase") or "").strip()
            if not phrase:
                continue
            pat = re.compile(r"\b" + re.escape(phrase) + r"\b", re.I)
            hits = [{"url": u, "fetched_at": p["fetched_at"], "excerpt": excerpt(t, m.start(), m.end())}
                    for u, p, _r, t in all_text for m in pat.finditer(t)]
            if hits:
                issues.append({"finding": f"The site's own pages say \"{phrase}\", which the brand facts file lists as false",
                               "severity": "high", "type": "claim-values-false-claim",
                               "impact": "AI answers repeat the site; a false claim on it is the most quotable source there is.",
                               "fix": f"Remove or correct \"{phrase}\" on every page listed, and in llms.txt.",
                               "examples": _examples(hits)})
        allowed = {float(v) for f in facts.get("facts") or [] if f.get("type") == "money"
                   for v in (f["value"] if isinstance(f.get("value"), list) else [f.get("value")])
                   if isinstance(v, (int, float))}
        if allowed:
            off = [hs for (c, a), hs in priced.items() if a not in allowed]
            if off:
                shown = ", ".join(sorted({f"{h[0]['currency']}{show_number(h[0]['amount'])}" for h in off}))
                issues.append({"finding": f"Prices on the site that are not in the brand facts file: {shown}",
                               "severity": "medium", "type": "claim-values-price-not-in-facts",
                               "impact": "Either the facts file or the page is out of date; AI answers will quote the page.",
                               "fix": "Correct the page, or update the facts file if the price changed.",
                               "examples": _examples([h for hs in off for h in hs])})

    order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    issues.sort(key=lambda i: order[i["severity"]])
    return {"families": families, "compliance": standards, "prices": price_list,
            "pricing_page_read": pricing_read, "issues": issues}


def run(url: str, max_pages: int = DEFAULT_MAX_PAGES, delay: float = DEFAULT_DELAY, extra=(), include_blog=False,
        facts=None, fetch=None) -> dict:
    site = read_site(url, max_pages, delay, list(extra), include_blog, fetch)
    result = analyze(site["pages"], facts)
    return {"url": url, "timestamp": _now(), "pages_read": sorted(site["pages"]), "skipped": site["skipped"], **result}


def to_markdown(result: dict) -> str:
    n = len(result["pages_read"])
    lines = [f"# Stated values: {result['url']}", "",
             f"Read {n} page{'s' if n != 1 else ''} at {result['timestamp']}"
             + (f"; {len(result['skipped'])} did not answer" if result["skipped"] else "") + "."]
    if not result["issues"]:
        found = result["families"] or result["compliance"] or result["prices"]
        lines.append("Every claim found is stated one way." if found else
                     "No count, compliance or price claims found on the pages read.")
    for issue in result["issues"]:
        lines += ["", f"**[{issue['severity']}] {issue['finding']}**", f"Fix: {issue['fix']}"]
        lines += [f"- {ex['url']}: “{ex['excerpt']}”" for ex in issue["examples"]]
    if result["families"]:
        lines += ["", "| Claim | Values stated (pages) |", "|---|---|"]
        for fam in result["families"]:
            lines.append(f"| {fam['family']} | " + "; ".join(f"{v['shown']} ({len(v['pages'])})" for v in fam["values"]) + " |")
    if result["compliance"]:
        lines += ["", "Compliance wording: " + "; ".join(
            f"{s['standard']}: " + ", ".join(sorted(s["wordings"])) for s in result["compliance"])]
    if not result["pricing_page_read"]:
        lines += ["", "No pricing page was read, so stray prices were not checked (add it with --urls)."]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("url", help="Site homepage")
    parser.add_argument("--urls", nargs="+", default=[], help="Extra pages to read (an integrations or trust page not linked from the homepage)")
    parser.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES, help=f"Pages to read (default {DEFAULT_MAX_PAGES})")
    parser.add_argument("--include-blog", action="store_true", help="Also read blog, news and press pages")
    parser.add_argument("--facts", help="Brand facts file (references/brand-facts-example.json shape): false claims and prices")
    parser.add_argument("--polite", action="store_true", help=f"{POLITE_DELAY:g} s between requests, for sites that rate-limit")
    parser.add_argument("--delay", type=float, help=f"Seconds between requests (default {DEFAULT_DELAY:g})")
    parser.add_argument("--json", action="store_true", help="Print JSON")
    args = parser.parse_args(argv)
    if not args.url.startswith(("http://", "https://")):
        parser.error("url must start with http:// or https://")
    if args.max_pages < 1:
        parser.error("--max-pages must be at least 1")
    delay = args.delay if args.delay is not None else (POLITE_DELAY if args.polite else DEFAULT_DELAY)
    try:
        facts = None
        if args.facts:
            from citation_sampling import load_facts
            facts = load_facts(args.facts)
        result = run(args.url, args.max_pages, delay, args.urls, args.include_blog, facts)
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({"error": str(exc)}) if args.json else f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2) if args.json else to_markdown(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
