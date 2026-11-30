"""1.27.0 report additions: site-wide hints, category grades, issue strip, Fix with AI, Lighthouse split."""

import os
import re
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import generate_report as gr  # noqa: E402


def _data(**sections):
    base = {
        "security": {"score": 90, "issues": [{"severity": "high", "finding": "Strict-Transport-Security header missing"}]},
        "social": {"score": 40}, "robots": {"status": 200, "sitemaps": ["s"], "ai_crawler_status": {}},
        "broken_links": {"summary": {"total": 50, "broken": 0}}, "readability": {"flesch_reading_ease": 45},
        "content_quality": {"score": 55}, "schema_validation": {"score": 30}, "sitemap": {"score": 100},
        "onpage": {"title": "t", "meta_description": "m", "h1": ["h"], "canonical": "https://ex.com/",
                   "issues": [{"severity": "medium", "finding": "Meta description is 40 characters", "fix": "Write 140-160."}]},
    }
    base.update(sections)
    return {"url": "https://ex.com/", "domain": "ex.com", "timestamp": "2026-11-30T10:00:00",
            "environment": {"primary": "Unknown", "runtime": "Unknown", "confidence": "low", "signals": [], "alternatives": []},
            "environment_fixes": [], "sections": base}


SITEWIDE_SNIPPETS = {
    "measured": True, "source": "site_graph", "pages_checked": 10, "header_measured": True,
    "controls": {"nosnippet": {"pages": 10, "engines": "Google and Bing", "stated_as": "nosnippet in X-Robots-Tag",
                               "examples": ["https://ex.com/a"]}},
    "issues": [{"code": "ai_snippets.nosnippet", "severity": "medium",
                "finding": "nosnippet keeps the page's text out of search snippets and AI answers on 10 of 10 pages checked",
                "fix": "Remove nosnippet.", "scope": "sitewide", "pages_affected": 10, "pages_checked": 10,
                "lane": "Assisted", "urls": ["https://ex.com/a", "https://ex.com/b"]}],
}


# --- reach ------------------------------------------------------------------------

def test_reach_from_pages_affected():
    assert gr.finding_reach({"pages_affected": 9, "pages_checked": 10}, "onpage")[0] == "sitewide"
    assert gr.finding_reach({"pages_affected": 7, "pages_checked": 10}, "onpage") == (None, None)
    # Too few pages to call anything site-wide.
    assert gr.finding_reach({"pages_affected": 2, "pages_checked": 2}, "onpage") == (None, None)


def test_reach_from_script_scope_and_whole_site_checks():
    reach, hint = gr.finding_reach({"scope": "sitewide", "pages_affected": 4, "pages_checked": 5}, "ai_snippets")
    assert reach == "sitewide" and hint.startswith(gr.SITEWIDE_HINT) and "4 of 5 pages" in hint
    assert gr.finding_reach({}, "security") == ("whole_site", gr.WHOLE_SITE_HINT)
    assert gr.finding_reach({"pages_affected": "x"}, "readability") == (None, None)


def test_sitewide_finding_carries_the_hint_into_summary_card_and_prompt():
    data = _data(ai_snippets=SITEWIDE_SNIPPETS)
    summary = gr.build_summary(data, gr.calculate_overall_score(data))
    finding = next(f for f in summary["findings"] if f["section"] == "ai_snippets")
    assert finding["reach"] == "sitewide" and "10 of 10 pages" in finding["reach_hint"]
    assert finding["severity"] == "medium" and finding["lane"] == "Assisted"
    html = gr.generate_html(data, gr.calculate_overall_score(data))
    assert "Site-wide</strong> · Probably in your shared layout or server setup" in html
    handoff = gr.build_agent_handoff(data, gr._collect_issues(data), gr.calculate_overall_score(data))
    assert "(Site-wide: fix it in the shared layout or server setup, once.)" in handoff


