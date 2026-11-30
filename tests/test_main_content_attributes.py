"""main_content_attributes.py: evidence for Google's four main-content attributes.

The check counts evidence in one page's HTML. These tests pin what it must not
do: rate a homepage or a thin page, read a headline as first-hand work, call a
footnoted claim unsourced, mistake a sign-up box for a tool, or move the score.
"""

import os
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import generate_report as gr  # noqa: E402
import main_content_attributes as mca  # noqa: E402

PARA = ("This paragraph is ordinary running prose that explains the subject in enough words to count as "
        "main content for the page being rated here today. It goes on for a second sentence so that a handful "
        "of these paragraphs is clearly an article and not a blurb. ")


def _page(body, head=""):
    return f"<html><head><title>t</title>{head}</head><body><header><nav>Home About</nav></header><main>{body}</main><footer>© 2026</footer></body></html>"


STRONG = _page(
    "<h1>How we cut build times</h1>"
    '<p class="byline">By <a href="/author/dana-lee">Dana Lee</a></p><time datetime="2026-10-02">2 Oct 2026</time>'
    + f"<p>{PARA}We tested four build caches on our own pipeline for six weeks.</p>" * 3
    + "<h2>Results</h2>"
    + '<figure><img src="/img/chart.png" alt="Build time by cache type"><figcaption>Median build time</figcaption></figure>'
    + "<table><tr><th>Cache</th><th>Minutes</th></tr><tr><td>A</td><td>12</td></tr><tr><td>B</td><td>7</td></tr></table>"
    + f'<p>{PARA}Our data shows a 41% drop, in line with <a href="https://research.example.org/builds">an independent study</a>.</p>'
    + f"<blockquote>{PARA}</blockquote>"
    + f"<p>{PARA}</p>" * 3
)
WEAK = _page("<h1>Build caches</h1>" + f"<p>{PARA}Studies show 80% of teams save time.</p>" * 8)


def test_a_page_with_visible_work_scores_on_every_attribute_and_raises_nothing():
    r = mca.analyze(STRONG, "https://ex.com/blog/build-times")
    assert r["measured"] and r["applicable"]
    levels = {k: v["level"] for k, v in r["attributes"].items()}
    assert levels["effort"] == 3 and levels["originality"] == 3 and levels["talent_or_skill"] == 3
    assert levels["accuracy"] == 3
    assert r["author"]["name"] == "Dana Lee" and r["dates"]["published"] == "2026-10-02"
    assert r["claims_total"] >= 1 and r["claims_sourced"] == r["claims_total"]
    assert r["evidence_score"] == sum(levels.values()) and r["evidence_max"] == 12
    assert r["issues"] == []


def test_prose_with_no_evidence_raises_low_hypothesis_findings_for_a_person():
    r = mca.analyze(WEAK, "https://ex.com/blog/caches")
    assert r["applicable"]
    assert r["attributes"]["effort"]["level"] == 0 and r["attributes"]["originality"]["level"] == 0
    assert r["attributes"]["accuracy"]["level"] == 0
    codes = {i["code"] for i in r["issues"]}
    assert codes == {"main_content.effort-evidence", "main_content.originality-evidence",
                     "main_content.accuracy-evidence"}
    for issue in r["issues"]:
        assert issue["severity"] == "low" and issue["lane"] == "Human" and issue["confidence"] == "Hypothesis"
        assert issue["falsifiability"] and issue["fix"] and issue["url"] == "https://ex.com/blog/caches"
    assert r["claims_to_verify"], "unsourced claims must be listed for a person to check"
    assert any("not Google's rating" in line for line in r["limits"])


def test_one_signal_out_of_three_is_shown_but_is_not_a_finding():
    html = _page("<h1>Caches</h1>" + f"<p>{PARA}</p>" * 8 + f"<blockquote>{PARA}</blockquote>")
    r = mca.analyze(html, "https://ex.com/blog/x")
    assert r["attributes"]["originality"]["level"] == 1
    assert "main_content.originality-evidence" not in {i["code"] for i in r["issues"]}


def test_a_homepage_and_a_thin_page_are_not_applicable_never_weak():
    home = mca.analyze(WEAK, "https://ex.com/")
    assert home["measured"] and home["applicable"] is False and home["issues"] == []
    assert "homepage" in home["reason"]
    thin = mca.analyze(_page("<h1>Contact</h1><p>Call us any time.</p>"), "https://ex.com/contact")
    assert thin["applicable"] is False and thin["issues"] == [] and "too little" in thin["reason"]


def test_a_landing_page_of_one_line_blurbs_is_not_rated():
    blurbs = "".join(f"<h3>Feature {i}</h3><p>Fast, simple and secure.</p>" for i in range(120))
    assert mca.analyze(_page("<h1>Product</h1>" + blurbs), "https://ex.com/product")["applicable"] is False


def test_a_title_case_headline_is_not_first_hand_work():
    html = _page("<h1>Notes</h1>" + f"<p>{PARA}See the report What We Learned From Ten Years Of Search.</p>" * 8)
    r = mca.analyze(html, "https://ex.com/blog/notes")
    assert not any("first-hand work stated" in line for line in r["attributes"]["effort"]["found"])


