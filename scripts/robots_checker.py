#!/usr/bin/env python3
"""
Parse and analyze robots.txt for SEO and AI crawler management.

Usage:
    python robots_checker.py https://example.com
    python robots_checker.py https://example.com --json
"""

import argparse
import json
import re
import sys
from urllib.parse import urljoin, urlparse

try:
    import requests
except ImportError:
    print("Error: requests library required. Install with: pip install requests")
    sys.exit(1)


# AI crawler tokens, grouped by what blocking each one costs. Roles follow each
# vendor's own crawler documentation (checked 2026-09-14):
#   search   -- builds the index an AI search product cites from. Blocking it
#               removes the site from that engine's answers.
#   user     -- fetches a page when a user asks. OpenAI, Perplexity, Meta and
#               Amazon say these may not follow robots.txt.
#   training -- collects content for model training, or is a control token
#               governing training use of content another bot crawled. Blocking
#               it is a licensing choice with no search-citation cost.
AI_CRAWLER_ROLES = {
    "OAI-SearchBot": "search",          # ChatGPT search — distinct from GPTBot
    "Claude-SearchBot": "search",
    "PerplexityBot": "search",
    "meta-webindexer": "search",        # Meta AI search
    "DuckAssistBot": "search",          # DuckDuckGo AI-assisted answers; not used for training
    "Amzn-SearchBot": "search",         # not used for training
    "ChatGPT-User": "user",
    "Claude-User": "user",
    "Perplexity-User": "user",          # Perplexity: generally ignores robots.txt
    "meta-externalfetcher": "user",
    "Amzn-User": "user",
    "MistralAI-User": "user",
    "Google-Agent": "user",             # Google agents acting for a user; Google says user-triggered fetchers generally ignore robots.txt
    "Google-GeminiNotebook": "user",    # fetches URLs a Gemini Notebook user added as sources (was Google-NotebookLM)
    "GPTBot": "training",
    "ClaudeBot": "training",
    "Google-Extended": "training",      # control token: Gemini training and grounding in Gemini Apps / Vertex AI; no effect on Google Search inclusion or ranking
    "Applebot-Extended": "training",    # control token — does not crawl, does not affect Apple search
    "meta-externalagent": "training",
    "Amazonbot": "training",
    "MistralAI-Training": "training",
    "Bytespider": "training",
    "CCBot": "training",
    "cohere-ai": "training",           # Cohere model data; no search product to be cited from
}
AI_CRAWLERS = list(AI_CRAWLER_ROLES)

# Statuses under which a crawler cannot fetch the site root.
BLOCKING_STATUSES = ("fully blocked", "blocked by wildcard (*)")

# Tokens their vendors no longer document, mapped to the current tokens. They
# are reported when a robots.txt names them, never scored.
LEGACY_AI_TOKENS = {
    "anthropic-ai": "ClaudeBot, Claude-SearchBot and Claude-User",
    "Claude-Web": "ClaudeBot, Claude-SearchBot and Claude-User",
    "FacebookBot": "meta-externalagent, meta-webindexer and meta-externalfetcher",
    "Google-NotebookLM": "Google-GeminiNotebook",
}

# Search engine crawlers whose full block takes the site out of web search.
SEARCH_ENGINE_CRAWLERS = ("Googlebot", "Bingbot")

# Standard crawlers for reference
STANDARD_CRAWLERS = [
    "Googlebot",
    "Bingbot",
    "Yandex",
    "Baiduspider",
    "DuckDuckBot",
]


_ASSET_RE = re.compile(
    r"""<(?:link[^>]+rel=["']?stylesheet["']?[^>]*href|script[^>]+src)=["']([^"'>\s]+)""", re.I)
_ASSET_RE_REV = re.compile(
    r"""<link[^>]+href=["']([^"'>\s]+)["'][^>]*rel=["']?stylesheet""", re.I)


def _rule_matches(rule: str, path: str) -> bool:
    """robots.txt path match (RFC 9309): prefix match, * wildcard, $ end anchor."""
    if not rule:
        return False
    anchored = rule.endswith("$")
    body = re.escape(rule[:-1] if anchored else rule).replace(r"\*", ".*")
    return re.match(body + ("$" if anchored else ""), path) is not None


def is_blocked(rules: dict, path: str) -> bool:
    """Longest matching rule wins; on a tie Allow wins (RFC 9309 sec 2.2.2)."""
    best_len, blocked = -1, False
    for kind in ("disallow", "allow"):
        for rule in rules.get(kind, []):
            if _rule_matches(rule, path) and (len(rule) > best_len or (len(rule) == best_len and kind == "allow")):
                best_len, blocked = len(rule), kind == "disallow"
    return blocked


def googlebot_rules(user_agents: dict) -> dict:
    """The group Googlebot obeys: its own, else the * group."""
    lower = {name.lower(): rules for name, rules in user_agents.items()}
    return lower.get("googlebot") or lower.get("*") or {"allow": [], "disallow": []}


