#!/usr/bin/env python3
"""
Dated events that move Search Console numbers: Google ranking updates, and
measurement changes that move the numbers without moving any ranking.

A level shift in clicks or impressions is read against this list before it is
blamed on the site. Two kinds of entry:

  ranking      a confirmed Google update (Search Status Dashboard): rankings moved
  measurement  the count changed, not the ranking: a Search Console logging
               error, a reclassification, or a change to who can see results

Each entry says which slice it touches (all traffic, branded rows, generative AI,
Discover, desktop, one search appearance) and where the date comes from:
"google" (Google's dashboard, data anomalies page or statement) or "reported"
(third-party measurement Google has not confirmed). Only "google" entries may be
named as the cause of a change; "reported" ones are leads to check.

Update this list when Google posts a new update or anomaly:
  https://status.search.google.com/summary
  https://support.google.com/webmasters/answer/6211453  (data anomalies)

Usage:
    python scripts/gsc_events.py --json
    python scripts/gsc_events.py --near 2026-12-06 --json
"""

from __future__ import annotations

import argparse
import json
from datetime import date, timedelta

CHECKED = "2026-12-18"
ANOMALIES_URL = "https://support.google.com/webmasters/answer/6211453"
DASHBOARD_URL = "https://status.search.google.com/summary"

# start/end inclusive; end None = still in effect (a lasting change in what is counted).
EVENTS: list[dict] = [
    # --- ranking updates (Search Status Dashboard) ---
    {"id": "core-2025-12", "kind": "ranking", "start": "2025-12-11", "end": "2025-12-29", "scope": "all",
     "source": "google", "url": DASHBOARD_URL, "what": "December 2025 core update"},
    {"id": "discover-2026-02", "kind": "ranking", "start": "2026-02-05", "end": "2026-02-27", "scope": "discover",
     "source": "google", "url": DASHBOARD_URL, "what": "February 2026 Discover core update"},
    {"id": "spam-2026-03", "kind": "ranking", "start": "2026-03-24", "end": "2026-03-24", "scope": "all",
     "source": "google", "url": DASHBOARD_URL, "what": "March 2026 spam update"},
    {"id": "core-2026-03", "kind": "ranking", "start": "2026-03-27", "end": "2026-04-08", "scope": "all",
     "source": "google", "url": DASHBOARD_URL, "what": "March 2026 core update"},
    {"id": "core-2026-05", "kind": "ranking", "start": "2026-05-21", "end": "2026-06-02", "scope": "all",
     "source": "google", "url": DASHBOARD_URL, "what": "May 2026 core update"},
    {"id": "spam-2026-06", "kind": "ranking", "start": "2026-06-24", "end": "2026-06-26", "scope": "all",
     "source": "google", "url": DASHBOARD_URL, "what": "June 2026 spam update"},
    {"id": "spam-2026-08", "kind": "ranking", "start": "2026-08-18", "end": "2026-08-21", "scope": "all",
     "source": "google", "url": DASHBOARD_URL, "what": "August 2026 spam update"},
    {"id": "spam-2026-09", "kind": "ranking", "start": "2026-09-24", "end": "2026-10-08", "scope": "all",
     "source": "google", "url": DASHBOARD_URL, "what": "September 2026 spam update"},
    {"id": "core-2026-11", "kind": "ranking", "start": "2026-11-10", "end": "2026-11-24", "scope": "all",
     "source": "google", "url": DASHBOARD_URL, "what": "November 2026 core update"},
    {"id": "core-2026-12", "kind": "ranking", "start": "2026-12-02", "end": "2026-12-18", "scope": "all",
     "source": "google", "url": DASHBOARD_URL,
     "what": "December 2026 core update (Google confirmed the Dec 2 start only on Dec 16)"},
    {"id": "spam-2026-12", "kind": "ranking", "start": "2026-12-08", "end": "2026-12-09", "scope": "all",
     "source": "google", "url": DASHBOARD_URL, "what": "December 2026 spam update"},

    # --- measurement changes (Search Console data anomalies page unless noted) ---
    {"id": "gsc-impressions-logging-2025", "kind": "measurement", "start": "2025-05-13", "end": "2026-04-27",
     "scope": "all", "metrics": ["impressions", "ctr", "position"], "source": "google", "url": ANOMALIES_URL,
     "what": ("A logging error kept Search Console from reporting impressions accurately; the fix lowered reported "
              "impressions. Clicks were not affected. Compare impressions across this span's edges with care.")},
    {"id": "gsc-jobs-appearance-2026-04", "kind": "measurement", "start": "2026-04-16", "end": "2026-04-27",
     "scope": "appearance:job", "metrics": ["clicks", "impressions"], "source": "google", "url": ANOMALIES_URL,
     "what": "Job listing and Job details search appearances were not reported."},
    {"id": "faq-rich-results-retired", "kind": "measurement", "start": "2026-05-07", "end": None,
     "scope": "appearance:faq", "metrics": ["impressions"], "source": "google", "url": ANOMALIES_URL,
     "what": "FAQ rich results no longer appear in Google Search, so FAQ appearance impressions fall to zero."},
    {"id": "discover-logging-2026-05-07", "kind": "measurement", "start": "2026-05-07", "end": "2026-05-08",
     "scope": "discover", "metrics": ["clicks", "impressions"], "source": "google", "url": ANOMALIES_URL,
     "what": "Discover logging error: clicks and impressions under-reported."},
    {"id": "discover-logging-2026-05-21", "kind": "measurement", "start": "2026-05-21", "end": "2026-05-21",
     "scope": "discover", "metrics": ["clicks", "impressions"], "source": "google", "url": ANOMALIES_URL,
     "what": "Discover logging error: clicks and impressions under-reported."},
    {"id": "discover-logging-2026-06-24", "kind": "measurement", "start": "2026-06-24", "end": "2026-06-24",
     "scope": "discover", "metrics": ["clicks", "impressions"], "source": "google", "url": ANOMALIES_URL,
     "what": "Discover (and Discover generative AI) logging error: clicks and impressions under-reported."},
    {"id": "discover-logging-2026-08-13", "kind": "measurement", "start": "2026-08-13", "end": "2026-08-13",
     "scope": "discover", "metrics": ["clicks", "impressions"], "source": "google", "url": ANOMALIES_URL,
     "what": "Discover (and Discover generative AI) logging error: clicks and impressions under-reported."},
    {"id": "genai-logging-2026-08", "kind": "measurement", "start": "2026-08-13", "end": "2026-08-17",
     "scope": "generative_ai", "metrics": ["impressions"], "source": "google", "url": ANOMALIES_URL,
     "what": "Generative AI report (Search) logging error; Google restored the data on Aug 21, 2026."},
    {"id": "bot-clicks-2026-10", "kind": "measurement", "start": "2026-10-31", "end": None,
     "scope": "all", "metrics": ["clicks", "impressions"], "source": "reported",
     "url": "https://www.seroundtable.com/google-search-console-performance-reports-bots-42730.html",
     "what": ("Third-party data (Morningscore): bot searches and clicks counted in Search Console from about Oct 31, "
              "2026; on one page group 95% of reported clicks never reached analytics. Not confirmed by Google. "
              "Check Search Console clicks against GA4 organic sessions per page.")},
    {"id": "genai-logging-2026-11", "kind": "measurement", "start": "2026-11-09", "end": "2026-11-11",
     "scope": "generative_ai", "metrics": ["impressions"], "source": "google", "url": ANOMALIES_URL,
     "what": "Generative AI report (Search) logging error: impressions under-reported."},
    {"id": "branded-reclassification-2026-12", "kind": "measurement", "start": "2026-12-05", "end": None,
     "scope": "branded", "metrics": ["clicks", "impressions"], "source": "google", "url": ANOMALIES_URL,
     "what": ("Precision improvements in branded query classification: branded clicks and impressions may fall from "
              "Dec 5, 2026. Branded and non-branded figures before and after that date are not comparable.")},
    {"id": "desktop-signin-cap-2026-12", "kind": "measurement", "start": "2026-12-16", "end": None,
     "scope": "desktop", "metrics": ["impressions", "position"], "source": "reported",
     "url": "https://www.theverge.com/tech/1057988/google-is-limiting-search-results-for-users-who-arent-signed-in",
     "what": ("Signed-out desktop users see only the first three result pages (about 30 results), confirmed by The "
              "Verge's testing; Google said only that it takes steps against spam and abuse. Rank trackers lose positions past 30. Expect "
              "desktop impressions beyond position 30 to fall and average position to improve; mobile is a control.")},
]


