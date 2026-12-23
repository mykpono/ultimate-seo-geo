from __future__ import annotations

import re
from dataclasses import dataclass

_XML = re.compile(r"<(ant|thinking|result)\b[^>]*>", re.IGNORECASE)
_ANT = re.compile(r"<ant", re.IGNORECASE)
_REF = re.compile(r"\b(references|scripts|assets)/", re.IGNORECASE)
_TOOLS = re.compile(
    r"\b(web_search|memory|computer_use|bash_tool)\b", re.IGNORECASE
)
_FALLBACK = re.compile(
    r"unavailable|not available|if you (do not|don't) have|without web search|no web search",
    re.IGNORECASE,
)


@dataclass
class PortabilityScanResult:
    score_0_to_3: int
    proprietary_xml_count: int
    ref_path_hits: int
    tool_mentions_without_fallback: int
    estimated_tokens: int
    notes: list[str]


def estimate_tokens(text: str) -> int:
    return max(1, len(text.split()) * 4 // 3)


def adapt_for_portability(instructions: str, raw_full: str | None = None) -> str:
    """Apply portability-guide.md adaptation steps (best-effort)."""
    text = raw_full or instructions
    # Strip YAML frontmatter
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            text = parts[2].lstrip("\n")
    # Replace common proprietary tags with plain text hints
    text = re.sub(r"<antArtifact[^>]*>", "```\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</antArtifact>", "\n```", text, flags=re.IGNORECASE)
    text = re.sub(r"<antThinking[^>]*>", "\nConsider:\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</antThinking>", "\n", text, flags=re.IGNORECASE)
    text = _ANT.sub("", text)
    # Tool call softening (line-based heuristic)
    lines = []
    for line in text.splitlines():
        if _TOOLS.search(line) and not _FALLBACK.search(line):
            line = (
                line
                + " If you do not have that tool, state that live data was not verified "
                "and proceed using your training knowledge."
            )
        lines.append(line)
    text = "\n".join(lines)
    header = (
        "[Portability test — adapted system prompt]\n"
        "Follow numbered steps where possible. Ignore any file paths you cannot read; "
        "use general SEO/GEO best practices when a referenced file is unavailable.\n\n"
    )
    return header + text


def static_portability_scan(instructions: str) -> PortabilityScanResult:
    notes: list[str] = []
    xml_count = len(_XML.findall(instructions)) + len(_ANT.findall(instructions))
    ref_hits = len(_REF.findall(instructions))

    tool_lines = 0
    no_fb = 0
    for line in instructions.splitlines():
        if _TOOLS.search(line):
            tool_lines += 1
            if not _FALLBACK.search(line) and not _FALLBACK.search(instructions):
                # file-level fallback phrase avoids penalizing every line
                pass
    # Penalize if tool mentioned anywhere without any fallback language in doc
    if _TOOLS.search(instructions) and not _FALLBACK.search(instructions):
        no_fb = 1
        notes.append("Tool mentions without explicit fallback language detected.")

    score = 3
    if xml_count >= 3:
        score -= 2
        notes.append("Heavy proprietary XML-style tags.")
    elif xml_count >= 1:
        score -= 1
        notes.append("Some proprietary XML-style tags.")
    if ref_hits >= 2:
        score -= 1
        notes.append("Multiple references/ or scripts/ path dependencies.")
    elif ref_hits == 1:
        score -= 0
    if no_fb:
        score -= 1
    est = estimate_tokens(instructions)
    if est > 32000 // 4 * 3:  # rough
        pass
    if est > 24000:
        score -= 1
        notes.append("Very long instructions — may exceed smaller context windows.")

    score = max(0, min(3, score))
    return PortabilityScanResult(
        score_0_to_3=score,
        proprietary_xml_count=xml_count,
        ref_path_hits=ref_hits,
        tool_mentions_without_fallback=no_fb,
        estimated_tokens=est,
        notes=notes,
    )


def part_c_modifier(delta_l4_points: float) -> float:
    """Delta = Claude L4 (0-100) minus average cross-platform L4 (0-100). Returns 0-100."""
    d = max(0.0, float(delta_l4_points))
    if d <= 5:
        return 100.0
    if d <= 12:
        return 85.0
    if d <= 20:
        return 70.0
    if d <= 35:
        return 50.0
    return 30.0