def blocked_render_assets(page_url: str, html: str, user_agents: dict) -> list:
    """Same-host CSS and JavaScript files on the page that robots.txt blocks for Googlebot."""
    host = urlparse(page_url).netloc.lower()
    rules = googlebot_rules(user_agents)
    out = []
    for src in _ASSET_RE.findall(html) + _ASSET_RE_REV.findall(html):
        full = urljoin(page_url, src)
        parsed = urlparse(full)
        if parsed.netloc.lower() != host:
            continue
        path = parsed.path + (f"?{parsed.query}" if parsed.query else "")
        if is_blocked(rules, path or "/") and full not in out:
            out.append(full)
    return out


def check_render_assets(url: str, result: dict, timeout: int = 15) -> None:
    """Add an issue when robots.txt stops Googlebot fetching the homepage's CSS or JS."""
    try:
        resp = requests.get(url, timeout=timeout, headers={
            "User-Agent": "Mozilla/5.0 (compatible; UltimateSEO/1.8)"})
    except requests.exceptions.RequestException:
        return
    if resp.status_code != 200:
        return
    blocked = blocked_render_assets(resp.url, resp.text, result["user_agents"])
    result["blocked_render_assets"] = blocked
    if blocked:
        result["issues"].append({
            "severity": "high",
            "code": "robots.blocked_render_assets",
            "finding": f"robots.txt blocks Googlebot from {len(blocked)} CSS/JavaScript file(s) the homepage "
                       "needs, so Google cannot render the page as users see it.",
            "evidence": ", ".join(blocked[:5]),
            "fix": "Remove the Disallow rule that covers these files, or add an Allow rule for them.",
            "confidence": "Confirmed",
        })


def fetch_robots_txt(url: str, timeout: int = 15) -> dict:
    """Fetch and parse robots.txt from a domain."""
    parsed = urlparse(url)
    if not parsed.scheme:
        url = f"https://{url}"
        parsed = urlparse(url)

    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    result = {
        "url": robots_url,
        "status": None,
        "raw": None,
        "user_agents": {},
        "sitemaps": [],
        "crawl_delays": {},
        "ai_crawler_status": {},
        "ai_crawler_roles": dict(AI_CRAWLER_ROLES),
        "search_engine_status": {},
        "issues": [],
        "error": None,
    }

    try:
        resp = requests.get(robots_url, timeout=timeout, headers={
            "User-Agent": "Mozilla/5.0 (compatible; UltimateSEO/1.8)"
        })
        result["status"] = resp.status_code

        if resp.status_code == 404:
            # A missing robots.txt lets every crawler in (RFC 9309 sec 2.3.1.3):
            # a missing hygiene file, not a block.
            result["issues"].append(
                "⚠️ No robots.txt found — every crawler is allowed; add one to declare your sitemap"
            )
            for crawler in AI_CRAWLERS:
                result["ai_crawler_status"][crawler] = "allowed (no robots.txt)"
            for crawler in SEARCH_ENGINE_CRAWLERS:
                result["search_engine_status"][crawler] = "allowed (no robots.txt)"
            return result

        if resp.status_code != 200:
            result["error"] = f"HTTP {resp.status_code}"
            return result

        result["raw"] = resp.text
        _parse_robots(resp.text, result)
        check_render_assets(url, result, timeout)

    except requests.exceptions.RequestException as e:
        result["error"] = str(e)

    return result


def crawler_status(user_agents: dict, crawler: str) -> str:
    """How robots.txt treats one crawler at the site root.

    User-agent tokens are case-insensitive (RFC 9309 sec 2.2.1), so match on a
    folded index while keeping the file's original casing for display.
    """
    agents_by_lower = {name.lower(): name for name in user_agents}
    declared = agents_by_lower.get(crawler.lower())
    if declared is not None:
        rules = user_agents[declared]
        if rules["disallow"] and "/" in rules["disallow"]:
            return "fully blocked"
        if rules["disallow"]:
            return f"partially blocked ({len(rules['disallow'])} paths)"
        if rules["allow"]:
            return "explicitly allowed"
        return "declared but no rules"
    if "*" in agents_by_lower:
        wildcard = user_agents[agents_by_lower["*"]]
        if wildcard["disallow"] and "/" in wildcard["disallow"]:
            return "blocked by wildcard (*)"
        return "not managed (inherits * rules)"
    return "not managed (allowed by default)"


