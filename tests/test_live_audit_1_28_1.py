"""1.28.1: defects found on a live audit of a Next.js site (2026-11-30).

Each test is named after what the live run showed. Fixtures use made-up names.
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)

import content_quality  # noqa: E402
import entity_checker  # noqa: E402
import generate_report as gr  # noqa: E402
import image_checker  # noqa: E402
import pagespeed  # noqa: E402
import sitemap_checker as sc  # noqa: E402
import tech_detect  # noqa: E402
from bs4 import BeautifulSoup  # noqa: E402

SITE = "https://fieldnotes.example/"


# --- 1. PageSpeed key from the environment ------------------------------------------------

class _Resp:
    status_code = 500

    def json(self):
        return {}


def _capture(monkeypatch):
    seen = {}

    def fake_get(url, params=None, timeout=None):
        seen["params"] = dict(params or {})
        return _Resp()

    monkeypatch.setattr(pagespeed.requests, "get", fake_get)
    return seen


def test_pagespeed_reads_the_key_from_the_environment(monkeypatch):
    seen = _capture(monkeypatch)
    monkeypatch.setenv("PAGESPEED_API_KEY", "env-key-123")
    pagespeed.get_pagespeed(SITE)
    assert seen["params"]["key"] == "env-key-123"


def test_an_explicit_key_wins_over_the_environment(monkeypatch):
    seen = _capture(monkeypatch)
    monkeypatch.setenv("PAGESPEED_API_KEY", "env-key-123")
    pagespeed.get_pagespeed(SITE, api_key="flag-key")
    assert seen["params"]["key"] == "flag-key"


def test_no_key_anywhere_sends_no_key(monkeypatch):
    seen = _capture(monkeypatch)
    monkeypatch.delenv("PAGESPEED_API_KEY", raising=False)
    pagespeed.get_pagespeed(SITE)
    assert "key" not in seen["params"]


def test_the_key_is_never_in_an_error(monkeypatch):
    def boom(url, params=None, timeout=None):
        raise pagespeed.requests.exceptions.ConnectionError(f"failed: {url}?key={params['key']}")

    monkeypatch.setattr(pagespeed.requests, "get", boom)
    monkeypatch.setenv("PAGESPEED_API_KEY", "env-key-123")
    result = pagespeed.get_pagespeed(SITE)
    assert result["error"] and "env-key-123" not in json.dumps(result)


def test_the_report_no_longer_tells_users_to_pass_a_flag_it_cannot_pass():
    src = open(os.path.join(SCRIPTS, "generate_report.py"), encoding="utf-8").read()
    assert "--api-key" not in src and "PAGESPEED_API_KEY" in src


# --- 2. LCP candidate on a container-sized hero ------------------------------------------

HERO_SRCSET = "/_next/image?url=%2Fhero.jpg&w=640&q=75 640w, /_next/image?url=%2Fhero.jpg&w=1920&q=75 1920w"
LOGOS = '<img alt="Fieldnotes" src="/logo.svg" width="197" height="24"><img alt="Fieldnotes" src="/logo-dark.svg" width="197" height="24">'
CUSTOMER_LOGOS = "".join(f'<img alt="Customer {i}" src="/c{i}.svg" loading="lazy" width="{w}" height="40">' for i, w in enumerate((100, 140, 183)))
BELOW_FOLD = ('<img alt="An inspector checking a joint" src="/site.jpg" loading="lazy" decoding="async" data-nimg="fill" '
              'style="position:absolute;height:100%;width:100%;left:0;top:0">')


def _page(hero, head=""):
    return f"<html><head>{head}</head><body><header>{LOGOS}</header><main>{hero}{CUSTOMER_LOGOS}{BELOW_FOLD}</main></body></html>"


def _lcp(html):
    soup = BeautifulSoup(html, "html.parser")
    return image_checker.lcp_candidate_with_basis(soup.find_all("img"), soup)


def _lazy_findings(html):
    return [i for i in image_checker.analyze_html(html, SITE)["issues"] if 'loading="lazy"' in i["finding"]]


def test_a_fill_hero_with_fetchpriority_is_the_candidate_and_raises_nothing():
    hero = (f'<img alt="" fetchPriority="high" decoding="async" data-nimg="fill" srcset="{HERO_SRCSET}" '
            'src="/_next/image?url=%2Fhero.jpg&w=1920&q=75" style="position:absolute;height:100%;width:100%;left:0;top:0">')
    head = f'<link rel="preload" as="image" imageSrcSet="{HERO_SRCSET}" imageSizes="100vw" fetchPriority="high">'
    img, basis = _lcp(_page(hero, head))
    assert "hero.jpg" in img["src"] and basis == "fetchpriority"
    result = image_checker.analyze_html(_page(hero, head), SITE)
    assert _lazy_findings(_page(hero, head)) == []
    assert not any(i["severity"] in ("critical", "high") for i in result["issues"])


def test_a_preloaded_hero_is_the_candidate_without_fetchpriority():
    hero = f'<img alt="" srcset="{HERO_SRCSET}" src="/_next/image?url=%2Fhero.jpg&w=1920&q=75">'
    head = f'<link rel="preload" as="image" imagesrcset="{HERO_SRCSET}">'
    img, basis = _lcp(_page(hero, head))
    assert "hero.jpg" in img["src"] and basis == "preload"
    assert _lazy_findings(_page(hero, head)) == []


def test_a_preload_matched_by_href():
    hero = '<img alt="" src="/hero.webp">'
    img, basis = _lcp(_page(hero, '<link rel="preload" as="image" href="/hero.webp">'))
    assert img["src"] == "/hero.webp" and basis == "preload"


@pytest.mark.parametrize("attrs", ['data-nimg="fill"', 'style="position: absolute; width: 100%; height: 100%"'])
def test_a_decorative_image_that_fills_its_box_counts_as_large(attrs):
    img, basis = _lcp(_page(f'<img alt="" src="/hero.jpg" {attrs}>'))
    assert img["src"] == "/hero.jpg" and basis == "first"


def test_a_small_logo_with_fetchpriority_is_not_the_candidate():
    html = ('<img alt="Fieldnotes" src="/logo.svg" width="120" height="24" fetchpriority="high">'
            '<img alt="A weld seam" src="/hero.jpg" width="1200" height="600">')
    img, basis = _lcp(html)
    assert img["src"] == "/hero.jpg" and basis == "first"


def test_a_lazy_candidate_picked_after_unsized_decorative_images_is_high_not_critical():
    html = _page('<img alt="" src="/mystery.jpg">')   # no size, no hint: may or may not be the hero
    img, basis = _lcp(html)
    assert img["src"] == "/site.jpg" and basis == "first-after-skipped"
    (finding,) = _lazy_findings(html)
    assert finding["severity"] == "high" and "inferred" in finding["evidence"] and finding["confidence"] == "Likely"


LOGO_STRIP = "".join(f'<img alt="Customer {i}" src="data:image/png;base64,AAAA" width="140" height="40" loading="lazy">'
                     for i in range(14))


def test_a_lazy_image_after_a_long_logo_strip_is_a_hypothesis_not_a_critical_lcp_finding():
    """A text hero, two logo strips, then a card image 800px down: the LCP element is text."""
    html = f'<main><h1>Marketing automation</h1>{LOGO_STRIP}<img alt="A speaker on stage" src="/card.png" loading="lazy"></main>'
    img, basis = _lcp(html)
    assert img["src"] == "/card.png" and basis == "first-after-many"
    result = image_checker.analyze_html(html, SITE)
    (finding,) = _lazy_findings(html)
    assert finding["severity"] == "warning" and finding["confidence"] == "Hypothesis"
    assert "14 images come before it" in finding["evidence"]
    assert not any("fetchpriority" in i["finding"] or i["finding"].startswith("LCP") for i in result["issues"])
    assert result["lcp_srcset"] is None
    assert gr.finding_code("image_seo", finding, finding["finding"]) == gr.finding_code(
        "image_seo", {}, 'First <img> has loading="lazy" — this delays the LCP element.')


def test_a_priority_hint_still_wins_after_a_long_logo_strip():
    img, basis = _lcp(f'{LOGO_STRIP}<img alt="Hero" src="/hero.jpg" fetchpriority="high">')
    assert img["src"] == "/hero.jpg" and basis == "fetchpriority"


def test_a_lazy_first_content_image_is_still_critical():
    (finding,) = _lazy_findings('<main><img alt="A weld seam" src="/hero.jpg" loading="lazy"></main>')
    assert finding["severity"] == "critical" and finding["finding"].startswith("LCP candidate")


@pytest.mark.parametrize("old_wording, html", [
    ('First <img> has loading="lazy" — this delays the LCP element.', '<img alt="A" src="/h.jpg" loading="lazy" fetchpriority="high" srcset="/h.jpg 1x">'),
    ('First <img> is missing fetchpriority="high".', '<img alt="A" src="/h.jpg" srcset="/h.jpg 1x">'),
    ("First <img> has no srcset attribute.", '<img alt="A" src="/h.jpg" fetchpriority="high">'),
])
def test_reworded_lcp_findings_keep_their_finding_code_and_key(old_wording, html):
    """A --previous comparison against a pre-1.28.1 summary must not read them as resolved and new."""
    (issue,) = [i for i in image_checker.analyze_html(html, SITE)["issues"] if i["finding"].startswith("LCP candidate")]
    assert gr.finding_code("image_seo", {}, old_wording) == gr.finding_code("image_seo", issue, issue["finding"])


# --- 6. Home-page findings that do not apply -----------------------------------------------

PRODUCT_COPY = ("The report is done when the job is. Reports show every joint on the job. Your data shows up in one place. "
                "Download the report from the dashboard. Our research team answers within a day. Take the survey.")


def test_a_reporting_product_describing_itself_makes_no_claims():
    data = content_quality.analyze_html(f"<main><p>{PRODUCT_COPY}</p></main>", SITE)
    assert data["claim_count"] == 0 and not any("citation" in i["finding"] for i in data["issues"])


@pytest.mark.parametrize("sentence", [
    "Rework fell 40% in the first quarter.",
    "A 2024 study found fewer failed joints.",
    "Research shows inspectors save an hour a day.",
    "According to the standards body, the limit is lower.",
    "A report from the trade association found costs rose.",
    "A recent industry survey covered small shops.",
    "Teams finish 3x faster.",
])
def test_figures_and_source_wording_are_still_claims(sentence):
    assert content_quality.analyze_html(f"<main><p>{sentence}</p></main>", SITE)["claim_count"] == 1


def _codes(data):
    return [i["finding"] for i in data["issues"]]


def test_a_home_page_is_not_asked_for_a_byline_or_a_date():
    home = content_quality.analyze_html("<main><p>Hello.</p></main>", SITE)
    article = content_quality.analyze_html("<main><p>Hello.</p></main>", SITE + "blog/how-to-inspect")
    assert not any("byline" in f or "date" in f for f in _codes(home)) and home["byline_and_date_assessed"] is False
    assert any("byline" in f for f in _codes(article)) and any("date" in f for f in _codes(article))
    assert home["score"] == article["score"] + 15


def _nap_findings(node):
    html = f'<html><body><script type="application/ld+json">{json.dumps(node)}</script><p>Software for inspectors.</p></body></html>'
    soup = BeautifulSoup(html, "html.parser")
    return [i["finding"] for i in entity_checker.check_nap_consistency(soup, entity_checker.extract_entities_from_schema(soup))]


def test_an_organization_is_not_asked_for_a_phone_number():
    assert not any("phone" in f for f in _nap_findings({"@context": "https://schema.org", "@type": "Organization", "name": "Fieldnotes"}))


@pytest.mark.parametrize("types", ["LocalBusiness", ["Organization", "Dentist"]])
def test_a_local_business_or_subtype_still_is(types):
    assert any("phone" in f for f in _nap_findings({"@context": "https://schema.org", "@type": types, "name": "Fieldnotes"}))


# --- 5. Analytics that load after consent ----------------------------------------------------

def test_tech_detect_says_unseen_not_absent():
    result = tech_detect.detect('<script src="/_next/static/chunks/main.js"></script>', {"server": "Vercel"})
    assert result["by_category"]["analytics"] == [] and result["not_seen"] == ["analytics", "tag_manager"]
    assert "not visible" in result["not_seen_note"] and result["issues"] == []


def test_the_report_panel_shows_an_unseen_analytics_row():
    data = {"url": SITE, "domain": "fieldnotes.example", "timestamp": "2026-11-30T10:00:00",
            "environment": {"primary": "Unknown", "runtime": "Unknown", "confidence": "low", "signals": [], "alternatives": []},
            "environment_fixes": [],
            "sections": {"onpage": {"title": "t", "meta_description": "m", "h1": ["h"], "canonical": SITE, "issues": []},
                         "technologies": {"measured": True, "by_category": {"framework": ["Next.js"], "hosting": ["Vercel"]}, "issues": []}}}
    html = gr.generate_html(data, gr.calculate_overall_score(data))
    assert gr.TECH_NOT_SEEN in html and html.count(gr.TECH_NOT_SEEN) == 2   # Analytics and Tag manager


# --- 7. Sitemap readings -----------------------------------------------------------------------

NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


def _entries(n, lastmod):
    return [{"url": f"{SITE}p{i}", "lastmod": lastmod, "source": "sm"} for i in range(n)]


def test_a_shared_lastmod_that_is_not_today_is_a_question_not_a_defect():
    r, issues = sc.analyze_lastmod(_entries(80, "2026-11-27"), check_pages=False, now=NOW)
    (issue,) = [i for i in issues if "same date" in i["finding"]]
    assert issue["severity"] == "info" and "confirm a sitewide change" in issue["fix"] and "build time" not in issue["fix"]
    assert r["most_common_is_today"] is False


def test_a_shared_lastmod_of_today_is_still_the_build_time_warning():
    _, issues = sc.analyze_lastmod(_entries(80, "2026-11-30"), check_pages=False, now=NOW)
    (issue,) = [i for i in issues if "same date" in i["finding"]]
    assert issue["severity"] == "warning" and "build time" in issue["fix"]


def test_theme_grouped_child_sitemaps_are_counted_not_called_unorganised():
    base = SITE + "sitemap"
    ents = ([{"url": f"{SITE}{sec}/p{i}", "source": f"{base}-library.xml"} for sec in ("standards", "methods", "glossary") for i in range(5)]
            + [{"url": f"{SITE}customers/c{i}", "source": f"{base}-customers.xml"} for i in range(6)])
    files = [{"url": base + ".xml", "status": 200, "url_count": 0, "is_index": True, "bytes": 0},
             {"url": f"{base}-library.xml", "status": 200, "url_count": 15, "is_index": False, "bytes": 0},
             {"url": f"{base}-customers.xml", "status": 200, "url_count": 6, "is_index": False, "bytes": 0}]
    _, issues = sc.analyze_structure(files, ents, "fieldnotes.example", is_index=True)
    (issue,) = [i for i in issues if "top-level path" in i["finding"]]
    assert issue["finding"].startswith("1 of 2 child sitemap files") and "sitemap-library.xml: 3 paths" in issue["evidence"]
    assert issue["severity"] == "info" and not any("not organised" in i["finding"] for i in issues)


# --- 4. agent_readability.py given a URL ---------------------------------------------------

def test_agent_readability_fetches_a_url(monkeypatch, capsys):
    import agent_readability
    import fetch_page as fp

    monkeypatch.setattr(fp, "fetch_page", lambda url, timeout=20: {"content": "<main><button><svg></svg></button></main>", "error": None})
    monkeypatch.setattr(sys, "argv", ["agent_readability.py", SITE, "--json"])
    assert agent_readability.main() == 0
    out = json.loads(capsys.readouterr().out)
    assert out["measured"] is True and out["counts"]["button"] == 1


def test_agent_readability_missing_file_says_what_to_pass():
    proc = subprocess.run([sys.executable, os.path.join(SCRIPTS, "agent_readability.py"), "no-such-file.html", "--json"],
                          capture_output=True, text=True)
    assert proc.returncode == 1 and "Pass saved HTML or an http(s) URL" in json.loads(proc.stdout)["error"]
