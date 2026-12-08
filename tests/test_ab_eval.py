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


def test_five_cases_with_valid_truth():
    assert len(CASES) >= 5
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
    status, headers, _ = _get(saas + "/old-pricing")
    assert status == 308 and headers["Location"] == saas + "/pricing-2023/"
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


def test_skill_copy_excludes_answer_keys(tmp_path):
    dest = common.make_skill_copy(tmp_path / "ultimate-seo-geo")
    assert (dest / "SKILL.md").exists() and (dest / "scripts").is_dir()
    for banned in ("ab-eval", "evals", "tests", "plugins", ".git"):
        assert not (dest / banned).exists(), banned
    assert not list(dest.rglob("truth.json"))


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
