#!/usr/bin/env python3
"""
Site graph: crawl a site once and persist a reusable structural model.

Discovers the sitemap (robots.txt, then the usual paths, expanding sitemap
indexes and recording <lastmod>), BFS-crawls internal links from the homepage,
and records for every fetched page its title, H1, canonical, robots meta,
JSON-LD types, word count, a hash of the main content, and every outbound
link together with the page REGION the link sits in (header, nav, footer,
breadcrumb, aside, main, other).

Region attribution is the new capability: every other checker in this repo
strips <nav>, <header> and <footer> as noise, so global navigation has been
invisible to the audit. Checkers that need the structure read the saved graph
(``--out site_graph.json``) instead of crawling again.

Completeness is recorded, never assumed. ``crawl.complete`` is true only when
no fetch failed, no cap truncated the crawl, and every internal page any
crawled page links to was itself fetched — the rule tests/test_orphan_detection.py
established: a claim that something is ABSENT site-wide needs a provably
complete crawl. ``sitemap.complete`` is true only when a sitemap was found and
every child sitemap was read without a cap cutting it short.

Usage:
    python site_graph.py https://example.com
    python site_graph.py https://example.com --max-pages 100 --depth 3 --out site_graph.json
    python site_graph.py https://example.com --json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

try:
    import requests
except ImportError:
    print("Error: requests required. Install with: pip install requests")
    sys.exit(1)

try:
    from bs4 import BeautifulSoup
except ImportError:
    print("Error: beautifulsoup4 required. Install with: pip install beautifulsoup4")
    sys.exit(1)

import jsonld
from url_safety import MAX_REDIRECTS, get_validated, is_crawlable_href

GRAPH_SCHEMA_VERSION = 2
USER_AGENT = "Mozilla/5.0 (compatible; UltimateSEO-SiteGraph/1.15; +https://github.com/mykpono/ultimate-seo-geo)"
HEADERS = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"}

SITEMAP_GUESSES = ("/sitemap.xml", "/sitemap_index.xml", "/sitemap-index.xml", "/wp-sitemap.xml")
MAX_SITEMAPS = 50
MAX_SITEMAP_URLS = 50_000

# Link targets that are files, not pages. They are never crawled and a crawl
# is not incomplete for having skipped them (same list as link_profile.py).
NON_PAGE_EXTENSIONS = (
    ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".avif", ".ico",
    ".zip", ".gz", ".mp3", ".mp4", ".webm", ".css", ".js", ".json", ".xml",
    ".txt", ".csv", ".xlsx", ".docx", ".pptx",
)

REGIONS = ("breadcrumb", "nav", "header", "footer", "aside", "main", "other")

# Path shapes that carry a date: /2026/09/, /2026-09-17-slug, /20260917/
_DATE_SEGMENT = re.compile(r"^(19|20)\d{2}(?:[-/]?(0[1-9]|1[0-2])(?:[-/]?(0[1-9]|[12]\d|3[01]))?)?(?:-|$)")
_NUMERIC_ID = re.compile(r"^\d{3,}$|-\d{3,}$|^[a-f0-9]{16,}$|^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
_PAGINATION = re.compile(r"(?:^|/)page/\d+/?$|(?:^|/)p/\d+/?$", re.I)
_PAGINATION_QUERY = {"page", "p", "pg", "paged", "offset", "start"}


# ---------------------------------------------------------------------------
# URL helpers
# ---------------------------------------------------------------------------

def page_key(url: str) -> str:
    """Identity of a page: scheme, lowercase host, path without trailing slash.

    A sitemap <loc> of /guide/ and an href of /guide are the same page, and so
    are EX.com and ex.com (same rule as link_profile.page_key). The fragment
    and the query string are not part of the identity.
    """
    parsed = urlparse(url)
    path = parsed.path.rstrip("/") or "/"
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}{path}"


def is_page_url(url: str) -> bool:
    return not urlparse(url).path.lower().endswith(NON_PAGE_EXTENSIONS)


def same_site(host: str, site_host: str) -> bool:
    """True for the site's own host, with and without a leading www."""
    a = host.lower().split(":")[0]
    b = site_host.lower().split(":")[0]
    return a == b or a == f"www.{b}" or b == f"www.{a}"


