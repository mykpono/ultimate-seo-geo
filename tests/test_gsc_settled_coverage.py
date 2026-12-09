"""Settled boundary, totals coverage, change points and the branded split (1.35.0)."""

import json
import os
import random
import sys
from datetime import date, timedelta

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

import gsc_insights as gi  # noqa: E402

TODAY = date(2026, 12, 8)


class Fake:
    """Routes each request by its body: settled probe, totals, or rows by dimension."""

    def __init__(self, probe=None, totals=None, rows=None, fail=()):
        self.probe = probe if probe is not None else {"rows": [], "metadata": {"firstIncompleteDate": "2026-12-06"}}
        self.totals = totals or {}
        self.rows = rows or {}
        self.fail = set(fail)
        self.bodies = []

    def searchanalytics(self):
        return self

    def query(self, siteUrl, body):
        self.bodies.append(body)
        self._body = body
        return self

    def execute(self):
        body = self._body
        if body.get("dataState") == "all":
            if "probe" in self.fail:
                raise OSError("500 backend error")
            return self.probe
        dims = tuple(body.get("dimensions") or ())
        if not dims:
            agg = body.get("aggregationType")
            if agg in self.fail:
                raise OSError("400 bad aggregation")
            t = self.totals.get(agg, {"clicks": 100, "impressions": 1000})
            return {"rows": [t], "responseAggregationType": agg}
        if dims in self.fail:
            raise OSError(f"400 unknown dimension {dims[0]}")
        rows = self.rows.get(dims, [])
        start = body.get("startRow", 0)
        return {"rows": rows[start:start + body["rowLimit"]]}


# --- Settled boundary ----------------------------------------------------------

@pytest.mark.parametrize("meta", [{"firstIncompleteDate": "2026-12-06"}, {"first_incomplete_date": "2026-12-06"}])
def test_probe_reads_either_spelling_of_first_incomplete_date(meta):
    s = gi.settled_probe(Fake(probe={"rows": [], "metadata": meta}), "p", TODAY)
    assert s == {"settled_through": "2026-12-05", "first_incomplete_date": "2026-12-06", "source": "api_metadata"}


def test_probe_asks_for_fresh_date_rows():
    fake = Fake()
    gi.settled_probe(fake, "p", TODAY)
    body = fake.bodies[0]
    assert body["dataState"] == "all" and body["dimensions"] == ["date"] and body["endDate"] == "2026-12-08"


def test_probe_without_metadata_uses_the_last_returned_day_and_ignores_non_dates():
    probe = {"rows": [{"keys": ["2026-12-03"]}, {"keys": ["2026-12-04"]}, {"keys": ["https://ex.com/"]}]}
    s = gi.settled_probe(Fake(probe=probe), "p", TODAY)
    assert s["settled_through"] == "2026-12-04" and s["source"] == "api_rows"


def test_probe_failure_is_reported_not_raised():
    s = gi.settled_probe(Fake(fail={"probe"}), "p", TODAY)
    assert s["settled_through"] is None and s["source"] == "unavailable" and "500" in s["reason"]


def test_end_defaults_to_the_settled_day():
    end, warnings = gi.resolve_end({"settled_through": "2026-12-05"}, None, TODAY)
    assert end == date(2026, 12, 5) and warnings == []


def test_end_falls_back_to_three_days_ago_with_a_warning():
    end, warnings = gi.resolve_end({"settled_through": None, "source": "unavailable"}, None, TODAY)
    assert end == date(2026, 12, 5) and warnings[0]["code"] == "SETTLED_UNKNOWN"


def test_explicit_end_past_the_settled_day_warns_partial_days():
    end, warnings = gi.resolve_end({"settled_through": "2026-12-05"}, "2026-12-07", TODAY)
    assert end == date(2026, 12, 7) and warnings[0]["code"] == "PARTIAL_DAYS" and "2 day(s)" in warnings[0]["message"]
    _, none = gi.resolve_end({"settled_through": "2026-12-05"}, "2026-12-01", TODAY)
    assert none == []


# --- Collect and coverage --------------------------------------------------------

QP = [{"keys": [f"q{i}", f"https://ex.com/{i % 3}"], "clicks": 10, "impressions": 100, "ctr": 0.1, "position": 4.0}
      for i in range(6)]
PAGES = [{"keys": [f"https://ex.com/{i}"], "clicks": 30, "impressions": 300, "ctr": 0.1, "position": 4.0} for i in range(3)]