def test_display_only_checks_leave_the_score_alone():
    plain = _data()
    with_new = _data(ai_snippets=SITEWIDE_SNIPPETS,
                     agent_readability={"measured": True, "pages_checked": 1, "counts": {"button": 3},
                                        "issues": [{"severity": "medium", "finding": "3 buttons AI agents cannot identify"}]},
                     technologies={"measured": True, "by_category": {"hosting": ["Vercel"]}, "issues": []})
    assert gr.calculate_overall_score(plain)["overall"] == gr.calculate_overall_score(with_new)["overall"]
    for key in ("ai_snippets", "agent_readability", "accessibility", "best_practices", "technologies"):
        assert key not in gr.CHECK_WEIGHTS and key in gr.CHECK_LANE and key in gr.CHECK_GROUP


# --- grades and measured counts ------------------------------------------------

def test_group_scores_carry_a_grade_and_measured_count():
    data = _data(pagespeed={"error": "Rate limited"})
    groups = gr.group_scores(gr.calculate_overall_score(data))
    assert groups["schema"]["grade"] == gr._grade(groups["schema"]["score"])
    assert groups["performance"]["grade"] is None and groups["performance"]["measured_checks"] == 0
    tech = groups["technical"]
    assert tech["measured_checks"] <= len(tech["checks"])


def test_score_bars_show_letter_grade_and_measured_of_total():
    html = gr.generate_html(_data(pagespeed={"error": "Rate limited"}), gr.calculate_overall_score(_data(pagespeed={"error": "Rate limited"})))
    score = re.search(r'<section id="score".*?</section>', html, re.S).group(0)
    assert re.search(r"\d+ of \d+ checks? measured", score)
    assert re.search(r'class="chip [a-z]">(A\+|A|B|C|D|F) · (Strong|Needs work|Gap)<', score)
    assert "0 of 1 check measured · 1 not measured" in score  # Core Web Vitals


# --- issue strip ------------------------------------------------------------------

def test_issue_counts_list_checks_that_ran_with_zeros():
    data = _data(hreflang={"hreflang_tags_found": 0}, pagespeed={"error": "Rate limited"})
    counts = {t["check"]: t["count"] for t in gr.issue_counts(data, gr._collect_issues(data))}
    assert counts["security"] == 1 and counts["onpage"] == 1 and counts["sitemap"] == 0
    assert "hreflang" not in counts  # not applicable
    assert "pagespeed" not in counts  # not measured


def test_issue_strip_links_each_tile_to_its_check():
    data = _data()
    html = gr.generate_html(data, gr.calculate_overall_score(data))
    strip = re.search(r'<section id="issues".*?</section>', html, re.S).group(0)
    assert '<a class="itile hit" href="#check-security"><b>1</b>' in strip
    assert 'class="itile zero" href="#check-sitemap"><b>0</b>' in strip
    nav = re.search(r'<nav class="toc".*?</nav>', html, re.S).group(0)
    assert 'href="#issues"' in nav
    assert html.index('<section id="score"') < html.index('<section id="issues"') < html.index('<section id="coverage"')


def test_summary_has_issue_counts():
    data = _data()
    summary = gr.build_summary(data, gr.calculate_overall_score(data))
    assert summary["issue_counts"]["security"] == 1


# --- Fix with AI --------------------------------------------------------------------

def test_fix_with_ai_button_jumps_to_the_auto_lane():
    data = _data()
    html = gr.generate_html(data, gr.calculate_overall_score(data))
    assert re.search(r'<a class="fix-ai" href="#lane-auto">Fix with AI · \d+</a>', html)
    assert 'id="lane-auto"' in html


def test_no_auto_items_no_button():
    data = _data(onpage={"title": "t", "meta_description": "m", "h1": ["h"], "canonical": "https://ex.com/"})
    html = gr.generate_html(data, gr.calculate_overall_score(data))
    assert 'class="fix-ai"' not in html