def url_parts(url: str) -> dict:
    """Decompose a URL into the columns a structure audit reads.

    Modelled on advertools' url_to_df: ``dirs`` is the list of path segments,
    ``dir_1``..``dir_3`` are the first three (or None), ``last_dir`` is the
    final segment, ``depth`` is the segment count. Flags cover the shapes that
    matter for taxonomy and hygiene checks: dates in the path, numeric ids,
    pagination, an extension, a trailing slash, mixed case, query keys.
    """
    parsed = urlparse(url)
    raw_path = parsed.path or "/"
    segments = [s for s in raw_path.split("/") if s]
    last = segments[-1] if segments else ""
    extension = ""
    if "." in last:
        candidate = last.rsplit(".", 1)[1].lower()
        if 1 <= len(candidate) <= 5 and candidate.isalnum():
            extension = candidate
    query_keys = []
    if parsed.query:
        for pair in parsed.query.split("&"):
            key = pair.split("=", 1)[0]
            if key and key not in query_keys:
                query_keys.append(key)
    has_date = any(_DATE_SEGMENT.match(s) for s in segments)
    if not has_date and len(segments) >= 2:
        # /2026/09/slug: year and month as separate segments
        has_date = any(
            re.fullmatch(r"(19|20)\d{2}", a) and re.fullmatch(r"0[1-9]|1[0-2]", b)
            for a, b in zip(segments, segments[1:])
        )
    has_numeric_id = any(_NUMERIC_ID.search(s) for s in segments)
    is_paginated = bool(_PAGINATION.search(raw_path)) or any(k.lower() in _PAGINATION_QUERY for k in query_keys)
    return {
        "scheme": parsed.scheme.lower(),
        "host": parsed.netloc.lower(),
        "path": raw_path,
        "dirs": segments,
        "dir_1": segments[0] if len(segments) > 0 else None,
        "dir_2": segments[1] if len(segments) > 1 else None,
        "dir_3": segments[2] if len(segments) > 2 else None,
        "last_dir": last or None,
        "depth": len(segments),
        "extension": extension or None,
        "query_keys": query_keys,
        "has_query": bool(parsed.query),
        "has_date": has_date,
        "has_numeric_id": has_numeric_id,
        "is_paginated": is_paginated,
        "trailing_slash": len(raw_path) > 1 and raw_path.endswith("/"),
        "mixed_case": raw_path != raw_path.lower(),
    }


# ---------------------------------------------------------------------------
# Fetching
# ---------------------------------------------------------------------------

def fetch_url(url: str, timeout: int = 10, plain_text: bool = False) -> dict:
    """Fetch one URL. Returns {status, final_url, html, headers, error}.

    Every hop goes through validate_url, the first and each redirect target, so a
    sitemap <loc> of file:///etc/passwd, a link into a private network, or a
    public page that 302s to 169.254.169.254 is refused rather than read.
    requests is never left to follow redirects itself: it would check nothing.
    Never raises: the caller records the error and the crawl is marked incomplete.

    The body is kept for HTML and XML. plain_text=True also keeps text/plain,
    which is how robots.txt is served.
    """
    result = {"status": None, "final_url": url, "html": "", "headers": {}, "error": None}
    try:
        resp, error = get_validated(
            lambda u: requests.get(u, headers=HEADERS, timeout=timeout, allow_redirects=False), url)
        if error:
            result["error"] = error
            return result
        result["status"] = resp.status_code
        result["final_url"] = resp.url
        result["headers"] = {k.lower(): v for k, v in resp.headers.items()}
        ctype = result["headers"].get("content-type", "")
        wanted = "html" in ctype or "xml" in ctype or not ctype or (plain_text and "text/plain" in ctype)
        if resp.status_code == 200 and wanted:
            # requests falls back to ISO-8859-1 when the header names no charset,
            # which turns every non-ASCII nav anchor into mojibake ("agent setup â").
            # Modern HTML is UTF-8; trust the declared charset when there is one.
            if "charset" not in ctype.lower():
                resp.encoding = "utf-8"
            result["html"] = resp.text
        elif resp.status_code != 200:
            result["error"] = f"HTTP {resp.status_code}"
        else:
            result["error"] = f"non-HTML content-type: {ctype[:60]}"
    except requests.exceptions.Timeout:
        result["error"] = "timeout"
    except requests.exceptions.RequestException as exc:
        result["error"] = f"{type(exc).__name__}: {str(exc)[:120]}"
    return result


# ---------------------------------------------------------------------------
# Sitemap discovery
# ---------------------------------------------------------------------------

_LOC_RE = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>", re.I)
_URL_BLOCK_RE = re.compile(r"<url>(.*?)</url>", re.I | re.S)
_SITEMAP_BLOCK_RE = re.compile(r"<sitemap>(.*?)</sitemap>", re.I | re.S)
_LASTMOD_RE = re.compile(r"<lastmod>\s*([^<\s]+)\s*</lastmod>", re.I)


def parse_sitemap(xml: str) -> tuple[list[dict], list[str], bool]:
    """Return (entries, child_sitemaps, is_index).

    Each entry is {"url", "lastmod"}. A sitemap index yields child sitemap
    URLs and no entries. Malformed XML is parsed leniently with regexes: the
    audit needs the URLs, not a validation verdict.
    """
    is_index = "<sitemapindex" in xml[:2000].lower()
    if is_index:
        children = []
        for block in _SITEMAP_BLOCK_RE.findall(xml):
            m = _LOC_RE.search(block)
            if m:
                children.append(m.group(1))
        if not children:
            children = _LOC_RE.findall(xml)
        return [], children, True
    entries = []
    blocks = _URL_BLOCK_RE.findall(xml)
    if blocks:
        for block in blocks:
            m = _LOC_RE.search(block)
            if not m:
                continue
            lm = _LASTMOD_RE.search(block)
            entries.append({"url": m.group(1).strip(), "lastmod": lm.group(1).strip() if lm else None})
    else:
        entries = [{"url": u, "lastmod": None} for u in _LOC_RE.findall(xml)]
    return entries, [], False


