"""mobile_view.py: what a phone-sized render shows, judged without a browser.

The browser only collects measurements; every judgement is a pure function.
These tests pin what the check must not do: call a link in a sentence a small
tap target, flag a lone small button, report sizes from a page with no viewport
tag, report a parity gap that showed on one load only, pass when it could not
render, or move the Health Score.
"""

import os
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import generate_report as gr  # noqa: E402
import mobile_view as mv  # noqa: E402

URL = "https://ex.com/"


def _raw(**over):
    raw = {
        "inner_width": 390, "scroll_width": 390, "viewport_meta": "width=device-width, initial-scale=1",
        "offenders": [], "targets": [], "text_sizes": {"16": 900, "14": 100}, "text_chars": 1000,
        "dom_words": 800, "visible_words": 700, "headings": 10, "h1": ["Title"],
        "internal_links": [f"https://ex.com/p{i}" for i in range(20)], "jsonld_types": ["Organization", "WebSite"],
        "title": "Ex", "canonical": URL, "robots": None, "status": 200, "final_url": URL,
    }
    raw.update(over)
    return raw


def _t(x, y, w, h, inline=False, text="link"):
    return {"el": "a", "text": text, "x": x, "y": y, "w": w, "h": h, "inline": inline}


def _codes(mobile, desktop=None):
    result = mv.analyse({"pages": [(URL, mobile, desktop)], "error": None})
    return [i["code"] for i in result["issues"]], result


# --- viewport ---------------------------------------------------------------------------

def test_viewport_meta_is_parsed():
    assert mv.parse_viewport("width=device-width, initial-scale=1")["problems"] == []
    assert mv.parse_viewport(None)["problems"] == ["missing"]
    assert mv.parse_viewport("width=1024")["problems"] == ["fixed_width"]
    assert mv.parse_viewport("width=device-width, user-scalable=no")["problems"] == ["blocks_zoom"]
    assert mv.parse_viewport("width=device-width, maximum-scale=1")["problems"] == ["blocks_zoom"]
    assert mv.parse_viewport("width=device-width, maximum-scale=5.0, user-scalable=yes")["problems"] == []
    assert mv.parse_viewport("initial-scale=1")["problems"] == []


def test_a_clean_page_raises_nothing():
    codes, result = _codes(_raw(), _raw())
    assert codes == [] and result["measured"] and result["pages_checked"] == 1


def test_missing_viewport_is_the_only_finding_on_a_shrunk_page():
    # Laid out 980px wide: sizes are in desktop px, so tap and text findings would mislead.
    tiny = [_t(0, i * 12, 30, 10) for i in range(20)]
    codes, _ = _codes(_raw(viewport_meta=None, inner_width=980, scroll_width=980, targets=tiny,
                           text_sizes={"9": 1000}, text_chars=1000))
    assert codes == ["mobile_view.viewport-missing"]


def test_zoom_block_is_low_and_says_it_is_not_a_ranking_signal():
    _, result = _codes(_raw(viewport_meta="width=device-width, initial-scale=1, user-scalable=no"))
    (issue,) = result["issues"]
    assert issue["code"] == "mobile_view.viewport-blocks-zoom" and issue["severity"] == "low"
    assert "Not a ranking signal" in issue["impact"]


# --- overflow ---------------------------------------------------------------------------

def test_sideways_scroll_names_the_widest_element():
    _, result = _codes(_raw(scroll_width=640, offenders=[{"el": "table.pricing", "right": 640, "width": 620}]))
    (issue,) = result["issues"]
    assert issue["code"] == "mobile_view.horizontal-overflow"
    assert "250px wider" in issue["finding"] and "table.pricing" in issue["evidence"]


def test_one_pixel_of_rounding_is_not_overflow():
    codes, result = _codes(_raw(scroll_width=391))
    assert codes == [] and result["pages"][0]["overflow"]["overflows"] is False


# --- tap targets ------------------------------------------------------------------------