def test_a_footnoted_claim_counts_as_sourced_and_loses_its_marker():
    para = f'<p>{PARA}According to the registry, 62% of sites use it.<sup><a href="#cite_note-4">[4]</a></sup></p>'
    r = mca.analyze(_page("<h1>Usage</h1>" + para * 8), "https://ex.com/wiki/usage")
    assert r["claims_total"] >= 8 and r["claims_sourced"] == r["claims_total"]
    assert all("[4]" not in c for c in r["claims_to_verify"])


def test_a_signup_box_is_not_a_tool_and_a_calculator_is():
    signup = '<form><input type="email" name="e"><input type="text" name="n"><button>Join</button></form>'
    calc = '<form><input type="number" name="amount"><input type="number" name="rate"><select name="y"><option>1</option></select></form>'
    assert "an interactive tool on the page" not in mca.analyze(
        _page("<h1>A</h1>" + f"<p>{PARA}</p>" * 8 + signup), "https://ex.com/a")["attributes"]["effort"]["found"]
    tool = mca.analyze(_page("<h1>Loan calculator</h1><p>Work out a payment.</p>" + calc), "https://ex.com/calc")
    assert tool["applicable"] and "an interactive tool on the page" in tool["attributes"]["effort"]["found"]


def test_schema_with_a_list_type_and_a_graph_does_not_crash_and_gives_the_author():
    head = ('<script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":["Article","TechArticle"],'
            '"author":[{"@type":"Person","name":"Sam Ortiz","url":"https://ex.com/sam"}],"reviewedBy":{"@type":"Person","name":"Dr. Kim"},'
            '"datePublished":"2026-09-01","dateModified":"2026-11-01"}]}</script>'
            '<script type="application/ld+json">not json</script>')
    r = mca.analyze(_page("<h1>A</h1>" + f"<p>{PARA}</p>" * 8, head), "https://ex.com/a")
    assert r["article_schema"] and r["author"]["name"] == "Sam Ortiz" and r["author"]["reviewer"] == "Dr. Kim"
    assert r["dates"] == {"published": "2026-09-01", "modified": "2026-11-01"}


def test_an_organization_author_is_not_a_named_person():
    head = '<script type="application/ld+json">{"@type":"Article","author":{"@type":"Organization","name":"Acme"}}</script>'
    r = mca.analyze(_page("<h1>A</h1>" + f"<p>{PARA}</p>" * 8, head), "https://ex.com/a")
    assert r["author"]["name"] is None
    assert "no named author or reviewer" in r["attributes"]["accuracy"]["missing"]


def test_no_html_is_an_error_not_a_rating():
    assert mca.analyze(None)["measured"] is False


# --- report wiring ---------------------------------------------------------------


def _data(**sections):
    base = {"security": {"score": 90}, "social": {"score": 40},
            "robots": {"status": 200, "sitemaps": ["s"], "ai_crawler_status": {}},
            "content_quality": {"score": 55}, "schema_validation": {"score": 30}, "sitemap": {"score": 100},
            "onpage": {"title": "t", "meta_description": "m", "h1": ["h"], "canonical": "https://ex.com/"}}
    base.update(sections)
    return {"url": "https://ex.com/blog/caches", "domain": "ex.com", "timestamp": "2026-11-30T10:00:00",
            "environment": {"primary": "Unknown", "runtime": "Unknown", "confidence": "low", "signals": [], "alternatives": []},
            "environment_fixes": [], "sections": base}


def test_the_check_is_display_only_and_never_moves_the_score():
    assert "main_content" in gr.DISPLAY_ONLY_CHECKS and "main_content" not in gr.CHECK_WEIGHTS
    assert gr.CHECK_GROUP["main_content"] == "content" and gr.CHECK_LANE["main_content"] == "Human"
    assert "main_content" in gr.PAGE_LEVEL_CHECKS
    plain = gr.calculate_overall_score(_data())["overall"]
    weak = mca.analyze(WEAK, "https://ex.com/blog/caches")
    assert gr.calculate_overall_score(_data(main_content=weak))["overall"] == plain


def test_the_report_shows_the_four_attributes_and_the_claims_to_check():
    data = _data(main_content=mca.analyze(WEAK, "https://ex.com/blog/caches"))
    html = gr.generate_html(data, gr.calculate_overall_score(data))
    for text in ("Main content: effort, originality, skill, accuracy", "Talent or skill",
                 "Claims a person should fact-check", "Evidence count, not Google"):
        assert text in html, text
    findings = [i for i in gr._collect_issues(data) if i["section"] == "main_content"]
    assert len(findings) == 3 and all(f["canonical_severity"] == "low" for f in findings)


def test_a_page_that_is_not_an_article_reads_not_applicable_in_the_report():
    data = _data(main_content=mca.analyze(WEAK, "https://ex.com/"))
    html = gr.generate_html(data, gr.calculate_overall_score(data))
    assert "Not an article-style page." in html
    assert not [i for i in gr._collect_issues(data) if i["section"] == "main_content"]


def test_the_check_runs_in_collect_data():
    import inspect

    assert '("main_content", "main_content_attributes.py", [html_path, "--url", url])' in inspect.getsource(gr.collect_data)