def discover_sitemap(site_url: str, timeout: int = 12, max_sitemaps: int = MAX_SITEMAPS, max_urls: int = MAX_SITEMAP_URLS) -> dict:
    """Find and read the site's sitemaps. Records completeness and lastmod per URL."""
    parsed = urlparse(site_url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    out = {
        "found": False,
        "complete": False,
        "reasons": [],
        "sources": [],
        "urls": {},
    }
    queue: deque[str] = deque()
    robots = fetch_url(f"{base}/robots.txt", timeout=timeout, plain_text=True)
    if robots["status"] == 200 and robots["html"]:
        for line in robots["html"].splitlines():
            stripped = line.strip()
            if stripped.lower().startswith("sitemap:"):
                sm = stripped.split(":", 1)[1].strip()
                if sm:
                    queue.append(sm)
    declared = set(queue)
    declared_in_robots = len(queue) > 0
    for guess in SITEMAP_GUESSES:
        queue.append(base + guess)

    seen: set[str] = set()
    truncated = False
    while queue:
        sm_url = queue.popleft()
        if sm_url in seen:
            continue
        if len(seen) >= max_sitemaps:
            truncated = True
            out["reasons"].append(f"stopped after {max_sitemaps} sitemap files")
            break
        seen.add(sm_url)
        # Once one sitemap has been found, the remaining guesses are only
        # tried when nothing was declared in robots.txt.
        if out["found"] and declared_in_robots and sm_url in {base + g for g in SITEMAP_GUESSES}:
            continue
        res = fetch_url(sm_url, timeout=timeout)
        body = res["html"]
        if res["status"] != 200 or not body or "<" not in body[:300]:
            # A missing guess is not an error. A sitemap robots.txt declares, or a
            # child an index lists, is: the site says it exists, so the inventory
            # is incomplete without it.
            if sm_url not in {base + g for g in SITEMAP_GUESSES}:
                kind = "sitemap declared in robots.txt" if sm_url in declared else "child sitemap"
                error = res["error"] or ("empty body" if not body else "not XML")
                out["sources"].append({"url": sm_url, "status": res["status"], "url_count": 0, "is_index": False, "error": error})
                out["reasons"].append(f"{kind} unreadable: {sm_url} ({error})")
            continue
        entries, children, is_index = parse_sitemap(body)
        out["found"] = True
        out["sources"].append({"url": sm_url, "status": 200, "url_count": len(entries), "is_index": is_index, "error": None})
        for child in children:
            if child.startswith("/"):
                child = urljoin(base + "/", child.lstrip("/"))
            if child not in seen:
                queue.append(child)
        for entry in entries:
            if len(out["urls"]) >= max_urls:
                truncated = True
                out["reasons"].append(f"stopped after {max_urls} sitemap URLs")
                break
            out["urls"].setdefault(entry["url"], {"lastmod": entry["lastmod"], "source": sm_url})
        if truncated:
            break

    if not out["found"]:
        out["reasons"].append("no sitemap found in robots.txt or at the usual paths")
    unreadable = any(s["error"] for s in out["sources"])
    out["complete"] = out["found"] and not truncated and not unreadable
    return out


# ---------------------------------------------------------------------------
# Page extraction
# ---------------------------------------------------------------------------

def _classes(tag) -> str:
    cls = tag.get("class") or []
    if isinstance(cls, str):
        cls = [cls]
    return " ".join(cls).lower()


def _is_breadcrumb(tag) -> bool:
    if tag.name not in ("nav", "ol", "ul", "div", "span", "section"):
        return False
    aria = (tag.get("aria-label") or "").lower()
    itemtype = (tag.get("itemtype") or "").lower()
    ident = (tag.get("id") or "").lower()
    return (
        "breadcrumb" in aria
        or "breadcrumb" in _classes(tag)
        or "breadcrumblist" in itemtype
        or "breadcrumb" in ident
    )


_TRAIL_SEP_RE = re.compile(r"\s*[›»→>]\s*")
_TRAIL_TAGS = ("p", "div", "span", "ol", "ul", "li", "nav")
_HOME_WORDS = ("home", "start", "homepage")


def text_breadcrumb(soup, schema_names: list[str]) -> list[str]:
    """A breadcrumb written as plain text, e.g. ``<p><a href="/">Home</a> › Shoes</p>``.

    No class, aria-label or itemtype marks it, so the region test misses it. It
    counts when a short element starts with a link and splits on ›, », → or >
    into two or more parts, and either the page has BreadcrumbList JSON-LD or
    the trail starts at Home. Returns the parts, shortest such element first.
    """
    best = None
    for tag in soup.find_all(_TRAIL_TAGS):
        text = tag.get_text(" ", strip=True)
        if not text or len(text) > 200 or not _TRAIL_SEP_RE.search(text):
            continue
        first_link = tag.find("a")
        parts = [x.strip() for x in _TRAIL_SEP_RE.split(text) if x.strip()]
        if first_link is None or len(parts) < 2 or parts[0] != first_link.get_text(" ", strip=True):
            continue
        if not schema_names and parts[0].lower() not in _HOME_WORDS:
            continue
        if best is None or len(text) < best[0]:
            best = (len(text), parts)
    return best[1] if best else []


CONTAINERS = ("header", "footer", "main", "aside", "other")


def _landmark_of(tag) -> str | None:
    name = tag.name.lower()
    role = (tag.get("role") or "").lower()
    if name == "header" or role == "banner":
        return "header"
    if name == "footer" or role == "contentinfo":
        return "footer"
    if name == "aside" or role == "complementary":
        return "aside"
    if name == "main" or role == "main":
        return "main"
    return None


def link_region_and_container(a_tag) -> tuple[str, str]:
    """(region, container) for an <a>.

    ``region`` is the nearest qualifying ancestor: breadcrumb is tested
    before nav on each ancestor because a breadcrumb trail is usually
    ``<nav aria-label="breadcrumb">`` — one element that is both, and the
    more specific answer is the useful one.

    ``container`` is the OUTERMOST page landmark the link sits in (header,
    footer, main, aside, or other). A ``<nav>`` inside the footer has region
    nav and container footer; that is how a footer nav is told apart from
    the primary navigation.
    """
    region = None
    container = None
    for parent in a_tag.parents:
        if parent is None or parent.name is None:
            continue
        name = parent.name.lower()
        role = (parent.get("role") or "").lower()
        if region is None:
            if _is_breadcrumb(parent):
                region = "breadcrumb"
            elif name == "nav" or role == "navigation":
                region = "nav"
            elif name == "header" or role == "banner":
                region = "header"
            elif name == "footer" or role == "contentinfo":
                region = "footer"
            elif name == "aside" or role == "complementary":
                region = "aside"
            elif name == "main" or role == "main" or name == "article":
                region = "main"
        lm = _landmark_of(parent)
        if lm:
            container = lm  # keep walking: the outermost wins
    return region or "other", container or "other"


def link_region(a_tag) -> str:
    return link_region_and_container(a_tag)[0]


# The robots meta names crawlers read: robots for every crawler, then the ones
# Google and Bing read for their own crawlers.
ROBOTS_META_NAMES_RE = re.compile(r"^(robots|googlebot|googlebot-news|bingbot)$", re.I)


def _squash(text: str | None) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def accessible_name(a_tag) -> str:
    """The name a screen reader (and a crawler reading the link) gives a link.

    aria-label, then aria-labelledby when its ids resolve in the document, then
    the visible text, then the alt of images and the <title> of SVGs inside the
    link, then the link's title attribute. A logo link (<a><img alt="Intuit"></a>)
    or a card link carrying aria-label is named; reading visible text only
    reported both as "no anchor text" (a live site, 2026-09-29).
    """
    label = _squash(a_tag.get("aria-label"))
    if label:
        return label
    ids = a_tag.get("aria-labelledby") or ""
    ids = ids.split() if isinstance(ids, str) else list(ids)
    if ids:
        root = a_tag
        while root.parent is not None:
            root = root.parent
        parts = []
        for ref in ids:
            el = root.find(id=ref)
            if el is not None:
                parts.append(_squash(el.get("aria-label")) or _squash(el.get_text(" ", strip=True)))
        label = _squash(" ".join(p for p in parts if p))
        if label:
            return label
    text = _squash(a_tag.get_text(" ", strip=True))
    if text:
        return text
    parts = []
    for el in a_tag.find_all(["img", "svg"]):
        if el.name == "img":
            parts.append(_squash(el.get("alt")))
        else:
            title = el.find("title")
            parts.append(_squash(el.get("aria-label")) or (_squash(title.get_text(" ", strip=True)) if title else ""))
    label = _squash(" ".join(p for p in parts if p))
    return label or _squash(a_tag.get("title"))


# Controls a person, a screen reader or an AI agent operates. Each needs a name,
# or none of them can tell what it does.
_FIELD_INPUT_TYPES = {"", "text", "email", "search", "tel", "url", "number", "password", "date",
                      "datetime-local", "month", "week", "time", "color", "range", "file", "checkbox", "radio"}
_BUTTON_INPUT_TYPES = {"button", "submit", "reset", "image"}
# Browsers give these input buttons a name of their own when value is empty.
_DEFAULT_BUTTON_NAMES = {"submit": "Submit", "reset": "Reset"}


# Utility class names that hide an element in the common CSS frameworks. The
# stylesheet is not read, so these stand in for it: a link hidden this way
# (<a class="hidden" rel="me">, a live site, 2026-11-30) is not an unnamed control.
_HIDING_CLASSES = {"hidden", "d-none", "is-hidden", "invisible", "u-hidden", "hide", "display-none"}


def _hidden(el) -> bool:
    """True when el, or an ancestor, is hidden from people and from the accessibility tree."""
    node = el
    while node is not None and getattr(node, "name", None):
        if node.name in ("template", "noscript", "head"):
            return True
        if node.has_attr("hidden") or str(node.get("aria-hidden", "")).strip().lower() == "true":
            return True
        classes = node.get("class") or []
        classes = classes.split() if isinstance(classes, str) else classes
        if _HIDING_CLASSES.intersection(c.lower() for c in classes):
            return True
        style = re.sub(r"\s+", "", str(node.get("style") or "")).lower()
        if "display:none" in style or "visibility:hidden" in style:
            return True
        node = node.parent
    return False


def unnamed_controls(soup) -> list[dict]:
    """Buttons, links and form fields with no accessible name, in document order.

    Each item is {"kind": "button" | "link" | "field", "tag", "excerpt"}. The
    name rules follow accessible_name() for buttons and links (aria-label,
    aria-labelledby, text, image alt, SVG title, title), plus value for input
    buttons and alt for image inputs. A field is named by aria-label,
    aria-labelledby, a <label for>, a wrapping <label>, title or placeholder.
    Hidden elements (hidden, aria-hidden, display:none, type=hidden) are skipped.
    """
    label_for = {}
    for label in soup.find_all("label"):
        target = (label.get("for") or "").strip()
        if target:
            label_for[target] = label_for.get(target, "") + " " + _squash(label.get_text(" ", strip=True))

    def field_name(el) -> str:
        name = _squash(el.get("aria-label"))
        if not name and el.get("aria-labelledby"):
            ids = el.get("aria-labelledby")
            ids = ids.split() if isinstance(ids, str) else list(ids)
            refs = [soup.find(id=i) for i in ids]
            name = _squash(" ".join(_squash(r.get_text(" ", strip=True)) for r in refs if r is not None))
        if not name and el.get("id"):
            name = _squash(label_for.get(el["id"], ""))
        if not name:
            wrapper = el.find_parent("label")
            name = _squash(wrapper.get_text(" ", strip=True)) if wrapper else ""
        return name or _squash(el.get("title")) or _squash(el.get("placeholder"))

    def content_name(el) -> str:
        """accessible_name(), then any name a descendant carries (an <img aria-label>, a titled icon)."""
        name = accessible_name(el)
        if name:
            return name
        for child in el.find_all(True):
            if str(child.get("aria-hidden", "")).strip().lower() == "true":
                continue
            name = _squash(child.get("aria-label")) or _squash(child.get("title"))
            if name:
                return name
        return ""

    found = []
    for el in soup.find_all(["a", "button", "input", "select", "textarea"]):
        if _hidden(el):
            continue
        role = str(el.get("role") or "").strip().lower()
        if el.name == "a":
            if not el.has_attr("href"):
                continue
            rel = el.get("rel") or []
            rel = rel.split() if isinstance(rel, str) else rel
            if "me" in [r.lower() for r in rel] and not el.find(True):
                continue  # an empty rel="me" link is identity verification, not a control
            kind, name = "link", content_name(el)
        elif el.name == "button":
            kind, name = "button", content_name(el)
        elif el.name == "input":
            itype = str(el.get("type") or "").strip().lower()
            if itype == "hidden":
                continue
            if itype in _BUTTON_INPUT_TYPES:
                kind = "button"
                name = (_squash(el.get("aria-label")) or _squash(el.get("value"))
                        or (_squash(el.get("alt")) if itype == "image" else "")
                        or _squash(el.get("title")) or _DEFAULT_BUTTON_NAMES.get(itype, ""))
            elif itype in _FIELD_INPUT_TYPES:
                kind, name = "field", field_name(el)
            else:
                continue
        else:
            kind, name = "field", field_name(el)
        if role in ("button", "link") and kind != "field":
            kind = role
        if not name:
            found.append({"kind": kind, "tag": el.name, "excerpt": _squash(str(el))[:160]})
    return found


def _jsonld_blocks(soup) -> list:
    blocks = []
    for script in soup.find_all("script", attrs={"type": re.compile(r"application/ld\+json", re.I)}):
        raw = (script.string or script.get_text() or "").strip()
        if not raw:
            continue
        try:
            blocks.append(json.loads(raw))
        except json.JSONDecodeError:
            try:
                blocks.append(json.loads(re.sub(r",\s*([}\]])", r"\1", raw)))
            except json.JSONDecodeError:
                continue
    return blocks


def _jsonld_items(blocks) -> list[dict]:
    items = []
    for data in blocks:
        for node in jsonld.nodes(data):
            graph = node.get("@graph") if isinstance(node.get("@graph"), list) else [node]
            items.extend(i for i in graph if isinstance(i, dict))
    return items


def breadcrumb_jsonld(soup_or_items) -> list[str]:
    """Item names of the page's BreadcrumbList, in position order (first list only)."""
    items = soup_or_items if isinstance(soup_or_items, list) else _jsonld_items(_jsonld_blocks(soup_or_items))
    for item in items:
        if not jsonld.is_type(item, "BreadcrumbList"):
            continue
        elements = item.get("itemListElement")
        if not isinstance(elements, list):
            continue
        rows = []
        for el in elements:
            if not isinstance(el, dict):
                continue
            name = el.get("name")
            if name is None and isinstance(el.get("item"), dict):
                name = el["item"].get("name")
            pos = el.get("position")
            try:
                pos = int(pos)
            except (TypeError, ValueError):
                pos = len(rows) + 1
            if isinstance(name, str) and name.strip():
                rows.append((pos, name.strip()))
        rows.sort(key=lambda r: r[0])
        return [n for _, n in rows]
    return []


def _jsonld_types(soup) -> list[str]:
    types: list[str] = []
    for script in soup.find_all("script", attrs={"type": re.compile(r"application/ld\+json", re.I)}):
        raw = script.string or script.get_text() or ""
        raw = raw.strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            try:
                data = json.loads(re.sub(r",\s*([}\]])", r"\1", raw))
            except json.JSONDecodeError:
                continue
        for node in jsonld.nodes(data):
            items = node.get("@graph") if isinstance(node.get("@graph"), list) else [node]
            for item in items:
                if isinstance(item, dict):
                    for t in jsonld.type_names(item.get("@type")):
                        if t not in types:
                            types.append(t)
    return types


def _main_text(soup) -> str:
    """Visible text of the page's own content: <main>, else <article>, else
    body minus the chrome. Used for the word count and the template hash."""
    root = soup.find("main") or soup.find(attrs={"role": "main"}) or soup.find("article")
    if root is None:
        root = soup.body or soup
        for el in root(["script", "style", "noscript", "template", "svg", "nav", "header", "footer", "aside", "form"]):
            el.decompose()
    else:
        for el in root(["script", "style", "noscript", "template", "svg"]):
            el.decompose()
    return root.get_text(separator=" ", strip=True)


def link_header_canonical(link_header: str | None, base_url: str) -> str | None:
    """The rel="canonical" target of an HTTP Link header, absolute; None when absent."""
    if not link_header:
        return None
    for part in link_header.split(","):
        m = re.match(r'\s*<([^>]+)>\s*;(.*)$', part)
        if m and re.search(r'rel\s*=\s*"?[^";]*\bcanonical\b', m.group(2), re.I):
            return urljoin(base_url, m.group(1).strip())
    return None


def extract_page(html: str, url: str, site_host: str, base_url: str | None = None) -> dict:
    """Structural facts about one fetched page, links annotated by region.

    Relative links and the canonical resolve against base_url, the URL the
    fetch ended on after redirects (the browser's base), not the URL asked for.
    A crawl started at https://smashingmagazine.com/ lands on https://www. and
    its relative links live there; resolving them against the apex put every
    link on a host that redirects, and gave the graph a www and an apex copy of
    each page.
    """
    base = base_url or url
    soup = BeautifulSoup(html, "html.parser")
    title_tag = soup.find("title")
    h1_tag = soup.find("h1")
    canonical_tag = soup.find("link", rel=lambda v: v and "canonical" in [x.lower() for x in (v if isinstance(v, list) else [v])])
    robots_tag = soup.find("meta", attrs={"name": re.compile(r"^robots$", re.I)})
    # Every robots meta a crawler reads: robots for all, then per-crawler names.
    robots_metas = {}
    for tag in soup.find_all("meta", attrs={"name": ROBOTS_META_NAMES_RE}):
        name = str(tag.get("name") or "").strip().lower()
        content = (tag.get("content") or "").strip().lower()
        robots_metas[name] = f"{robots_metas[name]}, {content}" if name in robots_metas else content
    html_tag = soup.find("html")

    out_links = []
    region_counts = {r: 0 for r in REGIONS}
    for a in soup.find_all("a", href=True):
        href = (a.get("href") or "").strip()
        if not is_crawlable_href(href):
            continue
        full = urljoin(base, href)
        parsed = urlparse(full)
        if parsed.scheme not in ("http", "https"):
            continue
        full = full.split("#", 1)[0]
        internal = same_site(parsed.netloc, site_host)
        rel = a.get("rel") or []
        if isinstance(rel, str):
            rel = rel.split()
        region, container = link_region_and_container(a)
        region_counts[region] += 1
        out_links.append({
            "href": full,
            "key": page_key(full) if internal else None,
            "anchor": accessible_name(a)[:120],
            "rel": [r.lower() for r in rel],
            "region": region,
            "container": container,
            "internal": internal,
        })

    jsonld_types = _jsonld_types(soup)
    crumbs_schema = breadcrumb_jsonld(soup)
    crumbs_visible = [l["anchor"] for l in out_links if l["region"] == "breadcrumb" and l["anchor"]]
    if not crumbs_visible:
        crumbs_visible = text_breadcrumb(soup, crumbs_schema)
    text = _main_text(soup)
    words = re.findall(r"\b\w+\b", text)
    return {
        "url": url,
        "key": page_key(url),
        "title": title_tag.get_text(strip=True)[:300] if title_tag else None,
        "h1": h1_tag.get_text(" ", strip=True)[:300] if h1_tag else None,
        "h1_count": len(soup.find_all("h1")),
        "canonical": urljoin(base, canonical_tag["href"].strip()) if canonical_tag and canonical_tag.get("href") else None,
        "robots_meta": (robots_tag.get("content") or "").strip().lower() if robots_tag else None,
        "lang": (html_tag.get("lang") or "").strip().lower() if html_tag and html_tag.get("lang") else None,
        "jsonld_types": jsonld_types,
        "breadcrumb_visible": crumbs_visible,
        "breadcrumb_jsonld": crumbs_schema,
        "word_count": len(words),
        "main_text_hash": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16] if text else None,
        "out_links": out_links,
        "internal_out": sum(1 for l in out_links if l["internal"]),
        "external_out": sum(1 for l in out_links if not l["internal"]),
        "region_counts": region_counts,
        "robots_metas": robots_metas,
        "data_nosnippet": len(soup.find_all(attrs={"data-nosnippet": True})),
        "unnamed_controls": _count_kinds(unnamed_controls(soup)),
    }