def test_collect_ends_on_the_settled_day_and_reads_both_totals():
    fake = Fake(rows={("query", "page"): QP, ("page",): PAGES},
                totals={"byPage": {"clicks": 100, "impressions": 1000}, "byProperty": {"clicks": 98, "impressions": 700}})
    ds = gi.collect(fake, "sc-domain:ex.com", 28, {"striking_distance"}, 1000, None, TODAY)
    assert ds["windows"]["current"] == ["2026-11-08", "2026-12-05"]
    assert ds["totals"]["by_page"]["clicks"] == 100 and ds["totals"]["by_property"]["impressions"] == 700
    assert "daily" not in ds and "branded" not in ds
    cov = gi.coverage(ds)
    assert cov["query_page_rows"] == {"clicks": 60, "impressions": 600, "clicks_share": 0.6, "impressions_share": 0.6}
    assert cov["page_rows"]["clicks_share"] == 0.9


def test_low_coverage_adds_a_limit_and_quote_totals_note():
    fake = Fake(rows={("query", "page"): QP, ("page",): PAGES}, totals={"byPage": {"clicks": 100, "impressions": 1000}})
    result = gi.analyse(gi.collect(fake, "p", 28, {"striking_distance"}, 1000, None, TODAY), {"striking_distance"})
    assert any("carry 60% of the window's clicks" in line for line in result["limits"])
    assert result["settled"]["settled_through"] == "2026-12-05" and result["warnings"] == []


def test_collect_returns_an_error_only_when_core_rows_fail():
    assert "error" in gi.collect(Fake(fail={("query", "page")}), "p", 28, {"low_ctr"}, 1000, None, TODAY)
    ds = gi.collect(Fake(rows={("query", "page"): QP}, fail={"byPage", ("date",), ("brandedClassification",)}),
                    "p", 28, {"change_points", "branded"}, 1000, None, TODAY)
    assert ds["totals"]["by_page"]["status"] == "not measured"
    assert ds["daily"]["status"] == "not measured"
    assert ds["branded"]["current"]["status"] == "not measured"
    result = gi.analyse(ds, {"change_points", "branded"})
    assert result["coverage"]["status"] == "not measured"
    assert result["change_points"]["status"] == "not measured" and result["branded"]["status"] == "not measured"


def test_replay_of_a_dataset_saved_before_these_fields_still_runs():
    old = {"site_url": "p", "days": 28, "windows": {"current": ["2026-09-01", "2026-09-28"]},
           "query_page": {"rows": [dict(query="q", page="https://ex.com/", clicks=1, impressions=10, ctr=0.1, position=3.0)]},
           "pages": {"current": {"rows": []}}}
    result = gi.analyse(old, set(gi.ANALYSES) - {"serve_map"})
    assert result["coverage"]["status"] == "not measured"
    assert result["change_points"]["status"] == "not measured" and result["branded"]["status"] == "not measured"
    assert result["settled"] is None and result["warnings"] == []


# --- Change points -----------------------------------------------------------------

def noisy(levels, seed=7):
    rng = random.Random(seed)
    return [lvl + rng.uniform(-5, 5) for lvl in levels]


def test_a_clean_step_is_found_on_its_day():
    found = gi.detect_change_points(noisy([200] * 60 + [120] * 60))
    assert [p["index"] for p in found["points"]] == [60]
    assert found["points"][0]["rel_change_pct"] < -35 and found["reason"] == "change_points_found"


def test_a_steady_ramp_is_a_trend_not_a_step():
    found = gi.detect_change_points(noisy([300 - 1.5 * k for k in range(120)]))
    assert found["points"] == [] and found["trend_dominant"] is True and found["reason"] == "trend"


def test_a_step_on_top_of_a_trend_is_dated_at_the_step():
    found = gi.detect_change_points(noisy([400 - k + (0 if k < 70 else -150) for k in range(120)]))
    assert 68 <= found["points"][-1]["index"] <= 72


def test_short_and_constant_series_find_nothing():
    assert gi.detect_change_points([5.0] * 20)["reason"] == "too_short"
    assert gi.detect_change_points([5.0] * 40)["reason"] == "constant"


def daily_block(start, values, end=None):
    rows = [{"date": (start + timedelta(days=k)).isoformat(), "clicks": v, "impressions": v * 20}
            for k, v in enumerate(values) if v is not None]
    end = end or start + timedelta(days=len(values) - 1)
    return {"rows": rows, "window": [(end - timedelta(days=119)).isoformat(), end.isoformat()]}


def test_change_points_carry_calendar_dates_and_skip_days_before_the_data_starts():
    start = date(2026, 8, 1)
    result = gi.traffic_change_points(daily_block(start, noisy([200] * 50 + [100] * 50)))
    assert result["series"]["start"] == "2026-08-01" and result["series"]["days"] == 100
    clicks = [i for i in result["items"] if i["metric"] == "clicks"]
    assert clicks[0]["date"] == "2026-09-20" and clicks[0]["direction"] == "drop"
    assert clicks[0]["before"]["to"] == "2026-09-19"


