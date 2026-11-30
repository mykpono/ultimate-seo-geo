"""snippet_controls.py: robots directives that keep pages out of snippets and AI answers."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import snippet_controls as sc  # noqa: E402


def _page(url, metas=None, header=None, nosnippet=0):
    return {"url": url, "robots_metas": metas or {}, "x_robots_tag": header, "data_nosnippet": nosnippet}


def test_header_agent_prefix_applies_until_the_next_prefix():
    found = sc.parse_directives("googlebot: nosnippet, max-snippet:20, bingbot: noarchive", "X-Robots-Tag")
    assert [(d["agent"], d["directive"], d["value"]) for d in found] == [
        ("googlebot", "nosnippet", None), ("googlebot", "max-snippet", "20"), ("bingbot", "noarchive", None)]


def test_max_snippet_is_a_directive_not_an_agent():
    found = sc.parse_directives("max-snippet:0", "X-Robots-Tag")
    assert found == [{"source": "X-Robots-Tag", "agent": "all", "directive": "max-snippet", "value": "0"}]


def test_classify_maps_each_control():
    hits = sc.classify(sc.page_directives(
        {"robots": "index, follow, max-snippet:-1", "googlebot": "max-snippet:0", "bingbot": "noarchive, nocache"},
        "noai"))
    assert set(hits) == {"max-snippet:0", "noarchive", "nocache", "noai"}


def test_none_is_noindex_and_nosnippet():
    assert set(sc.classify(sc.parse_directives("none", "meta robots"))) == {"noindex", "nosnippet"}


def test_unlimited_and_long_snippets_are_fine():
    assert sc.classify(sc.parse_directives("max-snippet:-1, max-snippet:320", "meta robots")) == {}


def test_short_snippet_is_low():
    result = sc.analyze("https://ex.com/", _page("https://ex.com/", {"robots": "max-snippet:20"}))
    assert [i["code"] for i in result["issues"]] == ["ai_snippets.max-snippet-short"]
    assert result["issues"][0]["severity"] == "low"


def test_noindex_is_evidence_only():
    result = sc.analyze("https://ex.com/", _page("https://ex.com/", {"robots": "noindex"}))
    assert result["issues"] == [] and result["controls"]["noindex"]["pages"] == 1


def test_clean_page_has_no_findings():
    result = sc.analyze("https://ex.com/", _page("https://ex.com/", {"robots": "index, follow, max-image-preview:large"}))
    assert result["measured"] and result["issues"] == [] and result["source"] == "homepage"


def test_header_on_every_graph_page_is_sitewide():
    pages = [_page(f"https://ex.com/p{i}", header="nosnippet") for i in range(5)]
    result = sc.analyze("https://ex.com/", None, pages)
    (issue,) = result["issues"]
    assert issue["code"] == "ai_snippets.nosnippet" and issue["scope"] == "sitewide"
    assert (issue["pages_affected"], issue["pages_checked"]) == (5, 5)
    assert "server or CDN" in issue["evidence"]
    assert issue["severity"] == "medium"  # display-only checks never go above medium


def test_one_page_in_five_is_not_sitewide():
    pages = [_page("https://ex.com/a", {"robots": "nosnippet"})] + [_page(f"https://ex.com/p{i}") for i in range(4)]
    (issue,) = sc.analyze("https://ex.com/", None, pages)["issues"]
    assert "scope" not in issue and issue["urls"] == ["https://ex.com/a"]
    assert "(1 of 5 pages checked)" in issue["finding"]


def test_data_nosnippet_is_info():
    result = sc.analyze("https://ex.com/", _page("https://ex.com/", nosnippet=3))
    (issue,) = result["issues"]
    assert issue["severity"] == "info" and "3 element(s)" in issue["evidence"]


def test_html_facts_reads_every_robots_meta_case_insensitively():
    html = ('<html><head><meta name="ROBOTS" content="Index, NoSnippet">'
            '<meta name="googlebot" content="max-snippet:0"><meta name="description" content="x"></head>'
            '<body><p data-nosnippet>a</p><div data-nosnippet="true">b</div></body></html>')
    facts = sc.html_facts(html)
    assert facts == {"robots_metas": {"robots": "index, nosnippet", "googlebot": "max-snippet:0"}, "data_nosnippet": 2}


def test_file_input_marks_the_header_unmeasured():
    result = sc.analyze("https://ex.com/", {**sc.html_facts("<html></html>"), "x_robots_tag": None,
                                             "header_measured": False})
    assert result["header_measured"] is False and "X-Robots-Tag not measured" in result["notes"][0]


def test_graph_pages_without_the_new_fields_fall_back_to_the_homepage():
    old_graph = [{"url": "https://ex.com/a", "robots_meta": "nosnippet"}]  # pre-1.27 graph
    result = sc.analyze("https://ex.com/", _page("https://ex.com/"), old_graph)
    assert result["source"] == "homepage" and result["pages_checked"] == 1
