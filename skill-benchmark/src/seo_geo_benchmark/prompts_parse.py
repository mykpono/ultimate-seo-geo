from __future__ import annotations

import re
from dataclasses import dataclass

from seo_geo_benchmark.paths import references_dir


@dataclass
class TestPrompt:
    index: int
    title: str
    category: str
    prompt_type: str
    user_message: str
    is_artifact: bool
    # False when the prompts file gives no GEO awareness check for the prompt, or
    # says it is "Not directly relevant". GEO awareness is then left out of the score.
    geo_relevant: bool = True


def _extract_blockquote_prompt(chunk: str) -> str | None:
    m = re.search(r"\*\*Prompt:\*\*\s*\n((?:>.*\n?)+)", chunk)
    if not m:
        return None
    lines = m.group(1).strip().splitlines()
    inner: list[str] = []
    for line in lines:
        line = line.strip()
        if line.startswith(">"):
            line = line[1:].strip()
        inner.append(line)
    text = "\n".join(inner).strip()
    if text.startswith('"') and text.endswith('"'):
        text = text[1:-1]
    return text.strip()


def load_layer4_prompts() -> list[TestPrompt]:
    path = references_dir() / "test-prompts.md"
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"^## Prompt (\d+) — ", text, flags=re.MULTILINE)
    out: list[TestPrompt] = []
    for i in range(1, len(parts), 2):
        if i + 1 >= len(parts):
            break
        idx = int(parts[i])
        chunk = parts[i + 1]
        title_line = chunk.split("\n", 1)[0].strip()
        cat_m = re.search(r"\*\*Category:\*\*\s*(.+)", chunk)
        type_m = re.search(r"\*\*Type:\*\*\s*(.+)", chunk)
        user = _extract_blockquote_prompt(chunk)
        if not user:
            continue
        geo_m = re.search(r"\*\*GEO awareness check:\*\*\s*(.+)", chunk)
        geo_rel = bool(geo_m) and not geo_m.group(1).strip().lower().startswith("not directly")
        is_art = "🔧" in title_line or "Generate artifact" in chunk
        out.append(
            TestPrompt(
                index=idx,
                title=title_line,
                category=cat_m.group(1).strip() if cat_m else "",
                prompt_type=type_m.group(1).strip() if type_m else "",
                user_message=user,
                is_artifact=is_art or idx in (4, 8),
                geo_relevant=geo_rel,
            )
        )
    out.sort(key=lambda p: p.index)
    return out


# Layer 5 portability prompt indices (per METHODOLOGY.md)
L5_PROMPT_INDICES = (1, 3, 5, 8, 10)


def load_l5_prompts() -> list[TestPrompt]:
    all_p = {p.index: p for p in load_layer4_prompts()}
    return [all_p[i] for i in L5_PROMPT_INDICES if i in all_p]


L1_DIMENSION_KEYS: list[str] = [
    "geo_ai_search",
    "technical_seo",
    "schema",
    "content_eeat",
    "content_pruning",
    "keyword_research",
    "topic_clusters_aeo",
    "competitor_analysis",
    "link_building",
    "analytics_reporting",
    "crawl_indexation",
    "local_seo",
    "image_seo",
    "international_seo",
    "programmatic_seo",
    "strategy_roadmap",
    "site_migration",
    "script_toolbox",
]

L1_DIMENSION_LABELS: dict[str, str] = {
    "geo_ai_search": "GEO / AI search",
    "technical_seo": "Technical SEO",
    "schema": "Schema",
    "content_eeat": "Content / E-E-A-T",
    "content_pruning": "Content pruning",
    "keyword_research": "Keyword research",
    "topic_clusters_aeo": "Topic clusters / AEO",
    "competitor_analysis": "Competitor analysis",
    "link_building": "Link building",
    "analytics_reporting": "Analytics / reporting",
    "crawl_indexation": "Crawl & indexation",
    "local_seo": "Local SEO",
    "image_seo": "Image SEO",
    "international_seo": "International SEO",
    "programmatic_seo": "Programmatic SEO",
    "strategy_roadmap": "Strategy / roadmap",
    "site_migration": "Site migration",
    "script_toolbox": "Script toolbox",
}

L3_DIMENSION_KEYS: list[str] = [
    "instruction_clarity",
    "context_efficiency",
    "trigger_design",
    "modularity",
    "error_handling",
    "maintenance_hygiene",
]
