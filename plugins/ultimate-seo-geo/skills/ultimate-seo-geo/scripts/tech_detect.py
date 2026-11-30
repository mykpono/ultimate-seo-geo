#!/usr/bin/env python3
"""Technology detection: CMS, framework, analytics, tag manager, hosting and CDN of a site.

Read from the homepage's HTML and response headers, so fixes can be written for
the platform the site actually runs on ("in vercel.json headers()", "in Webflow
Site settings > Custom code") instead of generic advice. Detection is by
fingerprint (asset paths, globals, generator meta, response headers) in the raw
HTML: a tag a script injects after load (analytics added by a tag manager or a
framework's script loader) is not seen, and a site can hide any fingerprint, so
absence of a match proves nothing and is never a finding.

Usage:
    python tech_detect.py https://example.com
    python tech_detect.py https://example.com --json
    python tech_detect.py https://example.com --html page.html --json   # no fetch; headers not read
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Tags in these categories are commonly injected after consent or on first
# interaction, so they are missing from the served HTML of sites that do run them.
LATE_LOADED = ("analytics", "tag_manager")
NOT_SEEN_NOTE = "none in the served HTML; consent-gated or lazy-loaded tags are not visible to this check"
CATEGORIES = ("cms", "framework", "ecommerce", "analytics", "tag_manager", "hosting", "cdn", "server")
CATEGORY_LABELS = {
    "cms": "CMS / site builder", "framework": "JavaScript framework", "ecommerce": "Ecommerce",
    "analytics": "Analytics", "tag_manager": "Tag manager", "hosting": "Hosting", "cdn": "CDN",
    "server": "Web server",
}

# (name, category, html substrings or regexes ("re:" prefix), header rules {header: substring or "" for presence})
_HTML_RULES = [
    # CMS / site builders
    ("WordPress", "cms", ["wp-content/", "wp-includes/", "re:<meta[^>]+generator[^>]+wordpress"]),
    ("Shopify", "ecommerce", ["cdn.shopify.com", "shopify.theme", "shopify-section"]),
    ("Wix", "cms", ["static.wixstatic.com", "wix-bolt", "re:<meta[^>]+generator[^>]+wix"]),
    ("Webflow", "cms", ["data-wf-site", "data-wf-page", "assets.website-files.com", "cdn.prod.website-files.com"]),
    ("Squarespace", "cms", ["static1.squarespace.com", "squarespace-cdn.com", "re:<!-- this is squarespace"]),
    ("Ghost", "cms", ["re:<meta[^>]+generator[^>]+ghost"]),
    ("Drupal", "cms", ["drupal-settings-json", "/sites/default/files/", "re:<meta[^>]+generator[^>]+drupal"]),
    ("Joomla", "cms", ["re:<meta[^>]+generator[^>]+joomla"]),
    ("HubSpot CMS", "cms", ["re:<meta[^>]+generator[^>]+hubspot", "hs-sites.com", "hubspotusercontent"]),
    ("Framer", "cms", ["framerusercontent.com", "re:<meta[^>]+generator[^>]+framer"]),
    ("Blogger", "cms", ["www.blogger.com/static", "bloggerusercontent.com"]),
    ("Contentful", "cms", ["images.ctfassets.net", "videos.ctfassets.net"]),
    ("Sanity", "cms", ["cdn.sanity.io"]),
    ("Storyblok", "cms", ["a.storyblok.com"]),
    ("Docusaurus", "cms", ["re:<meta[^>]+generator[^>]+docusaurus"]),
    ("Hugo", "cms", ["re:<meta[^>]+generator[^>]+hugo"]),
    ("Jekyll", "cms", ["re:<meta[^>]+generator[^>]+jekyll"]),
    ("Eleventy", "cms", ["re:<meta[^>]+generator[^>]+eleventy"]),
    ("WooCommerce", "ecommerce", ["wp-content/plugins/woocommerce/", "woocommerce-no-js"]),
    ("Magento", "ecommerce", ["mage/cookies", "magento_", "re:\"magento"]),
    ("BigCommerce", "ecommerce", ["cdn11.bigcommerce.com", "bigcommerce.com/s-"]),
    # Frameworks
    ("Next.js", "framework", ["/_next/", "__next_data__", "re:self\\.__next_f"]),
    ("Nuxt", "framework", ["/_nuxt/", "__nuxt__", "window.__nuxt"]),
    ("Gatsby", "framework", ["___gatsby", "re:<meta[^>]+generator[^>]+gatsby"]),
    ("Astro", "framework", ["astro-island", "/_astro/", "re:<meta[^>]+generator[^>]+astro"]),
    ("SvelteKit", "framework", ["__sveltekit", "data-sveltekit"]),
    ("Remix", "framework", ["__remixcontext", "__remixmanifest"]),
    ("Angular", "framework", ["re:ng-version=\""]),
    ("Vue", "framework", ["re:data-v-[0-9a-f]{8}", "data-server-rendered=\"true\""]),
    ("React", "framework", ["data-reactroot", "re:react(?:-dom)?(?:\\.production)?(?:\\.min)?\\.js"]),
    ("jQuery", "framework", ["re:jquery(?:[.-][0-9.]+)?(?:\\.min)?\\.js"]),
    # Analytics
    ("Google Analytics 4", "analytics", ["re:googletagmanager\\.com/gtag/js\\?id=g-", "re:gtag\\(\\s*['\"]config['\"]\\s*,\\s*['\"]g-"]),
    ("Universal Analytics (retired)", "analytics", ["re:gtag/js\\?id=ua-", "re:['\"]ua-\\d{4,10}-\\d{1,4}['\"]", "google-analytics.com/analytics.js"]),
    ("Segment", "analytics", ["cdn.segment.com"]),
    ("Mixpanel", "analytics", ["cdn.mxpnl.com", "mixpanel.init"]),
    ("Amplitude", "analytics", ["cdn.amplitude.com", "amplitude.getinstance", "re:amplitude\\.init\\("]),
    ("PostHog", "analytics", ["posthog.init", "i.posthog.com", "posthog.com/static/array.js"]),
    ("Heap", "analytics", ["cdn.heapanalytics.com", "heap.load("]),
    ("Hotjar", "analytics", ["static.hotjar.com"]),
    ("Microsoft Clarity", "analytics", ["clarity.ms/tag"]),
    ("Plausible", "analytics", ["plausible.io/js"]),
    ("Fathom", "analytics", ["cdn.usefathom.com"]),
    ("Matomo", "analytics", ["matomo.js", "piwik.js"]),
    ("HubSpot tracking", "analytics", ["js.hs-scripts.com", "js.hs-analytics.net"]),
    ("Meta Pixel", "analytics", ["connect.facebook.net/en_us/fbevents.js", "re:fbq\\(\\s*['\"]init"]),
    ("LinkedIn Insight Tag", "analytics", ["snap.licdn.com"]),
    ("Vercel Web Analytics", "analytics", ["/_vercel/insights"]),
    ("Vercel Speed Insights", "analytics", ["/_vercel/speed-insights"]),
    ("Cloudflare Web Analytics", "analytics", ["static.cloudflareinsights.com"]),
    # Tag managers
    ("Google Tag Manager", "tag_manager", ["googletagmanager.com/gtm.js", "re:gtm-[a-z0-9]{4,9}"]),
    ("Tealium", "tag_manager", ["tags.tiqcdn.com"]),
    ("Adobe Launch", "tag_manager", ["assets.adobedtm.com"]),
]

# (name, category, [(header, substring-or-empty-for-presence), ...])
_HEADER_RULES = [
    ("Vercel", "hosting", [("x-vercel-id", ""), ("x-vercel-cache", ""), ("server", "vercel")]),
    ("Netlify", "hosting", [("x-nf-request-id", ""), ("server", "netlify")]),
    ("GitHub Pages", "hosting", [("server", "github.com")]),
    ("Heroku", "hosting", [("via", "vegur")]),
    ("Fly.io", "hosting", [("fly-request-id", ""), ("server", "fly/")]),
    ("Render", "hosting", [("x-render-origin-server", "")]),
    ("WP Engine", "hosting", [("x-powered-by", "wp engine"), ("wpe-backend", "")]),
    ("Kinsta", "hosting", [("x-kinsta-cache", "")]),
    ("Pantheon", "hosting", [("x-pantheon-styx-hostname", "")]),
    ("Google Cloud", "hosting", [("server", "google frontend")]),
    ("Microsoft Azure", "hosting", [("x-azure-ref", ""), ("x-ms-request-id", "")]),
    ("Amazon S3", "hosting", [("server", "amazons3")]),
    ("Shopify", "ecommerce", [("x-shopid", ""), ("powered-by", "shopify")]),
    ("Wix", "cms", [("x-wix-request-id", "")]),
    ("Squarespace", "cms", [("server", "squarespace")]),
    ("Cloudflare", "cdn", [("cf-ray", ""), ("server", "cloudflare")]),
    ("Fastly", "cdn", [("x-fastly-request-id", ""), ("fastly-debug-digest", "")]),
    ("Amazon CloudFront", "cdn", [("x-amz-cf-id", ""), ("via", "cloudfront")]),
    ("Akamai", "cdn", [("server", "akamaighost"), ("x-akamai-transformed", "")]),
    ("Bunny CDN", "cdn", [("server", "bunnycdn")]),
    ("nginx", "server", [("server", "nginx")]),
    ("Apache", "server", [("server", "apache")]),
    ("LiteSpeed", "server", [("server", "litespeed")]),
    ("Microsoft IIS", "server", [("server", "microsoft-iis")]),
    ("Next.js", "framework", [("x-powered-by", "next.js")]),
    ("Express", "framework", [("x-powered-by", "express")]),
    ("PHP", "server", [("x-powered-by", "php")]),
    ("ASP.NET", "server", [("x-powered-by", "asp.net"), ("x-aspnet-version", "")]),
]

# A framework that implies another: Next.js, Gatsby and Remix render with React.
_IMPLIES = {"Next.js": "React", "Gatsby": "React", "Remix": "React", "Nuxt": "Vue", "WooCommerce": "WordPress"}
_IMPLIED_CATEGORY = {"React": "framework", "Vue": "framework", "WordPress": "cms"}


def _html_match(lower: str, pattern: str):
    if pattern.startswith("re:"):
        m = re.search(pattern[3:], lower)
        return m.group(0)[:80] if m else None
    return pattern if pattern in lower else None


def detect(html: str | None, headers: dict | None) -> dict:
    """{"technologies": [{name, category, evidence}], "by_category": {category: [names]}, "issues": []}."""
    lower = (html or "").lower()
    heads = {str(k).lower(): str(v).lower() for k, v in (headers or {}).items()}
    found: dict = {}

    def add(name, category, evidence):
        item = found.setdefault(name, {"name": name, "category": category, "evidence": []})
        if evidence not in item["evidence"]:
            item["evidence"].append(evidence)

    for name, category, patterns in _HTML_RULES:
        for pattern in patterns:
            hit = _html_match(lower, pattern)
            if hit:
                add(name, category, f"HTML contains “{hit}”")
    for name, category, rules in _HEADER_RULES:
        for header, needle in rules:
            value = heads.get(header)
            if value is not None and (not needle or needle in value):
                add(name, category, f"header {header}" + (f": {value[:60]}" if needle else ""))
    for name, implied in _IMPLIES.items():
        if name in found and implied not in found:
            add(implied, _IMPLIED_CATEGORY[implied], f"implied by {name}")

    technologies = sorted(found.values(), key=lambda t: (CATEGORIES.index(t["category"]), t["name"]))
    by_category = {c: [t["name"] for t in technologies if t["category"] == c] for c in CATEGORIES}
    issues = []
    if "Universal Analytics (retired)" in found:
        issues.append({
            "code": "technologies.universal-analytics",
            "severity": "low",
            "finding": "A Universal Analytics tag is still on the page",
            "evidence": "; ".join(found["Universal Analytics (retired)"]["evidence"])[:240],
            "impact": "Universal Analytics stopped processing data in July 2024: the tag adds a request and records nothing.",
            "fix": "Remove the UA- tag and confirm a Google Analytics 4 (G-) tag covers the page.",
            "confidence": "Confirmed",
            "lane": "Auto",
            "tags": ["analytics"],
        })
    return {
        "measured": True,
        "headers_read": bool(heads),
        "technologies": technologies,
        "by_category": by_category,
        "primary_platform": next((by_category[c][0] for c in ("cms", "ecommerce", "framework") if by_category[c]), None),
        "hosting": (by_category["hosting"] or [None])[0],
        "cdn": (by_category["cdn"] or [None])[0],
        # Late-loaded categories with no match: unseen, which is not the same as absent.
        "not_seen": [c for c in LATE_LOADED if not by_category[c]],
        "not_seen_note": NOT_SEEN_NOTE,
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Detect a site's CMS, framework, analytics, hosting and CDN.")
    parser.add_argument("url", help="Site URL")
    parser.add_argument("--html", help="Read this HTML file instead of fetching url (headers are then not read)")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()

    if args.html:
        try:
            with open(args.html, encoding="utf-8", errors="ignore") as fh:
                html, headers = fh.read(), {}
        except OSError as exc:
            print(json.dumps({"measured": False, "error": str(exc)}) if args.json else f"Error: {exc}")
            return 1
    else:
        from site_graph import fetch_url

        res = fetch_url(args.url)
        if res.get("error") or not (res.get("html") or res.get("headers")):
            error = res.get("error") or f"empty response (HTTP {res.get('status')})"
            print(json.dumps({"measured": False, "error": error}) if args.json else f"Not measured: {error}")
            return 0
        html, headers = res.get("html") or "", res.get("headers") or {}

    result = {"url": args.url, **detect(html, headers)}
    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    print(f"Technologies — {args.url}")
    if not result["technologies"]:
        print("  No known fingerprint matched (this proves nothing: sites can hide them).")
    for cat in CATEGORIES:
        if result["by_category"][cat]:
            print(f"  {CATEGORY_LABELS[cat]}: {', '.join(result['by_category'][cat])}")
        elif cat in result["not_seen"] and result["technologies"]:
            print(f"  {CATEGORY_LABELS[cat]}: {NOT_SEEN_NOTE}")
    for issue in result["issues"]:
        print(f"  [{issue['severity']}] {issue['finding']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
