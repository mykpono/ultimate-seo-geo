"""The A/B eval harness (ab-eval/): fixtures, server, isolation and scoring.

No Claude calls here: these pin the parts whose mistakes would silently skew
the comparison — a fixture that does not contain its planted issue, a server
that does not redirect like the deploy config says, a skill copy that leaks
the answer keys to arm B, or a quote check that accepts invented quotes.
"""

import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
AB = ROOT / "ab-eval"
sys.path.insert(0, str(AB))

import common  # noqa: E402
import grade  # noqa: E402
import serve  # noqa: E402

CASES = common.list_cases()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def _get(url):
    try:
        with _opener.open(url, timeout=5) as r:
            return r.status, r.headers, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode("utf-8", "replace")


@pytest.fixture(scope="module")
def saas():
    server = serve.start("saas-indexing", 0)
    yield server.base_url
    serve.stop(server)


def test_cases_with_valid_truth():
    assert len(CASES) >= 8
    levels = {common.load_truth(c)["difficulty"] for c in CASES}
    assert levels == {"basic", "hard"}
    for case in CASES:
        t = common.load_truth(case)
        assert "{url}" in t["prompt"], case
        ids = [i["id"] for i in t["issues"]] + [d["id"] for d in t["decoys"]]
        assert len(ids) == len(set(ids)), case
        assert t["issues"] and t["decoys"], case
        for i in t["issues"]:
            assert i["severity"] in grade.SEVERITY_WEIGHT, (case, i["id"])
        site = AB / "fixtures" / case / "site"
        for name in ("index.html", "robots.txt", "sitemap.xml", "vercel.json", "404.html"):
            assert (site / name).exists(), (case, name)


def test_answer_keys_live_outside_the_site():
    for case in CASES:
        site = AB / "fixtures" / case / "site"
        assert not list(site.rglob("truth.json")), case


def test_sitemaps_only_list_pages_that_exist():
    for case in CASES:
        site = AB / "fixtures" / case / "site"
        for loc in re.findall(r"<loc>\{\{BASE\}\}(/[^<]*)</loc>", (site / "sitemap.xml").read_text()):
            assert (site / loc.lstrip("/") / "index.html").exists() or (site / loc.lstrip("/")).is_file(), (case, loc)


def test_server_follows_vercel_json(saas):
    # Like Vercel with trailingSlash: the slash is added first, then redirect rules apply.
    status, headers, _ = _get(saas + "/old-pricing")
    assert status == 308 and headers["Location"] == saas + "/old-pricing/"
    status, headers, _ = _get(saas + "/old-pricing/")
    assert status == 308 and headers["Location"] == saas + "/pricing-2023/"
    status, headers, _ = _get(saas + "/does-not-exist")
    assert status == 308 and headers["Location"] == saas + "/does-not-exist/"
    assert _get(saas + "/does-not-exist/")[0] == 404
    assert _get(saas + "/robots.txt")[0] == 200  # files with an extension are not slashed
    status, headers, _ = _get(saas + "/pricing-2023/")
    assert status == 308 and headers["Location"] == saas + "/pricing/"
    status, headers, _ = _get(saas + "/pricing")  # trailingSlash: true
    assert status == 308 and headers["Location"] == saas + "/pricing/"
    assert _get(saas + "/features-old/")[0] == 404
    assert _get(saas + "/vercel.json")[0] == 404
    assert _get(saas + "/../truth.json")[0] == 404


def test_server_fills_in_base_url(saas):
    status, _, body = _get(saas + "/features/")
    assert status == 200
    assert f'<link rel="canonical" href="{saas}/features-old/">' in body
    assert "{{BASE}}" not in _get(saas + "/sitemap.xml")[2]


def test_planted_issues_are_present_in_the_source():
    """Spot-check that each fixture really contains what its truth.json claims."""
    src = {c: common.site_source(c, "https://x.test") for c in CASES}
    assert 'content="noindex, follow"' in src["saas-indexing"].split("=== /pricing/index.html ===")[1][:800]
    assert "Disallow: /" in src["ai-crawlers"] and "User-agent: OAI-SearchBot" in src["ai-crawlers"]
    assert '"postalCode": "78701",\n  },' in src["local-schema"]
    assert 'hreflang="en-UK"' in src["intl-hreflang"]
    hero = re.search(r'<img src="/img/hero.jpg"[^>]*>', src["perf-content"]).group(0)
    assert 'loading="lazy"' in hero and "width" not in hero


@pytest.fixture
def hard_server():
    started = []

    def _start(case):
        server = serve.start(case, 0)
        started.append(server)
        return server.base_url

    yield _start
    for server in started:
        serve.stop(server)


