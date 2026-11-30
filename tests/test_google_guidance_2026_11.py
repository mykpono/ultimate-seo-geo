"""Guidance checked against Google's own pages on 2026-11-30 (release 1.28.0).

These pin the statements most likely to be "simplified" back into a false claim:
Google names four main-content attributes (not a longer list of signals), names
fabricated authors as deception, and separates the Search Console generative AI
control from Google-Extended.
"""

import os
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
PLUGIN = os.path.join(ROOT, "plugins", "ultimate-seo-geo", "skills", "ultimate-seo-geo")
TREES = [("root", ROOT), ("plugin", PLUGIN)]

sys.path.insert(0, os.path.join(ROOT, "scripts"))

import ai_bot_logs  # noqa: E402
from robots_checker import AI_CRAWLER_ROLES, LEGACY_AI_TOKENS  # noqa: E402


def _read(tree, *rel):
    with open(os.path.join(tree, *rel), encoding="utf-8") as fh:
        return fh.read()


@pytest.mark.parametrize("tree_name,tree", TREES)
def test_eeat_reference_names_googles_four_attributes(tree_name, tree):
    text = _read(tree, "references", "eeat-framework.md")
    for attribute in ("**Effort**", "**Originality**", "**Talent or skill**", "**Accuracy**"):
        assert attribute in text, f"{tree_name}: {attribute} missing"
    assert "not itself a ranking factor" in text


@pytest.mark.parametrize("tree_name,tree", TREES)
def test_fabricated_authors_are_never_recommended(tree_name, tree):
    text = _read(tree, "references", "eeat-framework.md")
    assert "made-up names" in text and "false credentials" in text
    assert "Never recommend inventing an author" in text
    rules = _read(tree, "references", "procedures", "19-quality-gates-hard-rules.md")
    assert "Never invent an author" in rules


@pytest.mark.parametrize("tree_name,tree", TREES)
def test_search_console_control_is_kept_apart_from_google_extended(tree_name, tree):
    text = _read(tree, "references", "ai-search-geo.md")
    full = _read(tree, "references", "google-ai-controls.md")
    assert "Search generative AI control" in text and "Search generative AI control" in full
    assert "Does not affect training" in text
    # Google-Extended must never be offered as the way out of AI Overviews.
    assert "do not expect `Google-Extended` to do it" in text


def test_google_agent_is_a_user_fetcher_with_a_published_range_file():
    assert AI_CRAWLER_ROLES["Google-Agent"] == "user"
    assert AI_CRAWLER_ROLES["Google-GeminiNotebook"] == "user"
    assert "Google-NotebookLM" in LEGACY_AI_TOKENS
    assert ai_bot_logs.IP_RANGE_URLS["Google-Agent"].endswith("user-triggered-agents.json")
    assert ai_bot_logs.match_crawler(
        "Mozilla/5.0 (X11; Linux x86_64) Chrome/137.0.0.0 (compatible; Google-Agent; +https://developers.google.com/)"
    ) == "Google-Agent"
