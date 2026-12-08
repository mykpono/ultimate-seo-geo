#!/usr/bin/env python3
"""Shape-normalising helpers for JSON-LD.

`@type` may be a string or a list, and one `<script type="application/ld+json">`
block may hold a single object or a top-level array of them. Both shapes are
valid, both appear on real sites, and every audit script that assumed the single
form failed on the other — some by raising `TypeError`/`AttributeError`, the
more dangerous ones by silently reporting nothing and passing the page as clean.

Each script had grown its own copy of the same fix (`_type_names`, `_is_type`,
`_declares_type`, `_schema_nodes`). This is the one implementation they share,
so the next shape that needs handling is handled once.

Deliberately dependency-free, stdlib only: `faq_parity.py` and
`validate_schema.py` are regex/json by design and must not acquire a
BeautifulSoup dependency through the back door.

Note on scope: this module knows about JSON-LD *shapes*, plus the one piece of
schema.org taxonomy two scripts both need — the LocalBusiness subtype tree,
which is a fixed fact about the vocabulary rather than a judgement about it.
Which types are retired or no longer produce rich results is a judgement, moves
with Google's announcements, and stays in each script as a module-level
constant, pinned to `references/schema-types.md` by
`tests/test_schema_status_parity.py` (decision D-017).
"""

import re
from typing import List


# `type` may sit anywhere in the tag and is rarely the only attribute: Yoast
# emits class="yoast-schema-graph", Next.js and Shopify add id=, and some site
# builders put a data- attribute first. A pattern that wants `type` first finds
# nothing on those pages and reports them as having no schema at all.
_SCRIPT_BLOCK_RE = re.compile(
    r'<script\b[^>]*?\btype\s*=\s*["\']\s*application/ld\+json\s*["\'][^>]*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE,
)


def script_blocks(html: str) -> List[str]:
    """The raw text of every `<script type="application/ld+json">` block, in order.

    Every caller that counts blocks or parses them must use this one extractor,
    so the count and the validation can never disagree about what is on the page.
    """
    return _SCRIPT_BLOCK_RE.findall(html or "")


def soup_blocks(soup) -> List[str]:
    """script_blocks() for a caller that already holds a parsed page (a BeautifulSoup).

    Matches the type attribute case-insensitively, as script_blocks() does:
    find_all("script", type="application/ld+json") compares exactly and drops
    type="application/LD+json". Duck-typed, so this module still imports no bs4.
    """
    return [tag.string or "" for tag in soup.find_all("script")
            if str(tag.get("type") or "").strip().lower() == "application/ld+json"]


def without_script_blocks(html: str) -> str:
    """The page with every JSON-LD block removed, for scans of what the page itself shows.

    Same pattern as script_blocks(), so the two always agree on what a block is.
    """
    return _SCRIPT_BLOCK_RE.sub(" ", html or "")


def type_names(value) -> List[str]:
    """Return an `@type` value as a list of type strings.

    Accepts the string form, the list form, and anything else (returns empty).
    Non-string members of a list are dropped rather than coerced — an `@type`
    of `["Article", {"@id": "..."}]` yields `["Article"]`.
    """
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [v for v in value if isinstance(v, str)]
    return []


def is_type(node, wanted: str) -> bool:
    """True when `node` declares `wanted`, as a string or inside a list `@type`.

    `["WebPage", "FAQPage"]` is the ordinary shape for a page that is both, so
    an `!=` comparison against the raw value skips exactly the pages that carry
    the markup being looked for.
    """
    if not isinstance(node, dict):
        return False
    return wanted in type_names(node.get("@type"))


