#!/usr/bin/env python3
"""
Decision content check for one commercial page (GEO § 3, e-commerce § 24). Display-only.

A category, product, comparison or best-of page helps a buyer when it says
which option to pick and why, not only what is on sale. This script looks for
five kinds of decision content in the main content of the page:

- named_picks:       a block of named recommendations ("Top picks", "Best overall")
- how_to_choose:     selection criteria ("How to choose", "What to look for")
- pros_cons:         both sides labelled ("Pros" and "Cons", "What we like" / "What we don't like")
- who_its_for:       fit by buyer or use ("Best for", "Who it's for", "Not ideal for")
- comparison_table:  a data table with 3+ columns and 2+ rows

Which of them a page is expected to carry depends on its kind (EXPECTED). The
kind comes from --type, else the URL, the H1 and the JSON-LD types, in that
order. Any other page is reported as not applicable.

Limits, stated in the output too:
- It matches English words in headings, labels and a few set phrases. It
  cannot tell whether the advice is any good, and other languages are skipped.
- A page can help buyers choose with wording this script does not know, so a
  finding is a prompt to look, never proof.
- Nothing here is scored. Every finding is Low.

Usage:
    python decision_content.py https://example.com/collections/blenders --json
    python decision_content.py --file page.html --page-url https://example.com/p/x --json
    python decision_content.py --file page.html --type category
"""

import argparse
import json
import re
import sys
from urllib.parse import urlparse

try:
    from bs4 import BeautifulSoup
except ImportError:  # pragma: no cover - requirements.txt installs it
    BeautifulSoup = None

import citability_checker as cc
import jsonld
import page_type_classifier as ptc

KINDS = ("category", "product", "comparison", "best_of")
KIND_NAMES = {"category": "category", "product": "product", "comparison": "comparison", "best_of": "best-of"}
SIGNALS = ("named_picks", "how_to_choose", "pros_cons", "who_its_for", "comparison_table")
SIGNAL_NAMES = {
    "named_picks": "named top picks",
    "how_to_choose": "how-to-choose criteria",
    "pros_cons": "pros and cons",
    "who_its_for": "statement of who each option suits",
    "comparison_table": "comparison table",
}
# Decision content each kind of page is expected to carry.
EXPECTED = {
    "category": ("named_picks", "how_to_choose", "who_its_for"),
    # A seller's own product page rarely lists cons; expecting them would flag nearly every product page.
    "product": ("who_its_for",),
    "comparison": ("comparison_table", "pros_cons", "who_its_for"),
    "best_of": ("how_to_choose", "pros_cons", "who_its_for"),
}
MIN_WORDS = 30          # less main content than this is a page built by JavaScript, or an empty one
LABEL_MAX_WORDS = 12    # a heading or bold label longer than this is a sentence, not a label
TABLE_MIN_COLUMNS = 3
TABLE_MIN_ROWS = 2

URL_LABEL_TO_KIND = {"ecom_category": "category", "ecom_product": "product",
                     "comparison": "comparison", "alternatives": "comparison"}
CATEGORY_SCHEMA = ("ItemList", "CollectionPage", "OfferCatalog")
PRODUCT_SCHEMA = ("Product", "ProductGroup", "IndividualProduct")
H1_COMPARISON = re.compile(r"\bvs\.?(?:\s|$)|\bversus\b|\bcompared\b|\bcomparison\b|\balternatives?\b", re.I)
URL_COMPARISON = re.compile(r"(?:^|[-_/])(?:vs|versus)(?:[-_/]|$)|[-_/]alternatives?(?:[-_/.]|$)", re.I)
URL_BEST_OF = re.compile(r"/(?:the-)?(?:\d+-)?best[-/]", re.I)
H1_BEST_OF = re.compile(r"^\s*(?:\d+\s+)?best\b|^\s*top \d+\b|\b(?:the|our) (?:\d+ )?best\b", re.I)

LABEL_TAGS = ("h2", "h3", "h4", "h5", "h6", "strong", "b", "th", "dt", "summary", "caption", "legend")