def _parse_robots(content: str, result: dict):
    """Parse robots.txt content into structured data."""
    current_agents = []
    # Consecutive User-agent lines form ONE group sharing the rules that follow
    # (RFC 9309 sec 2.2.1). A rule directive closes the group, so the next
    # User-agent line starts a new one.
    in_agent_group = False

    for line in content.splitlines():
        line = line.strip()

        # Skip comments and empty lines
        if not line or line.startswith("#"):
            continue

        # Split on first colon
        if ":" not in line:
            continue

        directive, _, value = line.partition(":")
        directive = directive.strip().lower()
        value = value.strip()

        if directive == "user-agent":
            if not in_agent_group:
                current_agents = []
            in_agent_group = True
            if value not in current_agents:
                current_agents.append(value)
            if value not in result["user_agents"]:
                result["user_agents"][value] = {"allow": [], "disallow": []}

        elif directive == "disallow" and current_agents:
            in_agent_group = False
            for agent in current_agents:
                if agent not in result["user_agents"]:
                    result["user_agents"][agent] = {"allow": [], "disallow": []}
                if value:
                    result["user_agents"][agent]["disallow"].append(value)

        elif directive == "allow" and current_agents:
            in_agent_group = False
            for agent in current_agents:
                if agent not in result["user_agents"]:
                    result["user_agents"][agent] = {"allow": [], "disallow": []}
                result["user_agents"][agent]["allow"].append(value)

        elif directive == "sitemap":
            result["sitemaps"].append(value)

        elif directive == "crawl-delay" and current_agents:
            in_agent_group = False
            for agent in current_agents:
                try:
                    result["crawl_delays"][agent] = float(value)
                except ValueError:
                    pass

    # Analyze AI crawler management. User-agent tokens are case-insensitive
    # (RFC 9309 sec 2.2.1), so match on a folded index while keeping the file's
    # original casing for display.
    for crawler in AI_CRAWLERS:
        result["ai_crawler_status"][crawler] = crawler_status(result["user_agents"], crawler)
    result.setdefault("search_engine_status", {})
    for crawler in SEARCH_ENGINE_CRAWLERS:
        result["search_engine_status"][crawler] = crawler_status(result["user_agents"], crawler)

    # Generate issues
    unmanaged = [c for c, s in result["ai_crawler_status"].items()
                 if "not managed" in s or "allowed by default" in s]
    if unmanaged:
        result["issues"].append(
            f"ℹ️ {len(unmanaged)} AI crawlers have no rule of their own (allowed unless * blocks them): "
            f"{', '.join(unmanaged[:5])}"
        )

    blocked_engines = [c for c, s in result["search_engine_status"].items() if s in BLOCKING_STATUSES]
    if blocked_engines:
        result["issues"].append(
            f"🔴 robots.txt blocks {', '.join(blocked_engines)} from the whole site — pages cannot be "
            "crawled for web search"
        )

    blocked_search = [c for c, s in result["ai_crawler_status"].items()
                      if s in BLOCKING_STATUSES and AI_CRAWLER_ROLES.get(c) == "search"]
    if blocked_search:
        result["issues"].append(
            f"⚠️ AI search crawlers blocked: {', '.join(blocked_search)} — these build the "
            "indexes AI search answers cite, so the site cannot be cited from them"
        )

    agents_by_lower = {name.lower(): name for name in result["user_agents"]}
    for token, successors in LEGACY_AI_TOKENS.items():
        declared = agents_by_lower.get(token.lower())
        if declared is not None:
            result["issues"].append({
                "severity": "info",
                "code": "robots.retired_agent_token",
                "label": declared,
                "finding": f"robots.txt names {declared}, which its vendor no longer documents.",
                "evidence": f"User-agent: {declared}",
                "fix": f"Write the rule for {successors} instead; keep the same allow or block the {declared} group had.",
                "confidence": "Confirmed",
            })

    if not result["sitemaps"]:
        result["issues"].append("⚠️ No Sitemap directive found in robots.txt")


def main():
    parser = argparse.ArgumentParser(description="Analyze robots.txt for SEO and AI crawlers")
    parser.add_argument("url", help="Website URL or domain")
    parser.add_argument("--json", "-j", action="store_true", help="Output as JSON")

    args = parser.parse_args()
    result = fetch_robots_txt(args.url)

    if args.json:
        # Exclude raw content from JSON for brevity
        output = {k: v for k, v in result.items() if k != "raw"}
        print(json.dumps(output, indent=2))
        return

    if result["error"]:
        print(f"Error: {result['error']}")
        sys.exit(1)

    print(f"robots.txt Analysis — {result['url']}")
    print("=" * 50)
    print(f"Status: {result['status']}")

    if result["sitemaps"]:
        print(f"\nSitemaps ({len(result['sitemaps'])}):")
        for sm in result["sitemaps"]:
            print(f"  • {sm}")

    print(f"\nUser-Agents ({len(result['user_agents'])}):")
    for agent, rules in result["user_agents"].items():
        allow_count = len(rules["allow"])
        disallow_count = len(rules["disallow"])
        print(f"  {agent}: {disallow_count} disallow, {allow_count} allow")

    if result["crawl_delays"]:
        print(f"\nCrawl Delays:")
        for agent, delay in result["crawl_delays"].items():
            print(f"  {agent}: {delay}s")

    print(f"\nAI Crawler Management:")
    for crawler, status in result["ai_crawler_status"].items():
        role = AI_CRAWLER_ROLES.get(crawler, "unknown")
        if status in BLOCKING_STATUSES and role == "search":
            icon = "⛔"
        elif "not managed" in status:
            icon = "⚠️"
        else:
            icon = "ℹ️"
        print(f"  {icon} {crawler} ({role}): {status}")

    if result["issues"]:
        print(f"\nIssues ({len(result['issues'])}):")
        for issue in result["issues"]:
            print(f"  {'ℹ️ ' + issue['finding'] + ' ' + issue['fix'] if isinstance(issue, dict) else issue}")


if __name__ == "__main__":
    main()
