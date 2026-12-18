"""redirect_checker.check_host_variants: every http/https x www/apex variant of the
audited host should end at the site.

A live A/B run (2026-12-16) had www.<site> 302 to a parked page on another host that
answered 404. Plain Claude led with it in every run; no script looked at www at all.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import redirect_checker as rc  # noqa: E402


def _chain(*hops):
    chain = [{"url": u, "status": s} for u, s in hops]
    chain[-1]["final"] = True
    return {"final_url": hops[-1][0], "chain": chain, "total_hops": len(hops) - 1, "error": None}


def fake(table):
    return lambda url: table.get(url) or {"final_url": None, "chain": [], "total_hops": 0, "error": "DNS failure"}


def test_variants_are_the_other_three():
    assert rc.host_variants("https://ex.com/") == ["https://www.ex.com/", "http://ex.com/", "http://www.ex.com/"]
    assert rc.host_variants("https://www.ex.com/") == ["https://ex.com/", "http://ex.com/", "http://www.ex.com/"]


def test_www_that_lands_on_a_parked_page_is_high_once_per_host():
    parked = _chain(("https://www.ex.com/", 302), ("http://ext-sq.squarespace.com", 404))
    table = {"https://ex.com/": _chain(("https://ex.com/", 200)),
             "https://www.ex.com/": parked,
             "http://www.ex.com/": _chain(("http://www.ex.com/", 302), ("http://ext-sq.squarespace.com", 404)),
             "http://ex.com/": _chain(("http://ex.com/", 301), ("https://ex.com/", 200))}
    issues = rc.check_host_variants("https://ex.com/", check=fake(table))["issues"]
    assert [i["severity"] for i in issues] == ["high"]
    assert "squarespace" in issues[0]["finding"]


def test_clean_site_and_the_softer_cases():
    ok = {"https://ex.com/": _chain(("https://ex.com/", 200)),
          "https://www.ex.com/": _chain(("https://www.ex.com/", 308), ("https://ex.com/", 200)),
          "http://ex.com/": _chain(("http://ex.com/", 301), ("https://ex.com/", 200)),
          "http://www.ex.com/": _chain(("http://www.ex.com/", 301), ("https://ex.com/", 200))}
    assert rc.check_host_variants("https://ex.com/", check=fake(ok))["issues"] == []
    soft = dict(ok)
    soft["https://www.ex.com/"] = _chain(("https://www.ex.com/", 200))     # serves a second copy
    del soft["http://www.ex.com/"]                                          # no DNS for www over http
    found = {i["severity"]: i["finding"] for i in rc.check_host_variants("https://ex.com/", check=fake(soft))["issues"]}
    assert "serves the site itself" in found["medium"]
    assert "does not answer" in found["low"]
