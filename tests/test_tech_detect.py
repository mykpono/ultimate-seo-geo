"""tech_detect.py: CMS, framework, analytics, hosting and CDN fingerprints."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import tech_detect as td  # noqa: E402

NEXT_ON_VERCEL = """<html><head>
<script src="/_next/static/chunks/main.js"></script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-ABC123XYZ"></script>
<script>gtag('config', 'G-ABC123XYZ');</script>
</head><body><div id="__next"></div><script id="__NEXT_DATA__" type="application/json">{}</script></body></html>"""


def test_next_on_vercel_with_ga4():
    result = td.detect(NEXT_ON_VERCEL, {"x-vercel-id": "fra1::abc", "server": "Vercel", "x-vercel-cache": "HIT"})
    assert result["by_category"]["framework"] == ["Next.js", "React"]
    assert result["by_category"]["analytics"] == ["Google Analytics 4"]
    assert result["hosting"] == "Vercel" and result["primary_platform"] == "Next.js"
    assert result["issues"] == []


def test_wordpress_behind_cloudflare_on_nginx():
    html = '<link rel="stylesheet" href="/wp-content/themes/x/style.css"><meta name="generator" content="WordPress 6.6">'
    result = td.detect(html, {"server": "cloudflare", "cf-ray": "8a1-LHR"})
    assert result["by_category"]["cms"] == ["WordPress"]
    assert result["cdn"] == "Cloudflare" and result["hosting"] is None
    assert result["primary_platform"] == "WordPress"


def test_webflow_and_gtm():
    html = '<html data-wf-site="123" data-wf-page="456"><script src="https://www.googletagmanager.com/gtm.js?id=GTM-ABCD12"></script>'
    result = td.detect(html, {})
    assert "Webflow" in result["by_category"]["cms"] and result["by_category"]["tag_manager"] == ["Google Tag Manager"]
    assert result["headers_read"] is False


def test_universal_analytics_is_a_low_finding():
    result = td.detect("<script>ga('create', 'UA-123456-1', 'auto');</script>", {})
    (issue,) = result["issues"]
    assert issue["code"] == "technologies.universal-analytics" and issue["severity"] == "low"


def test_no_match_is_not_a_finding():
    result = td.detect("<html><body>Hello</body></html>", {"server": "custom"})
    assert result["technologies"] == [] and result["issues"] == [] and result["primary_platform"] is None


def test_nginx_does_not_match_inside_other_words():
    result = td.detect("", {"server": "openresty"})
    assert result["by_category"]["server"] == []


def test_every_rule_uses_a_known_category():
    for _name, category, _patterns in td._HTML_RULES + td._HEADER_RULES:
        assert category in td.CATEGORIES


def test_a_page_that_mentions_woocommerce_is_not_a_store():
    # wordpress.org/news links to WooCommerce and ships "isWooCommerceBlocksEnabled" (live, 2026-11-30).
    html = '<link href="/wp-content/themes/x.css"><script>var c={isWooCommerceBlocksEnabled:false}</script>'
    assert td.detect(html, {})["by_category"]["ecommerce"] == []
    store = '<body class="home woocommerce-no-js"><link href="/wp-content/plugins/woocommerce/assets/x.css">'
    assert td.detect(store, {})["by_category"]["ecommerce"] == ["WooCommerce"]
