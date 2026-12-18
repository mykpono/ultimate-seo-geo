"""Group C (1.40.0): newer Search Console and GA4 data sources.

- gsc_query.py --countries / --devices send the API's filterLists (country and device only).
- gsc_query.py --by-search-type reads every search type, with the generative AI subset.
- sc-creator-profile: platform properties are recognised and labelled.
- ga4_report.py --ai-referrals also counts GA4's own ai-assistant medium.
- ga4_report.py --google-ai-uk reads googsrc=ai-uk landing pages.
"""

import os
import re
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.dirname(__file__))

import ga4_report  # noqa: E402
import gsc_query as gq  # noqa: E402
from test_gsc_query_pages import run_main  # noqa: E402

ROWS = [{"keys": ["https://example.com/a"], "clicks": 10, "impressions": 100, "ctr": 0.1, "position": 3.0}]


# --- filterLists ---------------------------------------------------------------------

def test_filter_lists_are_built_in_the_api_shape():
    lists, problem = gq.parse_filter_lists("GBR, irl", "mobile,Desktop")
    assert problem is None
    assert lists == [{"dimension": "country", "expressions": ["gbr", "irl"]},
                     {"dimension": "device", "expressions": ["MOBILE", "DESKTOP"]}]


@pytest.mark.parametrize("countries,devices", [("uk", None), ("gb,usa", None), (None, "phone"), (",", None)])
def test_bad_filter_list_values_are_refused(countries, devices):
    _, problem = gq.parse_filter_lists(countries, devices)
    assert problem


def test_query_filter_and_filter_lists_share_one_group():
    groups = gq.filter_groups("pricing", [{"dimension": "device", "expressions": ["MOBILE"]}])
    assert groups == [{"filters": [{"dimension": "query", "operator": "contains", "expression": "pricing"}],
                       "filterLists": [{"dimension": "device", "expressions": ["MOBILE"]}]}]
    assert gq.filter_groups(None, []) is None


def test_rows_and_totals_carry_the_same_filter_lists(monkeypatch, capsys):
    out, service = run_main(monkeypatch, capsys, ROWS,
                            ["sc-domain:example.com", "--dimension", "page", "--countries", "gbr", "--query", "x"])
    group = service.bodies[0]["dimensionFilterGroups"][0]
    assert group["filterLists"] == [{"dimension": "country", "expressions": ["gbr"]}]
    assert group["filters"][0]["expression"] == "x"
    assert service.totals_bodies[0]["dimensionFilterGroups"] == service.bodies[0]["dimensionFilterGroups"]
    assert out["filter_lists"] == [{"dimension": "country", "expressions": ["gbr"]}]


def test_a_bad_country_exits_before_signing_in(monkeypatch, capsys):
    monkeypatch.setattr(gq, "_load_credentials", lambda: pytest.fail("must not sign in"))
    monkeypatch.setattr(sys, "argv", ["gsc_query.py", "sc-domain:example.com", "--countries", "uk", "--json"])
    with pytest.raises(SystemExit) as exc:
        gq.main()
    assert exc.value.code == 2 and "alpha-3" in capsys.readouterr().out


# --- by search type ------------------------------------------------------------------

def test_by_search_type_reads_each_type_and_the_ai_subset(monkeypatch, capsys):
    out, service = run_main(monkeypatch, capsys, ROWS, ["sc-domain:example.com", "--by-search-type",
                                                        "--start-date", "2026-11-01", "--end-date", "2026-11-28"])
    types = [t["search_type"] for t in out["by_search_type"]]
    assert types == gq.SEARCH_TYPES
    ai_types = {t["search_type"] for t in out["by_search_type"] if "generative_ai" in t}
    assert ai_types == set(gq.GENERATIVE_AI_SEARCH_TYPES)
    scoped = [b for b in service.totals_bodies if b.get("scope") == "generativeAi"]
    assert {b["type"] for b in scoped} == set(gq.GENERATIVE_AI_SEARCH_TYPES)
    assert any("never add up" in note for note in out["limits"])


