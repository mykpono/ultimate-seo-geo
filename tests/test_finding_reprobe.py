"""Finding examples (where a finding was seen, and when) and finding_reprobe.py.

What matters: every finding of a single-page check names the page it read and
when; a crawl-wide check that named no page gets no guessed URL; an excerpt is
only text a script quoted, verbatim. Before publishing, a finding whose check no
longer raises it, or whose quoted text left the page, does not hold; one whose
wording moved has changed; one nobody could re-check is not a pass. No network:
the audit and the fetches are replaced.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import finding_reprobe as fr  # noqa: E402
import generate_report as gr  # noqa: E402
import render_report as rr  # noqa: E402
import report_data_lint as rdl  # noqa: E402

NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
DATA = {"url": "https://ex.com/page", "timestamp": "2026-11-28T10:00:00",
        "checked_at": {"social": "2026-11-28T10:00:05-08:00", "robots": "2026-11-28T10:00:06-08:00"}}


# --- examples on summary findings --------------------------------------------------


def test_a_single_page_check_names_the_audited_page_and_when():
    [ex] = gr.finding_examples({"finding": "Missing og:title"}, "social", DATA)
    assert ex == {"url": "https://ex.com/page", "excerpt": None, "fetched_at": "2026-11-28T10:00:05-08:00",
                  "url_source": "audited_url"}


def test_a_root_file_check_names_the_file():
    assert gr.finding_examples({}, "robots", DATA)[0]["url"] == "https://ex.com/robots.txt"
    assert gr.finding_examples({}, "llms_txt", DATA)[0]["url"] == "https://ex.com/llms.txt"


def test_a_crawl_check_that_named_no_page_gets_no_guessed_url():
    assert gr.finding_examples({"finding": "12 broken links"}, "broken_links", DATA) == []
    assert gr.finding_examples({"finding": "Thin page"}, "duplicate_content", DATA) == []


def test_urls_a_script_named_win_and_carry_their_own_excerpts():
    issue = {"url": "https://ex.com/a", "examples": [{"url": "https://ex.com/b", "excerpt": "  Two   spaces "},
                                                     "https://ex.com/a", "not a url"]}
    examples = gr.finding_examples(issue, "duplicate_content", DATA)
    assert [e["url"] for e in examples] == ["https://ex.com/a", "https://ex.com/b"]
    assert [e["excerpt"] for e in examples] == [None, "Two spaces"]
    assert {e["url_source"] for e in examples} == {"check"}


def test_evidence_prose_is_never_taken_for_quoted_text():
    examples = gr.finding_examples({"evidence": "Found 3 images without alt"}, "image_seo", DATA)
    assert examples[0]["excerpt"] is None
    quoted = gr.finding_examples({"excerpt": "<h1>Pricing & <b>plans</b>" + "x" * 400}, "onpage", DATA)[0]["excerpt"]
    assert quoted.startswith("<h1>Pricing & <b>") and len(quoted) == gr.EXCERPT_LIMIT and quoted.endswith("…")


def test_examples_are_capped_and_fall_back_to_the_run_time():
    issue = {"urls": [f"https://ex.com/{n}" for n in range(9)]}
    examples = gr.finding_examples(issue, "internal_links", {"url": "https://ex.com/", "timestamp": "T0"})
    assert len(examples) == gr.MAX_EXAMPLES and examples[0]["fetched_at"] == "T0"


def test_the_summary_and_the_report_card_carry_the_examples():
    data = {**DATA, "sections": {"social": {"issues": [{"finding": "Missing og:title", "severity": "high"}]}}}
    [issue] = gr._collect_issues(data)
    assert gr._summary_finding(issue)["examples"][0]["url"] == "https://ex.com/page"
    card = gr._finding_card(issue)
    assert "Seen at" in card and 'href="https://ex.com/page"' in card and "read 2026-11-28 10:00" in card


# --- examples on report source findings --------------------------------------------


def lint_rules(finding: dict) -> tuple[set, set]:
    linter = rdl.Linter({"findings": [finding], "recommendations": []})
    linter._check_examples("finding F9", finding)
    return {e["rule"] for e in linter.errors}, {w["rule"] for w in linter.warnings}


BASE = {"id": "F9", "kind": "defect", "evidence_status": "measured"}


def test_a_measured_site_claim_without_examples_is_warned():
    assert lint_rules(BASE) == (set(), {"no-example"})
    assert lint_rules({**BASE, "examples": []}) == (set(), set())          # not about a page
    assert lint_rules({**BASE, "evidence_status": "inferred"}) == (set(), set())
    assert lint_rules({**BASE, "kind": "keep"}) == (set(), set())


def test_examples_are_checked_for_shape():
    good = {"url": "/pricing", "excerpt": "Free tier", "fetched_at": "2026-09-22T09:20:00Z"}
    assert lint_rules({**BASE, "examples": [good]}) == (set(), set())
    assert lint_rules({**BASE, "examples": [{**good, "fetched_at": None}]}) == (set(), {"example-undated"})
    for bad in ({**good, "url": "pricing"}, {**good, "fetched_at": "last week"}, {**good, "excerpt": 3}, "x"):
        assert "bad-example" in lint_rules({**BASE, "examples": [bad]})[0], bad
    assert "bad-example" in lint_rules({**BASE, "examples": "/pricing"})[0]


def test_the_report_shows_where_a_finding_was_seen():
    ctx = rr.Ctx({"meta": {"site": "https://ex.com/"}, "findings": [], "recommendations": []})
    html = rr.seen_at(ctx, [{"url": "/pricing", "excerpt": "Free <tier>", "fetched_at": "2026-09-22T09:20:00Z"}])
    assert 'href="https://ex.com/pricing"' in html and "read 2026-09-22 09:20" in html and "Free &lt;tier&gt;" in html


def test_the_sample_source_passes_its_own_lint():
    lint = rdl.lint(rr.sample_source())
    assert not lint["errors"] and not [w for w in lint["warnings"] if w["rule"] in ("no-example", "bad-example")]


# --- re-checking -------------------------------------------------------------------


def summary(*findings, **extra):
    return {"schema_version": 2, "categories": {}, "url": "https://ex.com/", "timestamp": "2026-11-20T10:00:00",
            "scope": "full", "sections_run": ["social", "onpage", "security"], "unmeasured": [], "throttled": [],
            "findings": list(findings), **extra}


def finding(fid, section, text, **extra):
    return {"id": fid, "section": section, "finding": text, "key": gr.finding_code(section, {}, text)[1], **extra}


def no_fetch(url, timeout=20):
    raise AssertionError(f"unexpected fetch of {url}")


def test_the_rerun_sorts_findings_into_hold_changed_gone_and_unchecked():
    before = summary(finding("F01", "social", "Missing og:title"),
                     finding("F02", "onpage", "Page has 114 words"),
                     finding("F03", "security", "HSTS header missing"),
                     finding("F04", "pagespeed", "LCP is 4.1 s"))
    after = summary(finding("F01", "social", "Missing og:title"),
                    finding("F02", "onpage", "Page has 676 words"),
                    finding("F03", "social", "Missing twitter:card"),
                    unmeasured=["pagespeed"])
    result = fr.reprobe(before, against=after, fetch=no_fetch, now=NOW)
    verdicts = {r["id"]: r["verdict"] for r in result["findings"]}
    assert verdicts == {"F01": "holds", "F02": "changed", "F03": "does_not_hold", "F04": "not_rechecked"}
    assert "676 words" in next(r["why"] for r in result["findings"] if r["id"] == "F02")
    assert result["new_findings"] == [{"id": "F03", "section": "social", "finding": "Missing twitter:card"}]
    assert fr.exit_code(result) == fr.EXIT_CHANGED


def test_a_check_throttled_on_the_rerun_is_not_rechecked_not_gone():
    before = summary(finding("F01", "security", "HSTS header missing"))
    after = summary(throttled=["security"])
    [row] = fr.reprobe(before, against=after, fetch=no_fetch, now=NOW)["findings"]
    assert row["verdict"] == "not_rechecked"


def test_excerpts_are_looked_for_on_the_live_page():
    pages = {"https://ex.com/pricing": {"status_code": 200, "content": "<h2>Free&nbsp;tier</h2><p>MCP tier $100</p>"},
             "https://ex.com/gone": {"status_code": 404, "content": "nope"}}
    fetched = []

    def fetch(url, timeout=20):
        fetched.append(url)
        return pages[url]

    src = {"meta": {"site": "https://ex.com"}, "findings": [
        {"id": "F1", "title": "No price", "examples": [{"url": "/pricing", "excerpt": "free TIER", "fetched_at": "2026-11-27"}]},
        {"id": "F2", "title": "Old copy", "examples": [{"url": "/pricing", "excerpt": "Enterprise only…"}]},
        {"id": "F3", "title": "Dead page", "examples": [{"url": "/gone", "excerpt": "x"}]},
        {"id": "F4", "title": "From GSC", "examples": []},
        {"id": "F5", "title": "Old read", "examples": [{"url": "/pricing", "excerpt": "MCP tier", "fetched_at": "2026-09-22"}]},
        {"id": "K1", "kind": "keep", "title": "Strength"},
    ]}
    result = fr.reprobe(src, delay=0, fetch=fetch, now=NOW)
    verdicts = {r["id"]: r["verdict"] for r in result["findings"]}
    assert verdicts == {"F1": "holds", "F2": "does_not_hold", "F3": "unreachable", "F4": "not_rechecked", "F5": "holds"}
    assert fetched == ["https://ex.com/pricing", "https://ex.com/gone"]          # each page once
    assert [s["id"] for s in result["stale_examples"]] == ["F5"]
    why = {r["id"]: r["why"] for r in result["findings"]}
    assert why["F2"] == "the quoted text is no longer on https://ex.com/pricing"
    assert why["F4"].startswith("not about a page")
    assert result["kind"] == "source" and fr.exit_code(result) == fr.EXIT_CHANGED


def test_nothing_rechecked_is_inconclusive_not_a_pass():
    result = fr.reprobe(summary(finding("F01", "social", "x")), rerun=False, fetch=no_fetch, now=NOW)
    assert result["counts"]["not_rechecked"] == 1 and fr.exit_code(result) == fr.EXIT_INCONCLUSIVE


def test_the_rerun_keeps_the_first_runs_scope_and_politeness():
    assert fr.rerun_args({"url": "https://ex.com/", "scope": "quick"}, "o.json", False, None)[-1] == "--quick"
    assert "--polite" in fr.rerun_args({"url": "https://ex.com/", "polite": True}, "o.json", False, None)
    assert fr.rerun_args({"url": "https://ex.com/"}, "o.json", True, 3.0)[-2:] == ["--delay", "3.0"]


def test_markdown_puts_what_to_correct_first(tmp_path):
    before = summary(finding("F01", "social", "Missing og:title"), finding("F02", "onpage", "Page has 114 words"))
    after = summary(finding("F01", "social", "Missing og:title"), finding("F02", "onpage", "Page has 676 words"))
    text = fr.to_markdown(fr.reprobe(before, against=after, fetch=no_fetch, now=NOW))
    rows = [line for line in text.splitlines() if line.startswith("| F")]
    assert rows[0].startswith("| F02 | CHANGED") and "Correct or drop" in text


def test_the_command_line_exit_codes(tmp_path, capsys):
    before, after = tmp_path / "a.json", tmp_path / "b.json"
    before.write_text(json.dumps(summary(finding("F01", "social", "Missing og:title"))))
    after.write_text(json.dumps(summary(finding("F01", "social", "Missing og:title"))))
    assert fr.main([str(before), "--against", str(after), "--json"]) == fr.EXIT_OK
    assert json.loads(capsys.readouterr().out)["counts"]["holds"] == 1
    (tmp_path / "bad.json").write_text("[]")
    assert fr.main([str(tmp_path / "bad.json")]) == fr.EXIT_BAD_INPUT


@pytest.mark.parametrize("excerpt, page, found", [
    ("Free tier", "<p>Free\n  tier</p>", True),
    ("Free tier", "<p>Free <b>tier</b></p>", True),
    ("AT&T plans", "<p>AT&amp;T plans</p>", True),
    ("Cut short…", "<p>Cut short of the end</p>", True),
    ("Free tier", "<script>var s='Free tier'</script><p>Paid</p>", True),   # in the markup counts
    ("Enterprise", "<p>Free tier</p>", False),
    ("", "<p>anything</p>", False),
])
def test_excerpt_matching(excerpt, page, found):
    assert fr.excerpt_on_page(excerpt, page) is found
