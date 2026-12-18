"""decision_content.py: decision content on commercial pages, display-only.

The fixtures are small pages shaped like the real ones the patterns were tuned
on: shop category grids, product pages, "X vs Y" pages and best-of articles.
"""

import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import decision_content as dc  # noqa: E402

FILLER = "<p>" + "Our range is built to last and ships free on orders over fifty dollars. " * 4 + "</p>"


def page(body: str, h1: str = "Blenders", head: str = "", lang: str = "en") -> str:
    return (f'<html lang="{lang}"><head><title>t</title>{head}</head><body><nav><strong>Top picks</strong> <a href="/">Home</a></nav>'
            f"<main><h1>{h1}</h1>{FILLER}{body}</main></body></html>")


GRID = "<ul><li>Acme Blend 500</li><li>Acme Blend 700</li><li>Acme Mini</li></ul>"
DECISION_BLOCK = """
<h2>Top picks</h2><p>Acme Blend 700 for most kitchens, Acme Mini for one person.</p>
<h2>How to choose a blender</h2><p>Start with jar size, then motor power, then noise.</p>
<h3>Best for small kitchens</h3><p>The Acme Mini takes a third of the counter space.</p>
"""
CATEGORY_URL = "https://shop.example/collections/blenders"


# --- page kind ---------------------------------------------------------------------------------


@pytest.mark.parametrize("url, h1, head, expected", [
    ("https://shop.example/collections/blenders", "Blenders", "", ("category", "url")),
    ("https://shop.example/products/acme-blend-700", "Acme Blend 700", "", ("product", "url")),
    ("https://app.example/vs/rival", "Example and Rival", "", ("comparison", "url")),
    ("https://app.example/compare-against/example-vs-rival", "Moving beyond Rival", "", ("comparison", "url")),
    ("https://app.example/rival-alternatives", "Other tools", "", ("comparison", "url")),
    ("https://mag.example/reviews/best-blenders", "Our favourite blenders", "", ("best_of", "url")),
    ("https://mag.example/a1", "Example vs Rival: an honest look", "", ("comparison", "h1")),
    ("https://mag.example/a2", "The best blenders this year", "", ("best_of", "h1")),
    ("https://mag.example/a3", "What's the best blender to buy?", "", ("best_of", "h1")),
    ("https://shop.example/x", "Blenders",
     '<script type="application/ld+json">{"@type": "CollectionPage"}</script>', ("category", "schema")),
    ("https://shop.example/y", "Acme Blend 700",
     '<script type="application/ld+json">{"@type": ["Product", "Thing"]}</script>', ("product", "schema")),
    ("https://mag.example/about", "About us", "", (None, None)),
    ("https://mag.example/bestiary", "Bestiary of blenders", "", (None, None)),
])
def test_page_kind(url, h1, head, expected):
    assert dc.detect_kind(page("", h1=h1, head=head), url, h1) == expected


def test_requested_url_names_the_kind_when_the_final_url_does_not():
    assert dc.detect_kind("", "https://app.example/compare/rival", "Moving on",
                          requested_url="https://app.example/example-vs-rival") == ("comparison", "url")


def test_other_pages_are_not_applicable():
    report = dc.analyze_html(page(DECISION_BLOCK, h1="About us"), "https://mag.example/about")

    assert report["applicable"] is False and report["issues"] == []
    assert "--type" in report["reason"]


def test_type_flag_overrides_detection():
    report = dc.analyze_html(page(GRID, h1="About us"), "https://mag.example/about", kind="category")

    assert report["applicable"] is True and report["kind_source"] == "flag"


# --- signals -----------------------------------------------------------------------------------


def test_bare_category_grid_misses_all_three():
    report = dc.analyze_html(page(GRID), CATEGORY_URL)

    assert report["missing"] == ["named_picks", "how_to_choose", "who_its_for"]
    [issue] = report["issues"]
    assert issue["severity"] == "low"
    assert issue["finding"] == ("No named top picks, how-to-choose criteria or statement of who each option suits "
                                "found on this category page")
    assert "none of the five" in issue["evidence"]


def test_category_with_a_decision_block_has_no_finding():
    report = dc.analyze_html(page(GRID + DECISION_BLOCK), CATEGORY_URL)

    assert report["missing"] == [] and report["issues"] == []
    assert report["signals"]["named_picks"]["evidence"] == ["Top picks"]
    assert report["signals"]["who_its_for"]["evidence"] == ["Best for small kitchens"]


def test_navigation_labels_do_not_count():
    # page() puts "Top picks" in <nav>; a bare grid must still miss named picks.
    assert dc.analyze_html(page(GRID), CATEGORY_URL)["signals"]["named_picks"]["present"] is False


def test_pros_need_cons():
    one_sided = dc.analyze_html(page("<h3>Pros</h3><ul><li>Quiet</li></ul>"), kind="best_of")
    both = dc.analyze_html(page("<h3>Pros</h3><ul><li>Quiet</li></ul><h3>Cons</h3><ul><li>Small jar</li></ul>"),
                           kind="best_of")

    assert one_sided["signals"]["pros_cons"]["present"] is False
    assert "Only the positive side" in one_sided["signals"]["pros_cons"]["note"]
    assert "Only the positive side" in one_sided["issues"][0]["evidence"]
    assert both["signals"]["pros_cons"]["present"] is True


