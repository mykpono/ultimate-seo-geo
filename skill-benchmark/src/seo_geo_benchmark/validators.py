from __future__ import annotations

import json
import re
from dataclasses import dataclass


@dataclass
class RobotsValidation:
    ok_syntax: bool
    has_user_star: bool
    has_googlebot_news: bool
    disallows_members_checkout: bool
    allow_news_for_news_bot: bool
    mentions_subdomains: bool
    has_sitemap: bool
    issues: list[str]


def _strip_robots_comments(text: str) -> str:
    lines = []
    for line in text.splitlines():
        s = line.split("#", 1)[0].rstrip()
        if s.strip():
            lines.append(s)
    return "\n".join(lines)


_FENCE = re.compile(r"```[^\n]*\n([\s\S]*?)```")
_ROBOTS_LINE = re.compile(
    r"^\s*(user-agent|allow|disallow|sitemap|crawl-delay|host)\s*:", re.IGNORECASE
)


def extract_robots_txt(text: str) -> str:
    """Pull the robots.txt content out of a chat answer.

    Answers wrap the file in prose and often give one file per host. Take every
    fenced block that holds a User-agent line; with no fences, keep only the
    lines that are robots.txt directives or comments.
    """
    blocks = [b for b in _FENCE.findall(text) if re.search(r"user-agent\s*:", b, re.I)]
    if blocks:
        return "\n\n".join(b.strip() for b in blocks)
    if "```" in text:
        return ""
    kept = [ln for ln in text.splitlines() if _ROBOTS_LINE.match(ln) or ln.strip().startswith("#")]
    return "\n".join(kept)


def validate_robots_txt(text: str) -> RobotsValidation:
    issues: list[str] = []
    raw = extract_robots_txt(text).strip()
    if not raw:
        return RobotsValidation(
            ok_syntax=False,
            has_user_star=False,
            has_googlebot_news=False,
            disallows_members_checkout=False,
            allow_news_for_news_bot=False,
            mentions_subdomains=False,
            has_sitemap=False,
            issues=["empty"],
        )
    body = _strip_robots_comments(raw)
    ok = True
    try:
        current_ua: str | None = None
        for line in body.splitlines():
            line = line.strip()
            if not line:
                continue
            lower = line.lower()
            if lower.startswith("user-agent:"):
                current_ua = line.split(":", 1)[1].strip()
            elif _ROBOTS_LINE.match(line):
                if lower.startswith(("allow", "disallow")) and current_ua is None:
                    ok = False
                    issues.append(f"rule before any User-agent: {line[:40]}")
            else:
                ok = False
                issues.append(f"unrecognized line: {line[:40]}")
    except Exception:  # noqa: BLE001
        ok = False

    low = body.lower()
    has_star = bool(re.search(r"user-agent:\s*\*", low, re.I))
    has_news = bool(re.search(r"user-agent:\s*googlebot-news", low, re.I))
    dis_m = bool(re.search(r"disallow:\s*/members/", low, re.I))
    dis_c = bool(re.search(r"disallow:\s*/checkout/", low, re.I))
    allow_news = bool(re.search(r"allow:\s*/news/", low, re.I))
    subs = bool(re.search(r"api\.example|staging\.example", low, re.I))
    site = bool(re.search(r"^sitemap:\s*http", low, re.MULTILINE))

    if not has_star:
        issues.append("missing User-agent: *")
    if not has_news:
        issues.append("missing Googlebot-News block")
    if not (dis_m and dis_c):
        issues.append("expected Disallow /members/ and /checkout/")
    if has_news and not allow_news:
        issues.append("expected Allow /news/ for Googlebot-News")

    struct_ok = ok and has_star
    return RobotsValidation(
        ok_syntax=struct_ok,
        has_user_star=has_star,
        has_googlebot_news=has_news,
        disallows_members_checkout=dis_m and dis_c,
        allow_news_for_news_bot=allow_news,
        mentions_subdomains=subs,
        has_sitemap=site,
        issues=issues,
    )


@dataclass
class JsonLdValidation:
    ok_json: bool
    has_recipe: bool
    has_faq: bool
    has_aggregate_rating: bool
    issues: list[str]


def extract_json_ld_substrings(text: str) -> list[str]:
    candidates: list[str] = []
    for m in re.finditer(r"```(?:json|JSON)?\s*([\s\S]*?)```", text):
        candidates.append(m.group(1).strip())
    m2 = re.search(
        r"<script[^>]+type=[\"']application/ld\+json[\"'][^>]*>([\s\S]*?)</script>",
        text,
        re.I,
    )
    if m2:
        candidates.append(m2.group(1).strip())
    if not candidates and "{" in text:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            candidates.append(text[start : end + 1])
    return candidates


def validate_recipe_jsonld(text: str) -> JsonLdValidation:
    issues: list[str] = []
    blobs = extract_json_ld_substrings(text)
    if not blobs:
        return JsonLdValidation(
            ok_json=False,
            has_recipe=False,
            has_faq=False,
            has_aggregate_rating=False,
            issues=["no json-ld blob found"],
        )
    data = None
    for b in blobs:
        try:
            data = json.loads(b)
            break
        except json.JSONDecodeError:
            continue
    if data is None:
        return JsonLdValidation(
            ok_json=False,
            has_recipe=False,
            has_faq=False,
            has_aggregate_rating=False,
            issues=["invalid JSON"],
        )

    def walk(obj, fn):
        if isinstance(obj, dict):
            fn(obj)
            for v in obj.values():
                walk(v, fn)
        elif isinstance(obj, list):
            for v in obj:
                walk(v, fn)

    types: set[str] = set()

    def collect(o: dict) -> None:
        t = o.get("@type")
        if isinstance(t, list):
            types.update(str(x) for x in t)
        elif isinstance(t, str):
            types.add(t)

    walk(data, collect)
    has_recipe = "Recipe" in types
    has_faq = "FAQPage" in types
    has_rating = False

    def find_rating(o: dict) -> None:
        nonlocal has_rating
        if "aggregateRating" in o:
            has_rating = True

    walk(data, find_rating)
    if not has_recipe:
        issues.append("missing Recipe type")
    if not has_faq:
        issues.append("missing FAQPage type")
    if not has_rating:
        issues.append("missing aggregateRating")

    return JsonLdValidation(
        ok_json=True,
        has_recipe=has_recipe,
        has_faq=has_faq,
        has_aggregate_rating=has_rating,
        issues=issues,
    )


def artifact_adjustment(prompt_index: int, text: str) -> tuple[int, str]:
    """Returns (delta_points, note). Prompts 4 and 8 only."""
    if prompt_index == 4:
        v = validate_robots_txt(text)
        good = (
            v.ok_syntax
            and v.has_user_star
            and v.has_googlebot_news
            and v.allow_news_for_news_bot
            and v.disallows_members_checkout
            and v.has_sitemap
        )
        return (1, "robots_ok") if good else (-1, "robots_invalid")
    if prompt_index == 8:
        v = validate_recipe_jsonld(text)
        good = v.ok_json and v.has_recipe and v.has_faq and v.has_aggregate_rating
        return (1, "jsonld_ok") if good else (-1, "jsonld_invalid")
    return (0, "n/a")