NAMED_PICKS = re.compile(
    r"\btop picks?\b|\bour (?:top )?picks?\b|\bbest overall\b|\bbest (?:budget|value|premium|splurge)\b"
    r"|\beditor'?s (?:choice|picks?)\b|\brunner[- ]up\b|\bour (?:top )?recommendations?\b|\bstaff picks?\b"
    r"|\bbest[- ]?sellers?\b|\bmost popular\b|\btop[- ]rated\b|\bbest\b.{0,40}\bat a glance\b", re.I)
HOW_TO_CHOOSE = re.compile(
    r"\bhow to (?:choose|pick|select|buy|find the right)\b|\bwhat to (?:look for|consider)\b"
    r"|\bthings to consider\b|\bbuying guide\b|\bbuyer'?s guide\b|\bbefore you buy\b"
    r"|\bwhich\b.{0,40}\b(?:is right for you|should (?:you|i) (?:buy|choose|get))\b"
    r"|\bwhich\b.{0,40}\bis best\b|\bwhat makes (?:a|an|the) (?:best|good|great)\b"
    r"|\bhow we (?:test|tested|evaluate|evaluated|picked|chose|selected|rate|rated)\b"
    r"|\bchoosing (?:the right|the best|a|an|your)\b", re.I)
PROS = re.compile(
    r"\bpros\b|\badvantages\b|\bstrengths\b|\bwhat we (?:like|liked|love|loved)\b|\breasons to buy\b|\bthe good\b",
    re.I)
CONS = re.compile(
    r"\bcons\b|\bdisadvantages\b|\bdrawbacks\b|\bdownsides\b|\bweaknesses\b|\blimitations\b"
    r"|\bwhat we (?:don'?t|didn'?t|do not|did not) (?:like|love)\b|\breasons to (?:avoid|skip)\b|\bthe bad\b", re.I)
WHO_LABEL = re.compile(
    r"\bwho (?:it'?s|it is|is it|this is|is this|they'?re|they are) (?:best )?for\b|\bwho should (?:buy|use|get|skip|choose)\b"
    r"|\bbest (?:\w+ ){0,3}for\b|\bideal for\b|\bperfect for\b|\bgreat for\b|\bnot (?:ideal |recommended |suitable |right )?for\b"
    r"|\bchoose\b.{0,40}\bif\b|\bskip (?:it|this) if\b|\bgood fit\b"
    r"|\bwhen to (?:choose|use|pick)\b|\bwhich (?:one )?should you (?:choose|pick|use|buy)\b"
    r"|\brecommendations? by\b|\b(?:buy|get|choose) (?:it|this) if\b", re.I)
# In running text only the less ambiguous phrases count: "great for" in ad copy says little.
WHO_PROSE = re.compile(
    r"\bwho (?:it'?s|it is|this is) (?:best )?for\b|\b(?:is|are|it'?s|they'?re) (?:best|ideal|best suited|well suited) for\b"
    r"|\bnot (?:ideal|recommended|suitable|the best choice|the right choice) for\b"
    r"|\bskip (?:it|this) if\b|\bchoose (?:it|this|the \w+) if\b", re.I)


def _short(text: str, limit: int = 80) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def _join_or(names: list) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1]


def _name(signal: str, kind: str) -> str:
    if signal == "who_its_for" and kind == "product":
        return "statement of who the product suits"
    return SIGNAL_NAMES[signal]


def _lang(soup) -> str:
    html = soup.find("html")
    return (html.get("lang") or "").strip().lower() if html is not None else ""


def kind_from_url(url: str):
    if not url:
        return None
    label = ptc.classify_url(url).get("label")
    if label in URL_LABEL_TO_KIND:
        return URL_LABEL_TO_KIND[label]
    path = urlparse(url).path
    if URL_COMPARISON.search(path):
        return "comparison"
    if URL_BEST_OF.search(path):
        return "best_of"
    return None


def detect_kind(html: str, url: str, h1: str, requested_url: str = "") -> tuple:
    """(kind, source) from the URL, then the H1, then JSON-LD types; (None, None) when none match.

    The requested URL is tried after the final one: a /x-vs-y address that
    redirects to /compare/y is still a comparison page.
    """
    by_url = kind_from_url(url) or kind_from_url(requested_url)
    if by_url:
        return by_url, "url"
    if h1 and H1_COMPARISON.search(h1):
        return "comparison", "h1"
    if h1 and H1_BEST_OF.search(h1):
        return "best_of", "h1"
    if any(jsonld.declares_type(html, t) for t in CATEGORY_SCHEMA):
        return "category", "schema"
    if any(jsonld.declares_type(html, t) for t in PRODUCT_SCHEMA):
        return "product", "schema"
    return None, None


