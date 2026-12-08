#!/usr/bin/env python3
"""
Page entity markup: check Wikidata/Wikipedia links and propose about/mentions.

Two jobs, one page at a time:

1. Check every Wikidata and Wikipedia link in the page's JSON-LD (sameAs,
   about, mentions, at any depth). A Wikidata link must name an item (Q-ID)
   that exists; a node's Wikipedia article must map to the same item as its
   Wikidata link; a node's name should match the item it points to.
2. Propose WebPage `about` / `mentions` entities from the page's own title,
   headings and body text, each matched to a Wikidata item that has a
   Wikipedia article, and print a ready-to-review JSON-LD snippet.

about/mentions are disambiguation, not a ranking factor: they tell search
engines and AI systems which concepts a page covers. Google shows no rich
result for them. Every proposed match is automated and must be reviewed by a
person before it is published — a phrase can match the wrong sense.

Display-only: nothing here feeds the Health Score.

Usage:
    python scripts/page_entities.py https://example.com/page --json
    python scripts/page_entities.py https://example.com/page --check-only --json
    python scripts/page_entities.py --file page.html --page-url https://example.com/page --json
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from difflib import SequenceMatcher

import jsonld

try:
    from bs4 import BeautifulSoup
except ImportError:
    print("Error: beautifulsoup4 required. Install with: pip install beautifulsoup4")
    sys.exit(1)


# Wikimedia's API etiquette asks for a descriptive User-Agent with a way to
# reach the tool's maintainers; browser-like strings are throttled first.
USER_AGENT = "UltimateSEO-GEO-PageEntities/1.0 (https://github.com/mykpono/ultimate-seo-geo)"
RETRY_STATUSES = (429, 503)
MAX_RETRIES = 3
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
_LANG_RE = re.compile(r"^[a-z][a-z0-9-]{1,11}$")

MAX_CANDIDATES = 40       # phrases resolved against Wikipedia (batched, 50 titles a call)
MAX_SEARCHES = 5          # Wikidata searches for niche phrases with no Wikipedia article
DEFAULT_MAX_ABOUT = 2
DEFAULT_MAX_MENTIONS = 8

# Wikidata items that match a phrase but are never what a page is "about".
_SKIP_DESCRIPTIONS = re.compile(
    r"disambiguation|wikimedia|family name|given name|surname|male given|female given|"
    r"scientific article|scholarly article|^year$|calendar year|natural number|"
    r"wikinews|wikiquote|^list of|^genus of|^species of",
    re.I,
)
# Creative works share common words as titles ("Changes", "Free", "Code").
# Accepted only when the page's title or H1 names them.
_CREATIVE_WORK = re.compile(
    r"\balbum\b|\bsingle by\b|\bsong\b|\bepisode\b|\bvideo game\b|\btelevision series\b|\bTV series\b|"
    r"\bfilm\b|\bnovel\b|\bband\b|musical group|\bpainting\b|\bsculpture\b",
    re.I,
)

_STOPWORDS = frozenset("""
a about above after again against all also am an and any are as at be because been before
being below between both but by can could did do does doing down during each few for from
further get got had has have having he her here hers him his how i if in into is it its itself
just let me more most my no nor not now of off on once only or other our ours out over own
same she should so some such than that the their them then there these they this those through
to too under until up very was we were what when where which while who whom why will with
would you your yours yourself new best top guide how-to vs use using used make way ways need
one two three first also like get see read learn more click here page home contact
isbn issn pmid pmc doi retrieved archived original pp press vol cite edit
january february march april may june july august september october november december
""".split())

_SEPARATORS = re.compile(r"\s+[|\-–—·:]\s+|[|·]")
_WORD = r"[A-Za-z][A-Za-z0-9'’.&+-]*"
# Runs of Capitalised Words, allowing a few lowercase joiners inside.
_CAP_RUN = re.compile(rf"\b([A-Z][A-Za-z0-9'’.&+-]*(?:\s+(?:of|and|to|de|la|del|von|&)?\s*[A-Z][A-Za-z0-9'’.&+-]*){{0,4}})")
_ACRONYM = re.compile(r"\b([A-Z]{2,6}(?:-[A-Z]{2,6})?)\b")
_TOKEN = re.compile(_WORD)


# ---------------------------------------------------------------------------
# Network
# ---------------------------------------------------------------------------

def _api_get(url: str, params: dict, timeout: int = 10) -> dict:
    """GET a MediaWiki API URL. Raises on any failure; callers record it."""
    query = urllib.parse.urlencode({**params, "format": "json"})
    req = urllib.request.Request(f"{url}?{query}", headers={"User-Agent": USER_AGENT})
    for attempt in range(MAX_RETRIES + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_STATUSES or attempt == MAX_RETRIES:
                raise
            try:
                wait = float(e.headers.get("Retry-After") or 0)
            except ValueError:
                wait = 0.0
            time.sleep(min(max(wait, 1.0 * (attempt + 1)), 10.0))
    raise RuntimeError("unreachable")


def _wikipedia_api(lang: str) -> str:
    # The host is built from a validated language code, never taken from the
    # page, so a crafted sameAs URL cannot send a request anywhere else.
    if not _LANG_RE.match(lang or ""):
        raise ValueError(f"invalid Wikipedia language code: {lang!r}")
    return f"https://{lang}.wikipedia.org/w/api.php"


def get_entities(qids: list, lang: str, errors: list) -> dict:
    """wbgetentities for up to 50 Q-IDs per call. Returns {requested_qid: info}.

    info = {"exists": bool, "qid": resolved Q-ID (differs when redirected),
            "label", "aliases", "description", "wikipedia": URL or None}
    """
    out: dict = {}
    qids = sorted(set(qids))
    site = f"{lang}wiki"
    for start in range(0, len(qids), 50):
        batch = qids[start:start + 50]
        try:
            data = _api_get(WIKIDATA_API, {
                "action": "wbgetentities", "ids": "|".join(batch),
                "props": "labels|aliases|descriptions|sitelinks/urls",
                "languages": f"{lang}|mul", "sitefilter": site, "redirects": "yes",
            })
        except Exception as e:  # noqa: BLE001 - recorded, not swallowed
            errors.append(f"Wikidata lookup failed for {', '.join(batch)}: {e}")
            continue
        if "error" in data:
            errors.append(f"Wikidata lookup error for {', '.join(batch)}: {data['error'].get('info', data['error'])}")
            continue
        # A merged item comes back under its new Q-ID, with the old one in a
        # "redirects" {from, to} pair (on the entity or at the top level).
        redirects = {}
        top = data.get("redirects")
        for r in (top if isinstance(top, list) else [top] if isinstance(top, dict) else []):
            redirects[r.get("to")] = r.get("from")
        for key, ent in (data.get("entities") or {}).items():
            r = ent.get("redirects")
            if isinstance(r, dict) and r.get("from"):
                redirects[ent.get("id", key)] = r["from"]
            requested = redirects.get(ent.get("id", key), key)
            if "missing" in ent:
                out[requested] = {"exists": False, "qid": requested}
                continue
            # Since 2024 many items carry their name as a "mul" (all languages)
            # label only, so the page language alone often returns nothing.
            labels, aliases_by_lang = ent.get("labels", {}), ent.get("aliases", {})
            label = (labels.get(lang) or labels.get("mul") or {}).get("value", "")
            aliases = [a.get("value", "") for a in aliases_by_lang.get(lang, []) + aliases_by_lang.get("mul", [])]
            desc = (ent.get("descriptions", {}).get(lang) or {}).get("value", "")
            wiki = (ent.get("sitelinks", {}).get(site) or {}).get("url")
            out[requested] = {"exists": True, "qid": ent.get("id", key), "label": label,
                              "aliases": aliases, "description": desc, "wikipedia": wiki}
    return out


def wikipedia_items(articles: list, errors: list) -> dict:
    """Resolve (lang, title) pairs on Wikipedia, following redirects.

    Returns {(lang, title): info}; info is None when the article does not
    exist, else {"qid", "title", "disambiguation"}. A title that redirects
    resolves to its target article.
    """
    out: dict = {}
    by_lang: dict = {}
    for lang, title in articles:
        by_lang.setdefault(lang, []).append(title)
    for lang, titles in by_lang.items():
        try:
            api = _wikipedia_api(lang)
        except ValueError as e:
            errors.append(str(e))
            continue
        for start in range(0, len(titles), 50):
            batch = titles[start:start + 50]
            plain: dict = {}
            for t in batch:
                plain.setdefault(urllib.parse.unquote(t).replace("_", " "), []).append(t)
            try:
                data = _api_get(api, {"action": "query", "prop": "pageprops",
                                      "ppprop": "wikibase_item|disambiguation",
                                      "redirects": "1", "titles": "|".join(plain)})
            except Exception as e:  # noqa: BLE001 - recorded, not swallowed
                errors.append(f"Wikipedia lookup failed ({lang}): {e}")
                continue
            if "error" in data:
                errors.append(f"Wikipedia lookup error ({lang}): {data['error'].get('info', data['error'])}")
                continue
            q = data.get("query", {})
            # Follow normalisation then redirects back to the titles we sent.
            origin = {t: [t] for t in plain}
            for step in q.get("normalized", []) + q.get("redirects", []):
                src = origin.get(step.get("from"), [step.get("from")])
                origin.setdefault(step.get("to"), [])
                origin[step.get("to")] = list(dict.fromkeys(origin[step.get("to")] + src))
            for page in (q.get("pages") or {}).values():
                title = page.get("title", "")
                for sent in origin.get(title, [title]):
                    for raw in plain.get(sent, []):
                        if "missing" in page or "invalid" in page:
                            out[(lang, raw)] = None
                        else:
                            props = page.get("pageprops") or {}
                            out[(lang, raw)] = {"qid": props.get("wikibase_item") or "", "title": title,
                                                "disambiguation": "disambiguation" in props}
    return out


def search_wikidata(phrase: str, lang: str) -> list:
    """wbsearchentities results for one phrase. Raises on failure."""
    data = _api_get(WIKIDATA_API, {"action": "wbsearchentities", "search": phrase, "language": lang,
                                   "uselang": lang, "type": "item", "limit": "7"})
    if "error" in data:
        raise RuntimeError(data["error"].get("info", data["error"]))
    return data.get("search", []) or []


# ---------------------------------------------------------------------------
# Part 1: check existing links
# ---------------------------------------------------------------------------

def _norm(text: str) -> str:
    return re.sub(r"[\W_]+", " ", (text or "").lower()).strip()


def _names_agree(name: str, label: str, aliases: list) -> bool:
    n = _norm(name)
    if not n:
        return True
    for cand in [label] + list(aliases or []):
        c = _norm(cand)
        if not c:
            continue
        if n == c or n in c or c in n:
            return True
        if set(n.split()) & set(c.split()) - _STOPWORDS:
            return True
    return False


def check_links(blocks: list, lang: str, errors: list) -> tuple:
    """Check Wikidata/Wikipedia links. Returns (link_checks, issues)."""
    links = []
    for i, data in enumerate(blocks, 1):
        for link in jsonld.entity_links(data):
            link["block"] = i
            link["node_key"] = (i, link["node_id"])
            links.append(link)

    qids = [jsonld.wikidata_qid(l["url"]) for l in links if jsonld.wikidata_qid(l["url"])]
    articles = list({jsonld.wikipedia_article(l["url"]) for l in links if jsonld.wikipedia_article(l["url"])})
    entities = get_entities(qids, lang, errors) if qids else {}
    articles_map = wikipedia_items(articles, errors) if articles else {}

    checks, issues = [], []
    node_qids: dict = {}
    for l in links:
        q = jsonld.wikidata_qid(l["url"])
        if q:
            node_qids.setdefault(l["node_key"], set()).add(q)

    for l in links:
        where = l["node_name"] or l["node_type"] or "a node"
        entry = {"url": l["url"], "property": l["property"], "node": where, "block": l["block"]}
        if jsonld.is_wikidata_url(l["url"]):
            q = jsonld.wikidata_qid(l["url"])
            entry["qid"] = q
            if not q:
                entry["status"] = "not_item"
                issues.append(_issue("entity.wikidata_not_item", "medium", l["url"],
                                     f"Wikidata link in {where} ({l['property']}) names no item: {l['url']}",
                                     "Link the item by Q-ID: https://www.wikidata.org/wiki/Q<number>. "
                                     "Search wikidata.org for the entity and copy its Q-ID."))
            elif q not in entities:
                entry["status"] = "not_measured"
            elif not entities[q]["exists"]:
                entry["status"] = "missing"
                issues.append(_issue("entity.wikidata_missing", "medium", q,
                                     f"Wikidata item {q} in {where} ({l['property']}) does not exist or was deleted",
                                     "Find the entity's current item on wikidata.org and replace the link."))
            else:
                info = entities[q]
                entry.update({"label": info["label"], "description": info["description"]})
                if info["qid"] != q:
                    entry["status"] = "redirect"
                    entry["resolves_to"] = info["qid"]
                    issues.append(_issue("entity.wikidata_redirect", "low", q,
                                         f"Wikidata item {q} in {where} was merged into {info['qid']}",
                                         f"Update the link to https://www.wikidata.org/wiki/{info['qid']}."))
                elif l["node_name"] and not _names_agree(l["node_name"], info["label"], info["aliases"]):
                    entry["status"] = "name_mismatch"
                    issues.append(_issue("entity.name_mismatch", "low", q,
                                         f"{where!r} links Wikidata {q}, which is {info['label']!r}"
                                         + (f" ({info['description']})" if info["description"] else ""),
                                         "Check the link points at this entity, not a namesake; fix the Q-ID "
                                         "or the name."))
                else:
                    entry["status"] = "ok"
        else:
            art = jsonld.wikipedia_article(l["url"])
            if art not in articles_map:
                entry["status"] = "not_measured"
            elif articles_map[art] is None:
                entry["status"] = "missing"
                issues.append(_issue("entity.wikipedia_missing", "medium", l["url"],
                                     f"Wikipedia article in {where} ({l['property']}) does not exist: {l['url']}",
                                     "Link the article's current URL, or drop the link if there is no article."))
            elif articles_map[art]["disambiguation"]:
                entry["status"] = "disambiguation"
                issues.append(_issue("entity.wikipedia_disambiguation", "medium", l["url"],
                                     f"Wikipedia link in {where} ({l['property']}) is a disambiguation page, "
                                     f"which names no single entity: {l['url']}",
                                     "Link the article for the specific entity meant."))
            else:
                item = articles_map[art]["qid"]
                entry["qid"] = item or None
                others = node_qids.get(l["node_key"], set())
                resolved = {entities.get(o, {}).get("qid", o) for o in others}
                if item and others and item not in others and item not in resolved:
                    entry["status"] = "mismatch"
                    issues.append(_issue("entity.sameas_mismatch", "medium", l["url"],
                                         f"In {where}, the Wikipedia article is item {item} but the Wikidata link "
                                         f"is {', '.join(sorted(others))}: the two links name different entities",
                                         "Keep the pair that names this entity and fix the other link."))
                else:
                    entry["status"] = "ok"
        checks.append(entry)
    return checks, issues


def _issue(code: str, severity: str, key: str, finding: str, fix: str) -> dict:
    return {"code": code, "key": key, "severity": severity, "finding": finding, "fix": fix, "scored": False}


# ---------------------------------------------------------------------------
# Part 2: propose about / mentions
# ---------------------------------------------------------------------------

_NOISE_CLASS = re.compile(r"reflist|references|citation|footnote|navbox|breadcrumb|cookie|share|related", re.I)
_GENERIC_HOST_LABELS = frozenset("www com org net co io blog app en de fr es uk us shop store".split())


def _clean_soup(html: str):
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    h1s = [h.get_text(" ", strip=True) for h in soup.find_all("h1")]
    for tag in soup(["script", "style", "noscript", "template", "svg", "nav", "header", "footer",
                     "aside", "form", "sup", "cite"]):
        tag.decompose()
    for tag in soup.find_all(class_=_NOISE_CLASS):
        if not getattr(tag, "decomposed", False):
            tag.decompose()
    return soup, title, h1s


def _site_names(soup, blocks: list, page_url: str = "", title: str = "") -> set:
    names = set()
    og = soup.find("meta", attrs={"property": "og:site_name"})
    if og and og.get("content"):
        names.add(_norm(og["content"]))
    for data in blocks:
        for node in jsonld.nodes(data):
            if any(jsonld.is_type(node, t) for t in ("Organization", "WebSite", "Corporation")) or jsonld.is_local_business(node):
                if isinstance(node.get("name"), str):
                    names.add(_norm(node["name"]))
    host = urllib.parse.urlparse(page_url).hostname or ""
    names.update(label for label in host.split(".")[:-1] if len(label) > 2 and label not in _GENERIC_HOST_LABELS)
    # "Classic lasagne recipe | BBC Good Food": a last title segment that
    # spells the host name is the brand.
    segments = [seg for seg in _SEPARATORS.split(title or "") if seg.strip()]
    squashed_host = host.replace(".", "").replace("-", "")
    if len(segments) > 1:
        last = _norm(segments[-1])
        if last and last.replace(" ", "") in squashed_host or (names & {last}):
            names.add(last)
    names.discard("")
    return names


def _phrases(text: str) -> list:
    """Candidate entity phrases in one piece of text."""
    out = []
    for seg in _SEPARATORS.split(text or ""):
        seg = seg.strip(" .,;!?\"'()[]")
        if not seg:
            continue
        for m in _CAP_RUN.finditer(seg):
            out.append(m.group(1).strip())
        out.extend(m.group(1) for m in _ACRONYM.finditer(seg))
        toks = [t.lower() for t in _TOKEN.findall(seg)]
        for n in (3, 2):
            for k in range(len(toks) - n + 1):
                gram = toks[k:k + n]
                if any(t in _STOPWORDS for t in gram):
                    continue
                out.append(" ".join(gram))
        out.extend(t for t in toks if len(t) > 3 and t not in _STOPWORDS)
    return [p for p in out if 2 < len(p) <= 60 and _norm(p) and _norm(p) not in _STOPWORDS
            and not _norm(p).replace(" ", "").isdigit()]


def collect_candidates(html: str, blocks: list, page_url: str = "") -> tuple:
    """Rank candidate phrases by where they appear.

    Returns (ranked, site_names, vocabulary): vocabulary is the set of words in
    the page's main text, used to check a match is on-topic.
    """
    soup, title, h1s = _clean_soup(html)
    site = _site_names(soup, blocks, page_url, title)
    score: Counter = Counter()
    where: dict = {}
    display: dict = {}

    def add(text, weight, label, cap=None):
        seen = Counter()
        for p in _phrases(text):
            key = _norm(p)
            # The site's own name, or any part of it ("good food" in "bbc good food").
            if not key or any(f" {key} " in f" {name} " for name in site):
                continue
            # "It's", "metric's": a lone word with an apostrophe is grammar, not a topic.
            if re.fullmatch(r"[A-Za-z]+['’][A-Za-z]*", p.strip()):
                continue
            seen[key] += 1
            if cap and seen[key] > cap:
                continue
            score[key] += weight
            where.setdefault(key, set()).add(label)
            # Prefer the capitalised form for display.
            if key not in display or (p[:1].isupper() and not display[key][:1].isupper()):
                display[key] = p

    add(title, 4, "title", cap=1)
    for h in h1s:
        add(h, 4, "h1", cap=1)
    for h in soup.find_all(["h2", "h3"]):
        add(h.get_text(" ", strip=True), 2, "heading", cap=1)
    main = soup.find("main") or soup.find("article") or soup.body or soup
    body = main.get_text(" ", strip=True)
    add(body, 1, "body", cap=6)
    vocabulary = set(_norm(body).split()) | set(_norm(title).split()) - _STOPWORDS

    ranked = []
    for key, s in score.most_common():
        places = where[key]
        named = " " in key and display[key][:1].isupper()
        # A phrase only in body text must recur to count; one stray mention is noise.
        if places == {"body"} and s < (2 if named else 3):
            continue
        # Lowercase single words only count when they are in the title.
        if " " not in key and not display[key][:1].isupper() and "title" not in places:
            continue
        ranked.append({"phrase": display[key], "key": key, "score": s, "where": sorted(places)})
    # Longer phrases first among equals, so "core web vitals" beats "web".
    ranked.sort(key=lambda c: (-c["score"], -len(c["key"].split())))
    return ranked, site, vocabulary


def _title_variants(phrase: str) -> list:
    """Wikipedia titles to try: as written, and sentence case ("Core web vitals")."""
    first = phrase[:1].upper() + phrase[1:]
    sentence = phrase[:1].upper() + phrase[1:].lower()
    return list(dict.fromkeys([first, sentence]))


def _on_topic(description: str, vocabulary: set, minimum: int = 2) -> bool:
    words = {w for w in _norm(description).split() if len(w) > 2} - _STOPWORDS
    return len(words & vocabulary) >= minimum


def _pick_match(phrase: str, results: list) -> "dict | None":
    want = _norm(phrase)
    for r in results:
        match = r.get("match") or {}
        if match.get("type") != "label" and _norm(r.get("label", "")) != want:
            continue
        if _norm(match.get("text", "")) != want and _norm(r.get("label", "")) != want:
            continue
        if _SKIP_DESCRIPTIONS.search(r.get("description", "") or ""):
            continue
        return {"qid": r.get("id"), "label": r.get("label", ""), "description": r.get("description", ""),
                "match_type": "label"}
    return None


def propose_entities(html: str, blocks: list, lang: str, existing_qids: set,
                     max_about: int, max_mentions: int, errors: list, page_url: str = "") -> dict:
    """Match candidate phrases to Wikidata items through Wikipedia titles.

    Wikipedia's own title resolution does the disambiguation: a title names
    its primary topic, redirects fold variants ("Yeasts" -> "Yeast") and
    disambiguation pages are flagged, so "Free" or "Changes" never resolve to
    a band or an album. Phrases with no article fall back to an exact-label
    Wikidata search, for niche multi-word topics only.
    """
    ranked, _site, vocabulary = collect_candidates(html, blocks, page_url)
    picked = ranked[:MAX_CANDIDATES]

    titles = []
    for c in picked:
        titles.extend((lang, t) for t in _title_variants(c["phrase"]))
    resolved = wikipedia_items(list(dict.fromkeys(titles)), errors) if titles else {}

    matched: dict = {}
    unresolved = []
    for c in picked:
        hit = None
        for t in _title_variants(c["phrase"]):
            info = resolved.get((lang, t))
            if info and info["qid"] and not info["disambiguation"]:
                hit = info
                break
        if not hit:
            unresolved.append(c)
            continue
        # A one-word phrase that redirects to an article of another name has
        # usually been read in a different sense ("Recommendations" ->
        # "Recommender system"); only plural/singular variants pass.
        if " " not in c["key"]:
            a, b = c["key"], _norm(re.sub(r"\s*\(.*\)$", "", hit["title"]))
            initials = "".join(w[0] for w in b.split())
            acronym = c["phrase"].isupper() and a == initials
            spelling = SequenceMatcher(None, a, b).ratio() >= 0.8  # lasagne -> Lasagna
            if not (a == b or spelling or acronym):
                continue
        cur = matched.get(hit["qid"])
        if cur is None or c["score"] > cur["score"]:
            matched[hit["qid"]] = {"phrase": c["phrase"], "score": c["score"], "where": c["where"],
                                   "match_type": "wikipedia_title"}

    # A word inside a longer phrase that resolved, and scores no better, is a
    # fragment of that phrase ("paint" in "largest contentful paint"): alone it
    # usually names another sense.
    key_scores = {_norm(m["phrase"]): m["score"] for m in matched.values()}
    fragments = [qid for qid, m in matched.items()
                 if any(k != _norm(m["phrase"]) and f" {_norm(m['phrase'])} " in f" {k} "
                        and score >= 0.8 * m["score"] for k, score in key_scores.items())]
    for qid in fragments:
        del matched[qid]

    searches = 0
    for c in unresolved:
        if searches >= MAX_SEARCHES:
            break
        if " " not in c["key"] or not set(c["where"]) & {"title", "h1", "heading"}:
            continue
        searches += 1
        try:
            m = _pick_match(c["phrase"], search_wikidata(c["phrase"], lang))
        except Exception as e:  # noqa: BLE001 - recorded, not swallowed
            errors.append(f"Wikidata search failed for {c['phrase']!r}: {e}")
            continue
        if m and m["qid"] not in matched:
            matched[m["qid"]] = {"phrase": c["phrase"], "score": c["score"], "where": c["where"],
                                 "match_type": "wikidata_label"}

    details = get_entities(list(matched), lang, errors) if matched else {}
    entities = []
    for qid, m in matched.items():
        info = details.get(qid)
        if not info or not info.get("exists"):
            continue
        description = info.get("description") or ""
        if _SKIP_DESCRIPTIONS.search(description):
            continue
        if _CREATIVE_WORK.search(description) and "title" not in m["where"]:
            continue
        # A one-word match (or acronym) elsewhere must share at least three
        # words with the page ("bread": "baked food made of flour,
        # water"); otherwise it is probably another sense ("FID": a marine
        # tool, "Umami": the taste, on an analytics page).
        # Multi-word phrases and title words need at least one shared word
        # ("Trip report", a psychedelic-drug account, on a web-performance page).
        single = " " not in _norm(m["phrase"])
        needed = 0 if ("title" in m["where"] and not single) else (1 if "title" in m["where"] or not single else 3)
        if needed and not _on_topic(description, vocabulary, minimum=needed):
            continue
        entities.append({
            "name": info.get("label") or m["phrase"], "qid": info["qid"],
            "wikidata": f"https://www.wikidata.org/wiki/{info['qid']}",
            "wikipedia": info.get("wikipedia"), "description": description,
            "matched_phrase": m["phrase"], "match_type": m["match_type"],
            "score": m["score"], "where": m["where"],
            "already_marked_up": info["qid"] in existing_qids,
        })
    entities.sort(key=lambda e: -e["score"])

    # about: what the title names; an H1-only phrase qualifies only when it is
    # multi-word (H1s on some sites carry widget text such as "Save to
    # collections" or "your preferences").
    titled = [e for e in entities if "title" in e["where"]
              or ("h1" in e["where"] and " " in _norm(e["matched_phrase"]))]
    # The most specific title entity wins: "Yosemite National Park", not
    # "park"; a word inside another title phrase is that phrase's fragment.
    keys = [_norm(e["matched_phrase"]) for e in titled]
    titled = [e for e, k in zip(titled, keys) if not any(k != o and f" {k} " in f" {o} " for o in keys)]
    titled.sort(key=lambda e: (" " not in _norm(e["matched_phrase"]), -e["score"]))
    about = titled[:max_about]
    about_ids = {e["qid"] for e in about}
    about_keys = [_norm(e["matched_phrase"]) for e in about]
    mentions = [e for e in entities if e["qid"] not in about_ids
                and not any(f" {_norm(e['matched_phrase'])} " in f" {k} " for k in about_keys)][:max_mentions]
    return {"about": about, "mentions": mentions, "candidates_checked": len(picked),
            "wikidata_searches": searches}


def _thing(e: dict) -> dict:
    same_as = [u for u in (e["wikidata"], e["wikipedia"]) if u]
    return {"@type": "Thing", "name": e["name"], "sameAs": same_as if len(same_as) > 1 else same_as[0]}


def build_snippet(page_url: str, proposed: dict) -> "dict | None":
    about = [_thing(e) for e in proposed["about"] if not e["already_marked_up"]]
    mentions = [_thing(e) for e in proposed["mentions"] if not e["already_marked_up"]]
    if not about and not mentions:
        return None
    node = {"@context": "https://schema.org", "@type": "WebPage"}
    if page_url:
        node["@id"] = page_url.split("#")[0] + "#webpage"
        node["url"] = page_url
    if about:
        node["about"] = about
    if mentions:
        node["mentions"] = mentions
    return node


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

def _parse_blocks(html: str, errors: list) -> list:
    blocks = []
    for i, raw in enumerate(jsonld.script_blocks(html), 1):
        try:
            blocks.append(json.loads(raw.strip()))
        except json.JSONDecodeError as e:
            errors.append(f"JSON-LD block {i} is not valid JSON ({e}); its links were not checked")
    return blocks


def _existing_about_mentions(blocks: list) -> dict:
    found = {"about": [], "mentions": []}
    for data in blocks:
        for node in jsonld.nodes(data):
            for prop in ("about", "mentions"):
                for item in jsonld._as_list(node.get(prop)):
                    if isinstance(item, dict):
                        found[prop].append(item.get("name") or item.get("@id") or "(unnamed)")
                    elif isinstance(item, str):
                        found[prop].append(item)
    return found


def analyze_html(html: str, page_url: str = "", lang: str = "en", check_only: bool = False,
                 max_about: int = DEFAULT_MAX_ABOUT, max_mentions: int = DEFAULT_MAX_MENTIONS) -> dict:
    if not _LANG_RE.match(lang or ""):
        return {"url": page_url, "error": f"invalid --lang {lang!r}"}
    errors: list = []
    blocks = _parse_blocks(html, errors)
    checks, issues = check_links(blocks, lang, errors)
    existing = _existing_about_mentions(blocks)

    report = {
        "url": page_url, "lang": lang, "jsonld_blocks": len(blocks),
        "existing": existing, "link_checks": checks, "issues": issues,
        "lookup_errors": errors, "scored": False,
        "note": ("Display-only. about/mentions help search engines and AI systems disambiguate the "
                 "page's topics; they produce no Google rich result and are not a ranking factor. "
                 "Review every proposed match before publishing."),
    }
    if not check_only:
        existing_qids = {c.get("qid") for c in checks if c.get("qid")}
        proposed = propose_entities(html, blocks, lang, existing_qids, max_about, max_mentions, errors, page_url)
        report["proposed"] = proposed
        report["jsonld_snippet"] = build_snippet(page_url, proposed)
        if not existing["about"] and not existing["mentions"] and report["jsonld_snippet"]:
            issues.append(_issue(
                "entity.about_mentions_absent", "info", page_url or "page",
                "The page's JSON-LD names no about/mentions entities; "
                f"{len(proposed['about']) + len(proposed['mentions'])} candidate(s) proposed",
                "Review the proposed entities, keep the ones the page is really about, and add them "
                "to the page's WebPage node (or the Article node) as about/mentions."))
    checked = [c for c in checks if c.get("status") != "not_measured"]
    report["summary"] = {
        "links_found": len(checks), "links_checked": len(checked),
        "links_with_problems": sum(c.get("status") not in ("ok", "not_measured") for c in checks),
        "proposed_about": len(report.get("proposed", {}).get("about", [])),
        "proposed_mentions": len(report.get("proposed", {}).get("mentions", [])),
    }
    return report


def analyze_url(url: str, **kwargs) -> dict:
    from fetch_page import fetch_page  # requests-dependent; only needed for live URLs

    page = fetch_page(url, render=kwargs.pop("render", "never"))
    if page.get("error") or not page.get("content"):
        return {"url": url, "error": page.get("error") or f"empty response (HTTP {page.get('status_code')})"}
    if page.get("status_code") and page["status_code"] >= 400:
        return {"url": url, "error": f"HTTP {page['status_code']}"}
    return analyze_html(page["content"], page_url=page.get("url") or url, **kwargs)


def _print_text(report: dict) -> None:
    if report.get("error"):
        print(f"Error: {report['error']}")
        return
    print(f"Page entities: {report['url'] or '(file)'}")
    s = report["summary"]
    print(f"  Wikidata/Wikipedia links: {s['links_found']} found, {s['links_checked']} checked, "
          f"{s['links_with_problems']} with problems")
    for issue in report["issues"]:
        print(f"  [{issue['severity']}] {issue['finding']}")
        print(f"      fix: {issue['fix']}")
    if "proposed" in report:
        for prop in ("about", "mentions"):
            for e in report["proposed"][prop]:
                mark = " (already marked up)" if e["already_marked_up"] else ""
                print(f"  {prop}: {e['name']} {e['qid']} - {e['description']}{mark}")
        if report.get("jsonld_snippet"):
            print("\nProposed JSON-LD (review every entity before publishing):")
            print(json.dumps(report["jsonld_snippet"], indent=2, ensure_ascii=False))
    for err in report["lookup_errors"]:
        print(f"  [not measured] {err}")


def main():
    parser = argparse.ArgumentParser(description="Check Wikidata links and propose about/mentions entities")
    parser.add_argument("url", nargs="?", help="Page URL to fetch")
    parser.add_argument("--file", help="Read HTML from a local file instead of fetching")
    parser.add_argument("--page-url", default="", help="With --file: the page's URL, for the snippet's @id")
    parser.add_argument("--lang", default="en", help="Wikidata/Wikipedia language code (default: en)")
    parser.add_argument("--check-only", action="store_true", help="Only check existing links; propose nothing")
    parser.add_argument("--max-about", type=int, default=DEFAULT_MAX_ABOUT)
    parser.add_argument("--max-mentions", type=int, default=DEFAULT_MAX_MENTIONS)
    parser.add_argument("--render", choices=["never", "auto", "always"], default="never",
                        help="Render JavaScript with Playwright before reading the page")
    parser.add_argument("--json", action="store_true", help="Emit JSON")
    args = parser.parse_args()

    kwargs = {"lang": args.lang, "check_only": args.check_only,
              "max_about": args.max_about, "max_mentions": args.max_mentions}
    if args.file:
        with open(args.file, encoding="utf-8", errors="replace") as fh:
            report = analyze_html(fh.read(), page_url=args.page_url, **kwargs)
    elif args.url:
        report = analyze_url(args.url, render=args.render, **kwargs)
    else:
        parser.error("give a URL or --file")

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        _print_text(report)
    sys.exit(1 if report.get("error") else 0)


if __name__ == "__main__":
    main()