def test_header_only_signals_are_served(hard_server):
    base = hard_server("headers-only")
    status, headers, body = _get(base + "/blog/slo-guide/")
    assert status == 200 and headers["X-Robots-Tag"] == "noindex"
    assert 'name="robots"' not in body  # the noindex lives only in the header
    status, headers, body = _get(base + "/docs/quickstart/")
    assert headers["Link"] == f'<{base}/docs-v1/>; rel="canonical"'
    assert f'<link rel="canonical" href="{base}/docs/quickstart/">' in body
    status, _, body = _get(base + "/no-such-page/")  # soft 404 via the catch-all rewrite
    assert status == 200 and "Page not found" in body
    status, headers, _ = _get(base + "/plans/")
    assert status == 307 and headers["Location"] == base + "/pricing/"
    status, headers, _ = _get(base + "/blog/slo-guide")  # no custom headers on the slash redirect
    assert status == 308 and "X-Robots-Tag" not in headers
    assert "X-Robots-Tag" not in _get(base + "/docs-v1/")[1]


def test_migration_redirects_and_js_noindex(hard_server):
    base = hard_server("migration-js")
    for old in ("/shop/item-101/", "/shop/gift-cards/"):
        status, headers, _ = _get(base + old)
        assert status == 308 and headers["Location"] == base + "/"
    status, headers, _ = _get(base + "/class-schedule/")
    assert status == 308 and headers["Location"] == base + "/schedule/"
    body = _get(base + "/contact/")[2]
    assert '<meta name="robots"' not in body and "m.content = 'noindex'" in body
    about = _get(base + "/about/")[2]
    assert about.count('rel="canonical"') == 2 and _get(base + "/about-us/")[0] == 404


def test_schema_rule_violations_are_valid_json():
    """The hard schema case must parse cleanly: its problems are Google's rules, not syntax."""
    site = AB / "fixtures" / "schema-rules" / "site"
    blocks = []
    for f in site.rglob("*.html"):
        blocks += re.findall(r'<script type="application/ld\+json">\n(.*?)\n</script>', f.read_text(), re.S)
    data = [json.loads(b) for b in blocks]
    products = {d["name"]: d for d in data if d.get("@type") == "Product"}
    assert "offers" not in products["10-inch cast iron skillet"]
    assert products["2-quart copper saucepan"]["offers"]["price"] == "$59.00"
    assert products["2-quart copper saucepan"]["aggregateRating"]["reviewCount"] == "0"
    assert products["5-quart Dutch oven"]["offers"]["availability"].endswith("InStock")
    assert any(d.get("datePublished") == "March 12, 2026" for d in data)


def test_export_fills_in_header_values(tmp_path):
    serve.export("headers-only", tmp_path / "out", "https://example.test")
    cfg = json.loads((tmp_path / "out" / "vercel.json").read_text())
    links = [h["value"] for r in cfg["headers"] for h in r["headers"] if h["key"] == "Link"]
    assert links == ['<https://example.test/docs-v1/>; rel="canonical"']
    assert "{{BASE}}" not in (tmp_path / "out" / "sitemap.xml").read_text()


def test_skill_copy_excludes_answer_keys(tmp_path):
    dest = common.make_skill_copy(tmp_path / "ultimate-seo-geo")
    assert (dest / "SKILL.md").exists() and (dest / "scripts").is_dir()
    for banned in ("ab-eval", "evals", "tests", "plugins", ".git", "CLAUDE.md", "_local", "COMPANIES"):
        assert not (dest / banned).exists(), banned
    assert not list(dest.rglob("truth.json"))
    # Same top-level layout as the shipped plugin (minus evals/).
    shipped = {p.name for p in (ROOT / common.PLUGIN_SKILL).iterdir()} - {"evals", "__pycache__", ".DS_Store"}
    assert {p.name for p in dest.iterdir()} == shipped


def test_workdirs_are_isolated(tmp_path):
    a = common.make_workdir("A", None)
    b = common.make_workdir("B", tmp_path)
    try:
        assert not (a / ".claude").exists()
        assert (b / ".claude" / "skills" / "ultimate-seo-geo").resolve() == tmp_path.resolve()
        # Outside the repo and home, so no parent CLAUDE.md is loaded.
        for w in (a, b):
            assert ROOT not in w.resolve().parents and Path.home() not in w.resolve().parents
    finally:
        import shutil
        shutil.rmtree(a), shutil.rmtree(b)


def test_cli_flags_keep_user_config_out():
    cmd = common.claude_cmd(model="sonnet", effort=None, budget=2, tools=common.ALLOWED_TOOLS)
    assert cmd[cmd.index("--setting-sources") + 1] == "project"
    assert "--strict-mcp-config" in cmd and "--verbose" in cmd