def test_pros_meaning_professionals_is_not_pros_and_cons():
    report = dc.analyze_html(page("<h2>Built for pros</h2><p>Used in commercial kitchens.</p>"), kind="best_of")

    assert report["signals"]["pros_cons"]["present"] is False


@pytest.mark.parametrize("body, signal", [
    ("<h2>What makes the best blender?</h2>", "how_to_choose"),
    ("<h2>How we test blenders</h2>", "how_to_choose"),
    ("<h2>Blender buying guide</h2>", "how_to_choose"),
    ("<p><strong>Reasons to buy</strong></p><p><strong>Reasons to avoid</strong></p>", "pros_cons"),
    ("<h3>What we like</h3><h3>What we don't like</h3>", "pros_cons"),
    ("<h2>When to choose Example vs Rival</h2>", "who_its_for"),
    ("<p><b>Who is it best for:</b> smoothie drinkers.</p>", "who_its_for"),
    ("<h3>Best blender for soups</h3>", "who_its_for"),
    ("<p>The Mini is not ideal for families of four, who will need the larger jar.</p>", "who_its_for"),
    ("<h2>Best overall</h2>", "named_picks"),
    ("<h2>The best blenders at a glance</h2>", "named_picks"),
])
def test_wording_seen_on_real_pages(body, signal):
    report = dc.analyze_html(page(body), kind="best_of")

    assert report["signals"][signal]["present"] is True


def test_loose_sales_phrases_in_running_text_do_not_count():
    report = dc.analyze_html(page("<p>This blender is great for any occasion and perfect for gifting.</p>"),
                             "https://shop.example/products/acme-blend-700")

    assert report["missing"] == ["who_its_for"]
    assert report["issues"][0]["finding"] == "No statement of who the product suits found on this product page"


def test_product_pages_are_not_asked_for_cons():
    assert dc.EXPECTED["product"] == ("who_its_for",)


TABLE = ("<table><tr><th>Feature</th><th>Example</th><th>Rival</th></tr>"
         "<tr><td>Price</td><td>$10</td><td>$12</td></tr><tr><td>Seats</td><td>5</td><td>3</td></tr></table>")


def test_comparison_table_needs_three_columns_and_two_rows():
    two_columns = "<table><tr><th>Spec</th><th>Value</th></tr><tr><td>a</td><td>b</td></tr><tr><td>c</td><td>d</td></tr></table>"
    url = "https://app.example/vs/rival"

    assert dc.analyze_html(page(TABLE), url)["signals"]["comparison_table"]["evidence"] == ["table, 3 columns x 2 rows"]
    assert dc.analyze_html(page(two_columns), url)["signals"]["comparison_table"]["present"] is False


def test_comparison_page_expectations():
    report = dc.analyze_html(page(TABLE), "https://app.example/vs/rival")

    assert report["missing"] == ["pros_cons", "who_its_for"]
    assert "Found: comparison table." in report["issues"][0]["evidence"]


# --- limits ------------------------------------------------------------------------------------


def test_other_languages_are_skipped():
    report = dc.analyze_html(page(GRID, lang="de-DE"), CATEGORY_URL)

    assert report["applicable"] is False and 'lang="de-de"' in report["reason"]


def test_empty_shell_points_to_render():
    html = '<html lang="en"><body><main><h1>Blenders</h1><div id="app"></div></main></body></html>'
    report = dc.analyze_html(html, CATEGORY_URL)

    assert report["applicable"] is False and "--render" in report["reason"]


def test_never_scored_and_never_above_low():
    for body in ("", GRID, TABLE):
        for kind in dc.KINDS:
            report = dc.analyze_html(page(body), kind=kind)
            assert report["scored"] is False and "score" not in report
            assert all(i["severity"] == "low" for i in report["issues"])


def test_every_kind_has_expectations_and_a_fix():
    assert set(dc.EXPECTED) == set(dc.KINDS) == set(dc.FIXES) == set(dc.KIND_NAMES)
    assert all(s in dc.SIGNALS for names in dc.EXPECTED.values() for s in names)


# --- CLI ---------------------------------------------------------------------------------------


def _run(*args):
    return subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "decision_content.py"), *args],
                          capture_output=True, text=True)


def test_cli_on_a_saved_file(tmp_path):
    saved = tmp_path / "page.html"
    saved.write_text(page(GRID), encoding="utf-8")
    out = _run("--file", str(saved), "--page-url", CATEGORY_URL, "--json")

    assert out.returncode == 0
    report = json.loads(out.stdout)
    assert report["page_kind"] == "category" and len(report["issues"]) == 1


def test_cli_text_output(tmp_path):
    saved = tmp_path / "page.html"
    saved.write_text(page(GRID + DECISION_BLOCK), encoding="utf-8")
    out = _run("--file", str(saved), "--type", "category")

    assert out.returncode == 0
    assert "named_picks (expected): found: Top picks" in out.stdout


def test_cli_requires_input():
    assert _run().returncode == 2