def nodes(data) -> list:
    """Every schema node carried by one parsed JSON-LD block.

    A block may hold a single object or a top-level array of objects. Calling
    `.get()` straight on the array form raises `AttributeError` and kills the
    parse for the whole page.

    An `@graph` container is expanded into its members: Yoast, Rank Math and
    most WordPress SEO plugins emit one block of the form
    `{"@context": ..., "@graph": [Organization, WebPage, Article, ...]}`, and
    treating the wrapper as the node yields a single typeless "Unknown" entry
    with every real type hidden behind it. The wrapper itself is kept (minus
    its `@graph`) only when it declares an `@type` of its own. Members inherit
    the wrapper's `@context` when they have none, so a has-context check does
    not fail on every graph member.
    """
    if isinstance(data, list):
        out = []
        for item in data:
            out.extend(nodes(item) if isinstance(item, dict) else [])
        return out
    if not isinstance(data, dict):
        return []
    graph = data.get("@graph")
    if not isinstance(graph, list):
        return [data]
    out = []
    if data.get("@type"):
        out.append({k: v for k, v in data.items() if k != "@graph"})
    context = data.get("@context")
    for member in graph:
        if not isinstance(member, dict):
            continue
        if context and "@context" not in member:
            member = {"@context": context, **member}
        out.extend(nodes(member))
    return out


def declares_type(html: str, wanted: str) -> bool:
    """True when raw HTML declares `wanted` as a JSON-LD `@type`, either shape.

    Matches `"@type": "LocalBusiness"` and `"@type": ["LocalBusiness", "Store"]`.
    For callers that scan raw HTML rather than parsed JSON; prefer `is_type()`
    where a parsed node is available.
    """
    escaped = re.escape(wanted)
    pattern = r'"@type"\s*:\s*(?:"%s"|\[[^\]]*"%s")' % (escaped, escaped)
    return bool(re.search(pattern, html or "", re.I))


# --- schema.org LocalBusiness hierarchy -------------------------------------
#
# A page marked up as `Restaurant` or `Dentist` *is* marked up as a
# LocalBusiness; schema.org's own guidance is to use the most specific subtype
# available. Matching the literal string "LocalBusiness" and nothing else told
# every correctly-marked-up local business, at high severity, to add the schema
# it already had.
#
# Grouped by parent to stay checkable against https://schema.org/LocalBusiness.
# Lowercase throughout: `@type` casing is conventional, not guaranteed.

_LOCAL_BUSINESS_TREE = {
    # Direct subtypes of LocalBusiness.
    "": (
        "localbusiness", "animalshelter", "archiveorganization",
        "automotivebusiness", "childcare", "dentist", "drycleaningorlaundry",
        "emergencyservice", "employmentagency", "entertainmentbusiness",
        "financialservice", "foodestablishment", "governmentoffice",
        "healthandbeautybusiness", "homeandconstructionbusiness",
        "internetcafe", "legalservice", "library", "lodgingbusiness",
        "medicalbusiness", "professionalservice", "radiostation",
        "realestateagent", "recyclingcenter", "selfstorage", "shoppingcenter",
        "sportsactivitylocation", "store", "televisionstation",
        "touristinformationcenter", "travelagency",
    ),
    "automotivebusiness": (
        "autobodyshop", "autodealer", "autopartsstore", "autorental",
        "autorepair", "autowash", "gasstation", "motorcycledealer",
        "motorcyclerepair",
    ),
    "emergencyservice": ("firestation", "hospital", "policestation"),
    "entertainmentbusiness": (
        "adultentertainment", "amusementpark", "artgallery", "casino",
        "comedyclub", "movietheater", "nightclub",
    ),
    "financialservice": (
        "accountingservice", "automatedteller", "bankorcreditunion",
        "insuranceagency",
    ),
    "foodestablishment": (
        "bakery", "barorpub", "brewery", "cafeorcoffeeshop", "distillery",
        "fastfoodrestaurant", "icecreamshop", "restaurant", "winery",
    ),
    "governmentoffice": ("postoffice",),
    "healthandbeautybusiness": (
        "beautysalon", "dayspa", "hairsalon", "healthclub", "nailsalon",
        "tattooparlor",
    ),
    "homeandconstructionbusiness": (
        "electrician", "generalcontractor", "housepainter", "hvacbusiness",
        "locksmith", "movingcompany", "plumber", "roofingcontractor",
    ),
    "legalservice": ("attorney", "notary"),
    "lodgingbusiness": (
        "bedandbreakfast", "campground", "hostel", "hotel", "motel", "resort",
        "skiresort",
    ),
    "medicalbusiness": (
        "communityhealth", "covidtestingfacility", "dermatology",
        "dietnutrition", "emergency", "geriatric", "gynecologic",
        "individualphysician", "medicalclinic", "midwifery", "nursing",
        "obstetric", "optician", "optometric", "otolaryngologic", "pediatric",
        "pharmacy", "physician", "physiciansoffice", "physiotherapy",
        "plasticsurgery", "podiatric", "primarycare", "psychiatric",
        "publichealth", "veterinarycare",
    ),
    "sportsactivitylocation": (
        "bowlingalley", "exercisegym", "golfcourse", "publicswimmingpool",
        "sportsclub", "stadiumorarena", "tenniscomplex",
    ),
    "store": (
        "bikestore", "bookstore", "clothingstore", "computerstore",
        "conveniencestore", "departmentstore", "electronicsstore", "florist",
        "furniturestore", "gardenstore", "grocerystore", "hardwarestore",
        "hobbyshop", "homegoodsstore", "jewelrystore", "liquorstore",
        "mensclothingstore", "mobilephonestore", "movierentalstore",
        "musicstore", "officeequipmentstore", "outletstore", "pawnshop",
        "petstore", "shoestore", "sportinggoodsstore", "tireshop", "toystore",
        "wholesalestore",
    ),
}

