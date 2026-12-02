"""1.32.0: TLS certificate check, broken-image check, and a Learn more link on findings. All offline."""

import os
import ssl
import sys
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import broken_links as bl  # noqa: E402
import generate_report as gr  # noqa: E402
import pagespeed  # noqa: E402
import security_headers as sh  # noqa: E402

NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)


def _cert(days_left, lifetime=90, issuer="Example Trust"):
    fmt = "%b %d %H:%M:%S %Y GMT"
    end = NOW + timedelta(days=days_left)
    return {"notAfter": end.strftime(fmt), "notBefore": (end - timedelta(days=lifetime)).strftime(fmt),
            "issuer": ((("organizationName", issuer),),)}


@pytest.fixture(autouse=True)
def _public_host(monkeypatch):
    monkeypatch.setattr(sh, "validate_url", lambda url: SimpleNamespace(ok=True, reason=""))


# --- certificate ------------------------------------------------------------------

def test_valid_certificate_reports_expiry_and_no_finding():
    out = sh.check_certificate("ex.com", now=NOW, fetch=lambda *a: _cert(60))
    assert out["measured"] and out["valid"] is True and out["issues"] == []
    assert out["days_left"] in (59, 60) and out["issuer"] == "Example Trust" and out["expires"] == "2027-01-31"


def test_certificate_past_its_renewal_window_is_flagged():
    out = sh.check_certificate("ex.com", now=NOW, fetch=lambda *a: _cert(5))
    assert [i["code"] for i in out["issues"]] == ["certificate-expiring"]
    assert out["issues"][0]["severity"] == "medium" and "expires in" in out["issues"][0]["finding"]
    assert out["issues"][0]["learn_more"].startswith("https://")


def test_short_lived_certificate_is_not_flagged_while_renewal_is_on_schedule():
    # A six-day certificate with four days left is healthy: more than a third of its life remains.
    assert sh.check_certificate("ex.com", now=NOW, fetch=lambda *a: _cert(4, lifetime=6))["issues"] == []
    # With one day left it has missed its renewal.
    late = sh.check_certificate("ex.com", now=NOW, fetch=lambda *a: _cert(1, lifetime=6))
    assert [i["code"] for i in late["issues"]] == ["certificate-expiring"]


def test_rejected_certificate_is_critical_with_the_reason():
    def fetch(*a):
        error = ssl.SSLCertVerificationError("verify failed")
        error.verify_message = "certificate has expired"
        raise error
    out = sh.check_certificate("ex.com", now=NOW, fetch=fetch)
    assert out["valid"] is False and out["measured"]
    assert out["issues"][0]["code"] == "certificate-invalid" and out["issues"][0]["severity"] == "critical"
    assert "certificate has expired" in out["issues"][0]["evidence"]


def test_unreachable_port_says_nothing_about_the_certificate():
    def fetch(*a):
        raise ConnectionRefusedError("refused")
    out = sh.check_certificate("ex.com", now=NOW, fetch=fetch)
    assert out["measured"] is False and out["valid"] is None and out["issues"] == [] and out["error"]


def test_blocked_host_is_not_contacted(monkeypatch):
    monkeypatch.setattr(sh, "validate_url", lambda url: SimpleNamespace(ok=False, reason="blocked address"))

    def fetch(*a):
        raise AssertionError("must not connect")
    out = sh.check_certificate("10.0.0.5", now=NOW, fetch=fetch)
    assert out["measured"] is False and "blocked address" in out["error"]


def test_certificate_finding_does_not_touch_the_security_score(monkeypatch):
    headers = {"Strict-Transport-Security": "max-age=31536000; includeSubDomains"}
    monkeypatch.setattr(sh.requests, "get", lambda *a, **k: SimpleNamespace(url="https://ex.com/", headers=headers))
    monkeypatch.setattr(sh, "check_certificate", lambda *a, **k: {
        "measured": True, "valid": True, "issues": [{"code": "certificate-expiring", "severity": "medium",
                                                     "finding": "x"}]})
    with_cert = sh.check_security_headers("https://ex.com/")
    without = sh.check_security_headers("https://ex.com/", certificate=False)
    assert with_cert["score"] == without["score"] == 45
    assert "certificate" in with_cert and "certificate" not in without
    assert "certificate-expiring" in [i["code"] for i in with_cert["issues"]]


def test_certificate_text_for_the_panel():
    assert gr.certificate_text(None) == "Not measured"
    assert gr.certificate_text({"measured": True, "valid": False, "error": "certificate has expired"}) == (
        "Rejected by browsers: certificate has expired")
    assert gr.certificate_text({"measured": True, "valid": True, "expires": "2027-02-13", "days_left": 73,
                                "issuer": "Example Trust"}) == (
        "Valid until 2027-02-13 (73 days left), issued by Example Trust")


