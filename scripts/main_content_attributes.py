#!/usr/bin/env python3
"""Main content: evidence for Google's four rater attributes.

Google's helpful-content page says quality raters judge a page's main content on
four attributes: effort, originality, talent or skill, and accuracy. This script
reads one page's HTML and reports what evidence of each the markup shows, on a
0-3 scale per attribute.

It is an evidence count, not Google's rating. A script cannot tell whether a
page says something no other site says, or whether a fact is true. So:

  * talent or skill is read from the page itself (Confidence: Likely);
  * effort, originality and accuracy are proxies (Confidence: Hypothesis): a
    plain-prose page by a real expert shows little of the evidence this looks
    for, and the output lists the claims a person still has to fact-check.

A finding is raised only when an attribute shows no evidence at all.

Pages with too little main content to judge (most homepages, app screens,
contact pages) are reported as not applicable, never as weak.

Usage:
    python main_content_attributes.py page.html
    python main_content_attributes.py page.html --url https://example.com/guide --json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ATTRIBUTES = ("effort", "originality", "talent_or_skill", "accuracy")
LABELS = {
    "effort": "Effort",
    "originality": "Originality",
    "talent_or_skill": "Talent or skill",
    "accuracy": "Accuracy",
}
MAX_LEVEL = 3
# Below this many words of running prose there is nothing to rate. It is an
# applicability floor, not a quality signal: Google says word count is not one.
# Prose is counted in paragraphs of PROSE_PARAGRAPH_WORDS or more, so a landing
# page made of headlines and one-line blurbs is not mistaken for an article.
MIN_WORDS = 250
PROSE_PARAGRAPH_WORDS = 12
ARTICLE_TYPES = {"Article", "BlogPosting", "NewsArticle", "TechArticle", "ScholarlyArticle", "Report",
                 "HowTo", "Recipe", "Review", "FAQPage", "QAPage", "MedicalWebPage"}
CHROME_SELECTOR = ("header, nav, footer, aside, [role=banner], [role=navigation], [role=contentinfo], "
                   "[role=complementary], [aria-hidden=true]")

FILLER_PHRASES = (
    "in today's digital landscape", "in today's fast-paced world", "it is important to note",
    "it's important to note", "it's worth noting", "delve into", "unlock the power", "game-changer",
    "look no further", "in conclusion,", "when it comes to", "plays a crucial role",
)
# First-hand work: a person did something and says so.
_FIRST_PERSON = r"\b(?:[Ww]e|I|[Oo]ur (?:team|editors|engineers))\b"
# Case-sensitive on purpose: a lowercase verb is running prose, while "What We Learned"
# is somebody's headline.
FIRST_HAND_RE = re.compile(
    _FIRST_PERSON + r"(?:\s+[a-z']+){0,2}\s+(?:tested|tried|measured|built|ran|surveyed|analy[sz]ed|compared|"
    r"interviewed|reviewed|used|visited|bought|installed|benchmarked|photographed|tracked|audited|migrated|"
    r"found|studied|looked at|spent|learned|discovered|noticed|recorded|ran into)\b"
    r"|\b(?:[Ii]n|[Dd]uring|[Ff]rom)\s+(?:our|my)\s+(?:testing|tests|experience|research|own\s+\w+)\b|\bhands-on\b",
)
OWN_DATA_RE = re.compile(
    r"\bour\s+(?:data|survey|study|analysis|research|findings|results|benchmarks?|dataset|sample|customers'?\s+data)\b"
    r"|\bwe\s+(?:surveyed|analy[sz]ed|studied|sampled|collected)\s+[\d,]+"
    r"|\b(?:a|our)\s+(?:survey|study|analysis)\s+of\s+[\d,]+",
    re.IGNORECASE,
)
QUOTE_RE = re.compile(
    r"[\"“][^\"”]{20,300}[\"”],?\s+(?:said|says|explains?|told us|according to)\s+[A-Z][a-z]+"
    r"|\b[A-Z][a-z]+\s+[A-Z][a-z]+,?\s+(?:[^.]{0,60},\s+)?(?:said|says|told us|explained)\b",
)
CLAIM_RE = re.compile(
    r"\d+(?:\.\d+)?\s?%|\b\d+(?:\.\d+)?x\b|\$\s?\d[\d,.]*|\b\d[\d,]*\s+(?:million|billion|thousand)\b"
    r"|\b(?:study|studies|research|survey|report)\s+(?:shows?|found|finds|suggests?|by)\b|\baccording to\b",
    re.IGNORECASE,
)
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[\"'“(\[A-Z0-9])")
_WORD = re.compile(r"[A-Za-z][A-Za-z'’-]*")
_DECORATIVE = re.compile(r"logo|icon|avatar|sprite|badge|spacer|pixel|placeholder|emoji|gravatar", re.IGNORECASE)
_VIDEO_HOST = re.compile(r"youtube\.com|youtu\.be|youtube-nocookie\.com|vimeo\.com|wistia\.|loom\.com", re.IGNORECASE)
# Fields that belong to a sign-up, search or login box, not to a tool.
_NON_TOOL_INPUTS = {"email", "password", "search", "hidden", "submit", "button", "checkbox", "tel", "file"}
_TOOL_NAME = re.compile(r"calculator|estimator|configurator|converter|simulator", re.IGNORECASE)
_FOOTNOTE_MARK = re.compile(r"\[\s*(?:\d+|[a-z]|citation needed)\s*\]", re.IGNORECASE)
WALL_OF_TEXT_WORDS = 150
LONG_SENTENCE_WORDS = 28
CLAIM_EXAMPLES = 5


def _clip(text: str, limit: int = 180) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _words(text: str) -> int:
    return len(_WORD.findall(text or ""))


def _schema_nodes(soup) -> list:
    from jsonld import nodes

    found = []
    for tag in soup.find_all("script", attrs={"type": re.compile(r"ld\+json", re.IGNORECASE)}):
        try:
            data = json.loads(tag.string or tag.get_text() or "")
        except (ValueError, TypeError):
            continue
        found.extend(n for n in nodes(data) if isinstance(n, dict))
    return found


def _main_root(soup):
    """The element holding the page's main content, with site chrome removed."""
    candidates = soup.select("main, [role=main]") or soup.find_all("article")
    if candidates:
        root = max(candidates, key=lambda el: len(el.get_text(" ", strip=True)))
    else:
        root = soup.body or soup
    for el in root.select(CHROME_SELECTOR):
        el.decompose()
    return root