def test_parse_stream_counts_tools_and_leaks():
    lines = [
        {"type": "system", "subtype": "init", "skills": ["ultimate-seo-geo"]},
        {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Skill", "input": {"skill": "ultimate-seo-geo"}},
            {"type": "tool_use", "name": "Bash", "input": {"command": "cat ../ab-eval/fixtures/x/truth.json"}},
        ]}},
        {"type": "result", "result": "Report text", "is_error": False, "total_cost_usd": 1.25,
         "num_turns": 7, "duration_ms": 1000, "usage": {"output_tokens": 10}},
    ]
    s = common.parse_stream("\n".join(json.dumps(x) for x in lines), forbid_skill_mentions=True)
    assert s.result_text == "Report text" and s.cost_usd == 1.25 and s.num_turns == 7
    assert s.tool_counts == {"Skill": 1, "Bash": 1}
    assert s.skills_invoked == ["ultimate-seo-geo"]
    assert {"ab-eval", "truth.json", "ultimate-seo-geo"} <= set(s.leaks)


def test_quote_check_accepts_reformatted_but_not_invented_quotes():
    report = "**Finding:** The `/pricing/` page has a `noindex` robots meta tag, so it cannot rank."
    assert common.quote_in_text("The /pricing/ page has a noindex robots meta tag", report)
    assert common.quote_in_text("noindex", report)
    assert not common.quote_in_text("The /features/ canonical points to a page that returns 404", report)
    assert not common.quote_in_text("", report)


def test_score_drops_found_claims_without_a_real_quote():
    truth = {"issues": [{"id": "i1", "severity": "critical"}, {"id": "i2", "severity": "low"}],
             "decoys": [{"id": "d1"}]}
    report = "The pricing page is set to noindex. Search results page is noindexed, which is a problem."
    raw = {"issues": [{"id": "i1", "found": True, "quote": "The pricing page is set to noindex"},
                      {"id": "i2", "found": True, "quote": "a sentence the report never contains at all"}],
           "decoys": [{"id": "d1", "flagged": True, "quote": "Search results page is noindexed"}],
           "extra_findings": [{"summary": "x", "verdict": "incorrect", "quote": "which is a problem"}]}
    g = grade.score(truth, raw, report)
    assert g["recall"] == 0.5 and g["weighted_recall"] == 4 / 5
    assert g["unverified_quotes"] == 1
    assert g["decoys_flagged"] == 1 and g["extra_incorrect"] == 1


def test_extract_json_handles_fences_and_prose():
    assert common.extract_json('Here:\n```json\n{"a": 1}\n```') == {"a": 1}
    assert common.extract_json('noise {"a": {"b": 2}} trailing') == {"a": {"b": 2}}


def test_deploy_check_probes_redirects_and_slash_variants():
    import check_deploy
    paths = check_deploy.paths_for("headers-only")
    for p in ("/plans/", "/plans", "/old-docs/", "/blog/slo-guide/", "/blog/slo-guide", "/does-not-exist",
              "/robots.txt", "/assets/app.css"):
        assert p in paths, p
    assert "/vercel.json" not in paths
    # Local vs local must agree with itself (the comparison logic, no network).
    server = serve.start("saas-indexing", 0)
    try:
        assert check_deploy.check_case("saas-indexing", server.base_url) == []
    finally:
        serve.stop(server)


def test_live_responses_reach_the_judge_and_grader_for_deployed_sites_only(monkeypatch):
    import check_deploy
    common.live_responses.cache_clear()
    calls = []

    def fake_fetch(url):
        calls.append(url)
        return 200, {"x-robots-tag": "noindex", "strict-transport-security": "max-age=1", "date": "today"}

    monkeypatch.setattr(check_deploy, "fetch", fake_fetch)
    local = common.site_evidence("headers-only", "http://127.0.0.1:8801/")
    assert local == common.site_source("headers-only", "http://127.0.0.1:8801/") and not calls
    deployed = common.site_evidence("headers-only", "https://abeval-headers-only.example/")
    assert "=== Live HTTP responses from https://abeval-headers-only.example/" in deployed
    assert "GET / -> 200 | x-robots-tag: noindex; strict-transport-security: max-age=1" in deployed
    assert "date:" not in deployed                     # only headers a finding can rest on
    assert all(u.startswith("https://abeval-headers-only.example/") for u in calls)
    common.live_responses.cache_clear()


def test_judge_treats_live_measurements_as_unverifiable_not_wrong():
    import judge
    assert "unverifiable, not wrong" in judge.JUDGE_PROMPT and "live HTTP responses" in judge.JUDGE_PROMPT