# --- broken images ----------------------------------------------------------------

PAGE = """<html><body>
<a href="/about">About</a>
<img src="/ok.png" alt="Fine">
<img src="/gone.png" alt="Hero photo">
<img src="https://cdn.example.net/refused.jpg">
<img src="data:image/gif;base64,R0lGOD" data-src="/lazy-gone.webp">
<img srcset="/set-1x.png 1x, /set-2x.png 2x">
<img src="data:image/png;base64,AAAA">
<img src="/ok.png">
</body></html>"""

STATUS = {"/ok.png": 200, "/gone.png": 404, "/lazy-gone.webp": 410, "/set-1x.png": 200,
          "/refused.jpg": 403, "/about": 200}


def _fake_requests(monkeypatch, head_overrides=None):
    calls = []

    def respond(method):
        def _call(url, **kwargs):
            calls.append((method, url))
            path = "/" + url.split("/", 3)[3] if url.count("/") >= 3 else "/"
            if path == "/":
                return SimpleNamespace(status_code=200, text=PAGE, url=url, history=[],
                                       headers={"content-type": "text/html"},
                                       elapsed=timedelta(milliseconds=5), close=lambda: None)
            status = STATUS.get(path, 200)
            if method == "head" and head_overrides and path in head_overrides:
                status = head_overrides[path]
            return SimpleNamespace(status_code=status, text="", url=url, history=[],
                                   headers={"content-type": "image/png"},
                                   elapsed=timedelta(milliseconds=5), close=lambda: None)
        return _call
    monkeypatch.setattr(bl.requests, "get", respond("get"))
    monkeypatch.setattr(bl.requests, "head", respond("head"))
    return calls


def test_extract_images_reads_lazy_and_srcset_sources_and_skips_data_uris():
    urls = [i["url"] for i in bl.extract_images(PAGE, "https://ex.com/")]
    assert urls == ["https://ex.com/ok.png", "https://ex.com/gone.png", "https://cdn.example.net/refused.jpg",
                    "https://ex.com/lazy-gone.webp", "https://ex.com/set-1x.png"]


def test_broken_images_are_reported_apart_from_links(monkeypatch):
    _fake_requests(monkeypatch)
    result = bl.check_broken_links("https://ex.com/")
    images = result["images"]
    assert images["checked"] == 5
    assert sorted(i["url"] for i in images["broken"]) == ["https://ex.com/gone.png", "https://ex.com/lazy-gone.webp"]
    # A refusal is not a broken image.
    assert [i["url"] for i in images["unverified"]] == ["https://cdn.example.net/refused.jpg"]
    # The link tally, which the score reads, does not see them.
    assert result["summary"]["broken"] == 0 and result["broken"] == [] and result["summary"]["total"] == 1
    issue = next(i for i in result["issues"] if i.get("code") == "broken-images")
    assert issue["severity"] == "medium" and issue["finding"] == "2 images fail to load"
    assert "https://ex.com/gone.png -> HTTP 404" in issue["evidence"]


def test_a_head_only_404_is_not_called_broken(monkeypatch):
    # The image service answers HEAD with 404 but serves the image to GET, as a browser asks.
    calls = _fake_requests(monkeypatch, head_overrides={"/set-1x.png": 404})
    result = bl.check_broken_links("https://ex.com/")
    assert "https://ex.com/set-1x.png" not in [i["url"] for i in result["images"]["broken"]]
    assert ("get", "https://ex.com/set-1x.png") in calls


def test_no_images_flag_skips_the_requests(monkeypatch):
    calls = _fake_requests(monkeypatch)
    result = bl.check_broken_links("https://ex.com/", images=False)
    assert result["images"]["checked"] == 0
    assert not [c for c in calls if c[1].endswith((".png", ".jpg", ".webp"))]


def test_image_cap_counts_what_was_skipped(monkeypatch):
    monkeypatch.setattr(bl, "_check_image", lambda image, timeout: {**image, "status": 200, "error": None})
    many = [{"url": f"https://ex.com/{n}.png", "anchor_text": "", "is_internal": True}
            for n in range(bl.MAX_IMAGES_PER_PAGE + 7)]
    out = bl.check_images(many)
    assert out["checked"] == bl.MAX_IMAGES_PER_PAGE and out["skipped"] == 7