def _count_kinds(items: list) -> dict:
    counts = {"button": 0, "link": 0, "field": 0}
    for item in items:
        counts[item["kind"]] = counts.get(item["kind"], 0) + 1
    return counts


# ---------------------------------------------------------------------------
# Crawl
# ---------------------------------------------------------------------------

def crawl(site_url: str, max_pages: int = 100, max_depth: int = 3, timeout: int = 10, workers: int = 5, delay: float = 0.0) -> dict:
    """BFS crawl of internal links from ``site_url``.

    Returns {"pages": {key: page}, "complete", "reasons", "fetched", "failed",
    "truncated", "max_pages", "max_depth"}. Non-page URLs (files) are neither
    fetched nor counted against completeness.
    """
    parsed = urlparse(site_url)
    if not parsed.scheme:
        site_url = f"https://{site_url}"
        parsed = urlparse(site_url)
    site_host = parsed.netloc

    pages: dict[str, dict] = {}
    failed: list[dict] = []
    reasons: list[str] = []
    seen: set[str] = {page_key(site_url)}
    depth_of: dict[str, int] = {page_key(site_url): 0}
    queue: deque[tuple[str, int]] = deque([(site_url, 0)])
    truncated = False
    skipped_depth = 0

    def _fetch_one(item):
        url, depth = item
        if delay:
            time.sleep(delay)
        return url, depth, fetch_url(url, timeout=timeout)

    while queue:
        if len(pages) + len(failed) >= max_pages:
            truncated = True
            break
        room = max_pages - len(pages) - len(failed)
        batch = []
        while queue and len(batch) < min(workers, room):
            batch.append(queue.popleft())
        with ThreadPoolExecutor(max_workers=max(1, len(batch))) as pool:
            futures = [pool.submit(_fetch_one, item) for item in batch]
            results = [f.result() for f in as_completed(futures)]
        # Keep BFS order deterministic for the tests and the reader.
        results.sort(key=lambda r: (r[1], r[0]))
        for url, depth, res in results:
            key = page_key(url)
            if res["error"] or not res["html"]:
                failed.append({"url": url, "status": res["status"], "error": res["error"] or "empty body", "depth": depth})
                continue
            page = extract_page(res["html"], url, site_host, base_url=res["final_url"])
            page["status"] = res["status"]
            page["final_url"] = res["final_url"]
            page["redirected"] = page_key(res["final_url"]) != key
            page["depth"] = depth
            page["content_type"] = res["headers"].get("content-type")
            page["last_modified_header"] = res["headers"].get("last-modified")
            page["x_robots_tag"] = res["headers"].get("x-robots-tag")
            page["http_canonical"] = link_header_canonical(res["headers"].get("link"), res["final_url"])
            pages[key] = page
            for link in page["out_links"]:
                if not link["internal"] or not is_page_url(link["href"]):
                    continue
                lk = link["key"]
                if lk in seen:
                    continue
                seen.add(lk)
                if depth + 1 > max_depth:
                    skipped_depth += 1
                    continue
                depth_of[lk] = depth + 1
                queue.append((link["href"], depth + 1))

    if queue:
        truncated = True
    if truncated:
        reasons.append(f"crawl stopped at max_pages={max_pages}: {len(queue)} discovered URL(s) not fetched")
    if skipped_depth:
        reasons.append(f"{skipped_depth} URL(s) beyond max_depth={max_depth} not fetched")
    if failed:
        reasons.append(f"{len(failed)} fetch(es) failed")

    # Every internal page target must be fetched for the crawl to be complete.
    unfetched_targets = 0
    for page in pages.values():
        for link in page["out_links"]:
            if link["internal"] and is_page_url(link["href"]) and link["key"] not in pages:
                unfetched_targets += 1
    if unfetched_targets and not truncated and not skipped_depth and not failed:
        reasons.append(f"{unfetched_targets} linked internal page(s) were not fetched")

    return {
        "site_host": site_host,
        "pages": pages,
        "complete": not truncated and not skipped_depth and not failed and unfetched_targets == 0,
        "reasons": reasons,
        "fetched": len(pages),
        "failed": failed,
        "truncated": truncated,
        "max_pages": max_pages,
        "max_depth": max_depth,
    }


