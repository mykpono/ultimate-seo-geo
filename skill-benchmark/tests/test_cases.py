import pytest

from seo_geo_benchmark.cases import BROKEN_FILES, CASES, robots_allowed, score

FIXED = {
    "c1": """User-agent: *
Disallow: /cart/
Disallow: /account/
Disallow: /search?
Disallow: /print/
Disallow: /internal-reports/

User-agent: GPTBot
Disallow: /

User-agent: Google-Extended
Disallow: /

Sitemap: https://www.example-shop.com/sitemap.xml
""",
    "c2": """{
  "@context": "https://schema.org",
  "@type": "Product",
  "name": "Trailhead 2 Hiking Boot",
  "image": "https://www.northpeak.example/img/trailhead-2.jpg",
  "sku": "TH2-BRN-42",
  "brand": {"@type": "Brand", "name": "Northpeak"},
  "aggregateRating": {"@type": "AggregateRating", "ratingValue": "4.6", "reviewCount": "212"},
  "offers": {"@type": "Offer", "price": "149.00", "priceCurrency": "USD",
             "availability": "https://schema.org/InStock", "priceValidUntil": "2027-12-31",
             "url": "https://www.northpeak.example/boots/trailhead-2"}
}""",
    "c3": """<link rel="canonical" href="https://www.example.com/uk/pricing/">
<link rel="alternate" hreflang="en-US" href="https://www.example.com/us/pricing/">
<link rel="alternate" hreflang="en-GB" href="https://www.example.com/uk/pricing/">
<link rel="alternate" hreflang="de-DE" href="https://www.example.com/de/preise/">
<link rel="alternate" hreflang="fr-CA" href="https://www.example.com/ca-fr/tarifs/">
<link rel="alternate" hreflang="x-default" href="https://www.example.com/us/pricing/">""",
    "c4": """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Heat Pump Costs: 2026 Price Guide</title>
<meta name="robots" content="index, follow, max-snippet:-1">
<meta name="googlebot" content="notranslate">
<meta name="description" content="What an air-source heat pump costs installed in 2026, with price ranges.">
<link rel="canonical" href="https://www.example.com/guides/heat-pump-costs/">
<meta property="og:url" content="https://www.example.com/guides/heat-pump-costs/">
<link rel="alternate" type="application/rss+xml" href="/feed.xml">
</head>
<body>
<div class="cookie-banner" data-nosnippet>We use cookies.</div>
<main><h1>Heat Pump Costs: 2026 Price Guide</h1><p>Text.</p></main>
</body>
</html>""",
    "c5": """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://www.example.org/</loc><lastmod>2026-11-30</lastmod></url>
  <url><loc>https://www.example.org/services/</loc><lastmod>2026-11-30</lastmod></url>
  <url><loc>https://www.example.org/services/roof-repair/</loc></url>
  <url><loc>https://www.example.org/blog/gutters/</loc></url>
  <url><loc>https://www.example.org/contact/</loc></url>
  <url><loc>https://www.example.org/about/</loc><lastmod>2026-10-02T09:15:00+00:00</lastmod></url>
  <url><loc>https://www.example.org/blog/gutters-&amp;-downpipes/</loc></url>
</urlset>""",
}


def _as_answer(body: str) -> str:
    return f"Here is the corrected file.\n\n```\n{body}\n```\n\nChanges:\n- `Disallow: /print/` and so on.\n"


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_correct_fix_scores_100(case):
    checks = case.check(_as_answer(FIXED[case.id]))
    assert all(checks.values()), [k for k, v in checks.items() if not v]


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_unchanged_broken_file_scores_low(case):
    checks = case.check(_as_answer(BROKEN_FILES[case.id]))
    assert score(checks) <= 50, checks


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_prompt_contains_the_broken_file(case):
    assert BROKEN_FILES[case.id].strip() in case.prompt


def test_robots_group_override_and_longest_match():
    txt = "User-agent: *\nDisallow: /cart/\n\nUser-agent: Googlebot\nAllow: /blog/\n"
    assert robots_allowed(txt, "googlebot", "/cart/x")  # own group replaces the * group
    assert not robots_allowed(txt, "bingbot", "/cart/x")
    txt = "User-agent: *\nDisallow: /p\nAllow: /products/\nDisallow: /*.pdf$\n"
    assert robots_allowed(txt, "x", "/products/a") and not robots_allowed(txt, "x", "/print/1")
    assert not robots_allowed(txt, "x", "/a/b.pdf") and robots_allowed(txt, "x", "/a/b.pdf?x=1")


def test_common_wrong_fixes_lose_the_matching_check():
    # Googlebot keeps its own group without the shared rules: cart stays open to Google.
    wrong = FIXED["c1"] + "\nUser-agent: Googlebot\nDisallow: /internal-reports/\n"
    assert not CASES[0].check(_as_answer(wrong))["googlebot_blocked_from_private_areas"]
    # ChatGPT search given a bare allow-all group: private areas open to it.
    wrong = FIXED["c1"] + "\nUser-agent: OAI-SearchBot\nAllow: /\n"
    assert not CASES[0].check(_as_answer(wrong))["chatgpt_search_blocked_from_private_areas"]
    # en-UK left in place.
    wrong = FIXED["c3"].replace("en-GB", "en-UK")
    c = CASES[2].check(_as_answer(wrong))
    assert not c["all_codes_well_formed"] and not c["en_gb_points_to_uk_page"]
    # noindex removed but snippets still switched off.
    wrong = FIXED["c4"].replace('content="notranslate"', 'content="max-snippet:0, notranslate"')
    assert not CASES[3].check(_as_answer(wrong))["snippets_allowed"]
    # Unescaped ampersand: the file still cannot be read.
    wrong = FIXED["c5"].replace("&amp;", "&")
    assert not any(CASES[4].check(_as_answer(wrong)).values())
