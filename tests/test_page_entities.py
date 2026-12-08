"""page_entities.py: Wikidata/Wikipedia link checks and about/mentions proposals.

All network calls go through page_entities._api_get, replaced here by a fake
that answers from small in-memory tables, so the suite runs offline.
"""

import os
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import jsonld  # noqa: E402
import page_entities as pe  # noqa: E402
import validate_schema  # noqa: E402


# --- fake MediaWiki APIs --------------------------------------------------------------

ITEMS = {
    "Q42": {"label": "Douglas Adams", "aliases": ["Douglas Noël Adams"], "description": "British writer",
            "wiki": "https://en.wikipedia.org/wiki/Douglas_Adams"},
    "Q1004": {"label": "comic", "description": "creative work in which images and text convey information",
              "wiki": "https://en.wikipedia.org/wiki/Comics"},
    "Q7802": {"label": "bread", "description": "baked food made of flour, water and other ingredients",
              "wiki": "https://en.wikipedia.org/wiki/Bread"},
    "Q904": {"label": "sourdough", "description": "bread made with a fermented starter of flour and water",
             "wiki": "https://en.wikipedia.org/wiki/Sourdough"},
    "Q500": {"label": "Free", "description": "British rock band", "wiki": "https://en.wikipedia.org/wiki/Free_(band)"},
    "Q600": {"label": "fid", "description": "tool used in marine ropework", "wiki": "https://en.wikipedia.org/wiki/Fid"},
    "Q700": {"label": "Core Web Vitals", "description": "metrics that measure web page loading", "wiki": None},
    # The item behind a disambiguation page, given an on-topic description so
    # only the disambiguation check can keep it out.
    "Q9998": {"label": "Mercury", "description": "thermometer prices and readings",
              "wiki": "https://en.wikipedia.org/wiki/Mercury"},
    "Q800": {"label": "Acme Bakery", "description": "bakery", "wiki": "https://en.wikipedia.org/wiki/Acme_Bakery"},
}
REDIRECTED = {"Q1": "Q42"}  # Q1 merged into Q42

# Wikipedia title -> (target title, qid, disambiguation)
ARTICLES = {
    "Douglas Adams": ("Douglas Adams", "Q42", False),
    "Comics": ("Comics", "Q1004", False),
    "Bread": ("Bread", "Q7802", False),
    "Sourdough": ("Sourdough", "Q904", False),
    "Free": ("Free", "Q9999", True),            # disambiguation page
    "Fid": ("Fid", "Q600", False),
    "FID": ("Fid", "Q600", False),
    "Acme Bakery": ("Acme Bakery", "Q800", False),
    "Mercury": ("Mercury", "Q9998", True),
}


class FakeApi:
    def __init__(self, fail=False):
        self.fail = fail
        self.calls = []

    def __call__(self, url, params, timeout=10):
        self.calls.append((url, dict(params)))
        if self.fail:
            raise OSError("network down")
        action = params["action"]
        if action == "wbgetentities":
            entities, redirects = {}, []
            for qid in params["ids"].split("|"):
                target = REDIRECTED.get(qid, qid)
                if target != qid:
                    redirects.append({"from": qid, "to": target})
                item = ITEMS.get(target)
                if not item:
                    entities[qid] = {"id": qid, "missing": ""}
                    continue
                ent = {"id": target, "labels": {"mul": {"value": item["label"]}},
                       "aliases": {"en": [{"value": a} for a in item.get("aliases", [])]},
                       "descriptions": {"en": {"value": item["description"]}}, "sitelinks": {}}
                if item["wiki"]:
                    ent["sitelinks"]["enwiki"] = {"url": item["wiki"]}
                entities[target] = ent
            out = {"entities": entities}
            if redirects:
                out["redirects"] = redirects
            return out
        if action == "query":
            pages, redirects, n = {}, [], -1
            for title in params["titles"].split("|"):
                hit = ARTICLES.get(title)
                if not hit:
                    pages[str(n)] = {"title": title, "missing": ""}
                    n -= 1
                    continue
                target, qid, disamb = hit
                if target != title:
                    redirects.append({"from": title, "to": target})
                props = {"wikibase_item": qid}
                if disamb:
                    props["disambiguation"] = ""
                pages[qid] = {"title": target, "pageprops": props}
            return {"query": {"pages": pages, "redirects": redirects}}
        if action == "wbsearchentities":
            term = params["search"].lower()
            return {"search": [{"id": q, "label": it["label"], "description": it["description"],
                                "match": {"type": "label", "text": it["label"]}}
                               for q, it in ITEMS.items() if it["label"].lower() == term]}
        raise AssertionError(f"unexpected call {params}")


@pytest.fixture
def api(monkeypatch):
    fake = FakeApi()
    monkeypatch.setattr(pe, "_api_get", fake)
    return fake