def _content_images(root) -> list:
    images = []
    for img in root.find_all("img"):
        ident = " ".join(str(img.get(a) or "") for a in ("src", "class", "id", "alt"))
        if isinstance(img.get("class"), list):
            ident += " " + " ".join(img["class"])
        if _DECORATIVE.search(ident):
            continue
        try:
            if int(str(img.get("width") or "999").rstrip("px")) < 80:
                continue
        except ValueError:
            pass
        images.append(img)
    return images


def _is_tool(root) -> bool:
    """A calculator, configurator or similar: a form (or a block named as a tool) with numeric or choice inputs."""
    blocks = root.find_all("form") + [
        el for el in root.find_all(["div", "section"])
        if _TOOL_NAME.search(" ".join([str(el.get("id") or "")] + list(el.get("class") or [])))
    ]
    for block in blocks:
        inputs = [i for i in block.find_all(["input", "select"])
                  if i.name == "select" or (i.get("type") or "text").lower() not in _NON_TOOL_INPUTS]
        numeric = [i for i in inputs if i.name == "select" or (i.get("type") or "").lower() in ("number", "range")]
        if numeric and len(inputs) >= 2:
            return True
    return False


def _claims(root, base_host: str) -> tuple[list, int]:
    """Sentences stating a figure or citing a study, and how many carry or sit beside an external link."""
    claims, sourced = [], 0
    for block in root.find_all(["p", "li", "td", "blockquote", "figcaption"]):
        if block.find(["p", "li"]):
            continue
        text = " ".join(block.get_text(" ", strip=True).split())
        if _words(text) < 6:
            continue
        hits = [s for s in _SENTENCE_SPLIT.split(text) if CLAIM_RE.search(s) and _words(s) >= 5]
        if not hits:
            continue
        # An external link, or a footnote marker (<sup><a href="#cite...">), counts as a source.
        has_source = any(_is_external(a.get("href", ""), base_host) for a in block.find_all("a", href=True)) or any(
            sup.find("a", href=re.compile(r"^#")) for sup in block.find_all("sup"))
        for sentence in hits:
            claims.append({"text": _clip(_FOOTNOTE_MARK.sub("", sentence)), "sourced": has_source})
            sourced += 1 if has_source else 0
    return claims, sourced