#: Every schema.org type that is a LocalBusiness or one of its subtypes,
#: lowercased. `Organization` is deliberately absent: it is LocalBusiness's
#: *parent*, and treating it as local would flag every company on the web.
LOCAL_BUSINESS_TYPES = frozenset(
    name for group in _LOCAL_BUSINESS_TREE.values() for name in group
)

#: Names that are *not* schema.org types but appear on real pages, mapped to
#: what the author meant. `maps_checker.py` matched all five before the taxonomy
#: moved here; keeping them means widening subtype coverage cannot narrow
#: anything. Held apart from LOCAL_BUSINESS_TYPES so the set above stays an
#: honest mirror of https://schema.org/LocalBusiness.
LOCAL_BUSINESS_ALIASES = {
    "autobody": "AutoBodyShop",
    "barorsalon": "BarOrPub",
    "cafe": "CafeOrCoffeeShop",
    "gym": "ExerciseGym",
    "selfstorge": "SelfStorage",
}

_LOCAL_BUSINESS_MATCH = LOCAL_BUSINESS_TYPES | frozenset(LOCAL_BUSINESS_ALIASES)

_TYPE_VALUE_RE = re.compile(r'"@type"\s*:\s*(?:"([^"]*)"|\[([^\]]*)\])', re.I)
_QUOTED_RE = re.compile(r'"([^"]*)"')


def declared_types(html: str) -> List[str]:
    """Every `@type` named in raw HTML, in document order, deduped case-insensitively.

    Reads both shapes — `"@type": "Restaurant"` and `"@type": ["WebPage",
    "Restaurant"]` — and returns the names as written, so callers can quote the
    site's own casing back at the user.
    """
    found, seen = [], set()
    for single, listed in _TYPE_VALUE_RE.findall(html or ""):
        for name in ([single] if single else _QUOTED_RE.findall(listed)):
            name = name.strip()
            key = name.lower()
            if key and key not in seen:
                seen.add(key)
                found.append(name)
    return found


def local_business_types_in(html: str) -> List[str]:
    """LocalBusiness types declared in raw HTML, most-specific-first is not implied.

    Empty for a publisher or SaaS page, which is what makes it safe to drive a
    "you are missing LocalBusiness schema" finding off.
    """
    return [t for t in declared_types(html) if t.lower() in _LOCAL_BUSINESS_MATCH]