# ---------------------------------------------------------------------------
# Graph assembly
# ---------------------------------------------------------------------------

def build_graph(site_url: str, max_pages: int = 100, max_depth: int = 3, timeout: int = 10, workers: int = 5, delay: float = 0.0, with_sitemap: bool = True) -> dict:
    parsed = urlparse(site_url)
    if not parsed.scheme:
        site_url = f"https://{site_url}"
        parsed = urlparse(site_url)
    site_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path or '/'}"

    sitemap = discover_sitemap(site_url, timeout=timeout) if with_sitemap else {
        "found": False, "complete": False, "reasons": ["sitemap discovery disabled"], "sources": [], "urls": {}
    }
    crawled = crawl(site_url, max_pages=max_pages, max_depth=max_depth, timeout=timeout, workers=workers, delay=delay)

    pages = crawled["pages"]
    # Inbound counts by region, for every known page key.
    inbound: dict[str, dict] = {}
    for page in pages.values():
        for link in page["out_links"]:
            if not link["internal"]:
                continue
            if link["key"] == page["key"]:
                continue  # a page's link to itself (logo, breadcrumb) is not inbound
            slot = inbound.setdefault(link["key"], {r: 0 for r in REGIONS})
            slot[link["region"]] += 1
    for key, page in pages.items():
        counts = inbound.get(key, {r: 0 for r in REGIONS})
        page["inbound_by_region"] = counts
        page["inbound_total"] = sum(counts.values())
        page["in_sitemap"] = any(page_key(u) == key for u in sitemap["urls"]) if sitemap["urls"] else None
        page["parts"] = url_parts(page["url"])

    sitemap_keys = {page_key(u) for u in sitemap["urls"]}
    crawled_keys = set(pages)
    summary = {
        "pages_fetched": len(pages),
        "pages_failed": len(crawled["failed"]),
        "sitemap_urls": len(sitemap["urls"]),
        "sitemap_urls_with_lastmod": sum(1 for v in sitemap["urls"].values() if v["lastmod"]),
        "crawled_not_in_sitemap": len(crawled_keys - sitemap_keys) if sitemap["found"] else None,
        "sitemap_not_crawled": len(sitemap_keys - crawled_keys) if sitemap["found"] else None,
        "internal_links": sum(p["internal_out"] for p in pages.values()),
        "external_links": sum(p["external_out"] for p in pages.values()),
        "links_by_region": {r: sum(p["region_counts"][r] for p in pages.values()) for r in REGIONS},
        "max_depth_seen": max((p["depth"] for p in pages.values()), default=0),
    }
    return {
        "schema_version": GRAPH_SCHEMA_VERSION,
        "site": site_url,
        "domain": parsed.netloc,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sitemap": sitemap,
        "crawl": {k: v for k, v in crawled.items() if k != "pages"},
        "pages": pages,
        "summary": summary,
    }


