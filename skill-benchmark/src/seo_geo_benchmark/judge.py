from __future__ import annotations

import json
import re
from typing import Any

from seo_geo_benchmark.config import ModelSpec
from seo_geo_benchmark.paths import references_dir
from seo_geo_benchmark.prompts_parse import L1_DIMENSION_KEYS, L3_DIMENSION_KEYS
from seo_geo_benchmark.providers.base import complete_message


def load_reference(name: str) -> str:
    return (references_dir() / name).read_text(encoding="utf-8")


def extract_json_object(text: str) -> dict[str, Any]:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", text)
    if m:
        return json.loads(m.group(1))
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("No JSON object found in model output")
    return json.loads(text[start : end + 1])


def judge_static_l123(
    plugin_name: str,
    core_instructions: str,
    judge_provider: str,
    judge_spec: ModelSpec,
) -> dict[str, Any]:
    rubric = load_reference("scoring-rubric.md")
    dims = ", ".join(L1_DIMENSION_KEYS)
    l3_dims = ", ".join(L3_DIMENSION_KEYS)
    system = (
        "You are an expert evaluator for SEO/GEO agent skills. "
        "Reply with a single JSON object only, no markdown fences."
    )
    user = f"""Rubric (full):\n{rubric}\n\n---
Plugin name: {plugin_name}

Skill instructions to evaluate (may be long):\n
<<<INSTRUCTIONS>>>
{core_instructions[:440000]}
<<<END>>>

Return JSON with this exact shape:
{{
  "l1_scores": {{ "{L1_DIMENSION_KEYS[0]}": 0, ... one 0-2 int per L1 key ... }},
  "l2_by_topic": {{
     "<topic_key>": {{"coverage": 0-3, "depth": 0-3, "output_quality": 0-3}}
     ... include only topics where l1_scores[topic] > 0
  }},
  "l3_scores": {{ "{L3_DIMENSION_KEYS[0]}": 0, ... one 0-3 int per L3 key ... }},
  "notes": ["short evidence strings"]
}}

L1 keys must be exactly: {dims}
L3 keys must be exactly: {l3_dims}
"""
    raw = complete_message(judge_provider, judge_spec, system, user)
    return extract_json_object(raw)


def compute_l1_normalized(l1: dict[str, int]) -> float:
    s = sum(max(0, min(2, int(l1.get(k, 0)))) for k in L1_DIMENSION_KEYS)
    return 100.0 * s / (18 * 2)


def compute_l2_normalized(l2: dict[str, dict[str, int]]) -> float:
    if not l2:
        return 0.0
    totals: list[float] = []
    for _topic, axes in l2.items():
        c = max(0, min(3, int(axes.get("coverage", 0))))
        d = max(0, min(3, int(axes.get("depth", 0))))
        o = max(0, min(3, int(axes.get("output_quality", 0))))
        totals.append(100.0 * (c + d + o) / 9.0)
    return sum(totals) / len(totals)


def compute_l3_normalized(l3: dict[str, int]) -> float:
    s = sum(max(0, min(3, int(l3.get(k, 0)))) for k in L3_DIMENSION_KEYS)
    return 100.0 * s / 18.0


def judge_l4_output(
    *,
    plugin_name: str,
    prompt_index: int,
    prompt_title: str,
    user_message: str,
    model_answer: str,
    test_prompts_excerpt: str,
    judge_provider: str,
    judge_spec: ModelSpec,
) -> dict[str, Any]:
    system = (
        "You grade benchmark answers for SEO/GEO assistant quality. "
        "Output a single JSON object only."
    )
    user = f"""Reference excerpt from test-prompts.md for this prompt:\n{test_prompts_excerpt}\n\n
Plugin simulated: {plugin_name}
Prompt #{prompt_index} — {prompt_title}

User message (verbatim):
{user_message}

Model answer to grade:
<<<ANSWER>>>
{model_answer[:80000]}
<<<END>>>

Score strictly:
- accuracy: 0-3
- completeness: 0-3
- actionability: 0-3
- format_fit: 0-2
- geo_awareness: 0-2

Return JSON: {{"accuracy": int, "completeness": int, "actionability": int, "format_fit": int, "geo_awareness": int, "one_line_reason": "..."}}
"""
    raw = complete_message(judge_provider, judge_spec, system, user)
    return extract_json_object(raw)


def l4_subtotal(scores: dict[str, Any]) -> int:
    return (
        max(0, min(3, int(scores.get("accuracy", 0))))
        + max(0, min(3, int(scores.get("completeness", 0))))
        + max(0, min(3, int(scores.get("actionability", 0))))
        + max(0, min(2, int(scores.get("format_fit", 0))))
        + max(0, min(2, int(scores.get("geo_awareness", 0))))
    )


def score_answer(scores: dict[str, Any], artifact_delta: int, geo_relevant: bool) -> tuple[int, int]:
    """Return (points, max points) for one answer.

    GEO awareness (0-2) counts only on prompts where AI search is relevant, so an
    answer is not rewarded for mentioning it where it does not belong. The maximum
    is 13 on those prompts and 11 on the rest. The artifact check adds or removes
    one point, kept within 0..max.
    """
    base = l4_subtotal(scores)
    geo = max(0, min(2, int(scores.get("geo_awareness", 0))))
    cap = 13 if geo_relevant else 11
    pts = base if geo_relevant else base - geo
    return max(0, min(cap, pts + artifact_delta)), cap


def extract_prompt_section_md(prompt_index: int) -> str:
    text = load_reference("test-prompts.md")
    pattern = rf"(## Prompt {prompt_index} —[\s\S]*?)(?=^## Prompt \d+ —|\Z)"
    m = re.search(pattern, text, re.MULTILINE)
    return m.group(1).strip() if m else ""


def pairwise_calibrate(
    *,
    answer_a: str,
    answer_b: str,
    label_a: str,
    label_b: str,
    user_message: str,
    judge_provider: str,
    judge_spec: ModelSpec,
) -> dict[str, Any]:
    system = "You compare two blind answers. Output JSON only."
    user = f"""Which answer is better for the user message (SEO/GEO quality)?

User message:
{user_message}

Answer A:
{answer_a[:40000]}

Answer B:
{answer_b[:40000]}

Return JSON: {{"winner": "A" or "B" or "tie", "reason": "..."}}"""
    raw = complete_message(judge_provider, judge_spec, system, user)
    return extract_json_object(raw)