def test_small_targets_fail_only_when_crowded():
    alone = [_t(10, 10, 30, 30), _t(10, 400, 30, 30)]
    assert mv.tap_targets(alone)["small_and_crowded"] == 0 and mv.tap_targets(alone)["small"] == 2
    stacked = [_t(10, i * 24, 120, 20) for i in range(6)]
    got = mv.tap_targets(stacked)
    assert got["small_and_crowded"] == 6 and got["under_24px"] == 6 and got["share_failing"] == 1.0


def test_links_inside_a_sentence_are_exempt():
    inline = [_t(10, i * 20, 60, 18, inline=True) for i in range(30)]
    got = mv.tap_targets(inline)
    assert got["total"] == 0 and got["inline_exempt"] == 30 and got["small_and_crowded"] == 0
    assert _codes(_raw(targets=inline))[0] == []


def test_large_targets_pass_even_when_touching():
    big = [_t(0, i * 48, 390, 48) for i in range(8)]
    assert mv.tap_targets(big)["small_and_crowded"] == 0


def test_tap_target_finding_severity_follows_the_share():
    big = [_t(0, 1000 + i * 60, 390, 50) for i in range(40)]
    few = [_t(10, i * 24, 120, 20) for i in range(5)]
    _, low = _codes(_raw(targets=big + few))
    assert [(i["code"], i["severity"]) for i in low["issues"]] == [("mobile_view.tap-targets", "low")]
    many = [_t(10, i * 24, 120, 20) for i in range(30)]
    _, medium = _codes(_raw(targets=big[:10] + many))
    assert medium["issues"][0]["severity"] == "medium"
    one = [_t(10, 0, 20, 20), _t(10, 22, 20, 20)]
    assert _codes(_raw(targets=big + one))[0] == []  # two of 42: below both thresholds


# --- text -------------------------------------------------------------------------------

def test_text_sizes():
    got = mv.text_sizes({"10": 500, "16": 500}, 1000)
    assert got["share_under_12"] == 0.5 and got["legible_share"] == 0.5 and got["share_under_16"] == 0.5
    assert mv.text_sizes({}, 0)["dominant_px"] is None


def test_mostly_tiny_text_is_medium_and_small_base_text_is_low():
    codes, result = _codes(_raw(text_sizes={"10": 700, "16": 300}))
    assert codes == ["mobile_view.small-text"] and result["issues"][0]["severity"] == "medium"
    codes, result = _codes(_raw(text_sizes={"13": 900, "16": 100}))
    assert codes == ["mobile_view.small-base-text"] and result["issues"][0]["severity"] == "low"
    assert _codes(_raw(text_sizes={"15": 900, "16": 100}))[0] == []  # 15px body text is not a finding


# --- parity -----------------------------------------------------------------------------

def test_identical_renders_have_no_gaps():
    assert mv.parity(_raw(), _raw())["gaps"] == []


def test_parity_is_unmeasured_without_a_desktop_render():
    assert mv.parity(_raw(), None)["measured"] is False
    assert mv.parity(_raw(), {"error": "HTTP 403"})["reason"] == "HTTP 403"
    assert _codes(_raw(), {"error": "HTTP 403"})[0] == []


def test_less_content_on_mobile_is_reported_with_both_counts():
    mobile = _raw(dom_words=300, headings=4, internal_links=[f"https://ex.com/p{i}" for i in range(8)],
                  jsonld_types=["WebSite"])
    codes, result = _codes(mobile, _raw())
    assert codes == ["mobile_view.parity"]
    issue = result["issues"][0]
    assert issue["severity"] == "medium" and issue["lane"] == "Human" and issue["confidence"] == "Likely"
    assert "300 words in the mobile DOM against 800" in issue["evidence"]
    assert "Organization" in issue["evidence"] and "8 internal links against 20" in issue["evidence"]


def test_small_differences_are_not_gaps():
    # 5% fewer words, two fewer links: rotating content, not a mobile/desktop difference.
    mobile = _raw(dom_words=760, internal_links=[f"https://ex.com/p{i}" for i in range(18)])
    assert mv.parity(mobile, _raw())["gaps"] == []
    # A big ratio on a tiny page is under the absolute floor.
    assert mv.parity(_raw(dom_words=40), _raw(dom_words=90))["gaps"] == []


