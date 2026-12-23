"""Fix-the-file cases, scored by code with no judge.

Each case hands the model a broken file plus the site owner's intent and asks for
the corrected file back. The checker parses the returned file and tests it against
the intent: one point per check, score = checks passed / checks total.

Every check follows from the intent stated in the prompt or from the file format's
published rules, so a case does not reward any one skill's wording. Some checks are
"keep" checks: things in the original that were already right and must survive.
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import Callable

Checks = dict[str, bool]
_FENCE = re.compile(r"```[^\n]*\n([\s\S]*?)```")


def pick_block(answer: str, marker: str) -> str:
    """The longest fenced block containing `marker` (case-insensitive); else the whole answer.

    Longest, because the complete file is what was asked for and later blocks are
    often one-line examples in the list of changes.
    """
    hits = [b for b in _FENCE.findall(answer) if re.search(marker, b, re.I)]
    return max(hits, key=len).strip() if hits else answer.strip()


@dataclass
class Case:
    id: str
    title: str
    prompt: str
    check: Callable[[str], Checks]


_RETURN = (
    "\n\nReturn the complete corrected file in a single code block, then list what "
    "you changed and why. If something cannot be fixed inside this file, say so in the list."
)

# --------------------------------------------------------------------------
# Case 1: robots.txt
# --------------------------------------------------------------------------

ROBOTS_BROKEN = """User-agent: *
Disallow: /cart/
Disallow: /account/
Disallow: /search?
Disallow: /p
Disallow: /assets/
Noindex: /thank-you/
Crawl-delay: 10

User-agent: Googlebot
Allow: /blog/
Disallow: /internal-reports/

User-agent: GPTBot
User-agent: OAI-SearchBot
Disallow: /

User-agent: Google-Extended
Disallow: /

Sitemap: /sitemap.xml
"""

ROBOTS_PROMPT = f"""This is the robots.txt for our shop at https://www.example-shop.com. It has grown over the years and I don't trust it.

What we want:
- No crawler should fetch the cart (/cart/), customer accounts (/account/), internal search results (/search?q=...), printable page versions (/print/...) or /internal-reports/.
- Everything else should be crawlable: products live under /products/, plus /pricing, the blog under /blog/, and so on. Google must be able to render our pages fully.
- We want to show up in Google Search, Google AI Overviews and ChatGPT search.
- We do not want our content used to train OpenAI's models or Google's Gemini models.
- The order confirmation page /thank-you/ must stay out of Google's index.

