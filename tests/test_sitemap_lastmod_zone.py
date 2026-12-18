"""sitemap_checker.py (1.41.0): Google's sitemap page says a <lastmod> that includes a time
"must also specify a time zone offset ... or the date is treated as invalid", and warns
that word processors turn straight quotes into curly ones that break XML parsing."""

import os
import sys
from datetime import datetime, timezone

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import sitemap_checker as sc  # noqa: E402


@pytest.mark.parametrize("value,flag", [
    ("2026-02-21", False), ("2026-02-21T18:00:15+00:00", False), ("2026-02-21T18:00:15Z", False),
    ("2026-02-21T18:00", True), ("2026-02-21T18:00:15", True), ("2026-02-21T18:00:15.5", True),
    ("yesterday", False),
])
def test_time_without_zone(value, flag):
    assert sc.lastmod_time_without_zone(value) is flag


def test_a_time_without_zone_is_reported_and_not_counted_as_a_date():
    entries = [{"url": f"https://example.com/{i}", "lastmod": "2026-02-21T18:00:15"} for i in range(3)]
    entries.append({"url": "https://example.com/ok", "lastmod": "2026-02-21"})
    result, issues = sc.analyze_lastmod(entries, check_pages=False, now=datetime(2026, 3, 1, tzinfo=timezone.utc))
    assert result["time_without_zone_count"] == 3 and result["invalid_count"] == 0
    issue = next(i for i in issues if "time-zone offset" in i["finding"])
    assert "invalid" in issue["finding"] and "+00:00" in issue["fix"]


def test_curly_quotes_inside_tags_are_found_but_not_in_text():
    xml = ('<?xml version=\u201c1.0\u201d encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
           '<url><loc>https://example.com/it\u2019s</loc></url></urlset>')
    hits = sc.curly_quote_tags(xml)
    assert len(hits) == 1 and hits[0].startswith("<?xml")
    assert sc.curly_quote_tags('<urlset xmlns="x"><url><loc>a</loc></url></urlset>') == []
