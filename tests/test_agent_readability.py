"""agent_readability.py and site_graph.unnamed_controls: controls AI agents cannot identify."""

import os
import sys

from bs4 import BeautifulSoup

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import agent_readability as ar  # noqa: E402
import site_graph  # noqa: E402


def _unnamed(html):
    return site_graph.unnamed_controls(BeautifulSoup(html, "html.parser"))


def test_named_controls_pass():
    html = """
    <button>Search</button>
    <button aria-label="Close"><svg></svg></button>
    <button><svg><title>Menu</title></svg></button>
    <span id="lbl">Email</span><input type="email" aria-labelledby="lbl">
    <label for="q">Query</label><input id="q">
    <label>Name <input type="text"></label>
    <input type="search" placeholder="Search docs">
    <input type="submit">
    <input type="image" src="go.png" alt="Go">
    <a href="/"><img src="logo.png" alt="Acme home"></a>
    <a href="/x" title="Twitter"><i class="icon"></i></a>
    <select aria-label="Country"><option>UK</option></select>
    """
    assert _unnamed(html) == []


def test_icon_only_controls_and_bare_fields_are_found():
    html = """
    <button class="hamburger"><svg viewBox="0 0 10 10"><path d="M0"/></svg></button>
    <a href="/cart"><i class="icon-cart"></i></a>
    <input type="text" name="email">
    <input type="button">
    <textarea></textarea>
    """
    kinds = [c["kind"] for c in _unnamed(html)]
    assert kinds == ["button", "link", "field", "button", "field"]


def test_hidden_controls_are_skipped():
    html = """
    <input type="hidden" name="csrf">
    <div hidden><button></button></div>
    <div aria-hidden="true"><a href="/x"></a></div>
    <button style="display: none"></button>
    <noscript><a href="/no-js"></a></noscript>
    <a name="anchor-target"></a>
    """
    assert _unnamed(html) == []


def test_role_button_on_a_link_is_a_button():
    assert [c["kind"] for c in _unnamed('<a href="#" role="button"><svg></svg></a>')] == ["button"]


def test_homepage_findings_carry_counts_and_an_excerpt():
    result = ar.analyze('<button class="x"><svg></svg></button>', "https://ex.com/")
    (issue,) = result["issues"]
    assert issue["code"] == "agent_readability.unnamed-button" and issue["severity"] == "medium"
    assert issue["url"] == "https://ex.com/" and issue["excerpt"].startswith("<button")
    assert result["counts"] == {"button": 1, "field": 0, "link": 0}


def test_unnamed_links_alone_are_low():
    (issue,) = ar.analyze('<a href="/a"></a><a href="/b"></a>', "https://ex.com/")["issues"]
    assert issue["severity"] == "low" and issue["finding"].startswith("2 links")


def test_clean_page_has_no_issues():
    assert ar.analyze("<button>OK</button>", "https://ex.com/")["issues"] == []


def test_graph_counts_decide_sitewide():
    pages = [{"url": f"https://ex.com/p{i}", "unnamed_controls": {"button": 1, "link": 0, "field": 0}}
             for i in range(4)] + [{"url": "https://ex.com/clean", "unnamed_controls": {"button": 0, "link": 0, "field": 0}}]
    result = ar.analyze('<button><svg></svg></button>', "https://ex.com/", pages)
    (issue,) = result["issues"]
    assert issue["scope"] == "sitewide" and (issue["pages_affected"], issue["pages_checked"]) == (4, 5)
    assert "on 4 of 5 pages checked" in issue["finding"]


def test_site_graph_page_records_the_new_fields():
    html = ('<html><head><meta name="robots" content="nosnippet"><meta name="bingbot" content="noarchive"></head>'
            '<body><button></button><p data-nosnippet>x</p><a href="/a">A</a></body></html>')
    page = site_graph.extract_page(html, "https://ex.com/", "ex.com")
    assert page["robots_metas"] == {"robots": "nosnippet", "bingbot": "noarchive"}
    assert page["data_nosnippet"] == 1
    assert page["unnamed_controls"] == {"button": 1, "link": 0, "field": 0}


# --- real cases from live runs, 2026-11-30 ---------------------------------------

def test_css_hidden_rel_me_link_is_not_a_control():
    # A publisher's Mastodon verification link: <a class="hidden" rel="me"></a>.
    assert _unnamed('<a class="hidden" href="https://mastodon.social/@x" rel="me"></a>') == []
    assert _unnamed('<a href="https://mastodon.social/@x" rel="me"></a>') == []
    assert _unnamed('<div class="d-none"><button></button></div>') == []


def test_image_named_by_aria_label_names_its_link():
    # A news homepage's card link: the image carries aria-label, alt is empty.
    html = '<a href="/story"><div><img aria-label="image unavailable" src="p.png"><img alt="" src="s.jpg"></div></a>'
    assert _unnamed(html) == []


def test_linked_image_without_alt_is_still_unnamed():
    # An encyclopedia's file link: <a><img></a> with no alt at all.
    assert [c["kind"] for c in _unnamed('<a href="/File:x.jpg"><img src="x.jpg" width="250"></a>')] == ["link"]


def test_logo_link_with_only_an_aria_hidden_svg_is_unnamed():
    assert [c["kind"] for c in _unnamed('<a href="/"><div><svg aria-hidden="true"><path d="M0"/></svg></div></a>')] == ["link"]