def _is_external(href: str, base_host: str) -> bool:
    if not href.startswith(("http://", "https://")):
        return False
    host = (urlparse(href).hostname or "").lower().removeprefix("www.")
    return bool(host) and (not base_host or (host != base_host and not host.endswith("." + base_host)))


def _author(soup, schema: list) -> dict:
    """Who the page says wrote or reviewed it. Presence only: identity cannot be verified from markup."""
    name, url, reviewer = None, None, None
    for node in schema:
        for key, target in (("author", "author"), ("reviewedBy", "reviewer")):
            value = node.get(key)
            for person in value if isinstance(value, list) else [value]:
                if isinstance(person, dict) and person.get("name"):
                    kind = person.get("@type")
                    kinds = kind if isinstance(kind, list) else [kind]
                    if target == "reviewer":
                        reviewer = reviewer or str(person["name"])
                    elif "Organization" not in kinds:
                        name = name or str(person["name"])
                        url = url or person.get("url") or (person.get("sameAs") if isinstance(person.get("sameAs"), str) else None)
                elif isinstance(person, str) and person.strip() and target == "author":
                    name = name or person.strip()
    el = soup.select_one('[rel~="author"], [itemprop="author"], .byline, .author-name, [class*="byline"], '
                         'a[href*="/author/"], a[href*="/authors/"]')
    if el is not None:
        text = re.sub(r"^(?:written\s+)?by[:\s]+", "", _clip(el.get_text(" ", strip=True), 80), flags=re.IGNORECASE)
        name = name or (text or None)
        if el.name == "a" and el.get("href"):
            url = url or el["href"]
        else:
            link = el.find("a", href=True)
            url = url or (link["href"] if link else None)
    meta = soup.find("meta", attrs={"name": "author"})
    if meta is not None and (meta.get("content") or "").strip():
        name = name or meta["content"].strip()
    if re.search(r"\b(?:medically |fact[- ]|technically |expert[- ])?reviewed by\s+[A-Z]", soup.get_text(" ", strip=True)[:20000]):
        reviewer = reviewer or "named on page"
    return {"name": name, "url": url, "reviewer": reviewer}


def _dates(soup, schema: list) -> dict:
    published = modified = None
    for node in schema:
        published = published or node.get("datePublished")
        modified = modified or node.get("dateModified")
    for prop, slot in (("article:published_time", "p"), ("article:modified_time", "m"), ("og:updated_time", "m")):
        meta = soup.find("meta", attrs={"property": prop})
        if meta is not None and meta.get("content"):
            if slot == "p":
                published = published or meta["content"]
            else:
                modified = modified or meta["content"]
    if not published:
        time_el = soup.find("time", attrs={"datetime": True})
        published = time_el["datetime"] if time_el is not None else None
    return {"published": str(published)[:25] if published else None,
            "modified": str(modified)[:25] if modified else None}


def _level(points: int) -> int:
    return max(0, min(MAX_LEVEL, points))


def _rating(level: int) -> str:
    return "strong" if level >= 3 else "partial" if level >= 1 else "weak"