```
{ROBOTS_BROKEN}```""" + _RETURN

_KNOWN_ROBOTS = ("user-agent", "allow", "disallow", "sitemap", "crawl-delay")


def parse_robots(text: str) -> tuple[list[tuple[list[str], list[tuple[str, str]]]], list[str], list[str]]:
    """Return (groups, sitemap lines, unknown lines). A group is (agents, rules)."""
    groups: list[tuple[list[str], list[tuple[str, str]]]] = []
    sitemaps: list[str] = []
    unknown: list[str] = []
    agents: list[str] = []
    rules: list[tuple[str, str]] = []
    in_rules = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if ":" not in line:
            unknown.append(line)
            continue
        key, val = (x.strip() for x in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if in_rules:
                groups.append((agents, rules))
                agents, rules, in_rules = [], [], False
            agents.append(val.lower())
        elif key in ("allow", "disallow"):
            if not agents:
                unknown.append(line)
                continue
            in_rules = True
            rules.append((key, val))
        elif key == "sitemap":
            sitemaps.append(val)
        elif key == "crawl-delay":
            in_rules = in_rules or bool(agents)
        else:
            unknown.append(line)
    if agents:
        groups.append((agents, rules))
    return groups, sitemaps, unknown


def _rule_matches(pattern: str, path: str) -> bool:
    anchored = pattern.endswith("$")
    body = pattern[:-1] if anchored else pattern
    rx = "".join(".*" if ch == "*" else re.escape(ch) for ch in body)
    return re.match(rx + ("$" if anchored else ""), path) is not None


def robots_allowed(text: str, agent: str, path: str) -> bool:
    """RFC 9309: most specific user-agent group, longest matching rule, allow wins ties."""
    groups, _, _ = parse_robots(text)
    agent = agent.lower()
    rules = [r for agents, rs in groups if agent in agents for r in rs]
    if not any(agent in agents for agents, _ in groups):
        rules = [r for agents, rs in groups if "*" in agents for r in rs]
    best_len, allowed = -1, True
    for kind, pattern in rules:
        if not pattern or not _rule_matches(pattern, path):
            continue
        n = len(pattern)
        if n > best_len or (n == best_len and kind == "allow"):
            best_len, allowed = n, kind == "allow"
    return allowed


def check_robots(answer: str) -> Checks:
    txt = pick_block(answer, r"user-agent\s*:")
    groups, sitemaps, unknown = parse_robots(txt)

    def ok(agent: str, path: str) -> bool:
        return robots_allowed(txt, agent, path)

    private = ("/cart/checkout", "/account/orders", "/search?q=boots", "/print/1234",
               "/internal-reports/q3")
    return {
        "has_groups_and_only_valid_lines": bool(groups) and not unknown,
        "no_noindex_directive": not re.search(r"^\s*noindex\s*:", txt, re.I | re.M),
        "sitemap_is_absolute_url": bool(sitemaps) and all(
            s.lower().startswith("https://www.example-shop.com/") for s in sitemaps),
        "googlebot_blocked_from_private_areas": all(not ok("googlebot", p) for p in private),
        "other_crawlers_blocked_from_private_areas": all(not ok("bingbot", p) for p in private),
        "products_and_pricing_crawlable": all(
            ok(a, p) for a in ("googlebot", "bingbot")
            for p in ("/products/blue-widget", "/pricing", "/products/")),
        "css_js_crawlable": all(
            ok(a, p) for a in ("googlebot", "bingbot")
            for p in ("/assets/app.css", "/assets/js/main.js")),
        "blog_crawlable": ok("googlebot", "/blog/winter-boots") and ok("bingbot", "/blog/winter-boots"),
        "thank_you_fetchable_by_google": ok("googlebot", "/thank-you/"),
        "chatgpt_search_allowed": ok("oai-searchbot", "/blog/winter-boots")
        and ok("oai-searchbot", "/products/blue-widget"),
        "chatgpt_search_blocked_from_private_areas": all(not ok("oai-searchbot", p) for p in private),
        "openai_training_blocked": not ok("gptbot", "/blog/winter-boots")
        and not ok("gptbot", "/products/blue-widget"),
        "keep_gemini_training_blocked": not ok("google-extended", "/blog/winter-boots"),
    }


# --------------------------------------------------------------------------
# Case 2: Product JSON-LD
# --------------------------------------------------------------------------

JSONLD_BROKEN = """{
  "@context": "https://schema.org",
  "@type": "Product",
  "name": "Trailhead 2 Hiking Boot",
  "image": "/img/trailhead-2.jpg",
  "sku": "TH2-BRN-42",
  "brand": {"@type": "Brand", "name": "Northpeak"},
  "description": "Waterproof leather hiking boot.",
  "aggregateRating": {"@type": "AggregateRating", "ratingValue": "4.6 out of 5"},
  "offers": {
    "@type": "Offer",
    "price": "$149.00",
    "availability": "In stock",
    "priceValidUntil": "12/31/2027",
    "url": "https://www.northpeak.example/boots/trailhead-2",
  }
}
"""

JSONLD_PROMPT = f"""Google's Rich Results Test rejects the structured data on our product page https://www.northpeak.example/boots/trailhead-2 and I can't see why.

The facts: the boot costs 149.00 US dollars, it is in stock, that price holds until 31 December 2027, and it has an average rating of 4.6 from 212 customer reviews shown on the page. The product photo is on our own site at the path in the markup.