def test_broken_images_leave_the_report_score_alone():
    def data(images):
        sections = {"broken_links": {"summary": {"total": 50, "broken": 0, "soft_404s": 0}, "images": images,
                                     "issues": [bl._broken_image_issue(images["broken"])] if images["broken"] else []},
                    "security": {"score": 90}, "social": {"score": 40}}
        return {"url": "https://ex.com/", "domain": "ex.com", "timestamp": "2026-12-02T10:00:00",
                "environment": {"primary": "Unknown", "runtime": "Unknown", "confidence": "low", "signals": [],
                                "alternatives": []},
                "environment_fixes": [], "sections": sections}
    broken = [{"url": "https://ex.com/gone.png", "status": 404, "anchor_text": "Hero", "is_internal": True}]
    clean = data({"checked": 3, "broken": [], "unverified": [], "skipped": 0})
    dirty = data({"checked": 3, "broken": broken, "unverified": [], "skipped": 0})
    assert gr.calculate_overall_score(clean)["overall"] == gr.calculate_overall_score(dirty)["overall"]
    html = gr.generate_html(dirty, gr.calculate_overall_score(dirty))
    assert "Images that fail to load (shown, not scored)" in html and "https://ex.com/gone.png" in html


# --- learn more -------------------------------------------------------------------

def test_lighthouse_link_is_read_from_the_full_description():
    long = "x" * 400 + " [Learn more about button names](https://dequeuniversity.com/rules/axe/4.11/button-name)."
    assert pagespeed.learn_more_link(long) == "https://dequeuniversity.com/rules/axe/4.11/button-name"
    assert pagespeed.learn_more_link("No link here.") == ""
    assert pagespeed.learn_more_link("[old](http://insecure.example/page)") == ""
    both = "See [the spec](https://example.org/spec). [Learn how](https://developer.chrome.com/docs/x)."
    assert pagespeed.learn_more_link(both) == "https://developer.chrome.com/docs/x"


def test_lighthouse_findings_carry_their_link():
    audits = {"button-name": {"score": 0, "scoreDisplayMode": "binary", "title": "Buttons do not have a name",
                              "description": "Why. [Learn how](https://dequeuniversity.com/rules/axe/4.11/button-name)."}}
    lighthouse = {"categories": {"accessibility": {"score": 0.8, "auditRefs": [{"id": "button-name", "weight": 10}]}},
                  "audits": audits}
    summary = pagespeed.summarize_category(lighthouse, "accessibility")
    assert summary["failing"][0]["learn_more"].endswith("/button-name")
    assert pagespeed._accessibility_issues(summary, "https://ex.com/")[0]["learn_more"].endswith("/button-name")


def test_finding_learn_more_prefers_the_scripts_own_https_link():
    own = {"learn_more": "https://web.dev/articles/why-https-matters"}
    assert gr.finding_learn_more(own, "security") == own["learn_more"]
    assert gr.finding_learn_more({}, "security") == gr.SECTION_LEARN_MORE["security"]
    assert gr.finding_learn_more({}, "technologies") is None


@pytest.mark.parametrize("bad", ["http://ex.com/a", "javascript:alert(1)", 'https://ex.com/"onmouseover="x',
                                 "https://ex.com/a b", 7, None])
def test_unsafe_or_malformed_links_fall_back_to_the_check_link(bad):
    assert gr.finding_learn_more({"learn_more": bad}, "robots") == gr.SECTION_LEARN_MORE["robots"]


def test_every_section_link_is_https_and_names_a_known_check():
    for section, link in gr.SECTION_LEARN_MORE.items():
        assert section in gr.CHECK_LABELS, section
        assert link.startswith("https://") and " " not in link, link


def test_learn_more_reaches_the_summary_and_the_finding_card():
    sections = {"security": {"score": 60, "issues": [{"severity": "medium", "finding": "2 security header(s) missing",
                                                      "fix": "Add them."}]},
                "technologies": {"issues": [{"severity": "info", "finding": "No analytics detected"}]},
                "broken_links": {"summary": {"total": 5, "broken": 0}}, "social": {"score": 40}}
    data = {"url": "https://ex.com/", "domain": "ex.com", "timestamp": "2026-12-02T10:00:00",
            "environment": {"primary": "Unknown", "runtime": "Unknown", "confidence": "low", "signals": [],
                            "alternatives": []},
            "environment_fixes": [], "sections": sections}
    scores = gr.calculate_overall_score(data)
    findings = {f["section"]: f for f in gr.build_summary(data, scores)["findings"]}
    assert findings["security"]["learn_more"] == gr.SECTION_LEARN_MORE["security"]
    assert findings["technologies"]["learn_more"] is None
    html = gr.generate_html(data, scores)
    assert ('<dt>Learn more</dt><dd><a href="https://owasp.org/projects/secure-headers-project" '
            'target="_blank" rel="noopener noreferrer">owasp.org/projects/secure-headers-project</a></dd>') in html
