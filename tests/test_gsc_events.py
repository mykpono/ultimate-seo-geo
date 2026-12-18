"""Known Google updates and Search Console measurement events (gsc_events.py).

A step in Search Console data is read against these dates before it is blamed on
the site: Google's December 5, 2026 branded reclassification, its logging errors,
the December 16, 2026 desktop sign-in cap, and the ranking updates.
"""

import json
import os
import random
import sys
from datetime import date, timedelta

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import gsc_events as ge  # noqa: E402
import gsc_insights as gi  # noqa: E402

KINDS = {"ranking", "measurement"}
SOURCES = {"google", "reported"}


def ids(events):
    return {e["id"] for e in events}


# --- the list itself ----------------------------------------------------------------

def test_every_event_is_well_formed():
    seen = set()
    for e in ge.EVENTS:
        assert e["id"] not in seen, e["id"]
        seen.add(e["id"])
        assert e["kind"] in KINDS and e["source"] in SOURCES
        start = date.fromisoformat(e["start"])
        if e["end"]:
            assert date.fromisoformat(e["end"]) >= start, e["id"]
        assert e["url"].startswith("https://") and e["what"]
        assert e["scope"] in {"all", "desktop", "branded", "generative_ai", "discover"} or e["scope"].startswith("appearance:")
        if e["kind"] == "measurement":
            assert set(e["metrics"]) <= {"clicks", "impressions", "ctr", "position"} and e["metrics"]


def test_only_google_confirmed_entries_are_marked_google():
    # Google never confirmed these two; they stay leads to check.
    by_id = {e["id"]: e for e in ge.EVENTS}
    assert by_id["bot-clicks-2026-10"]["source"] == "reported"
    assert by_id["desktop-signin-cap-2026-12"]["source"] == "reported"
    assert by_id["branded-reclassification-2026-12"]["source"] == "google"


def test_events_near_covers_ranking_rollouts_and_measurement_edges():
    assert {"core-2026-12", "spam-2026-12"} <= ids(ge.events_near("2026-12-10"))
    assert "branded-reclassification-2026-12" in ids(ge.events_near("2026-12-06"))
    # A lasting change counts at its start, not weeks later.
    assert "branded-reclassification-2026-12" not in ids(ge.events_near("2026-12-30"))
    # A year-long logging error explains a step at its edges, not every step inside it.
    assert "gsc-impressions-logging-2025" not in ids(ge.events_near("2026-01-15"))
    assert "gsc-impressions-logging-2025" in ids(ge.events_near("2026-04-28"))


def test_straddles_the_branded_reclassification():
    assert ge.straddles("branded-reclassification-2026-12", ("2026-11-01", "2026-11-28"), ("2026-11-29", "2026-12-26"))
    assert not ge.straddles("branded-reclassification-2026-12", ("2026-12-06", "2027-01-02"), ("2027-01-03", "2027-01-30"))


def test_cli_lists_events_near_a_date(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["gsc_events.py", "--near", "2026-12-17", "--json"])
    ge.main()
    out = json.loads(capsys.readouterr().out)
    assert out["checked"] == ge.CHECKED
    assert "desktop-signin-cap-2026-12" in {e["id"] for e in out["events"]}


# --- change points and findings ------------------------------------------------------

def noisy(levels, seed=7):
    rng = random.Random(seed)
    return [lvl + rng.uniform(-5, 5) for lvl in levels]


def series_with_step_on(step_day: date, high=200, low=100, impressions_per_click=20):
    start = step_day - timedelta(days=60)
    values = noisy([high] * 60 + [low] * 60)
    rows = [{"date": (start + timedelta(days=k)).isoformat(), "clicks": v, "impressions": v * impressions_per_click}
            for k, v in enumerate(values)]
    end = start + timedelta(days=119)
    return {"rows": rows, "window": [start.isoformat(), end.isoformat()]}


def drop_issue(result):
    return next(i for i in gi.build_issues({"change_points": result}, "w") if i["code"] == "traffic_level_drop")


