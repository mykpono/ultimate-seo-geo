"""preferred_sources_checker.py after Google renamed preferred sources to Favorites (Dec 2026).

Google's page: <div google-favorites-btn data-label="..."></div> (default, source, creator);
the old google-add-preferred-source-btn "continues to work"; deeplink /preferences/favorites?q=.
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import preferred_sources_checker as psc  # noqa: E402

JS = '<script async src="https://news.google.com/swg/js/v1/publisher.js"></script>'


def check(monkeypatch, html, url="https://example.com/"):
    monkeypatch.setattr(psc, "_fetch", lambda u, timeout=15: (u, html, 200))
    result = psc.check_preferred_sources(url)
    return result, psc.build_findings(result)


def test_the_favorites_button_with_a_label_is_detected(monkeypatch):
    result, findings = check(monkeypatch, JS + '<div class="x" google-favorites-btn data-label="creator"></div>')
    assert result["implemented"] and result["button_attribute"] == "favorites"
    assert result["button_labels"] == ["creator"]
    assert findings == []


def test_the_old_attribute_still_counts_and_gets_an_optional_note(monkeypatch):
    result, findings = check(monkeypatch, JS + "<div google-add-preferred-source-btn></div>")
    assert result["implemented"] and result["button_attribute"] == "legacy"
    note = next(f for f in findings if "pre-Favorites" in f["finding"])
    assert note["severity"] == "info" and "continues to work" in note["impact"]


def test_both_deeplink_routes_are_read(monkeypatch):
    html = ('<a href="https://www.google.com/preferences/favorites?q=example.com">a</a>'
            '<a href="https://google.com/preferences/source?q=example.org">b</a>')
    result, findings = check(monkeypatch, html)
    assert result["deeplink_targets"] == ["example.com", "example.org"]
    assert result["deeplink_routes"] == ["favorites", "source"]
    assert any("pre-Favorites" in f["finding"] for f in findings)


def test_an_undocumented_label_is_noted(monkeypatch):
    _, findings = check(monkeypatch, JS + '<div google-favorites-btn data-label="publisher"></div>')
    assert any("not a documented value: publisher" in f["finding"] for f in findings)


def test_a_button_without_publisher_js_is_still_a_warning(monkeypatch):
    _, findings = check(monkeypatch, "<div google-favorites-btn></div>")
    warning = next(f for f in findings if f["severity"] == "warning")
    assert "publisher.js" in warning["finding"]


def test_no_opt_in_recommends_the_current_markup(monkeypatch):
    _, findings = check(monkeypatch, "<p>nothing</p>")
    assert "google-favorites-btn" in findings[0]["fix"] and "Favorites" in findings[0]["finding"]