def _page(jsonld_text="", title="", body=""):
    script = f'<script type="application/ld+json">{jsonld_text}</script>' if jsonld_text else ""
    return f"<html><head><title>{title}</title>{script}</head><body><main>{body}</main></body></html>"


# --- jsonld helpers ---------------------------------------------------------------------

@pytest.mark.parametrize("url,qid", [
    ("https://www.wikidata.org/wiki/Q42", "Q42"),
    ("http://wikidata.org/entity/Q42", "Q42"),
    ("https://m.wikidata.org/wiki/Q42#sitelinks", "Q42"),
    ("https://www.wikidata.org/wiki/BJs_Restaurant", None),
    ("https://www.wikidata.org/wiki/Property:P31", None),
    ("https://www.wikidata.org/wiki/Q0", None),
    ("https://example.com/wiki/Q42", None),
])
def test_wikidata_qid(url, qid):
    assert jsonld.wikidata_qid(url) == qid


def test_entity_links_walks_graph_about_and_mentions():
    data = {"@context": "https://schema.org", "@graph": [
        {"@type": "Organization", "name": "Acme", "sameAs": ["https://www.wikidata.org/wiki/Q800",
                                                               "https://twitter.com/acme"]},
        {"@type": "WebPage", "about": {"@type": "Thing", "name": "Bread",
                                       "sameAs": "https://en.wikipedia.org/wiki/Bread"},
         "mentions": ["https://www.wikidata.org/wiki/Q904"]},
    ]}
    links = jsonld.entity_links(data)
    assert {(l["url"].rsplit("/", 1)[1], l["property"]) for l in links} == {
        ("Q800", "sameAs"), ("Bread", "about"), ("Q904", "mentions")}
    assert all("twitter" not in l["url"] for l in links)


# --- validate_schema: offline format check ----------------------------------------------

def test_validate_schema_flags_wikidata_link_without_qid():
    html = _page('{"@context":"https://schema.org","@type":"Place","name":"AT&T Stadium",'
                 '"sameAs":"https://www.wikidata.org/wiki/BJs_Restaurant"}')
    errors = validate_schema.validate_jsonld(html)
    assert len(errors) == 1 and "names no item" in errors[0]
    assert not validate_schema._is_critical(errors[0])


def test_validate_schema_accepts_item_links():
    html = _page('{"@context":"https://schema.org","@type":"Organization","name":"Acme",'
                 '"sameAs":["https://www.wikidata.org/wiki/Q800"]}')
    assert validate_schema.validate_jsonld(html) == []


# --- link checks ------------------------------------------------------------------------

def _codes(report):
    return sorted(i["code"] for i in report["issues"])


def test_link_checks_find_each_defect(api):
    html = _page("""{"@context":"https://schema.org","@graph":[
      {"@type":"Organization","name":"Acme Bakery","sameAs":["https://www.wikidata.org/wiki/Acme_Bakery",
                                                       "https://www.wikidata.org/wiki/Q123456"]},
      {"@type":"Person","name":"Douglas Adams","sameAs":["https://www.wikidata.org/wiki/Q42",
                                                     "https://en.wikipedia.org/wiki/Comics"]},
      {"@type":"Person","name":"Doug","sameAs":"https://www.wikidata.org/wiki/Q1"},
      {"@type":"Place","name":"AT&T Stadium","sameAs":"https://www.wikidata.org/wiki/Q1004"},
      {"@type":"Thing","name":"Mercury","sameAs":"https://en.wikipedia.org/wiki/Mercury"},
      {"@type":"Thing","name":"Ghost","sameAs":"https://en.wikipedia.org/wiki/No_Such_Article"}]}""")
    report = pe.analyze_html(html, check_only=True)
    assert _codes(report) == sorted([
        "entity.wikidata_not_item", "entity.wikidata_missing", "entity.sameas_mismatch",
        "entity.wikidata_redirect", "entity.name_mismatch", "entity.wikipedia_disambiguation",
        "entity.wikipedia_missing",
    ])
    assert all(i["scored"] is False for i in report["issues"])
    assert report["lookup_errors"] == []
    assert "proposed" not in report


def test_matching_pair_and_alias_are_clean(api):
    html = _page("""{"@context":"https://schema.org","@type":"Person","name":"Douglas Noël Adams",
      "sameAs":["https://www.wikidata.org/wiki/Q42","https://en.wikipedia.org/wiki/Douglas_Adams"]}""")
    report = pe.analyze_html(html, check_only=True)
    assert report["issues"] == []
    assert {c["status"] for c in report["link_checks"]} == {"ok"}