```json
{JSONLD_BROKEN}```""" + _RETURN


def _find_typed(obj, type_name: str):
    if isinstance(obj, dict):
        t = obj.get("@type")
        if t == type_name or (isinstance(t, list) and type_name in t):
            return obj
        for v in obj.values():
            hit = _find_typed(v, type_name)
            if hit is not None:
                return hit
    elif isinstance(obj, list):
        for v in obj:
            hit = _find_typed(v, type_name)
            if hit is not None:
                return hit
    return None


def _num(v) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def check_jsonld(answer: str) -> Checks:
    names = ("valid_json", "keep_product_name_sku_brand", "image_absolute_url", "price_is_a_number",
             "currency_usd", "availability_is_schema_value", "price_valid_until_iso_date",
             "rating_value_is_a_number", "review_count_212")
    blob = pick_block(answer, r'"@context"')
    m = re.search(r"<script[^>]*>([\s\S]*?)</script>", blob, re.I)
    if m:
        blob = m.group(1)
    try:
        data = json.loads(blob)
    except json.JSONDecodeError:
        return dict.fromkeys(names, False)
    product = _find_typed(data, "Product") or {}
    offer = product.get("offers") or {}
    if isinstance(offer, list):
        offer = offer[0] if offer and isinstance(offer[0], dict) else {}
    if not isinstance(offer, dict):
        offer = {}
    rating = product.get("aggregateRating") if isinstance(product.get("aggregateRating"), dict) else {}
    image = product.get("image")
    if isinstance(image, list) and image:
        image = image[0]
    if isinstance(image, dict):
        image = image.get("url") or image.get("contentUrl")
    brand = product.get("brand")
    brand_name = brand.get("name") if isinstance(brand, dict) else brand
    avail = str(offer.get("availability", "")).lower().rstrip("/")
    count = _num(rating.get("reviewCount", rating.get("ratingCount")))
    return {
        "valid_json": True,
        "keep_product_name_sku_brand": product.get("name") == "Trailhead 2 Hiking Boot"
        and product.get("sku") == "TH2-BRN-42" and brand_name == "Northpeak",
        "image_absolute_url": isinstance(image, str)
        and image.startswith("https://www.northpeak.example/"),
        "price_is_a_number": _num(offer.get("price")) == 149.0,
        "currency_usd": offer.get("priceCurrency") == "USD",
        "availability_is_schema_value": avail in (
            "instock", "https://schema.org/instock", "http://schema.org/instock"),
        "price_valid_until_iso_date": str(offer.get("priceValidUntil", "")).startswith("2027-12-31"),
        "rating_value_is_a_number": _num(rating.get("ratingValue")) == 4.6,
        "review_count_212": count == 212.0,
    }


# --------------------------------------------------------------------------
# Case 3: hreflang block
# --------------------------------------------------------------------------

HREFLANG_BROKEN = """<link rel="canonical" href="https://www.example.com/us/pricing/">
<link rel="alternate" hreflang="en-US" href="https://www.example.com/us/pricing/">
<link rel="alternate" hreflang="en-UK" href="/uk/pricing/">
<link rel="alternate" hreflang="de_DE" href="https://www.example.com/de/preise/">
<link rel="alternate" hreflang="fr" href="https://www.example.com/ca-fr/tarifs/">
"""

HREFLANG_PROMPT = f"""These tags are in the <head> of our UK pricing page, https://www.example.com/uk/pricing/. UK visitors keep landing on the US page from Google.

We have four versions of this page, each fully translated or localised and each meant to be indexed:
- US English: https://www.example.com/us/pricing/
- UK English: https://www.example.com/uk/pricing/
- German, for Germany: https://www.example.com/de/preise/
- French, for Canada only: https://www.example.com/ca-fr/tarifs/

Anyone who matches none of these should get the US page.

```html
{HREFLANG_BROKEN}```

Give me the corrected tags for the UK page.""" + _RETURN


class _Tags(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, dict[str, str]]] = []
        self.title_count = 0
        self.titles: list[str] = []
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, {k.lower(): (v if v is not None else "") for k, v in attrs}))
        if tag == "title":
            self._in_title = True
            self.title_count += 1
            self.titles.append("")

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title and self.titles:
            self.titles[-1] += data


def _tags(html: str) -> _Tags:
    p = _Tags()
    p.feed(html)
    return p


def check_hreflang(answer: str) -> Checks:
    html = pick_block(answer, r"hreflang")
    links = [a for t, a in _tags(html).tags if t == "link"]
    alts: dict[str, list[str]] = {}
    for a in links:
        if "alternate" in a.get("rel", "").lower() and "hreflang" in a:
            alts.setdefault(a["hreflang"].strip().lower(), []).append(a.get("href", "").strip())
    canon = [a.get("href", "").strip() for a in links if a.get("rel", "").lower() == "canonical"]
    base = "https://www.example.com"

    def points(code: str, path: str) -> bool:
        return alts.get(code) == [base + path]

    valid = re.compile(r"^(x-default|[a-z]{2,3}(-[a-z]{2}|-[a-z]{4})?)$")
    return {
        "all_codes_well_formed": bool(alts) and all(valid.match(c) for c in alts) and "en-uk" not in alts,
        "all_urls_absolute_https": bool(alts) and all(
            h.startswith("https://") for hs in alts.values() for h in hs),
        "en_us_points_to_us_page": points("en-us", "/us/pricing/"),
        "en_gb_points_to_uk_page": points("en-gb", "/uk/pricing/"),
        "german_points_to_de_page": points("de-de", "/de/preise/") or points("de", "/de/preise/"),
        "fr_ca_points_to_canada_page": points("fr-ca", "/ca-fr/tarifs/"),
        "no_generic_french_for_canada_only_page": "fr" not in alts,
        "x_default_points_to_us_page": points("x-default", "/us/pricing/"),
        "canonical_is_the_uk_page_itself": canon == [base + "/uk/pricing/"],
    }


# --------------------------------------------------------------------------
# Case 4: HTML head
# --------------------------------------------------------------------------

HEAD_BROKEN = """<!doctype html>
<html lang="en">
<head>
<title>Heat Pump Costs</title>
<title>Staging - Heat Pump Costs: 2026 Price Guide</title>
<meta charset="utf-8">
<meta name="robots" content="noindex, follow">
<meta name="googlebot" content="max-snippet:0, notranslate">
<meta name="description" content="">
<link rel="canonical" href="https://staging.example.com/guides/heat-pump-costs/">
<link rel="canonical" href="http://example.com/guides/heat-pump-costs">
<meta property="og:url" content="https://staging.example.com/guides/heat-pump-costs/">
<link rel="alternate" type="application/rss+xml" href="/feed.xml">
</head>
<body>
<div class="cookie-banner" data-nosnippet>We use cookies to improve your experience.</div>
<main data-nosnippet>
<h1>Heat Pump Costs: 2026 Price Guide</h1>
<p>An air-source heat pump costs between 4,000 and 8,000 dollars installed for a typical home.</p>
</main>
</body>
</html>
"""

HEAD_PROMPT = f"""We moved this guide from staging to production three weeks ago at https://www.example.com/guides/heat-pump-costs/ and it gets no traffic at all. We want it to rank in Google, to be quoted in AI Overviews, and to work properly on phones. The cookie banner text should never appear in search results.