def test_a_step_inside_a_core_update_names_it():
    result = gi.traffic_change_points(series_with_step_on(date(2026, 12, 10)))
    step = next(i for i in result["items"] if i["metric"] == "clicks")
    assert step["date"] == "2026-12-10"
    assert {"core-2026-12", "spam-2026-12"} <= ids(step["known_events"])
    issue = drop_issue(result)
    assert issue["kind"] == "defect"
    assert "December 2026 core update" in issue["fix"]
    assert "known events near the date" in issue["evidence"]


def test_a_branded_only_event_is_not_attached_to_total_traffic():
    result = gi.traffic_change_points(series_with_step_on(date(2026, 12, 5)))
    step = next(i for i in result["items"] if i["metric"] == "clicks")
    assert "branded-reclassification-2026-12" not in ids(step["known_events"])


def test_a_google_logged_clicks_change_makes_the_drop_a_measurement_finding(monkeypatch):
    fake = {"id": "test-logging", "kind": "measurement", "start": "2026-07-01", "end": "2026-07-01", "scope": "all",
            "metrics": ["clicks", "impressions"], "source": "google", "url": "https://example.test", "what": "Test logging error"}
    monkeypatch.setattr(ge, "EVENTS", [fake])
    issue = drop_issue(gi.traffic_change_points(series_with_step_on(date(2026, 7, 1))))
    assert issue["kind"] == "measurement" and issue["severity"] == "low"
    assert "Test logging error" in issue["fix"] and "GA4" in issue["fix"]


def test_an_impressions_only_event_does_not_explain_a_clicks_drop(monkeypatch):
    fake = {"id": "test-impr", "kind": "measurement", "start": "2026-07-01", "end": None, "scope": "desktop",
            "metrics": ["impressions"], "source": "reported", "url": "https://example.test", "what": "Impressions-only change"}
    monkeypatch.setattr(ge, "EVENTS", [fake])
    result = gi.traffic_change_points(series_with_step_on(date(2026, 7, 1)))
    impressions = next(i for i in result["items"] if i["metric"] == "impressions")
    assert ids(impressions["known_events"]) == {"test-impr"}  # still shown on the impressions step
    issue = drop_issue(result)
    assert issue["kind"] == "defect" and "Impressions-only change" not in issue["fix"]


def test_a_step_with_no_event_keeps_the_old_advice(monkeypatch):
    monkeypatch.setattr(ge, "EVENTS", [])
    issue = drop_issue(gi.traffic_change_points(series_with_step_on(date(2026, 7, 1))))
    assert issue["fix"].startswith("Check what shipped or changed")
    assert "known events" not in issue["evidence"]


# --- branded split -------------------------------------------------------------------

def branded_entry(window, b, nb):
    return {"window": window, "rows": [{"brandedClassification": "BRANDED", "clicks": b, "impressions": b * 10},
                                       {"brandedClassification": "NON_BRANDED", "clicks": nb, "impressions": nb * 30}]}


def test_branded_windows_across_dec_5_are_not_comparable():
    block = {"previous": branded_entry(["2026-11-01", "2026-11-28"], 400, 900),
             "current": branded_entry(["2026-11-29", "2026-12-26"], 250, 600)}
    out = gi.branded_split(block)
    assert out["comparable"] is False and "2026-12-05" in out["note"]
    issue = next(i for i in gi.build_issues({"branded": out}, "w") if i["code"] == "non_branded_decline")
    assert issue["confidence"] == "Possible"


def test_branded_windows_after_dec_5_compare_normally():
    block = {"previous": branded_entry(["2026-12-06", "2027-01-02"], 400, 900),
             "current": branded_entry(["2027-01-03", "2027-01-30"], 380, 600)}
    out = gi.branded_split(block)
    assert "comparable" not in out
    issue = next(i for i in gi.build_issues({"branded": out}, "w") if i["code"] == "non_branded_decline")
    assert issue["confidence"] == "Confirmed"