def analyze(html: str | None, url: str | None = None) -> dict:
    """Evidence levels for the four attributes, or {"applicable": False} when the page has no article-style content."""
    if not html:
        return {"measured": False, "error": "No page could be read.", "issues": []}
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    schema = _schema_nodes(soup)
    author = _author(soup, schema)
    dates = _dates(soup, schema)
    h1_count = len(soup.find_all("h1"))
    for tag in soup(["script", "style", "noscript", "template", "svg"]):
        tag.decompose()
    root = _main_root(soup)
    is_tool = _is_tool(root)
    for tag in root(["form", "button", "select", "input", "textarea"]):
        tag.decompose()
    text = " ".join(root.get_text(" ", strip=True).split())
    word_count = _words(text)

    from jsonld import type_names

    schema_types = {t for node in schema for t in type_names(node.get("@type"))}
    article_schema = bool(schema_types & ARTICLE_TYPES)
    prose_words = sum(n for n in (_words(p.get_text(" ", strip=True)) for p in root.find_all(["p", "li"]))
                      if n >= PROSE_PARAGRAPH_WORDS)
    is_homepage = bool(url) and (urlparse(url).path or "/") == "/" and not article_schema
    if is_homepage or (prose_words < MIN_WORDS and not is_tool and not (article_schema and word_count >= MIN_WORDS)):
        why = ("This is the site's homepage" if is_homepage
               else f"The page has {prose_words} words of running prose in its main content, too little to rate")
        return {
            "measured": True, "applicable": False, "url": url, "word_count": word_count, "prose_words": prose_words,
            "reason": (f"{why}. This check is for articles, guides, reviews and tools; run it on one of those "
                       "pages: python scripts/main_content_attributes.py page.html --url URL"),
            "issues": [],
        }

    base_host = (urlparse(url or "").hostname or "").lower().removeprefix("www.")
    lower = text.lower()
    paragraphs = [" ".join(p.get_text(" ", strip=True).split()) for p in root.find_all("p")]
    paragraphs = [p for p in paragraphs if _words(p) >= 8]
    sentences = [s for p in paragraphs for s in _SENTENCE_SPLIT.split(p) if _words(s) >= 3]
    images = _content_images(root)
    described = [i for i in images if _words(str(i.get("alt") or "")) >= 3 or i.find_parent("figure") is not None
                 and i.find_parent("figure").find("figcaption") is not None]
    videos = [f for f in root.find_all(["iframe", "video"]) if f.name == "video" or _VIDEO_HOST.search(f.get("src") or "")]
    data_tables = [t for t in root.find_all("table")
                   if len(t.find_all("tr")) >= 3 and re.search(r"\d", t.get_text(" ", strip=True))]
    steps = [o for o in root.find_all("ol") if len(o.find_all("li", recursive=False)) >= 3]
    code = root.find_all(["pre", "code"])
    first_hand = [_clip(m.group(0), 80) for m in FIRST_HAND_RE.finditer(text)]
    own_data = [_clip(m.group(0), 80) for m in OWN_DATA_RE.finditer(text)]
    quotes = bool(root.find("blockquote")) or bool(QUOTE_RE.search(text))
    filler = [p for p in FILLER_PHRASES if p in lower]
    subheads = root.find_all(["h2", "h3"])
    walls = [p for p in paragraphs if _words(p) > WALL_OF_TEXT_WORDS]
    avg_sentence = round(sum(_words(s) for s in sentences) / len(sentences), 1) if sentences else 0.0
    missing_alt = [i for i in images if not str(i.get("alt") or "").strip()]
    claims, sourced = _claims(root, base_host)
    external_links = [a["href"] for a in root.find_all("a", href=True) if _is_external(a["href"], base_host)]

    results = {}

    # Effort: visible human work in the content or the thing behind it.
    found, missing = [], []
    (found if described or videos else missing).append(
        f"{len(described)} described image(s), {len(videos)} video(s)" if described or videos
        else "no described images or video in the main content")
    work = []
    if data_tables:
        work.append(f"{len(data_tables)} data table(s)")
    if steps:
        work.append(f"{len(steps)} step list(s)")
    if code:
        work.append("code samples")
    (found if work else missing).append(", ".join(work) if work else "no data tables, step lists or code samples")
    if is_tool:
        found.append("an interactive tool on the page")
    (found if first_hand else missing).append(
        f"first-hand work stated ({len(first_hand)}×, e.g. “{first_hand[0]}”)" if first_hand
        else "no statement of work done first-hand (tested, measured, built, surveyed)")
    points = bool(described or videos) + bool(work) + bool(is_tool) + bool(first_hand)
    if len(filler) >= 2:
        points -= 1
        missing.append("generic filler phrasing: " + ", ".join(f"“{p.rstrip(',')}”" for p in filler[:3]))
    results["effort"] = {"level": _level(points), "found": found, "missing": missing, "confidence": "Hypothesis"}

    # Originality: proxies only. Whether other sites already say it cannot be read from one page.
    found, missing = [], []
    (found if first_hand else missing).append(
        "first-hand experience language" if first_hand else "no first-hand experience language")
    (found if own_data else missing).append(
        f"own data or research named (e.g. “{own_data[0]}”)" if own_data else "no own data, survey or analysis named")
    (found if quotes else missing).append(
        "quoted people or sources" if quotes else "no quoted people or sources")
    (found if described or videos or is_tool else missing).append(
        "own media or tool" if described or videos or is_tool else "no media or tool of its own")
    points = bool(first_hand) + bool(own_data) + bool(quotes) + bool(described or videos or is_tool)
    results["originality"] = {"level": _level(points), "found": found, "missing": missing, "confidence": "Hypothesis"}

    # Talent or skill: is it well made. Starts full and loses a point per production defect.
    found, missing = [], []
    points = MAX_LEVEL
    if h1_count == 0:
        points -= 1
        missing.append("no H1 heading")
    if word_count > 400 and not subheads:
        points -= 1
        missing.append(f"{word_count} words with no subheadings")
    elif subheads:
        found.append(f"{len(subheads)} subheading(s)")
    if walls or avg_sentence > LONG_SENTENCE_WORDS:
        points -= 1
        missing.append(f"{len(walls)} paragraph(s) over {WALL_OF_TEXT_WORDS} words" if walls
                       else f"average sentence is {avg_sentence} words")
    else:
        found.append(f"readable paragraphs (average sentence {avg_sentence} words)")
    if images and len(missing_alt) * 2 >= len(images):
        points -= 1
        missing.append(f"{len(missing_alt)} of {len(images)} content images have no alt text")
    if is_tool:
        found.append("a working tool is content in its own right")
    results["talent_or_skill"] = {"level": _level(points), "found": found, "missing": missing, "confidence": "Likely"}

    # Accuracy: can a reader check it. Truth itself needs a person.
    found, missing = [], []
    unsourced = [c for c in claims if not c["sourced"]]
    if not claims:
        sources_ok = True
        found.append("no figures or cited studies that need a source")
    else:
        sources_ok = sourced * 2 >= len(claims)
        (found if sources_ok else missing).append(
            f"{sourced} of {len(claims)} factual claim(s) sit beside an external source link")
    who = author["name"] or author["reviewer"]
    (found if who else missing).append(
        f"named author or reviewer ({_clip(str(author['name'] or author['reviewer']), 60)})" if who
        else "no named author or reviewer")
    dated = dates["published"] or dates["modified"]
    (found if dated else missing).append("published or updated date" if dated else "no published or updated date")
    points = bool(sources_ok) + bool(who) + bool(dated)
    results["accuracy"] = {"level": _level(points), "found": found, "missing": missing, "confidence": "Hypothesis"}

    for key in ATTRIBUTES:
        results[key]["label"] = LABELS[key]
        results[key]["rating"] = _rating(results[key]["level"])
    total = sum(results[k]["level"] for k in ATTRIBUTES)
    weakest = min(ATTRIBUTES, key=lambda k: results[k]["level"])

    return {
        "measured": True,
        "applicable": True,
        "url": url,
        "word_count": word_count,
        "prose_words": prose_words,
        "article_schema": article_schema,
        "attributes": results,
        "evidence_score": total,
        "evidence_max": MAX_LEVEL * len(ATTRIBUTES),
        "weakest": weakest,
        "author": author,
        "dates": dates,
        "claims_total": len(claims),
        "claims_sourced": sourced,
        "claims_to_verify": [c["text"] for c in (unsourced or claims)[:CLAIM_EXAMPLES]],
        "external_links": len(external_links),
        "limits": [
            "This counts evidence in the page's HTML. It is not Google's rating and it is not a ranking signal.",
            "Originality is a proxy: one page cannot show whether other sites already say the same thing.",
            "Accuracy is a proxy: no script can tell whether a claim is true. Fact-check the listed claims.",
            "An author's name is read, not verified. Check that the person and their credentials are real.",
        ],
        "issues": _issues(results, url, [c["text"] for c in unsourced[:2]]),
    }