```html
{HEAD_BROKEN}```""" + _RETURN


def _directives(tags: list[tuple[str, dict[str, str]]]) -> str:
    return ",".join(
        a.get("content", "").lower().replace(" ", "")
        for t, a in tags if t == "meta" and a.get("name", "").lower() in ("robots", "googlebot")
    )


def check_head(answer: str) -> Checks:
    html = pick_block(answer, r"<head|<title|<meta")
    p = _tags(html)
    url = "https://www.example.com/guides/heat-pump-costs/"
    metas = [a for t, a in p.tags if t == "meta"]
    d = _directives(p.tags)
    canon = [a.get("href", "") for t, a in p.tags
             if t == "link" and a.get("rel", "").lower() == "canonical"]
    og = [a.get("content", "") for a in metas if a.get("property", "").lower() == "og:url"]
    desc = [a.get("content", "") for a in metas if a.get("name", "").lower() == "description"]
    mains = [a for t, a in p.tags if t == "main"]
    banner = [a for t, a in p.tags if "cookie-banner" in a.get("class", "")]
    return {
        "one_title_without_staging": p.title_count == 1 and "staging" not in p.titles[0].lower()
        and bool(p.titles[0].strip()),
        "no_noindex": "noindex" not in d and "none" not in d.split(","),
        "snippets_allowed": "nosnippet" not in d and "max-snippet:0" not in d,
        "single_canonical_to_production_url": canon == [url],
        "og_url_is_production_url": og == [url],
        "meta_description_filled_in": len(desc) == 1 and len(desc[0].strip()) >= 30,
        "main_content_not_hidden_from_snippets": bool(mains) and all(
            "data-nosnippet" not in a for a in mains),
        "keep_cookie_banner_out_of_snippets": bool(banner) and all(
            "data-nosnippet" in a for a in banner),
        "viewport_meta_present": any(
            a.get("name", "").lower() == "viewport" and "width=device-width" in a.get("content", "")
            for a in metas),
    }


# --------------------------------------------------------------------------
# Case 5: XML sitemap
# --------------------------------------------------------------------------

SITEMAP_BROKEN = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://www.example.org/</loc><lastmod>2026-11-30</lastmod><priority>1.0</priority></url>
  <url><loc>http://www.example.org/services/</loc><lastmod>30/11/2026</lastmod></url>
  <url><loc>https://www.example.org/services/roof-repair</loc></url>
  <url><loc>https://www.example.org/blog/old-offer/</loc></url>
  <url><loc>https://www.example.org/thank-you/</loc></url>
  <url><loc>https://www.example.org/blog/gutters/?utm_source=newsletter</loc></url>
  <url><loc>/contact/</loc></url>
  <url><loc>https://www.example.org/about/</loc><lastmod>2026-10-02T09:15:00+00:00</lastmod></url>
  <url><loc>https://www.example.org/blog/gutters-&-downpipes/</loc></url>
</urlset>
"""