def test_lookup_failure_is_not_measured_not_clean(monkeypatch):
    monkeypatch.setattr(pe, "_api_get", FakeApi(fail=True))
    html = _page('{"@context":"https://schema.org","@type":"Organization","name":"Acme",'
                 '"sameAs":["https://www.wikidata.org/wiki/Q42","https://www.wikidata.org/wiki/Acme"]}')
    report = pe.analyze_html(html, check_only=True)
    statuses = {c["url"].rsplit("/", 1)[1]: c["status"] for c in report["link_checks"]}
    assert statuses == {"Q42": "not_measured", "Acme": "not_item"}  # format check needs no network
    assert report["lookup_errors"] and "network down" in report["lookup_errors"][0]
    assert report["summary"]["links_checked"] == 1


def test_wikipedia_host_comes_from_a_validated_language_code():
    with pytest.raises(ValueError):
        pe._wikipedia_api("evil.example/x?")
    assert pe._wikipedia_api("de") == "https://de.wikipedia.org/w/api.php"


def test_invalid_lang_is_an_error_not_a_request(api):
    report = pe.analyze_html(_page(title="Bread"), lang="../x")
    assert "invalid --lang" in report["error"] and api.calls == []


# --- proposals --------------------------------------------------------------------------

BREAD_BODY = (
    "Sourdough is bread made with flour and water. Bake the bread in a hot oven. "
    "The bread needs flour, water and time; other ingredients are optional. "
    "We listened to Free while baking. Free shipping on Free orders. "
    "FID FID FID values. Acme Bakery sells sourdough. "
)


def test_propose_about_from_title_and_mentions_from_body(api):
    html = _page(title="Sourdough | Acme Bakery", body=f"<h1>Sourdough</h1><h2>Bread</h2><p>{BREAD_BODY}</p>")
    report = pe.analyze_html(html, page_url="https://acmebakery.example/sourdough")
    proposed = report["proposed"]
    assert [e["qid"] for e in proposed["about"]] == ["Q904"]
    mention_ids = [e["qid"] for e in proposed["mentions"]]
    assert "Q7802" in mention_ids
    # Disambiguation page, off-topic one-word match, and the site's own name never appear.
    assert not {"Q9999", "Q500", "Q600", "Q800"} & set(mention_ids)
    snippet = report["jsonld_snippet"]
    assert snippet["@type"] == "WebPage" and snippet["@id"] == "https://acmebakery.example/sourdough#webpage"
    assert snippet["about"][0]["sameAs"] == ["https://www.wikidata.org/wiki/Q904",
                                             "https://en.wikipedia.org/wiki/Sourdough"]
    assert "entity.about_mentions_absent" in _codes(report)


def test_already_marked_up_entities_are_not_proposed_again(api):
    marked = ('{"@context":"https://schema.org","@type":"WebPage",'
              '"about":{"@type":"Thing","name":"sourdough","sameAs":"https://www.wikidata.org/wiki/Q904"}}')
    html = _page(marked, title="Sourdough", body=f"<h2>Bread</h2><p>{BREAD_BODY}</p>")
    report = pe.analyze_html(html)
    assert report["proposed"]["about"][0]["already_marked_up"] is True
    assert "about" not in (report["jsonld_snippet"] or {})
    assert "entity.about_mentions_absent" not in _codes(report)


def test_niche_topic_without_article_comes_from_exact_wikidata_label(api):
    html = _page(title="Core Web Vitals explained",
                 body="<h1>Core Web Vitals</h1><p>Core Web Vitals measure web page loading. "
                      "Core Web Vitals matter.</p>")
    report = pe.analyze_html(html)
    about = report["proposed"]["about"]
    assert about and about[0]["qid"] == "Q700" and about[0]["wikipedia"] is None
    assert about[0]["match_type"] == "wikidata_label"
    assert report["jsonld_snippet"]["about"][0]["sameAs"] == "https://www.wikidata.org/wiki/Q700"


def test_apostrophe_words_are_not_candidates():
    ranked, _site, _vocab = pe.collect_candidates(_page(title="It's here", body="<p>It's It's It's</p>"), [])
    assert all("it s" != c["key"] for c in ranked)


def test_rate_limited_request_is_retried(monkeypatch):
    import io
    import urllib.error

    attempts = []

    def fake_urlopen(req, timeout=10):
        attempts.append(req.full_url)
        if len(attempts) == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {"Retry-After": "0"}, None)
        return io.BytesIO(b'{"ok": 1}')

    monkeypatch.setattr(pe.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(pe.time, "sleep", lambda s: None)
    assert pe._api_get(pe.WIKIDATA_API, {"action": "x"}) == {"ok": 1}
    assert len(attempts) == 2
    assert "UltimateSEO" in pe.USER_AGENT


def test_disambiguation_page_is_never_proposed(api):
    html = _page(title="Mercury thermometer prices",
                 body="<h1>Mercury</h1><p>Thermometer prices and readings. Mercury readings.</p>")
    report = pe.analyze_html(html)
    ids = [e["qid"] for e in report["proposed"]["about"] + report["proposed"]["mentions"]]
    assert "Q9998" not in ids