_FIX = {
    "effort": "Add the work only this site can show: its own photos or screenshots with captions, test results or "
              "data in a table, the steps actually followed, or a tool. State what was done first-hand.",
    "originality": "Add what the top results do not have: first-hand experience, the site's own data or analysis, "
                   "or quotes from named people. Summarising other pages is what this attribute marks down.",
    "talent_or_skill": "Fix the production defects listed: add an H1 and subheadings, break up long paragraphs and "
                       "sentences, and give content images alt text.",
    "accuracy": "Link each figure and cited study to its primary source, name a real author or reviewer with a "
                "bio, and show a published or updated date. Then have a person fact-check the claims.",
}
_INDICATOR = {
    "effort": "Re-run shows described media, data or first-hand statements in the main content.",
    "originality": "Re-run shows first-hand, own-data or quoted-source evidence; a reviewer confirms the page says "
                   "something the top results do not.",
    "talent_or_skill": "Re-run shows no production defects.",
    "accuracy": "Re-run shows sourced claims, a named author and a date; a person has checked the facts.",
}


def _issues(results: dict, url: str | None, unsourced: list) -> list:
    issues = []
    for key in ATTRIBUTES:
        item = results[key]
        # Only a complete absence is raised. One signal out of three is shown in the panel, not as a finding.
        if item["level"] > 0:
            continue
        label = LABELS[key].lower()
        gaps = "; ".join(item["missing"][:3])
        evidence = f"{LABELS[key]} evidence {item['level']} of {MAX_LEVEL}. Not found: {gaps}."
        if key == "accuracy" and unsourced:
            evidence += " Unsourced, for example: " + " | ".join(f"“{c}”" for c in unsourced)
        issue = {
            "code": f"main_content.{key.replace('_', '-')}-evidence",
            "severity": "low",
            "finding": f"Main content shows no evidence of {label} in its HTML",
            "evidence": evidence[:600],
            "impact": ("Google's helpful-content page says raters judge main content on effort, originality, talent "
                       "or skill, and accuracy. Pages weak on these are the ones its guidance describes as unhelpful."),
            "fix": _FIX[key],
            "confidence": item["confidence"],
            "falsifiability": ("Wrong if the evidence exists but is not in the HTML this check read: content loaded "
                               "by script, text inside images or video, or work described without the phrases this "
                               "check looks for. A person reading the page decides."),
            "leading_indicator": _INDICATOR[key],
            "lane": "Human",
            "tags": ["content", "eeat", "main-content"],
        }
        if url:
            issue["url"] = url
        issues.append(issue)
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description="Evidence for Google's four main-content attributes on one page.")
    parser.add_argument("html_file", help="Saved HTML of the page")
    parser.add_argument("--url", help="The page's URL, used to tell external links from internal ones")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()

    try:
        with open(args.html_file, encoding="utf-8", errors="ignore") as fh:
            html = fh.read()
    except OSError as exc:
        print(json.dumps({"error": str(exc), "measured": False}) if args.json else f"Error: {exc}")
        return 1
    result = analyze(html, args.url)
    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    if result.get("error"):
        print(f"Error: {result['error']}")
        return 1
    if not result.get("applicable"):
        print(f"Not applicable: {result.get('reason')}")
        return 0
    print(f"Main content evidence: {result['evidence_score']} of {result['evidence_max']} "
          f"({result['word_count']} words). Weakest: {LABELS[result['weakest']]}.")
    for key in ATTRIBUTES:
        item = result["attributes"][key]
        print(f"\n{item['label']}: {item['level']} of {MAX_LEVEL} ({item['rating']}, Confidence: {item['confidence']})")
        for line in item["found"]:
            print(f"  + {line}")
        for line in item["missing"]:
            print(f"  - {line}")
    if result["claims_to_verify"]:
        print("\nClaims to fact-check:")
        for claim in result["claims_to_verify"]:
            print(f"  * {claim}")
    print("\n" + "\n".join(f"Note: {line}" for line in result["limits"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