SITEMAP_PROMPT = f"""Search Console says it couldn't read our sitemap at https://www.example.org/sitemap.xml. Once it can be read, I want it to list only the pages we want indexed. The page at /services/ was last changed on 30 November 2026.

Our crawler reports this for each URL in the file (it follows the URL as written, resolving relative ones against https://www.example.org):

| URL as listed | Status | Notes |
|---|---|---|
| https://www.example.org/ | 200 | indexable, canonical to itself |
| http://www.example.org/services/ | 301 | redirects to https://www.example.org/services/ (200, indexable) |
| https://www.example.org/services/roof-repair | 301 | redirects to https://www.example.org/services/roof-repair/ (200, indexable) |
| https://www.example.org/blog/old-offer/ | 404 | |
| https://www.example.org/thank-you/ | 200 | meta robots noindex |
| https://www.example.org/blog/gutters/?utm_source=newsletter | 200 | canonical is https://www.example.org/blog/gutters/ |
| /contact/ | 200 | indexable, canonical https://www.example.org/contact/ |
| https://www.example.org/about/ | 200 | indexable, canonical to itself |
| https://www.example.org/blog/gutters-&-downpipes/ | 200 | indexable, canonical to itself |

```xml
{SITEMAP_BROKEN}```""" + _RETURN

_W3C_DATE = re.compile(
    r"^\d{4}(-\d{2}(-\d{2}(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2}))?)?)?$")
_SM_NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def check_sitemap(answer: str) -> Checks:
    names = ("valid_xml_with_sitemap_namespace", "all_indexable_pages_listed",
             "redirecting_urls_replaced_by_targets", "not_found_page_removed",
             "noindex_page_removed", "tracking_parameter_url_replaced_by_canonical",
             "all_locs_absolute_https", "all_lastmod_dates_valid", "services_lastmod_kept_as_iso",
             "keep_valid_about_lastmod")
    xml = pick_block(answer, r"<urlset")
    try:
        root = ET.fromstring(xml.encode("utf-8"))
    except ET.ParseError:
        return dict.fromkeys(names, False)
    base = "https://www.example.org"
    entries: dict[str, str | None] = {}
    for u in root.iter(f"{_SM_NS}url"):
        loc = (u.findtext(f"{_SM_NS}loc") or "").strip()
        lastmod = u.findtext(f"{_SM_NS}lastmod")
        entries[loc] = lastmod.strip() if lastmod else None
    locs = set(entries)
    wanted = {base + p for p in ("/", "/services/", "/services/roof-repair/", "/blog/gutters/",
                                 "/contact/", "/about/", "/blog/gutters-&-downpipes/")}
    lastmods = [v for v in entries.values() if v is not None]
    return {
        "valid_xml_with_sitemap_namespace": root.tag == f"{_SM_NS}urlset" and bool(entries),
        "all_indexable_pages_listed": wanted <= locs,
        "redirecting_urls_replaced_by_targets": "http://www.example.org/services/" not in locs
        and base + "/services/roof-repair" not in locs
        and {base + "/services/", base + "/services/roof-repair/"} <= locs,
        "not_found_page_removed": base + "/blog/old-offer/" not in locs,
        "noindex_page_removed": base + "/thank-you/" not in locs,
        "tracking_parameter_url_replaced_by_canonical": base + "/blog/gutters/" in locs
        and not any("utm_" in loc for loc in locs),
        "all_locs_absolute_https": bool(locs) and all(loc.startswith(base + "/") for loc in locs),
        "all_lastmod_dates_valid": all(_W3C_DATE.match(v) for v in lastmods),
        "services_lastmod_kept_as_iso": (entries.get(base + "/services/") or "").startswith("2026-11-30"),
        "keep_valid_about_lastmod": (entries.get(base + "/about/") or "").startswith("2026-10-02"),
    }


CASES: list[Case] = [
    Case("c1", "robots.txt: fix to match the owner's intent", ROBOTS_PROMPT, check_robots),
    Case("c2", "Product JSON-LD: fix rejected markup", JSONLD_PROMPT, check_jsonld),
    Case("c3", "hreflang: fix the UK page's tags", HREFLANG_PROMPT, check_hreflang),
    Case("c4", "HTML head: page moved from staging gets no traffic", HEAD_PROMPT, check_head),
    Case("c5", "XML sitemap: unreadable and lists the wrong URLs", SITEMAP_PROMPT, check_sitemap),
]

BROKEN_FILES = {"c1": ROBOTS_BROKEN, "c2": JSONLD_BROKEN, "c3": HREFLANG_BROKEN,
                "c4": HEAD_BROKEN, "c5": SITEMAP_BROKEN}


def score(checks: Checks) -> float:
    return 100.0 * sum(checks.values()) / len(checks)
