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
