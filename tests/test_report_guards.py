"""Two guards on what a report recommends and claims.

The destructive-fix guard: a fix that noindexes, deletes, redirects,
consolidates or disallows pages is checked against pages in paid or live use
(--live-pages) and Search Console clicks (--gsc-pages) before it reaches a
plan. In use means blocked and a decision; clicks mean a decision; nothing to
check against means it is never handed to an agent unreviewed. Report sources
get the same rule through report_data_lint.

The internal-absence rule: "the company has no CRM / no lead scoring / no
content process" is not something a crawl can see, so both lints warn unless
an internal source backs it. No network.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate_report as gr  # noqa: E402
import report_data_lint as rdl  # noqa: E402
import report_lint as rl  # noqa: E402

SITE = "https://ex.com/"


# --- what is destructive -----------------------------------------------------------


def test_both_lints_share_one_definition():
    assert gr.DESTRUCTIVE == rdl.DESTRUCTIVE


@pytest.mark.parametrize("fix, action", [
    ("Add a noindex meta tag to these thin pages", "noindex"),
    ("Delete the empty tag archives", "delete"),
    ("Remove these pages and return a 410", "remove"),
    ("301 redirect the duplicate pages to /guide", "redirect"),
    ("Consolidate the three posts into one guide", "consolidate"),
    ("Add Disallow: /search/ to robots.txt", "disallow"),
    ("Remove the noindex tag", None),
    ("Remove the URLs from the sitemap", None),
    ("Redirect http to https", None),
    ("Merge duplicate JSON-LD blocks", None),
    ("Remove the Disallow line for GPTBot", None),
    ("Remove duplicate meta description tags", None),
])
def test_what_counts_as_destructive(fix, action):
    assert gr.destructive_action(fix) == action


# --- the live-use list -------------------------------------------------------------


def test_live_pages_read_csv_json_and_plain_lists(tmp_path):
    csv_file = tmp_path / "ga4.csv"
    # GA4 quotes a count with a thousands separator.
    csv_file.write_text('Landing page,Sessions,Source\nhttps://www.ex.com/demo/,"1,200",google / cpc\n/pricing,40,\n')
    live = gr.load_live_pages(str(csv_file))
    assert live["pages"]["ex.com/demo"] == {"url": "https://www.ex.com/demo/", "count": 1200.0,
                                            "count_label": "sessions", "source": "google / cpc"}
    assert "*/pricing" in live["pages"]
    one_col = tmp_path / "ads.csv"
    one_col.write_text("Final URL\nhttps://ex.com/lp\n")
    assert list(gr.load_live_pages(str(one_col))["pages"]) == ["ex.com/lp"]
    js = tmp_path / "live.json"
    js.write_text(json.dumps(["https://ex.com/tool", {"url": "https://ex.com/calc", "clicks": 5}]))
    assert set(gr.load_live_pages(str(js))["pages"]) == {"ex.com/tool", "ex.com/calc"}
    txt = tmp_path / "live.txt"
    txt.write_text("# pages sales sends\nhttps://ex.com/one-pager\n")
    assert list(gr.load_live_pages(str(txt))["pages"]) == ["ex.com/one-pager"]
    empty = tmp_path / "e.csv"
    empty.write_text("name,sessions\nx,1\n")
    with pytest.raises(ValueError, match="no URLs"):
        gr.load_live_pages(str(empty))


# --- the guard on generate_report findings -----------------------------------------


def data_with(fix, finding="Thin page https://ex.com/old-guide", section="duplicate_content", live=None, gsc=None):
    data = {"url": SITE, "timestamp": "T", "sections": {section: {"issues": [
        {"finding": finding, "severity": "medium", "fix": fix}]}}}
    if live:
        data["live_pages"] = {"source": "ga4.csv", "pages": live}
    if gsc is not None:
        data["gsc_traffic"] = gr.traffic_from_pages(gsc, "gsc.csv")
    return data


def collected(data):
    [issue] = gr._collect_issues(data)
    return issue


LIVE = {"ex.com/old-guide": {"url": "https://ex.com/old-guide", "count": 640.0, "count_label": "sessions",
                             "source": "google / cpc"}}


def test_a_page_in_paid_use_blocks_the_fix_and_needs_a_decision():
    issue = collected(data_with("Add a noindex tag to the thin page", live=LIVE, gsc=[]))
    g = issue["guard"]
    assert g["verdict"] == "blocked" and g["action"] == "noindex"
    assert g["live_use"] == [{"url": "https://ex.com/old-guide", "count": 640.0, "count_label": "sessions",
                              "source": "google / cpc"}]
    assert issue["lane"] == "Decision" and "in paid or live use (640 sessions)" in issue["lane_reason"]


def test_search_clicks_make_it_a_decision():
    issue = collected(data_with("301 redirect the old page to /guide", live={},
                                gsc=[{"page": "https://ex.com/old-guide", "clicks": 120, "impressions": 900}]))
    assert issue["guard"]["verdict"] == "check" and issue["guard"]["search_clicks"] == 120
    assert issue["lane"] == "Decision"


def test_both_sources_and_nothing_found_is_clear():
    issue = collected(data_with("Delete the thin page", live={"ex.com/other": LIVE["ex.com/old-guide"]},
                                gsc=[{"page": "https://ex.com/other", "clicks": 3}]))
    assert issue["guard"]["verdict"] == "clear" and issue["lane"] != "Decision"


def test_without_data_it_is_unchecked_and_never_auto():
    issue = collected(data_with("Remove these pages", section="internal_links"))
    g = issue["guard"]
    assert g["verdict"] == "unchecked" and len(g["missing"]) == 2
    assert issue["lane"] == "Assisted" and "a person confirms" in issue["lane_reason"]


def test_a_finding_that_names_no_page_says_so():
    issue = collected(data_with("Consolidate overlapping posts into one guide", finding="Overlapping posts",
                                section="programmatic_seo", live=LIVE, gsc=[]))
    assert issue["guard"]["verdict"] == "unchecked" and "names no page" in issue["guard"]["note"]


def test_paths_in_the_live_list_match_any_host():
    live = {"*/old-guide": {"url": "/old-guide", "count": 0.0, "count_label": None, "source": None}}
    assert collected(data_with("Delete the page", live=live, gsc=[]))["guard"]["verdict"] == "blocked"


def test_a_harmless_fix_has_no_guard():
    issue = collected(data_with("Rewrite the title to lead with the product name", section="onpage"))
    assert issue["guard"] is None and issue["lane"] == "Auto"


def test_the_guard_reaches_the_summary_digest_and_card():
    data = data_with("Add a noindex tag to the thin page", live=LIVE, gsc=[])
    data["sections"]["duplicate_content"]["measured"] = True
    [issue] = gr._collect_issues(data)
    assert gr._summary_finding(issue)["guard"]["verdict"] == "blocked"
    assert "Before acting" in gr._finding_card(issue) and "BLOCKED" in gr._finding_card(issue)
    summary = {"url": SITE, "timestamp": "T", "schema_version": 2, "overall": None, "measured_categories": 0,
               "counts": {}, "findings": [gr._summary_finding(issue)], "action_plan": {}, "open_questions": [],
               "groups": {}, "group_scores": {}, "categories": {}}
    assert "Guard (BLOCKED): Do not noindex yet" in gr.build_digest(summary)


def test_the_live_pages_flag_rejects_an_unreadable_file(tmp_path, capsys):
    bad = tmp_path / "x.csv"
    bad.write_text("name\nx\n")
    with pytest.raises(SystemExit):
        sys.argv = ["generate_report.py", SITE, "--live-pages", str(bad), "--format", "none"]
        gr.main()
    assert "--live-pages" in capsys.readouterr().err


# --- report sources: destructive recommendations ----------------------------------


def rec(**extra):
    return {"id": "T1", "action": "Add a noindex tag to the 40 thin tag pages", "fixes": ["F1"], "basis": "Documented",
            "tier": "Gated", "owner_role": "Engineering", "lane": "Assisted", "effort": "S", "done_when": "x",
            "horizon": "now", **extra}


def rec_rules(r):
    linter = rdl.Linter({"findings": [{"id": "F1"}], "recommendations": [r], "decisions": []})
    linter.check_recommendations()
    return {e["rule"] for e in linter.errors}, {w["rule"] for w in linter.warnings}


def test_a_destructive_recommendation_needs_a_guard_and_is_never_free():
    errors, warnings = rec_rules(rec())
    assert "unguarded-destructive" in warnings and "destructive-free" not in errors
    errors, _ = rec_rules(rec(tier="Free"))
    assert "destructive-free" in errors
    _, warnings = rec_rules(rec(guard="No paid sessions (GA4, 90 days); 0 search clicks."))
    assert "unguarded-destructive" not in warnings
    _, warnings = rec_rules(rec(status="dropped"))
    assert "unguarded-destructive" not in warnings
    errors, warnings = rec_rules(rec(action="Rewrite the pricing page title", tier="Free"))
    assert not ({"destructive-free"} & errors) and "unguarded-destructive" not in warnings


# --- internal absence claims -------------------------------------------------------


@pytest.mark.parametrize("text, phrase", [
    ("The team has no CRM integration for form leads", "has no CRM"),
    ("No lead scoring model exists", "No lead scoring"),
    ("There is no content approval process", "no content approval process"),
    ("Without call tracking, phone leads are invisible", "Without call tracking"),
    ("Nobody owns the pricing process", "Nobody owns the pricing process"),
    ("Pages have no H1", None),
    ("Missing canonical on /pricing", None),
    ("The sitemap has no owner tag", None),
    ("No crawl budget problem", None),
    ("No internal links to the hub", None),
])
def test_what_reads_as_a_claim_about_internals(text, phrase):
    assert rdl._internal_absence(text) == phrase


def finding_rules(**f):
    base = {"id": "F1", "kind": "defect", "evidence_status": "inferred", "title": "t", "observation": "o"}
    linter = rdl.Linter({"findings": [{**base, **f}], "recommendations": []})
    linter.check_findings()
    return {w["rule"] for w in linter.warnings}


def test_the_source_lint_warns_unless_an_internal_source_backs_it():
    assert "internal-absence" in finding_rules(title="Form leads never reach a CRM", observation="The company has no CRM.")
    assert "internal-absence" not in finding_rules(observation="The company has no CRM.", evidence_status="internal")
    assert "internal-absence" not in finding_rules(kind="keep", observation="No lead scoring needed yet.")


def test_the_markdown_lint_warns_unless_the_evidence_is_internal():
    def warnings(evidence):
        text = ("# SEO Audit Report — ex.com\n\n## High Priority (fix this week)\n\n"
                "Finding: Leads are lost because there is no lead scoring\n"
                f"Evidence: {evidence}\nImpact: x\nFix: y\nConfidence: Likely\nSeverity: High\n")
        return {w["rule"] for w in rl.lint(text, excerpt=True)["warnings"]}
    assert "internal-absence" in warnings("The forms post to a generic inbox.")
    assert "internal-absence" not in warnings("Confirmed by the marketing lead in the kickoff interview.")


def test_a_held_fix_is_never_cut_from_the_digest():
    held = {"id": "F40", "severity": "low", "lane": "Decision", "kind": "defect", "section": "architecture",
            "finding": "Parameter URL in sitemap", "fix": "noindex the variant",
            "guard": {"verdict": "blocked", "note": "Do not noindex yet: /lp is in paid use."}}
    others = [{"id": f"F{n:02d}", "severity": "high", "section": "onpage", "finding": f"x{n}"} for n in range(1, 20)]
    summary = {"url": SITE, "timestamp": "T", "schema_version": 2, "overall": None, "measured_categories": 0,
               "counts": {}, "findings": others + [held], "action_plan": {}, "open_questions": [],
               "groups": {}, "group_scores": {}, "categories": {}}
    digest = gr.build_digest(summary, max_findings=5)
    assert "- F40 [low · Decision · defect]" in digest and "Guard (BLOCKED)" in digest
    more = next(line for line in digest.splitlines() if "more non-info findings" in line)
    assert "F40" not in more and more.startswith("- … 14 more")