def load_graph(path: str) -> dict:
    """Read a graph written by ``--out``. Raises on a missing or foreign file."""
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or "pages" not in data or "crawl" not in data:
        raise ValueError(f"{path} is not a site_graph.py output")
    version = data.get("schema_version")
    if version != GRAPH_SCHEMA_VERSION:
        raise ValueError(f"{path}: schema_version {version!r}, expected {GRAPH_SCHEMA_VERSION}")
    return data


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _print_summary(graph: dict) -> None:
    s = graph["summary"]
    c = graph["crawl"]
    sm = graph["sitemap"]
    print(f"\n🕸️  Site graph: {graph['site']}")
    print(f"   Pages fetched: {s['pages_fetched']}  failed: {s['pages_failed']}  max depth seen: {s['max_depth_seen']}")
    print(f"   Crawl complete: {'yes' if c['complete'] else 'no'}")
    for r in c["reasons"]:
        print(f"     - {r}")
    if sm["found"]:
        print(f"   Sitemap: {len(sm['sources'])} file(s), {s['sitemap_urls']} URL(s), {s['sitemap_urls_with_lastmod']} with lastmod, complete: {'yes' if sm['complete'] else 'no'}")
        print(f"     crawled but not in sitemap: {s['crawled_not_in_sitemap']}   in sitemap but not crawled: {s['sitemap_not_crawled']}")
    else:
        print("   Sitemap: not found")
    for r in sm["reasons"]:
        print(f"     - {r}")
    print(f"   Internal links: {s['internal_links']}  external: {s['external_links']}")
    print("   Links by region: " + ", ".join(f"{k}={v}" for k, v in s["links_by_region"].items() if v))


