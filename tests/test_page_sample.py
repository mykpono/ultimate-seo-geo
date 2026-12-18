"""page_sample.py: page checks on up to three pages of each page type.

In an A/B eval (2026-12-08) the skill read only the homepage closely, so faults
planted on product, recipe, FAQ and about pages went unreported while plain
Claude, opening every page, found them. Each fixture below is one of those faults.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import generate_report as gr  # noqa: E402
import page_sample as ps  # noqa: E402
import site_graph  # noqa: E402

S = "https://ex.com"


def _ld(obj) -> str:
    return f'<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", **obj})}</script>'


def _html(body: str, head: str = "") -> str:
    return f"<html><head><title>t</title>{head}</head><body>{body}</body></html>"


DESC = '<meta name="description" content="A short description.">'


def _codes(faults):
    return {f["code"] for f in faults}


# --- schema against Google's rules and against the page --------------------------

def test_price_with_a_currency_symbol_is_flagged():
    html = _html("<h1>Saucepan</h1><p>$59.00</p>", _ld(
        {"@type": "Product", "name": "Saucepan", "offers": {"@type": "Offer", "price": "$59.00", "priceCurrency": "USD"}}))
    assert "offer_price_not_numeric" in _codes(ps.schema_faults(html, S))


def test_numeric_price_matching_the_page_is_clean():
    html = _html("<h1>Skillet</h1><p>Price: $89.00</p>", _ld(
        {"@type": "Product", "name": "Skillet", "offers": {"@type": "Offer", "price": "89.00", "priceCurrency": "USD",
                                                          "availability": "https://schema.org/InStock"}}))
    assert ps.schema_faults(html, S) == []


def test_in_stock_markup_on_a_sold_out_page():
    html = _html("<h1>Dutch oven</h1><p>$120</p><p>Sold out</p>", _ld(
        {"@type": "Product", "name": "Dutch oven",
         "offers": {"@type": "Offer", "price": 120, "priceCurrency": "USD", "availability": "https://schema.org/InStock"}}))
    assert "availability_contradicts_page" in _codes(ps.schema_faults(html, S))


def test_schema_price_that_no_visible_price_matches():
    html = _html("<h1>Whitening</h1><p>From $249 per session</p>", _ld(
        {"@type": "Service", "name": "Whitening", "offers": {"@type": "Offer", "price": "199", "priceCurrency": "USD"}}))
    assert "price_contradicts_page" in _codes(ps.schema_faults(html, S))


def test_rating_from_zero_reviews_and_self_serving_stars():
    product = _html("<h1>Pan</h1>", _ld({"@type": "Product", "name": "Pan",
                                          "aggregateRating": {"@type": "AggregateRating", "ratingValue": 4.8, "reviewCount": 0}}))
    assert "rating_without_reviews" in _codes(ps.schema_faults(product, S))
    dentist = _html("<h1>Reviews</h1>", _ld({"@type": "Dentist", "name": "Smile",
                                             "aggregateRating": {"@type": "AggregateRating", "ratingValue": 5, "reviewCount": 40}}))
    assert _codes(ps.schema_faults(dentist, S)) == {"self_serving_rating"}


def test_faq_answers_missing_from_the_page():
    faq = {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": "Does it hurt?",
                                               "acceptedAnswer": {"@type": "Answer", "text": "Never, we use numbing gel first."}}]}
    assert "faq_schema_not_on_page" in _codes(ps.schema_faults(_html("<h1>FAQ</h1><p>Call us.</p>", _ld(faq)), S))
    shown = _html("<h1>FAQ</h1><h2>Does it hurt?</h2><p>Never, we use numbing gel first.</p>", _ld(faq))
    assert ps.schema_faults(shown, S) == []


# --- the HTML -----------------------------------------------------------------

def test_html_faults():
    html = _html('<h1>Bread</h1><h1>Method</h1><img src="a.jpg"><img src="b.jpg" alt="">',
                 '<link rel="canonical" href="https://ex.com/about/"><link rel="canonical" href="https://ex.com/team/">'
                 + DESC)
    codes = _codes(ps.html_faults(html, S))
    assert codes == {"multiple_h1", "conflicting_canonicals", "images_without_alt"}
    alt = next(f for f in ps.html_faults(html, S) if f["code"] == "images_without_alt")
    assert alt["finding"].startswith("1 image")   # alt="" is a decorative image, not a fault



def test_long_title_and_description_on_a_sampled_page():
    """A live-site A/B run (2026-12-13): plain Claude listed a dozen titles over 60
    characters across the site; the skill checked the homepage title only."""
    long_t = "Balloon Decorations in San Francisco | Arches, Garlands | Balloon Bay"
    head = f'<title>{long_t}</title><meta name="description" content="{"x" * 170}">'
    html = f"<html><head>{head}</head><body><h1>B</h1></body></html>"
    faults = {f["code"]: f for f in ps.html_faults(html, S)}
    assert {"title_long", "description_long"} <= set(faults)
    assert faults["title_long"]["evidence"].startswith(f"{len(long_t)} chars")
    ok = '<html><head><title>Pricing | Balloon Bay</title><meta name="description" content="Short."></head><body></body></html>'
    assert not {"title_long", "description_long"} & _codes(ps.html_faults(ok, S))

# --- sampling and the run --------------------------------------------------------

def _page(url, **kw):
    page = {"url": url, "key": site_graph.page_key(url), "status": 200, "robots_meta": None, "x_robots_tag": None,
            "redirected": False, "final_url": url, "depth": 1, "out_links": [], "title": "", "h1": []}
    page.update(kw)
    return page


def test_pick_pages_takes_up_to_n_per_type_and_skips_noindex():
    pages = [_page(S + "/")] + [_page(f"{S}/products/p{i}/") for i in range(5)] + [
        _page(S + "/blog/a/"), _page(S + "/products/hidden/", x_robots_tag="noindex")]
    graph = {"pages": {p["key"]: p for p in pages}}
    sample = ps.pick_pages(graph, S + "/", per_type=3, max_pages=15)
    urls = [u for u, _ in sample]
    assert urls[0] == S + "/"
    assert sum("/products/" in u for u in urls) == 3
    assert S + "/products/hidden/" not in urls
    assert len(ps.pick_pages(graph, S + "/", per_type=3, max_pages=2)) == 2


def test_run_merges_one_fault_across_pages_and_skips_html_checks_on_the_audited_url():
    two_h1 = _html("<h1>a</h1><h1>b</h1>", DESC)
    graph = {"pages": {p["key"]: p for p in [_page(S + "/"), _page(S + "/x/"), _page(S + "/y/")]}}
    fetch = lambda url: {"status": 200, "html": two_h1}  # noqa: E731
    result = ps.run(S + "/", graph, per_type=3, max_pages=15, fetch=fetch)
    [issue] = result["issues"]
    assert issue["code"] == "multiple_h1" and issue["pages_affected"] == 2
    assert S + "/" not in issue["urls"]          # the report's own parse covers the audited URL
    assert [p["url"] for p in result["sample"]][0] == S + "/"


def test_a_page_that_fails_to_load_is_listed_not_checked():
    result = ps.run(S + "/", None, 3, 15, fetch=lambda url: {"status": 503, "html": "", "error": "HTTP 503"})
    assert result["pages_checked"] == 0 and result["pages"][0]["error"] == "HTTP 503"


# --- report wiring -----------------------------------------------------------------

def test_page_sample_is_display_only_and_skipped_by_quick():
    assert "page_sample" in gr.DISPLAY_ONLY_CHECKS and "page_sample" not in gr.CHECK_WEIGHTS
    assert "page_sample" in gr.QUICK_SKIPPED_CHECKS and "page_sample" in gr.CRAWL_CHECKS
    assert gr.CHECK_GROUP["page_sample"] == "schema" and gr.CHECK_LABELS["page_sample"]


def test_digest_lists_the_pages_to_open():
    summary = {"url": S + "/", "findings": [], "sampled_pages": [{"url": S + "/products/p1/", "page_type": "ecom_product"}]}
    digest = gr.build_digest(summary)
    assert "## Pages to open yourself" in digest and S + "/products/p1/ (ecom_product)" in digest
    assert "Pages to open yourself" not in gr.build_digest({"url": S + "/", "findings": []})



# --- checks added after the 2026-12-16 live-site A/B run -------------------------
# Plain Claude, reading pages itself, reported each of these on a live site; the
# skill's scripts had no check for them.

def _article(**kw):
    return _ld({"@type": "Article", "headline": "Same post", **kw})


def test_two_article_blocks_that_disagree_and_a_relative_image():
    html = _html("<h1>Post</h1>", DESC + _article(dateModified="2026-06-01", image="/img/a.png")
                 + _article(dateModified="2024-03-02", image="https://ex.com/img/a.png"))
    faults = {f["code"]: f for f in ps.schema_faults(html, S)}
    dup = faults["duplicate_schema_blocks"]
    assert dup["severity"] == "medium" and "dateModified" in dup["finding"] and "image" in dup["finding"]
    assert "image: /img/a.png" in faults["schema_relative_url"]["evidence"]
    one = _html("<h1>Post</h1>", _article(image="https://ex.com/a.png", url="#main"))
    assert not {"duplicate_schema_blocks", "schema_relative_url"} & _codes(ps.schema_faults(one, S))


def test_missing_description_and_og_url_that_is_not_the_canonical():
    head = '<link rel="canonical" href="https://ex.com/a/"><meta property="og:url" content="https://ex.com/b/">'
    assert {"description_missing", "og_url_not_canonical"} <= _codes(ps.html_faults(_html("<h1>A</h1>", head), S))
    same = DESC + '<link rel="canonical" href="https://ex.com/a/"><meta property="og:url" content="https://ex.com/a">'
    assert not {"description_missing", "og_url_not_canonical"} & _codes(ps.html_faults(_html("<h1>A</h1>", same), S))


def test_bulk_date_modified_across_sampled_pages():
    pages = [{"url": f"{S}/p{i}", "date_modified": "2026-06-14"} for i in range(5)] + [{"url": f"{S}/q", "date_modified": "2025-01-02"}]
    [issue] = ps.bulk_date_faults(pages)
    assert issue["code"] == "bulk_date_modified" and issue["finding"].startswith("5 of 6")
    varied = [{"url": f"{S}/p{i}", "date_modified": f"2026-0{1 + i}-10"} for i in range(6)]
    assert ps.bulk_date_faults(varied) == []


def test_same_main_text_at_two_self_canonical_urls():
    a = _page(S + "/post/", main_text_hash="h1", word_count=900, canonical=S + "/post/")
    b = _page(S + "/blog/post/", main_text_hash="h1", word_count=900, canonical=S + "/blog/post/")
    [issue] = ps.duplicate_text_faults({"pages": {a["key"]: a, b["key"]: b}})
    assert issue["code"] == "duplicate_main_text" and issue["pages_affected"] == 2
    b["canonical"] = S + "/post/"   # one copy points at the other: handled
    assert ps.duplicate_text_faults({"pages": {a["key"]: a, b["key"]: b}}) == []


def test_favicon_is_checked_where_the_homepage_declares_it():
    home = _html("<h1>H</h1>", '<link rel="icon" href="/static/icon.png">')
    seen = []
    def fetch(url):
        seen.append(url)
        return {"status": 404}
    [issue] = ps.favicon_faults(home, S + "/", fetch)
    assert seen == [S + "/static/icon.png"] and issue["code"] == "favicon_missing"
    assert ps.favicon_faults(home, S + "/", lambda u: {"status": 200}) == []