def _labels(root) -> list:
    """Short headings and bold labels of the main content, in document order."""
    seen, out = set(), []
    for el in root.find_all(list(LABEL_TAGS)):
        text = cc._clean_text(el)
        if text and text not in seen and len(cc.words(text)) <= LABEL_MAX_WORDS:
            seen.add(text)
            out.append(text)
    return out


def _comparison_tables(root) -> list:
    found = []
    for table in root.find_all("table"):
        if table.find_parent("table") is not None or cc._is_layout_table(table):
            continue
        rows = [r for r in table.find_all("tr") if r.find_parent("table") is table]
        if not rows:
            continue
        columns = max(len(r.find_all(["th", "td"], recursive=False)) for r in rows)
        body_rows = sum(1 for r in rows if r.find("td") is not None)
        if columns >= TABLE_MIN_COLUMNS and body_rows >= TABLE_MIN_ROWS:
            found.append(f"table, {columns} columns x {body_rows} rows")
    return found


def find_signals(root) -> dict:
    labels = _labels(root)
    text = cc._clean_text(root)

    def matching(pattern) -> list:
        return [_short(t) for t in labels if pattern.search(t)]

    pros, cons = matching(PROS), matching(CONS)
    who = matching(WHO_LABEL)
    if not who:
        who = [_short(text[max(0, m.start() - 30):m.end() + 40]) for m in WHO_PROSE.finditer(text)]
    signals = {
        "named_picks": {"present": False, "evidence": matching(NAMED_PICKS)},
        "how_to_choose": {"present": False, "evidence": matching(HOW_TO_CHOOSE)},
        # One-sided praise is a sales pitch: both sides must be labelled.
        "pros_cons": {"present": False, "evidence": (pros[:2] + cons[:2]) if pros and cons else []},
        "who_its_for": {"present": False, "evidence": who},
        "comparison_table": {"present": False, "evidence": _comparison_tables(root)},
    }
    for sig in signals.values():
        sig["evidence"] = sig["evidence"][:3]
        sig["present"] = bool(sig["evidence"])
    if pros and not cons:
        signals["pros_cons"]["note"] = "Only the positive side is labelled (" + "; ".join(pros[:2]) + ")."
    return signals


FIXES = {
    "category": "Above or beside the product grid, add a short block that names two to four picks, gives the "
                "criteria for choosing between them, and says who each pick suits.",
    "product": "Add a line or short list on who the product suits and who should look at something else, using "
               "what reviews and returns actually say.",
    "comparison": "Add a table of the differences that matter, the weak points of each option including your "
                  "own, and a 'choose X if' line for each.",
    "best_of": "Add the criteria the picks were judged on, and for each pick its pros, its cons and who it suits.",
}