def is_local_business(node) -> bool:
    """True when a parsed node declares LocalBusiness or any of its subtypes."""
    if not isinstance(node, dict):
        return False
    return any(t.lower() in _LOCAL_BUSINESS_MATCH for t in type_names(node.get("@type")))


# ---------------------------------------------------------------------------
# Entity links (Wikidata / Wikipedia) carried in sameAs, about and mentions
# ---------------------------------------------------------------------------

# A Wikidata *item* link names a Q-ID. Anything else under wikidata.org/wiki/ —
# a free-text title such as /wiki/BJs_Restaurant, a property (P31) or a lexeme
# (L1) — is not an entity identifier and disambiguates nothing.
_WIKIDATA_HOST_RE = re.compile(r"^https?://(?:www\.|m\.)?wikidata\.org/", re.I)
_WIKIDATA_ITEM_RE = re.compile(
    r"^https?://(?:www\.|m\.)?wikidata\.org/(?:wiki|entity)/(Q[1-9]\d*)/?(?:[#?].*)?$", re.I
)
_WIKIPEDIA_RE = re.compile(r"^https?://([a-z][a-z0-9-]{1,11})\.(?:m\.)?wikipedia\.org/wiki/([^#?]+)", re.I)

# Properties whose values name an entity. Values may be a URL string, a node
# with its own sameAs, or a list of either.
ENTITY_LINK_PROPERTIES = ("sameAs", "about", "mentions")


def is_wikidata_url(url) -> bool:
    return isinstance(url, str) and bool(_WIKIDATA_HOST_RE.match(url.strip()))


def wikidata_qid(url) -> "str | None":
    """The Q-ID of a Wikidata item URL, or None when the URL names no item."""
    if not isinstance(url, str):
        return None
    m = _WIKIDATA_ITEM_RE.match(url.strip())
    return m.group(1).upper() if m else None


def wikipedia_article(url) -> "tuple | None":
    """(language, title) of a Wikipedia article URL, else None."""
    if not isinstance(url, str):
        return None
    m = _WIKIPEDIA_RE.match(url.strip())
    return (m.group(1).lower(), m.group(2)) if m else None


def _as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def entity_links(data) -> list:
    """Every Wikidata or Wikipedia link in one parsed JSON-LD block.

    Walks nested nodes (an Organization's sameAs, a WebPage's about/mentions,
    a Person inside author) so a link is found wherever it sits. Each entry is
    {"url", "property", "node_type", "node_name", "node_id"}; links that sit in
    the same node share node_id, which lets a caller compare a node's Wikidata
    and Wikipedia links against each other.
    """
    out: list = []
    counter = [0]

    def walk(node, prop_hint=None):
        if isinstance(node, list):
            for item in node:
                walk(item, prop_hint)
            return
        if not isinstance(node, dict):
            return
        counter[0] += 1
        node_id = counter[0]
        types = type_names(node.get("@type"))
        name = node.get("name") if isinstance(node.get("name"), str) else ""
        for url in _as_list(node.get("sameAs")):
            if isinstance(url, str) and (is_wikidata_url(url) or wikipedia_article(url)):
                out.append({
                    "url": url.strip(), "property": prop_hint or "sameAs",
                    "node_type": types[0] if types else "", "node_name": name, "node_id": node_id,
                })
        for key, value in node.items():
            if key in ("sameAs", "@context"):
                continue
            if key in ("about", "mentions"):
                for item in _as_list(value):
                    if isinstance(item, str) and (is_wikidata_url(item) or wikipedia_article(item)):
                        counter[0] += 1
                        out.append({"url": item.strip(), "property": key, "node_type": "",
                                    "node_name": "", "node_id": counter[0]})
                    else:
                        walk(item, key)
            elif isinstance(value, (dict, list)):
                walk(value, prop_hint if key == "@graph" else None)

    walk(data)
    return out
