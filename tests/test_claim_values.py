"""claim_values.py: every value a site states for the same claim.

What matters: a count the site states in more than one way is a finding, with
one example page per number; a customer's number (a story page, an outcome
sentence, a stat tile's label) is not the site's claim; a price needs a period
or a pricing word and is never a savings figure; SOC 2 and HIPAA are never
"certified"; and every finding carries examples finding_reprobe.py can
re-check. No network: pages are served from a dict.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import claim_values as cv  # noqa: E402

SITE = "https://ex.com/"


def page(title="", body="", headings=(), meta=""):
    hs = "".join(f"<h2>{h}</h2>" for h in headings)
    m = f'<meta name="description" content="{meta}">' if meta else ""
    return f"<html><head><title>{title}</title>{m}</head><body>{hs}<p>{body}</p></body></html>"


def serve(pages):
    calls = []

    def fetch(url, timeout=20):
        calls.append(url)
        if url in pages:
            return {"status_code": 200, "content": pages[url]}
        return {"status_code": 404, "content": "not found"}
    fetch.calls = calls
    return fetch


def homepage(*paths, **kw):
    links = "".join(f'<a href="{p}">x</a>' for p in paths)
    return page(**kw).replace("</body>", links + "</body>")


def analyze(pages):
    stamped = {u: {"content": c, "fetched_at": "2026-11-30T10:00:00-08:00"} for u, c in pages.items()}
    return cv.analyze(stamped)


def issue_types(result):
    return [i["type"] for i in result["issues"]]


# --- counts ------------------------------------------------------------------------


def test_a_count_stated_two_ways_is_a_finding_with_a_page_per_number():
    result = analyze({
        "https://ex.com/": page(body="Connect 1,000+ data sources in minutes."),
        "https://ex.com/integrations": page(title="1,383 integrations | Ex"),
        "https://ex.com/faq": page(body="We offer over 1,000 connectors."),
        "https://ex.com/llms.txt": "Ex connects 632 sources.",
    })
    [issue] = result["issues"]
    assert issue["type"] == "claim-values-integrations" and issue["severity"] == "medium"
    assert "3 different numbers of integrations: 632 (1 page); 1,000+ (2 pages); 1,383 (1 page)" in issue["finding"]
    urls = [e["url"] for e in issue["examples"][:3]]
    assert set(urls) == {"https://ex.com/llms.txt", "https://ex.com/", "https://ex.com/integrations"}
    assert all(e["fetched_at"] and e["excerpt"] for e in issue["examples"])


def test_one_number_everywhere_is_consistent():
    result = analyze({"https://ex.com/": page(body="1,400+ data sources."),
                      "https://ex.com/a": page(title="1,400+ Data Sources | Ex")})
    assert result["issues"] == [] and result["families"][0]["consistent"]


def test_close_numbers_are_low_far_numbers_medium():
    close = analyze({"https://ex.com/": page(body="1,000+ connectors"), "https://ex.com/a": page(body="1,050+ connectors")})
    assert close["issues"][0]["severity"] == "low"


@pytest.mark.parametrize("region, text, counted", [
    ("body", "Join 5,000+ customers today", True),
    ("body", "Trusted by more than 300 brands", True),
    ("body", "We onboarded 12 customers last week", False),          # body copy, no "+": not a claim
    ("heading", "500 integrations", True),                           # a heading states the claim
    ("title", "The 2025 connectors report", False),                  # a year
    ("body", "Acme unified 200+ siloed sources and saved weeks", False),   # the customer's number
    ("body", "Autodesk built self-service data for 13,000+ employees", False),
])
def test_what_counts_as_a_claim(region, text, counted):
    found = cv.count_claims(region, text)
    assert bool(found) is counted, found


def test_a_stat_tile_label_is_not_read_as_the_number_before_it():
    assert cv.count_claims("body", "time zones 95+ Data sources 1,400+") == []
    assert [c["value"] for c in cv.count_claims("body", "1,400+ data sources and more")] == [1400]


def test_numbers_parse_with_commas_and_k():
    assert cv.parse_number("1,383") == 1383 and cv.parse_number("1.2k") == 1200 and cv.parse_number("2K") == 2000


# --- compliance --------------------------------------------------------------------


def test_soc2_and_hipaa_are_never_certified():
    result = analyze({"https://ex.com/": page(headings=["SOC 2 Type II, GDPR & HIPAA certified"]),
                      "https://ex.com/trust": page(body="Our SOC 2 Type II report, examined by an auditor.")})
    assert set(issue_types(result)) == {"claim-values-soc2-certified", "claim-values-hipaa-certified"}
    soc = next(i for i in result["issues"] if i["type"] == "claim-values-soc2-certified")
    assert [e["url"] for e in soc["examples"]] == ["https://ex.com/"]


@pytest.mark.parametrize("text, certified", [
    ("SOC 2 Type II, GDPR & HIPAA certified", True),
    ("SOC 2 and ISO 27001 certification", True),
    ("SOC 2 GDPR HIPAA BAA ISO 27001", False),
    ("SOC 2 Type II. Our team is certified in AWS", False),
])
def test_certified_at_the_end_of_a_list_covers_the_list(text, certified):
    soc = [c for c in cv.compliance_claims("body", text) if c["standard"] == "SOC 2"]
    assert (soc[0]["word"] in ("certified", "certification")) is certified


def test_aicpa_certified_is_the_same_overstatement():
    result = analyze({"https://ex.com/": page(body="We are AICPA certified.")})
    assert issue_types(result) == ["claim-values-soc2-certified"]


def test_soc2_type_one_and_two_conflict():
    result = analyze({"https://ex.com/": page(body="SOC 2 Type 1 compliant."),
                      "https://ex.com/trust": page(body="SOC 2 Type II report.")})
    assert issue_types(result) == ["claim-values-soc2-type"]


def test_iso_certified_and_aligned_conflict_and_pci_levels_conflict():
    result = analyze({"https://ex.com/": page(body="ISO 27001 certified. PCI DSS Level 1."),
                      "https://ex.com/trust": page(body="ISO 27001 aligned controls. PCI DSS Level 2 merchant.")})
    assert set(issue_types(result)) == {"claim-values-iso27001-status", "claim-values-pci-level"}


def test_wording_variants_alone_are_listed_not_findings():
    result = analyze({"https://ex.com/": page(body="SOC 2 GDPR HIPAA BAA"),
                      "https://ex.com/trust": page(body="SOC 2 Type II report. GDPR compliant. HIPAA eligible.")})
    assert result["issues"] == []
    wordings = {s["standard"]: set(s["wordings"]) for s in result["compliance"]}
    assert wordings["SOC 2"] == {"SOC 2", "SOC 2 Type II report"}


# --- prices ------------------------------------------------------------------------


@pytest.mark.parametrize("text, prices", [
    ("Pro is $29/month", [29]),
    ("Plans start at $99", [99]),
    ("Starting at $1.2k per seat", [1200]),
    ("saved $100K in resourcing", []),
    ("a valuation of $5.6B", []),
    ("Estimated savings: $20,268/mo", []),
    ("$765K pipeline created from $205K of spend", []),
    ("CPL climbed from $58 to $91", []),
])
def test_what_counts_as_a_price(text, prices):
    assert [p["amount"] for p in cv.price_claims("body", text)] == prices


def test_a_price_off_the_pricing_page_that_it_does_not_state():
    result = analyze({"https://ex.com/pricing": page(body="Starter $29/month. Pro $99/month."),
                      "https://ex.com/features": page(body="Pro is $79/month."),
                      "https://ex.com/": page(body="Plans start at $29.")})
    [issue] = result["issues"]
    assert issue["type"] == "claim-values-stray-price" and "$79" in issue["finding"] and "$29" not in issue["finding"]


def test_without_a_pricing_page_prices_are_only_listed():
    result = analyze({"https://ex.com/": page(body="Pro is $79/month.")})
    assert result["issues"] == [] and not result["pricing_page_read"] and result["prices"][0]["price"] == "$79"


def test_facts_file_false_claims_and_prices():
    facts = {"brand": "Ex", "facts": [{"field": "pricing", "type": "money", "value": [0, 29]}],
             "false_claims": [{"phrase": "open source"}]}
    pages = {"https://ex.com/": {"content": page(body="Ex is open source. Pro is $49/month."), "fetched_at": "T"}}
    result = cv.analyze(pages, facts)
    assert issue_types(result) == ["claim-values-false-claim", "claim-values-price-not-in-facts"]
    assert result["issues"][0]["severity"] == "high"


# --- reading the site --------------------------------------------------------------


def test_reads_claim_pages_first_and_skips_posts_and_customer_stories():
    pages = {
        SITE: homepage("/blog/launch", "/customers/acme", "/customers", "/careers", "/pricing", "/integrations",
                       body="1,000+ connectors"),
        "https://ex.com/llms.txt": "Ex: 1,000+ connectors",
        "https://ex.com/pricing": page(body="Pro $99/month"),
        "https://ex.com/integrations": page(title="900+ integrations"),
        "https://ex.com/customers": page(body="Trusted by 5,000+ customers"),
        "https://ex.com/careers": page(body="Join us"),
    }
    fetch = serve(pages)
    result = cv.run(SITE, max_pages=5, delay=0, fetch=fetch)
    assert fetch.calls[:2] == [SITE, "https://ex.com/llms.txt"]
    assert "https://ex.com/blog/launch" not in fetch.calls and "https://ex.com/customers/acme" not in fetch.calls
    # Likely claim pages first, shortest path first; /careers is past the five-page cap.
    assert fetch.calls[2:] == ["https://ex.com/pricing", "https://ex.com/customers", "https://ex.com/integrations"]
    assert issue_types(result) == ["claim-values-integrations"]
    assert result["skipped"] == []


def test_include_blog_reads_posts_but_never_customer_stories():
    plan = cv.choose_pages(SITE, ["https://ex.com/blog/a", "https://ex.com/case-studies/acme"], [], 10, True)
    assert "https://ex.com/blog/a" in plan and "https://ex.com/case-studies/acme" not in plan


def test_a_homepage_that_does_not_answer_is_an_error():
    with pytest.raises(RuntimeError, match="did not answer"):
        cv.run(SITE, delay=0, fetch=serve({}))


def test_pages_that_fail_are_listed_and_llms_txt_absence_is_not():
    fetch = serve({SITE: homepage("/pricing", body="hello")})
    result = cv.run(SITE, delay=0, fetch=fetch)
    assert result["skipped"] == [{"url": "https://ex.com/pricing", "reason": "HTTP 404"}]


def test_markdown_and_json_output(capsys, monkeypatch):
    monkeypatch.setattr(cv, "fetch_page", serve({SITE: page(body="1,000+ connectors"),
                                                  "https://ex.com/llms.txt": "800+ connectors"}))
    monkeypatch.setattr(cv, "DEFAULT_DELAY", 0)
    assert cv.main([SITE, "--delay", "0"]) == 0
    out = capsys.readouterr().out
    assert "**[medium] The site states 2 different numbers of integrations" in out and "| integrations |" in out
    assert cv.main([SITE, "--delay", "0", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["issues"][0]["examples"][0]["url"].startswith("https://ex.com/")


def test_nothing_found_says_so():
    text = cv.to_markdown({"url": SITE, "timestamp": "T", "pages_read": [SITE], "skipped": [], "families": [],
                           "compliance": [], "prices": [], "pricing_page_read": False, "issues": []})
    assert "Read 1 page at" in text and "No count, compliance or price claims" in text