def analyze_html(html: str, page_url: str = "", kind: str = "", requested_url: str = "") -> dict:
    if BeautifulSoup is None:
        return {"url": page_url, "error": "beautifulsoup4 is not installed (pip install -r requirements.txt)"}
    soup = BeautifulSoup(html, "html.parser")
    lang = _lang(soup)
    h1_el = soup.find("h1")
    h1 = cc._clean_text(h1_el) if h1_el is not None else ""
    result = {
        "url": page_url, "h1": h1, "page_kind": None, "kind_source": None, "applicable": False,
        "scored": False, "expected": [], "missing": [], "signals": {}, "issues": [],
        "basis": "Keyword matches in English headings, labels and set phrases of the main content. "
                 "Display-only: it does not change any score, and a finding is a prompt to read the page.",
    }
    if kind:
        result["page_kind"], result["kind_source"] = kind, "flag"
    else:
        result["page_kind"], result["kind_source"] = detect_kind(html, page_url, h1, requested_url)
    if result["page_kind"] is None:
        result["reason"] = ("Not recognised as a category, product, comparison or best-of page from its URL, H1 "
                            "or JSON-LD. Pass --type to check it anyway.")
        return result
    if lang and not lang.startswith("en"):
        result["reason"] = f"The page declares lang=\"{lang}\"; this check only knows English wording."
        return result

    root, source = cc._root(soup)
    main_words = len(cc.words(cc._clean_text(root)))
    result["content_source"], result["words"] = source, main_words
    if main_words < MIN_WORDS:
        result["reason"] = (f"Only {main_words} words of main content in the HTML. If the page builds its content "
                            f"with JavaScript, rerun with --render auto.")
        return result

    kind = result["page_kind"]
    signals = find_signals(root)
    expected = list(EXPECTED[kind])
    missing = [s for s in expected if not signals[s]["present"]]
    result.update(applicable=True, expected=expected, missing=missing, signals=signals)
    if missing:
        found = [SIGNAL_NAMES[s] for s in SIGNALS if signals[s]["present"]]
        note = signals["pros_cons"].get("note")
        result["issues"].append({
            "severity": "low",
            "finding": "No " + _join_or([_name(s, kind) for s in missing])
                       + f" found on this {KIND_NAMES[kind]} page",
            "evidence": f"Read {main_words} words of main content ({source}). Found: "
                        + (", ".join(found) if found else "none of the five kinds of decision content")
                        + "." + (f" {note}" if note and "pros_cons" in missing else ""),
            "fix": FIXES[kind],
            "falsifiability": "If the page already tells a buyer which option to pick in other words, or sends "
                              "them to a guide that does, nothing is missing.",
            "leading_indicator": "Rerun decision_content.py: nothing missing for this page kind.",
        })
    return result


def analyze_url(url: str, kind: str = "", render: str = "never") -> dict:
    from fetch_page import fetch_page  # requests-dependent; only needed for live URLs

    page = fetch_page(url, render=render)
    if page.get("error") or not page.get("content"):
        return {"url": url, "error": page.get("error") or f"empty response (HTTP {page.get('status_code')})"}
    if page.get("status_code") and page["status_code"] >= 400:
        return {"url": url, "error": f"HTTP {page['status_code']}"}
    return analyze_html(page["content"], page_url=page.get("url") or url, kind=kind, requested_url=url)


def _print_text(report: dict) -> None:
    if report.get("error"):
        print(f"Error: {report['error']}")
        return
    if not report["applicable"]:
        print(f"Not applicable: {report['reason']}")
        return
    print(f"Decision content: {report['url'] or '(file)'}")
    print(f"  Page kind: {KIND_NAMES[report['page_kind']]} (from {report['kind_source']})")
    for name in SIGNALS:
        sig = report["signals"][name]
        need = "expected" if name in report["expected"] else "optional"
        state = "found" if sig["present"] else "not found"
        detail = f": {'; '.join(sig['evidence'])}" if sig["evidence"] else ""
        print(f"  {name} ({need}): {state}{detail}")
    for issue in report["issues"]:
        print(f"  [{issue['severity']}] {issue['finding']}")
        print(f"      fix: {issue['fix']}")


def main():
    parser = argparse.ArgumentParser(description="Decision content check for one commercial page (display-only)")
    parser.add_argument("url", nargs="?", help="Page URL to fetch")
    parser.add_argument("--file", help="Read HTML from a local file instead of fetching")
    parser.add_argument("--page-url", default="", help="With --file: the page's URL, used to tell the page kind")
    parser.add_argument("--type", choices=KINDS, default="", dest="kind",
                        help="Page kind; default is to work it out from the URL, H1 and JSON-LD")
    parser.add_argument("--render", choices=["never", "auto", "always"], default="never",
                        help="Render JavaScript with Playwright before reading the page")
    parser.add_argument("--json", action="store_true", help="Emit JSON")
    args = parser.parse_args()

    if args.file:
        with open(args.file, encoding="utf-8", errors="replace") as fh:
            report = analyze_html(fh.read(), page_url=args.page_url, kind=args.kind)
    elif args.url:
        report = analyze_url(args.url, kind=args.kind, render=args.render)
    else:
        parser.error("give a URL or --file")

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        _print_text(report)
    sys.exit(1 if report.get("error") else 0)


if __name__ == "__main__":
    main()
