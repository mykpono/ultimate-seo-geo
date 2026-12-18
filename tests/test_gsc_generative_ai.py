"""Search Console generative AI data: the API scope and the CSV fallback.

Google added clicks and CTR to the generative AI performance reports on December 1,
2026 and the scope=generativeAi parameter to the Search Analytics API on December 9,
2026. Before 1.38.0 the skill said this data had no API and called any API figure
fabricated. These tests drive gsc_query.main() through the fake service from
test_gsc_query_pages, so no test needs credentials.
"""

import json
import os
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

import gsc_ai_import  # noqa: E402
import gsc_query as gq  # noqa: E402
from test_gsc_query_pages import FakeService, run_main  # noqa: E402

SITE = "sc-domain:acme-analytics.example"
GUIDE = "https://acme-analytics.example/guide"


def ai_row(page, clicks, impressions):
    # The API returns no position for this scope.
    return {"keys": [page], "clicks": clicks, "impressions": impressions,
            "ctr": clicks / impressions if impressions else 0}


AI_ROWS = [ai_row(GUIDE, 420, 12_500), ai_row(GUIDE + "#faq", 30, 2_500),
           ai_row("https://acme-analytics.example/overview", 185, 5_000)]


def test_generative_ai_sends_the_scope_on_rows_and_totals(monkeypatch, capsys):
    out, service = run_main(monkeypatch, capsys, AI_ROWS, [SITE, "--generative-ai", "--dimension", "page"])
    assert service.bodies[0]["scope"] == "generativeAi"
    assert "type" not in service.bodies[0]  # web is the API default; the body stays as before
    assert service.totals_bodies[0]["scope"] == "generativeAi"
    assert out["scope"] == "generativeAi"
    assert out["search_type"] == "web"
    assert any("subset of the same search type" in limit for limit in out["limits"])


def test_generative_ai_rows_carry_no_position(monkeypatch, capsys):
    out, _ = run_main(monkeypatch, capsys, AI_ROWS, [SITE, "--generative-ai", "--dimension", "page"])
    guide = next(r for r in out["rows"] if r["page"] == GUIDE)
    assert "position" not in guide
    assert guide["clicks"] == 450 and guide["impressions"] == 15_000  # #faq folded in
    assert guide["ctr"] == 0.03


def test_discover_generative_ai_sends_the_type(monkeypatch, capsys):
    out, service = run_main(monkeypatch, capsys, AI_ROWS,
                            [SITE, "--generative-ai", "--search-type", "discover", "--dimension", "date"])
    assert service.bodies[0]["type"] == "discover"
    assert service.bodies[0]["scope"] == "generativeAi"
    assert out["search_type"] == "discover"


@pytest.mark.parametrize("argv, needle", [
    (["--generative-ai"], "no query breakdown"),  # default dimension is query
    (["--generative-ai", "--dimension", "searchAppearance"], "no searchAppearance breakdown"),
    (["--generative-ai", "--dimension", "page", "--query", "ramen"], "cannot filter by query"),
    (["--generative-ai", "--dimension", "page", "--search-type", "image"], "not image"),
])
def test_generative_ai_refuses_what_the_api_does_not_return(monkeypatch, capsys, argv, needle):
    monkeypatch.setattr(gq, "_load_credentials", lambda: pytest.fail("must stop before signing in"))
    monkeypatch.setattr(sys, "argv", ["gsc_query.py", SITE, *argv, "--json"])
    with pytest.raises(SystemExit) as exc:
        gq.main()
    assert exc.value.code == 2
    assert needle in json.loads(capsys.readouterr().out)["error"]


def test_window_before_the_data_start_warns(monkeypatch, capsys):
    out, _ = run_main(monkeypatch, capsys, AI_ROWS,
                      [SITE, "--generative-ai", "--dimension", "date", "--start-date", "2026-05-01"])
    assert any(w["code"] == "generative_ai_before_data_start" for w in out["warnings"])


def test_no_rows_is_not_zero_visibility(monkeypatch, capsys):
    out, _ = run_main(monkeypatch, capsys, [], [SITE, "--generative-ai", "--dimension", "page"])
    assert out["rows"] == []
    assert any("not the same as measured zero visibility" in limit for limit in out["limits"])


def test_ordinary_queries_still_report_position(monkeypatch, capsys):
    rows = [{"keys": ["ramen"], "clicks": 3, "impressions": 100, "ctr": 0.03, "position": 4.2}]
    out, service = run_main(monkeypatch, capsys, rows, [SITE])
    assert "scope" not in service.bodies[0]
    assert out["rows"][0]["position"] == 4.2
    assert out["scope"] == "all"


def test_human_output_shows_a_dash_for_missing_position(capsys):
    gq.print_human({"site_url": SITE, "start_date": "2026-11-01", "end_date": "2026-11-30",
                    "search_type": "web", "scope": "generativeAi", "dimensions": ["page"],
                    "rows": [{"page": GUIDE, "clicks": 420, "impressions": 12_500, "ctr": 0.0336}]})
    out = capsys.readouterr().out
    assert "generative AI features only" in out
    assert GUIDE[:25] in out and "    -" in out


# --- gsc_ai_import: exports since Dec 1, 2026 carry clicks and CTR ---------------------

def test_csv_with_clicks_imports_clicks_and_recomputes_ctr(tmp_path):
    path = tmp_path / "ai.csv"
    path.write_text("Top pages,Clicks,Impressions,CTR\nhttps://x.com/a,42,1.234,3.4%\nhttps://x.com/b,8,400,2%\n",
                    encoding="utf-8")
    result = gsc_ai_import.import_ai_csv(str(path))
    assert result["total_clicks"] == 50
    assert result["total_impressions"] == 1634
    assert result["rows"][0]["ctr"] == round(42 / 1234, 4)
    assert result["metrics_unavailable"] == ["position", "queries"]
    assert result["ignored_columns"] == []


def test_csv_without_clicks_says_so_and_invents_nothing(tmp_path, capsys):
    path = tmp_path / "ai.csv"
    path.write_text("Top pages,Impressions\nhttps://x.com/a,100\n", encoding="utf-8")
    result = gsc_ai_import.import_ai_csv(str(path))
    assert "total_clicks" not in result
    assert "clicks" not in result["rows"][0]
    assert "clicks" in result["metrics_unavailable"]
    assert "before December 1, 2026" in result["note"]
    gsc_ai_import.print_human(result, 25)
    assert "gsc_query.py --generative-ai" in capsys.readouterr().out


def test_csv_position_column_is_still_ignored(tmp_path):
    path = tmp_path / "ai.csv"
    path.write_text("Top pages,Impressions,Position\nhttps://x.com/a,100,3.2\n", encoding="utf-8")
    result = gsc_ai_import.import_ai_csv(str(path))
    assert result["ignored_columns"] == ["position"]
    assert "position" not in result["rows"][0]