def test_by_search_type_skips_the_ai_subset_before_its_data_starts(monkeypatch, capsys):
    out, service = run_main(monkeypatch, capsys, ROWS, ["sc-domain:example.com", "--by-search-type",
                                                        "--start-date", "2026-03-01", "--end-date", "2026-03-28"])
    assert not any("generative_ai" in t for t in out["by_search_type"])
    assert not any(b.get("scope") for b in service.totals_bodies)


def test_by_search_type_refuses_a_single_type(monkeypatch, capsys):
    monkeypatch.setattr(gq, "_load_credentials", lambda: pytest.fail("must not sign in"))
    monkeypatch.setattr(sys, "argv", ["gsc_query.py", "sc-domain:example.com", "--by-search-type",
                                      "--search-type", "image", "--json"])
    with pytest.raises(SystemExit) as exc:
        gq.main()
    assert exc.value.code == 2


# --- platform properties -------------------------------------------------------------

@pytest.mark.parametrize("site,kind", [("sc-domain:example.com", "domain"),
                                       ("https://example.com/", "url_prefix"),
                                       ("sc-creator-profile:tiktok.com/user/xyz", "platform"),
                                       ("SC-Creator-Profile:youtube.com/@x", "platform")])
def test_property_types(site, kind):
    assert gq.property_type(site) == kind


def test_platform_property_results_say_what_they_are(monkeypatch, capsys):
    out, _ = run_main(monkeypatch, capsys, ROWS, ["sc-creator-profile:tiktok.com/user/xyz", "--dimension", "page"])
    assert out["property_type"] == "platform"
    assert any("not a website" in note for note in out["limits"])


# --- GA4 -----------------------------------------------------------------------------

def test_ai_referrals_or_ga4s_own_ai_assistant_medium():
    specs = ga4_report.ai_referral_filter_specs()
    assert specs[0]["field_name"] == "sessionSource"
    assert specs[1] == {"field_name": "sessionMedium", "match_type": "EXACT", "value": "ai-assistant"}


def test_an_unlisted_source_tagged_ai_assistant_is_named_by_host():
    assert ga4_report.ai_engine_for("grok.com") == "Grok"
    assert ga4_report.ai_engine_for("newbot.example", "ai-assistant") == "Other AI assistant (newbot.example)"
    assert ga4_report.ai_engine_for("newbot.example", "referral") is None
    rows = [{"sessionSource": "newbot.example", "sessionMedium": "ai-assistant", "sessions": 4},
            {"sessionSource": "chatgpt.com", "sessionMedium": "referral", "sessions": 9}]
    assert ga4_report.summarize_ai_rows(rows) == {"ChatGPT": 9, "Other AI assistant (newbot.example)": 4}


@pytest.mark.parametrize("url,hit", [
    ("/ramen?googsrc=ai-uk", True),
    ("/ramen?utm_source=x&googsrc=ai-uk", True),
    ("/ramen?googsrc=ai-uk&ref=1", True),
    ("/ramen?googsrc=ai-ukx", False),
    ("/ramen?xgoogsrc=ai-uk", False),
    ("/ramen", False),
])
def test_googsrc_pattern(url, hit):
    assert (re.fullmatch(ga4_report.GOOGLE_AI_UK_PATTERN, url) is not None) == hit


def test_google_ai_uk_rows_add_up_per_page():
    rows = [{"landingPagePlusQueryString": "/ramen?googsrc=ai-uk", "sessions": 5},
            {"landingPagePlusQueryString": "/ramen?utm_source=x&googsrc=ai-uk", "sessions": 2},
            {"landingPagePlusQueryString": "/udon?googsrc=ai-uk", "sessions": 3}]
    assert ga4_report.summarize_google_ai_uk(rows) == [{"landing_page": "/ramen", "sessions": 7},
                                                        {"landing_page": "/udon", "sessions": 3}]
    assert ga4_report.google_ai_uk_filter_spec()["field_name"] == "landingPagePlusQueryString"


def test_google_ai_uk_refuses_to_combine_with_ai_referrals():
    proc = subprocess.run([sys.executable, os.path.join(SCRIPTS, "ga4_report.py"), "--property", "1",
                           "--google-ai-uk", "--ai-referrals"], capture_output=True, text=True, timeout=30)
    assert proc.returncode == 2 and "cannot be combined" in proc.stderr
