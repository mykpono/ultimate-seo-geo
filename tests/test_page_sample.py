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
                 '<link rel="canonical" href="https://ex.com/about/"><link rel="canonical" href="https://ex.com/team/">')
    codes = _codes(ps.html_faults(html, S))
    assert codes == {"multiple_h1", "conflicting_canonicals", "images_without_alt"}
    alt = next(f for f in ps.html_faults(html, S) if f["code"] == "images_without_alt")
    assert alt["finding"].startswith("1 image")   # alt="" is a decorative image, not a fault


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
    two_h1 = _html("<h1>a</h1><h1>b</h1>")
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