def _d(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def events_near(day: str | date, days: int = 3, today: date | None = None) -> list[dict]:
    """Events that could explain a step within `days` of `day`.

    A ranking update counts anywhere in its rollout. A measurement change counts only near
    its start or end, where the count changes: a logging error that ran for a year explains
    a step at its edges, not every step inside it. A lasting change counts at its start.
    """
    target = day if isinstance(day, date) else date.fromisoformat(day)
    lo, hi = target - timedelta(days=days), target + timedelta(days=days)
    out = []
    for e in EVENTS:
        start, end = _d(e["start"]), _d(e["end"])
        if end is None:
            # A lasting change matters at its start, not on every later day.
            if lo <= start <= hi:
                out.append(e)
        elif e["kind"] == "measurement":
            if lo <= start <= hi or lo <= end <= hi:
                out.append(e)
        elif start <= hi and end >= lo:
            out.append(e)
    return out


def straddles(event_id: str, before: tuple, after: tuple) -> bool:
    """True when the event's start falls after the `before` window begins and on or before the `after` window ends."""
    e = next(x for x in EVENTS if x["id"] == event_id)
    start = _d(e["start"])
    b0 = before[0] if isinstance(before[0], date) else date.fromisoformat(before[0])
    a1 = after[1] if isinstance(after[1], date) else date.fromisoformat(after[1])
    return b0 < start <= a1


def brief(e: dict) -> dict:
    """The fields a finding or report quotes."""
    return {**{k: e[k] for k in ("id", "kind", "start", "end", "scope", "source", "what", "url")},
            "metrics": e.get("metrics", ["clicks", "impressions", "position"])}


def main() -> None:
    parser = argparse.ArgumentParser(description="Known Google ranking updates and Search Console measurement events")
    parser.add_argument("--near", help="Only events within --days of this date (YYYY-MM-DD)")
    parser.add_argument("--days", type=int, default=3)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    items = events_near(args.near, args.days) if args.near else EVENTS
    if args.json:
        print(json.dumps({"checked": CHECKED, "count": len(items), "events": [brief(e) for e in items]}, indent=2))
        return
    print(f"Known events (list checked {CHECKED}; Google entries can be named as a cause, reported ones are leads)")
    for e in items:
        span = e["start"] + (f" – {e['end']}" if e["end"] and e["end"] != e["start"] else (" onward" if not e["end"] else ""))
        print(f"  {span:<26} {e['kind']:<12} {e['scope']:<16} [{e['source']}] {e['what']}")


if __name__ == "__main__":
    main()