def test_handoff_separates_lanes():
    data = _data()
    scores = gr.calculate_overall_score(data)
    handoff = gr.build_agent_handoff(data, gr._collect_issues(data), scores)
    assert handoff.startswith("# Fix with AI: https://ex.com/")
    fix_now = handoff.index("## Fix now (Safe change class)")
    draft = handoff.index("## Draft, then wait for approval (High-risk change class)")
    assert fix_now < handoff.index("Meta description is 40 characters") < draft
    assert draft < handoff.index("Strict-Transport-Security header missing")


# --- Lighthouse sections and technologies ---------------------------------------

def test_lighthouse_blocks_become_display_only_sections():
    data = {"sections": {"pagespeed": {
        "url": "https://ex.com/", "performance_score": 70,
        "accessibility": {"score": 88, "total": 30, "measured": 25, "no_data": 5, "passed": 23, "failing": [],
                          "issues": [{"severity": "medium", "finding": "Accessibility: Buttons do not have an accessible name"}]},
    }}}
    gr.split_lighthouse_sections(data)
    assert data["sections"]["accessibility"]["score"] == 88
    assert data["sections"]["best_practices"]["measured"] is False  # PSI returned no such block


def test_lighthouse_sections_unmeasured_when_pagespeed_failed():
    data = {"sections": {"pagespeed": {"error": "Rate limited by Google API."}}}
    gr.split_lighthouse_sections(data)
    assert data["sections"]["accessibility"] == {"error": "Rate limited by Google API.", "measured": False}


def test_quick_skip_marker_is_kept():
    data = {"sections": {"accessibility": {"error": "skipped", "measured": False, "skipped": True}}}
    gr.split_lighthouse_sections(data)  # no pagespeed section in a quick run
    assert data["sections"]["accessibility"]["skipped"] is True


def test_technologies_fill_an_unknown_platform_and_name_the_host_in_header_fixes():
    data = _data(security={"score": 60, "headers_missing": {"Content-Security-Policy": "x"}},
                 technologies={"measured": True, "primary_platform": "Next.js", "hosting": "Vercel", "cdn": None,
                               "by_category": {"framework": ["Next.js", "React"], "hosting": ["Vercel"]}, "issues": []})
    gr.merge_technologies(data)
    assert data["environment"]["primary"] == "Next.js" and data["environment"]["hosting"] == "Vercel"
    fixes = gr.build_environment_fixes(data)
    header_fix = next(f for f in fixes if "security headers missing" in f["title"])
    assert "vercel.json" in header_fix["fix"] and "next.config.js" in header_fix["fix"]


def test_html_platform_guess_wins_over_the_scan():
    data = _data(technologies={"measured": True, "primary_platform": "React", "by_category": {"framework": ["React"]}})
    data["environment"]["primary"] = "WordPress"
    gr.merge_technologies(data)
    assert data["environment"]["primary"] == "WordPress"


def test_new_checks_run_in_collect_data():
    import inspect

    src = inspect.getsource(gr.collect_data)
    assert '("ai_snippets", "snippet_controls.py"' in src
    assert '("technologies", "tech_detect.py", [url])' in src
    assert '"agent_readability", "agent_readability.py"' in src
    assert "split_lighthouse_sections(data)" in src and "merge_technologies(data)" in src


def test_header_and_footer_findings_are_sitewide_but_breadcrumbs_are_not():
    assert gr.finding_reach({"type": "nav_link_broken"}, "navigation") == ("sitewide", gr.LAYOUT_HINT)
    assert gr.finding_reach({"type": "breadcrumb_missing"}, "navigation") == (None, None)


def test_a_group_with_no_applicable_check_does_not_read_zero_of_zero():
    data = _data()
    html = gr.generate_html(data, gr.calculate_overall_score(data))
    assert "0 of 0 checks measured" not in html and "no weighted check applies" in html