def main() -> None:
    parser = argparse.ArgumentParser(description="Crawl a site once and save a reusable structural graph")
    parser.add_argument("url", help="Site URL (homepage)")
    parser.add_argument("--max-pages", type=int, default=100, help="Maximum pages to fetch (default 100)")
    parser.add_argument("--depth", type=int, default=3, help="Maximum click depth from the homepage (default 3)")
    parser.add_argument("--timeout", type=int, default=10, help="Per-request timeout in seconds")
    parser.add_argument("--workers", type=int, default=5, help="Parallel fetches (default 5)")
    parser.add_argument("--delay", type=float, default=0.0, help="Seconds to wait before each fetch (politeness)")
    parser.add_argument("--no-sitemap", action="store_true", help="Skip sitemap discovery")
    parser.add_argument("--out", "-o", help="Write the graph JSON to this file")
    parser.add_argument("--json", "-j", action="store_true", help="Print the graph JSON to stdout")
    args = parser.parse_args()

    graph = build_graph(
        args.url,
        max_pages=max(1, args.max_pages),
        max_depth=max(0, args.depth),
        timeout=args.timeout,
        workers=max(1, args.workers),
        delay=max(0.0, args.delay),
        with_sitemap=not args.no_sitemap,
    )
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(graph, fh, indent=2)
    if args.json:
        print(json.dumps(graph, indent=2))
    else:
        _print_summary(graph)
        if args.out:
            print(f"   Saved: {args.out}")


if __name__ == "__main__":
    main()
