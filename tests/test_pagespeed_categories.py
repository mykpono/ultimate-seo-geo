"""pagespeed.py: accessibility and best-practices from the same PageSpeed call, offline."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import pagespeed  # noqa: E402


def _audit(score, mode="binary", items=None, title=None, display="", numeric=None):
    audit = {"score": score, "scoreDisplayMode": mode, "title": title or "t", "displayValue": display}
    if items is not None:
        audit["details"] = {"items": [{}] * items}
    if numeric is not None:
        audit["numericValue"] = numeric
    return audit


def _response():
    audits = {
        # performance metrics (read separately) and diagnostics
        "largest-contentful-paint": _audit(0.6, "numeric", numeric=3350),
        "total-blocking-time": _audit(0.24, "numeric", numeric=1210),
        "speed-index": _audit(0.85, "numeric", numeric=3100),
        "interactive": _audit(0.62, "numeric", numeric=6250),
        "legacy-javascript-insight": _audit(0.5, "metricSavings", items=3, title="Legacy JavaScript"),
        "bf-cache": _audit(1, "binary", title="Page didn't prevent back/forward cache restoration"),
        "lcp-discovery-insight": _audit(None, "notApplicable", title="LCP request discovery"),
        "screenshot-thumbnails": _audit(None, "informative"),
        # accessibility
        "button-name": _audit(0, items=2, title="Buttons do not have an accessible name"),
        "color-contrast": _audit(0, items=1, title="Background and foreground colors do not have a sufficient contrast ratio."),
        "image-alt": _audit(1, title="Image elements have [alt] attributes"),
        "video-caption": _audit(None, "notApplicable"),
        "focus-traps": _audit(None, "manual"),
        # best practices
        "geolocation-on-start": _audit(0, title="Requests the geolocation permission on page load"),
        "errors-in-console": _audit(1),
        "deprecations": _audit(None, "error"),
    }
    return {"lighthouseResult": {
        "categories": {
            "performance": {"score": 0.67, "auditRefs": [
                {"id": "largest-contentful-paint", "group": "metrics", "weight": 25},
                {"id": "total-blocking-time", "group": "metrics", "weight": 30},
                {"id": "legacy-javascript-insight", "weight": 0},
                {"id": "bf-cache", "weight": 0},
                {"id": "lcp-discovery-insight", "weight": 0},
                {"id": "screenshot-thumbnails", "weight": 0}]},
            "accessibility": {"score": 0.86, "auditRefs": [
                {"id": "button-name", "weight": 10}, {"id": "color-contrast", "weight": 7},
                {"id": "image-alt", "weight": 10}, {"id": "video-caption", "weight": 10},
                {"id": "focus-traps", "weight": 0}]},
            "best-practices": {"score": 0.92, "auditRefs": [
                {"id": "geolocation-on-start", "weight": 1}, {"id": "errors-in-console", "weight": 1},
                {"id": "deprecations", "weight": 5}]},
        },
        "audits": audits,
    }}


def _parse(categories=pagespeed.CATEGORIES):
    result = {"url": "https://ex.com/", "strategy": "mobile", "performance_score": None, "metrics": {},
              "opportunities": [], "diagnostics": [], "field_data_available": False, "error": None}
    return pagespeed.parse_response(_response(), result, categories)


def test_performance_score_and_metrics_unchanged():
    result = _parse()
    assert result["performance_score"] == 67
    assert result["metrics"]["LCP"]["value"] == 3350 and result["metrics"]["LCP"]["source"] == "lab"


def test_lab_extra_metrics_never_include_fid():
    lab = _parse()["lab_metrics"]
    assert set(lab) == {"TBT", "SI", "TTI"} and lab["TBT"]["value"] == 1210
    assert "FID" not in _parse()["metrics"]


def test_performance_audits_count_measured_and_no_data():
    perf = _parse()["performance_audits"]
    # metrics and informative audits are left out: legacy-js, bf-cache, lcp-discovery
    assert (perf["total"], perf["measured"], perf["no_data"], perf["passed"]) == (3, 2, 1, 1)
    assert [a["id"] for a in perf["failing"]] == ["legacy-javascript-insight"]


def test_accessibility_block_with_findings():
    a11y = _parse()["accessibility"]
    assert a11y["score"] == 86
    assert (a11y["total"], a11y["measured"], a11y["no_data"], a11y["passed"]) == (4, 3, 1, 1)
    assert [a["id"] for a in a11y["failing"]] == ["button-name", "color-contrast"]  # heaviest first
    codes = {i["code"]: i for i in a11y["issues"]}
    assert codes["accessibility.button-name"]["severity"] == "medium"
    assert "ai-agents" in codes["accessibility.button-name"]["tags"]
    assert "(2 elements)" in codes["accessibility.button-name"]["finding"]
    assert codes["accessibility.color-contrast"]["severity"] == "medium"


def test_best_practices_block():
    bp = _parse()["best_practices"]
    assert bp["score"] == 92 and (bp["measured"], bp["no_data"]) == (2, 1)
    (issue,) = bp["issues"]
    assert issue["code"] == "best_practices.geolocation-on-start" and issue["severity"] == "medium"


def test_performance_only_request_has_no_extra_blocks():
    result = _parse(categories=["performance"])
    assert "accessibility" not in result and "best_practices" not in result
    assert result["category_scores"] == {"performance": 67}


def test_requested_categories_always_include_performance(monkeypatch):
    seen = {}

    class Resp:
        status_code = 200

        def json(self):
            return _response()

    def fake_get(url, params=None, timeout=None):
        seen["category"] = params["category"]
        return Resp()

    monkeypatch.setattr(pagespeed.requests, "get", fake_get)
    pagespeed.get_pagespeed("https://ex.com/", categories=["accessibility"])
    assert seen["category"] == ["performance", "accessibility"]


# --- 1.32.1: Lighthouse 13 audit names, hidden audits, page facts, descriptions -----

def _lh13():
    """The shapes Lighthouse 13 returns for the audits these fixes read."""
    link = "[Learn more about render blocking](https://developer.chrome.com/docs/performance/insights/render-blocking)."
    audits = {
        "largest-contentful-paint": _audit(0.4, "numeric", numeric=4100),
        "render-blocking-insight": {**_audit(0, "metricSavings", items=6, title="Render blocking requests",
                                             display="Est savings of 860 ms"),
                                    "metricSavings": {"FCP": 850, "LCP": 0},
                                    "description": "Requests are blocking the page's initial render, which may "
                                                   "delay LCP. Deferring or inlining can move these network "
                                                   "requests out of the critical path. " + "Padding words. " * 12 + link},
        "image-delivery-insight": {**_audit(0.5, "metricSavings", items=4, title="Improve image delivery"),
                                   "metricSavings": {"FCP": 0, "LCP": 0}},
        "dom-size-insight": _audit(1, "numeric", items=3, title="Optimize DOM size"),
        "font-display-insight": {**_audit(1, "metricSavings", items=0), "metricSavings": {"INP": 0}},
        "unsized-images": {**_audit(0.5, "metricSavings", items=2, title="Image elements do not have explicit width and height"),
                           "metricSavings": {"CLS": 0.2}},
        "unused-javascript": {**_audit(0.5, "metricSavings", items=1, title="Reduce unused JavaScript"),
                              "details": {"type": "opportunity", "items": [{}], "overallSavingsMs": 450}},
        "mainthread-work-breakdown": {**_audit(0, "metricSavings", items=6, title="Minimize main-thread work"),
                                      "metricSavings": {"TBT": 1050}},
        "long-tasks": {**_audit(1, "informative", items=2, title="Avoid long main-thread tasks"),
                       "metricSavings": {"TBT": 1050}},
        "total-byte-weight": _audit(1, "metricSavings", items=10, numeric=1871037),
        "third-parties-insight": _audit(1, "numeric", items=4, title="3rd parties"),
        "network-requests": _audit(1, "informative", items=29),
        "layout-shifts": _audit(1, "informative", items=2),
        # hidden: Lighthouse keeps these but does not show them
        "max-potential-fid": _audit(0, "numeric", numeric=1060, title="Max Potential First Input Delay"),
        "interactive": _audit(0.42, "numeric", numeric=8012),
        "server-response-time": {**_audit(0, "metricSavings", items=1, title="Initial server response time was short"),
                                 "details": {"type": "opportunity", "items": [{}], "overallSavingsMs": 900}},
    }
    hidden = ("max-potential-fid", "interactive", "server-response-time", "network-requests", "layout-shifts")
    refs = [{"id": "largest-contentful-paint", "group": "metrics", "weight": 25}]
    refs += [{"id": i, "group": "hidden" if i in hidden else "insights", "weight": 0}
             for i in audits if i != "largest-contentful-paint"]
    return {"lighthouseResult": {"categories": {"performance": {"score": 0.5, "auditRefs": refs}}, "audits": audits}}


def _parse13():
    result = {"url": "https://ex.com/", "strategy": "mobile", "performance_score": None, "metrics": {},
              "opportunities": [], "diagnostics": [], "field_data_available": False, "error": None}
    return pagespeed.parse_response(_lh13(), result, ["performance"])


def test_hidden_audits_are_not_listed_as_failing():
    failing = [a["id"] for a in _parse13()["performance_audits"]["failing"]]
    assert "max-potential-fid" not in failing and "interactive" not in failing
    assert "server-response-time" not in failing
    assert "render-blocking-insight" in failing and "mainthread-work-breakdown" in failing
    # Time to Interactive is still read as a lab metric, by its id.
    assert _parse13()["lab_metrics"]["TTI"]["value"] == 8012


def test_opportunities_read_insight_savings_and_older_overall_savings():
    opps = {o["id"]: o for o in _parse13()["opportunities"]}
    assert opps["render-blocking-insight"]["savings_ms"] == 850      # metricSavings
    assert opps["unused-javascript"]["savings_ms"] == 450            # details.overallSavingsMs
    assert opps["mainthread-work-breakdown"]["savings_ms"] == 1050
    # Informative, hidden, zero-saving and CLS-only audits are not time savings.
    for absent in ("long-tasks", "server-response-time", "image-delivery-insight", "unsized-images"):
        assert absent not in opps
    assert [o["savings_ms"] for o in _parse13()["opportunities"]] == [1050, 850, 450]
    assert opps["render-blocking-insight"]["learn_more"].endswith("/insights/render-blocking")


def test_diagnostics_use_the_insight_audit_ids():
    ids = [d["id"] for d in _parse13()["diagnostics"]]
    assert ids == ["render-blocking-insight", "image-delivery-insight"]   # the two scoring under 100


def test_diagnostics_still_read_an_older_lighthouse():
    data = _lh13()
    data["lighthouseResult"]["audits"] = {"render-blocking-resources": _audit(0.4, "numeric", title="Eliminate"),
                                          "uses-webp-images": _audit(0.5, "numeric", title="Next-gen formats")}
    data["lighthouseResult"]["categories"]["performance"]["auditRefs"] = []
    result = {"url": "u", "strategy": "mobile", "performance_score": None, "metrics": {}, "opportunities": [],
              "diagnostics": [], "field_data_available": False, "error": None}
    ids = [d["id"] for d in pagespeed.parse_response(data, result, ["performance"])["diagnostics"]]
    assert ids == ["render-blocking-resources", "uses-webp-images"]


def test_page_facts_come_from_informative_audits():
    assert _parse13()["page_facts"] == {"requests": 29, "long_tasks": 2, "third_parties": 4, "layout_shifts": 2,
                                        "total_bytes": 1871037}
    assert pagespeed.page_facts({}) == {}


def test_description_drops_markdown_links_and_cuts_at_a_word():
    audit = next(a for a in _parse13()["performance_audits"]["failing"] if a["id"] == "render-blocking-insight")
    text = audit["description"]
    assert len(text) <= pagespeed.DESCRIPTION_MAX + 1 and text.endswith("…")
    assert "](" not in text and "https://" not in text and not text.endswith(" …")
    assert audit["learn_more"].endswith("/insights/render-blocking")
    assert pagespeed.plain_description("Short. [Learn more](https://ex.com/a).") == "Short. Learn more."
    assert pagespeed.plain_description(None) == ""


def test_savings_ignore_cls_and_missing_values():
    assert pagespeed.audit_savings_ms({"metricSavings": {"CLS": 0.3}}) == 0
    assert pagespeed.audit_savings_ms({"metricSavings": {"LCP": 600, "FCP": 120}}) == 600
    assert pagespeed.audit_savings_ms({}) == 0


def test_report_lists_every_failing_audit_and_the_page_facts():
    import generate_report as gr
    failing = [{"id": f"audit-{n}", "title": f"Audit {n}", "score": 0, "items": 1, "display": ""} for n in range(22)]
    html = gr._lighthouse_audits_html({"total": 30, "measured": 30, "no_data": 0, "failing": failing}, "Failing audits")
    assert html.count("<tr><td>Audit ") == 22 and "not shown" not in html
    many = failing * 3
    html = gr._lighthouse_audits_html({"total": 70, "measured": 70, "no_data": 0, "failing": many}, "Failing audits")
    assert html.count("<tr><td>Audit ") == gr.LIGHTHOUSE_AUDIT_ROWS and "6 more failing audits not shown" in html
    rows = dict(gr.page_fact_rows({"requests": 5013, "total_bytes": 1017344, "third_parties": 6}))
    assert rows == {"Requests (lab)": "5,013", "Page weight (lab)": "994 KB", "Third-party providers (lab)": "6"}
    assert gr.page_fact_rows(None) == []