def test_missing_days_inside_the_series_count_as_zero():
    start = date(2026, 8, 1)
    values = [100] * 40 + [None] * 30 + [100] * 30
    result = gi.traffic_change_points(daily_block(start, values))
    assert result["series"]["days"] == 100
    assert any(i["metric"] == "clicks" and i["direction"] == "drop" and i["date"] == "2026-09-10" for i in result["items"])


def test_a_drop_becomes_a_medium_finding_and_never_high():
    result = gi.traffic_change_points(daily_block(date(2026, 8, 1), noisy([200] * 60 + [120] * 60)))
    issues = gi.build_issues({"change_points": result}, "w")
    assert issues[0]["code"] == "traffic_level_drop" and issues[0]["severity"] == "medium"
    rise = gi.traffic_change_points(daily_block(date(2026, 8, 1), noisy([120] * 60 + [200] * 60)))
    assert gi.build_issues({"change_points": rise}, "w") == []


# --- Branded split -------------------------------------------------------------

def branded_entry(window, b, nb, totals=(None, None)):
    rows = [{"brandedClassification": "BRANDED", "clicks": b[0], "impressions": b[1]},
            {"brandedClassification": "NON_BRANDED", "clicks": nb[0], "impressions": nb[1]}]
    entry = {"window": window, "rows": rows}
    if totals[0] is not None:
        entry["totals"] = {"clicks": totals[0], "impressions": totals[1]}
    return entry


def test_branded_split_shares_unclassified_and_change():
    block = {"current": branded_entry(["2026-11-08", "2026-12-05"], (300, 2000), (500, 20000), (900, 25000)),
             "previous": branded_entry(["2026-10-11", "2026-11-07"], (280, 1900), (800, 26000), (1150, 30000))}
    out = gi.branded_split(block)
    assert out["current"]["branded"]["clicks_share"] == round(300 / 900, 4)
    assert out["current"]["unclassified"] == {"clicks": 100, "impressions": 3000}
    assert out["change"]["non_branded"] == {"clicks_before": 800, "clicks_now": 500, "clicks_pct": -0.375}
    issue = gi.build_issues({"branded": out}, "w")[0]
    assert issue["code"] == "non_branded_decline" and issue["severity"] == "medium"


def test_branded_split_without_rows_is_not_measured():
    out = gi.branded_split({"current": {"window": ["a", "b"], "rows": []}, "previous": {"window": ["c", "d"], "rows": []}})
    assert out["status"] == "not measured" and "top-level properties" in out["reason"]
    assert gi.build_issues({"branded": out}, "w") == []


def test_branded_windows_before_google_classifies_are_not_requested():
    fake = Fake()
    block = gi.fetch_branded(fake, "p", date(2026, 3, 10), 28)
    assert block["current"]["status"] == "not measured" and "2026-02-21" in block["current"]["reason"]
    assert fake.bodies == []


def test_branded_fetch_groups_by_classification_with_final_data():
    rows = [{"keys": ["BRANDED"], "clicks": 5, "impressions": 50, "ctr": 0.1, "position": 1.0},
            {"keys": ["NON_BRANDED"], "clicks": 7, "impressions": 90, "ctr": 0.08, "position": 6.0}]
    fake = Fake(rows={("brandedClassification",): rows})
    block = gi.fetch_branded(fake, "sc-domain:ex.com", date(2026, 12, 5), 28)
    assert block["current"]["rows"][0]["brandedClassification"] == "BRANDED"
    assert all(b.get("dataState") == "final" for b in fake.bodies)
    assert {b.get("aggregationType") for b in fake.bodies if not b.get("dimensions")} == {"byProperty"}


# --- CLI -------------------------------------------------------------------------

def test_cli_replay_with_all_prints_new_sections(tmp_path, capsys, monkeypatch):
    start = date(2026, 8, 1)
    ds = {"site_url": "p", "days": 28, "windows": {"current": ["2026-11-08", "2026-12-05"]},
          "query_page": {"rows": []}, "pages": {"current": {"rows": []}},
          "settled": {"settled_through": "2026-12-05", "source": "api_metadata"}, "warnings": [],
          "totals": {"by_page": {"clicks": 10, "impressions": 100}, "by_property": {"clicks": 10, "impressions": 90}},
          "daily": daily_block(start, noisy([200] * 60 + [120] * 60)),
          "branded": {"current": branded_entry(["2026-11-08", "2026-12-05"], (3, 20), (5, 200), (9, 250)),
                      "previous": branded_entry(["2026-10-11", "2026-11-07"], (3, 20), (5, 200), (9, 250))}}
    path = tmp_path / "rows.json"
    path.write_text(json.dumps(ds))
    monkeypatch.setattr(sys, "argv", ["gsc_insights.py", "--replay", str(path), "--all"])
    assert gi.main() == 0
    out = capsys.readouterr().out
    assert "Last settled day: 2026-12-05" in out and "Property totals: 10 clicks" in out
    assert "Change points (" in out and "Branded split (Google's classification)" in out