def test_a_gap_seen_on_one_load_only_is_not_reported():
    mobile = _raw(dom_words=300, parity_confirmed=[])
    codes, result = _codes(mobile, _raw())
    assert codes == []
    assert result["pages"][0]["parity"]["seen_once_only"] == ["words"]
    confirmed = _raw(dom_words=300, parity_confirmed=["words"])
    assert _codes(confirmed, _raw())[0] == ["mobile_view.parity"]


def test_differing_title_alone_is_low_and_differing_robots_is_medium():
    _, title = _codes(_raw(title="Ex mobile"), _raw())
    assert title["issues"][0]["severity"] == "low"
    _, robots = _codes(_raw(robots="noindex"), _raw())
    assert robots["issues"][0]["severity"] == "medium"


# --- not measured -----------------------------------------------------------------------

def test_no_browser_is_unmeasured_never_a_pass():
    result = mv.analyse({"pages": [], "error": "Playwright not installed. Install with: pip install playwright"})
    assert result["measured"] is False and "Playwright" in result["error"] and result["issues"] == []


def test_a_page_that_would_not_render_is_unmeasured():
    result = mv.analyse({"pages": [(URL, {"error": "HTTP 403"}, None)], "error": None})
    assert result["measured"] is False and result["error"] == "HTTP 403"
    mixed = mv.analyse({"pages": [(URL, {"error": "HTTP 403"}, None), (URL + "a", _raw(), _raw())], "error": None})
    assert mixed["measured"] and mixed["pages_checked"] == 1 and mixed["pages"][0]["measured"] is False


def test_render_pages_reports_a_missing_playwright(monkeypatch):
    import builtins
    real = builtins.__import__

    def fake(name, *args, **kwargs):
        if name.startswith("playwright"):
            raise ImportError("no playwright")
        return real(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake)
    got = mv.render_pages([URL])
    assert got["pages"] == [] and "Playwright not installed" in got["error"]


def test_json_mode_exits_zero_with_the_reason(monkeypatch, capsys):
    monkeypatch.setattr(mv, "render_pages", lambda *a, **k: {"pages": [], "error": "Playwright not installed."})
    assert mv.main([URL, "--json"]) == 0
    assert '"measured": false' in capsys.readouterr().out
    assert mv.main([URL]) == 1


# --- report wiring ----------------------------------------------------------------------

def test_mobile_view_is_display_only_labelled_and_skipped_by_quick():
    assert "mobile_view" in gr.DISPLAY_ONLY_CHECKS and "mobile_view" not in gr.CHECK_WEIGHTS
    assert gr.CHECK_LABELS["mobile_view"] == "Mobile view" and gr.CHECK_GROUP["mobile_view"] == "technical"
    assert gr.CHECK_LANE["mobile_view"] == "Assisted" and "mobile_view" in gr.QUICK_SKIPPED_CHECKS


def test_status_is_not_measured_without_a_browser_and_reviewed_when_clean():
    assert gr._check_status("mobile_view", {"measured": False, "error": "Playwright not installed."}, None) == \
        ("deferred", "Not measured")
    _, clean = _codes(_raw(), _raw())
    assert gr._check_status("mobile_view", clean, None) == ("ok", "Reviewed")
    _, gap = _codes(_raw(viewport_meta=None, inner_width=980, scroll_width=980))
    assert gr._check_status("mobile_view", gap, None) == ("flag", "Needs work")


def test_screenshot_is_embedded_only_when_small_enough(tmp_path):
    shot = tmp_path / "phone.jpg"
    shot.write_bytes(b"\xff\xd8\xff" + b"0" * 100)
    assert gr._inline_screenshot(str(shot)).startswith("data:image/jpeg;base64,")
    assert gr._inline_screenshot(str(tmp_path / "missing.jpg")) == ""
    assert gr._inline_screenshot(None) == ""
    big = tmp_path / "big.jpg"
    big.write_bytes(b"0" * (gr._SCREENSHOT_MAX_BYTES + 1))
    assert gr._inline_screenshot(str(big)) == ""
    empty = tmp_path / "empty.jpg"
    empty.write_bytes(b"")
    assert gr._inline_screenshot(str(empty)) == ""
