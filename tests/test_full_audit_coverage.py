"""Checks a full audit missed on planted test sites (A/B eval, 2026-12-08).

A full generate_report.py run on two seeded sites scored 80 and 81 and missed most of
what was planted: noindex sent only as an X-Robots-Tag header, canonicals sent in an
HTTP Link header that disagree with the HTML, canonicals on crawled pages (blog page 2
pointing at page 1), unknown URLs answering 200, and robots.txt blocking the CSS and
JavaScript the homepage needs. Meanwhile missing Open Graph tags and a missing
Organization node were reported as Critical. Each test pins one of those fixes.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import broken_links  # noqa: E402
import canonical_checker  # noqa: E402
import entity_checker  # noqa: E402
import robots_checker  # noqa: E402
import site_graph  # noqa: E402
import sitemap_checker as sc  # noqa: E402
import social_meta  # noqa: E402

S = "https://ex.com"


def _page(url, **kw):
    page = {"url": url, "key": site_graph.page_key(url), "status": 200, "robots_meta": None,
            "canonical": url, "http_canonical": None, "x_robots_tag": None,
            "redirected": False, "final_url": url, "depth": 1, "out_links": []}
    page.update(kw)
    return page


def _graph(pages):
    return {"schema_version": site_graph.GRAPH_SCHEMA_VERSION, "site": S + "/", "sitemap": {},
            "crawl": {"complete": True, "failed": [], "reasons": []},
            "pages": {p["key"]: p for p in pages}}


# --- HTTP Link header canonical -------------------------------------------------

def test_link_header_canonical_is_read_and_made_absolute():
    header = '</fonts/a.woff2>; rel=preload, </docs/v2/>; rel="canonical"'
    assert site_graph.link_header_canonical(header, S + "/docs/") == S + "/docs/v2/"
    assert site_graph.link_header_canonical("<https://ex.com/x>; rel=canonical", S) == S + "/x"
    assert site_graph.link_header_canonical("</a>; rel=preload", S) is None
    assert site_graph.link_header_canonical(None, S) is None


# --- sitemap vs crawl ------------------------------------------------------------

def test_sitemap_counts_x_robots_tag_noindex():
    pages = [_page(S + "/"), _page(S + "/blog/", x_robots_tag="noindex")]
    entries = [{"url": p["url"], "lastmod": None, "source": "sm"} for p in pages]
    r, issues = sc.reconcile_with_graph(entries, _graph(pages))
    assert r["sitemap_noindex"]["examples"] == [S + "/blog/"]
    assert any("X-Robots-Tag" in i["finding"] for i in issues)


def test_sitemap_flags_html_and_header_canonicals_that_disagree():
    pages = [_page(S + "/"), _page(S + "/pricing/", http_canonical=S + "/plans/")]
    entries = [{"url": p["url"], "lastmod": None, "source": "sm"} for p in pages]
    r, issues = sc.reconcile_with_graph(entries, _graph(pages))
    assert r["canonical_header_conflict"]["examples"][0]["header"] == S + "/plans/"
    assert any(i["severity"] == "high" and "HTTP Link header" in i["finding"] for i in issues)
    # The header canonical points elsewhere, so the sitemap URL is canonicalised away too.
    assert r["sitemap_canonicalised_elsewhere"]["examples"][0]["canonical"] == S + "/plans/"


def test_a_sitemap_url_reached_through_a_redirect_is_not_unreached():
    pages = [_page(S + "/"), _page(S + "/new/", final_url=S + "/new/")]
    pages[1]["key"] = site_graph.page_key(S + "/old/")
    pages[1]["redirected"] = True
    entries = [{"url": S + "/", "lastmod": None, "source": "sm"}, {"url": S + "/new/", "lastmod": None, "source": "sm"}]
    r, _ = sc.reconcile_with_graph(entries, _graph(pages))
    assert r["sitemap_unreached_by_crawl"]["count"] == 0


# --- canonicals on crawled pages ---------------------------------------------------

def test_crawled_pages_canonical_issues():
    graph = _graph([
        _page(S + "/"),
        _page(S + "/blog/page/2/", canonical=S + "/blog/"),
        _page(S + "/docs/", http_canonical=S + "/docs/v2/"),
        _page(S + "/tag/x/", canonical=S + "/blog/", robots_meta="noindex"),
        _page(S + "/moved/", canonical=S + "/elsewhere/", redirected=True),
    ])
    issues = canonical_checker.graph_canonical_issues(graph, S + "/")
    conflict = next(i for i in issues if "HTTP Link header" in i["finding"])
    assert conflict["severity"] == "high" and "/docs/" in conflict["examples"][0]
    away = next(i for i in issues if i["severity"] == "warning")
    assert any("/blog/page/2/" in e for e in away["examples"])
    assert not any("/moved/" in e for i in issues for e in i["examples"])  # redirected pages are skipped
    assert any("noindex" in i["finding"] and "/tag/x/" in i["examples"][0] for i in issues)


def test_a_clean_crawl_adds_no_canonical_issue():
    assert canonical_checker.graph_canonical_issues(_graph([_page(S + "/"), _page(S + "/a/")]), S + "/") == []


# --- soft-404 probe --------------------------------------------------------------

class _Resp:
    def __init__(self, status, url):
        self.status_code, self.url, self.history = status, url, []


def test_unknown_url_answering_200_is_a_soft_404(monkeypatch):
    seen = []
    monkeypatch.setattr(broken_links.requests, "get", lambda u, **k: seen.append(u) or _Resp(200, u))
    issue = broken_links.probe_missing_page(S + "/blog/")
    assert issue["code"] == "soft-404-unknown-urls" and issue["severity"] == "high"
    assert seen[0].startswith(S + "/seo-audit-missing-")


def test_unknown_url_answering_404_is_fine(monkeypatch):
    monkeypatch.setattr(broken_links.requests, "get", lambda u, **k: _Resp(404, u))
    assert broken_links.probe_missing_page(S + "/") is None


# --- robots.txt blocking CSS / JS ------------------------------------------------

def test_robots_rule_matching_follows_rfc_9309():
    rules = {"disallow": ["/assets/", "/*.json$"], "allow": ["/assets/public/"]}
    assert robots_checker.is_blocked(rules, "/assets/app.css")
    assert not robots_checker.is_blocked(rules, "/assets/public/app.css")  # longer Allow wins
    assert robots_checker.is_blocked(rules, "/data/feed.json")
    assert not robots_checker.is_blocked(rules, "/data/feed.json?x=1")    # $ anchors the end
    assert not robots_checker.is_blocked(rules, "/about/")


def test_blocked_render_assets_lists_same_host_css_and_js():
    html = ('<link rel="stylesheet" href="/assets/app.css"><link href="/assets/b.css" rel="stylesheet">'
            '<script src="/assets/app.js"></script><script src="https://cdn.other.com/assets/x.js"></script>'
            '<script src="/js/ok.js"></script>')
    agents = {"*": {"allow": [], "disallow": ["/assets/"]}}
    assert robots_checker.blocked_render_assets(S + "/", html, agents) == [
        S + "/assets/app.css", S + "/assets/app.js", S + "/assets/b.css"]
    # Googlebot obeys its own group when it has one.
    agents["Googlebot"] = {"allow": [], "disallow": []}
    assert robots_checker.blocked_render_assets(S + "/", html, agents) == []


# --- severities --------------------------------------------------------------------

class _Html:
    status_code, url, history, headers = 200, S + "/", [], {"content-type": "text/html"}
    text = content = "<html><head><title>Plain page</title></head><body><p>hi</p></body></html>"


def test_missing_open_graph_is_a_warning_not_critical(monkeypatch):
    monkeypatch.setattr(social_meta.requests, "get", lambda *a, **k: _Html())
    result = social_meta.check_social_meta(S + "/")
    assert result["og_missing"]                                   # the tags are still reported
    texts = [i if isinstance(i, str) else i.get("finding", "") for i in result["issues"]]
    assert texts and not any("🔴" in t for t in texts)


def test_missing_organization_schema_is_a_warning(monkeypatch):
    monkeypatch.setattr(entity_checker, "fetch_html", lambda *a, **k: _Html.text)
    monkeypatch.setattr(entity_checker, "check_wikidata", lambda *a, **k: {"found": False})
    monkeypatch.setattr(entity_checker, "check_wikipedia", lambda *a, **k: {"found": False})
    issues = entity_checker.run_entity_check(S + "/", entity_name="Plain")["issues"]
    org = next(i for i in issues if "No Organization/Person entity" in i["finding"])
    assert org["severity"] == "Warning"


# --- plain-text breadcrumbs ------------------------------------------------------

def _soup(html):
    from bs4 import BeautifulSoup
    return BeautifulSoup(html, "html.parser")


def test_a_plain_text_breadcrumb_counts_as_visible():
    html = '<main><p><a href="/">Home</a> › Teeth whitening</p><h1>Whitening</h1></main>'
    assert site_graph.text_breadcrumb(_soup(html), ["Home", "Teeth whitening"]) == ["Home", "Teeth whitening"]
    # Without BreadcrumbList markup it still counts when the trail starts at Home.
    assert site_graph.text_breadcrumb(_soup('<div><a href="/">Home</a> » <a href="/a/">Shop</a> » Pans</div>'), []) == [
        "Home", "Shop", "Pans"]


def test_text_that_only_looks_like_a_trail_is_not_a_breadcrumb():
    assert site_graph.text_breadcrumb(_soup('<p><a href="/p">Privacy</a> | <a href="/t">Terms</a></p>'), []) == []
    assert site_graph.text_breadcrumb(_soup('<p><a href="/x">Pricing</a> > Plans</p>'), []) == []   # not from Home, no markup
    assert site_graph.text_breadcrumb(_soup('<p>Step 1 › Step 2 <a href="/">Home</a></p>'), ["Home"]) == []  # no leading link
    long_text = '<p><a href="/">Home</a> › ' + "word " * 60 + "</p>"
    assert site_graph.text_breadcrumb(_soup(long_text), ["Home"]) == []


def test_extract_page_uses_the_plain_text_trail():
    html = ('<html><head><script type="application/ld+json">{"@context":"https://schema.org","@type":"BreadcrumbList",'
            '"itemListElement":[{"@type":"ListItem","position":1,"name":"Home","item":"https://ex.com/"},'
            '{"@type":"ListItem","position":2,"name":"Whitening"}]}</script></head>'
            '<body><p><a href="/">Home</a> › Whitening</p></body></html>')
    page = site_graph.extract_page(html, S + "/whitening/", "ex.com")
    assert page["breadcrumb_visible"] == ["Home", "Whitening"] and page["breadcrumb_jsonld"] == ["Home", "Whitening"]


# --- retired sitemap URLs ----------------------------------------------------------

def test_uncrawled_sitemap_urls_are_probed_and_blanket_home_redirects_flagged():
    pages = [_page(S + "/"), _page(S + "/schedule/")]
    graph = _graph(pages)
    graph["sitemap"] = {"urls": {S + "/shop/a/": {"source": S + "/sitemap-2024.xml"},
                                 S + "/shop/b/": {"source": S + "/sitemap-2024.xml"},
                                 S + "/old-plan/": {"source": S + "/sitemap-2024.xml"}}}
    entries = sc.all_sitemap_entries([{"url": S + "/", "lastmod": None, "source": S + "/sitemap.xml"},
                                      {"url": S + "/schedule/", "lastmod": None, "source": S + "/sitemap.xml"}], graph)
    assert len(entries) == 5
    answers = {S + "/shop/a/": (200, S + "/"), S + "/shop/b/": (200, S + "/"), S + "/old-plan/": (404, S + "/old-plan/")}
    seen = []

    def fetch(url):
        seen.append(url)
        status, final = answers[url]
        return {"status": status, "final_url": final}

    probed = sc.probe_uncrawled(entries, graph, fetch=fetch)
    assert sorted(seen) == sorted(answers)                       # crawled pages are not fetched again
    r, issues = sc.reconcile_with_graph(entries, graph, probed)
    assert r["sitemap_redirect_to_home"]["count"] == 2
    assert r["retired_sitemaps"] == [{"sitemap": S + "/sitemap-2024.xml", "urls": 3}]
    assert r["sitemap_unreached_by_crawl"]["count"] == 0          # retired URLs are not orphans
    findings = " ".join(i["finding"] for i in issues)
    assert "redirect to the homepage" in findings and "lists only retired URLs" in findings
    assert any(n["status"] == 404 for n in r["sitemap_non_200"]["examples"])


def test_probe_count_is_capped():
    graph = _graph([_page(S + "/")])
    entries = [{"url": f"{S}/p{i}/", "lastmod": None, "source": "sm"} for i in range(10)]
    probed = sc.probe_uncrawled(entries, graph, fetch=lambda u: {"status": 200, "final_url": u}, limit=3)
    assert len(probed) == 3
