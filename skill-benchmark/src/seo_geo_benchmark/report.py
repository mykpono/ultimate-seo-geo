from __future__ import annotations

from pathlib import Path
from typing import Any


def portability_verdict(l5_block: dict[str, Any]) -> str:
    scan = (l5_block.get("static_scan") or {}).get("score_0_to_3", 0)
    delta = float(l5_block.get("part_c_delta_l4", 0))
    if scan >= 3 and delta <= 8:
        return "Fully portable"
    if scan >= 2 and delta <= 15:
        return "Mostly portable"
    if scan >= 1:
        return "Claude-optimized"
    return "Claude-only"


def _show(v: Any) -> str:
    return "not run" if v is None else str(v)


def render_markdown(results: dict[str, Any], out_path: Path) -> None:
    plugs: list[dict[str, Any]] = results.get("plugins") or []
    winner = plugs[0]["name"] if plugs else "n/a"

    lines: list[str] = []
    lines.append("# SEO-GEO benchmark report\n")
    lines.append("## 1. Executive summary\n")
    lines.append(
        f"This run compared **{len(plugs)}** plugin(s). Highest composite score: **{winner}**. "
        "Scores use weights from config (L1–L5). Review per-plugin cards for trade-offs between "
        "static capability depth (L1–L3), live answers (L4), and portability (L5).\n"
    )

    lines.append("## 2. Master scorecard\n")
    header = "| Plugin | L1 | L2 | L3 | L4 | L5 | Final | Flags |"
    sep = "|---|---:|---:|---:|---:|---:|---:|---|"
    lines.extend([header, sep])
    for pl in plugs:
        flags = ""
        for layer in ("l1_100", "l2_100", "l3_100", "l4_100", "l5_100"):
            v = pl.get(layer)
            if v is not None and float(v) < 40:
                flags += "⚠ "
                break
        lines.append(
            f"| {pl.get('name','')} | {pl.get('l1_100','')} | {pl.get('l2_100','')} | "
            f"{pl.get('l3_100','')} | {pl.get('l4_100','')} | {_show(pl.get('l5_100'))} | "
            f"{pl.get('final_100','')} | {flags or '—'} |"
        )
    lines.append("")

    lines.append("## 3. GEO / AI Search deep-dive\n")
    lines.append(
        "Derived from static L1 mapping (`geo_ai_search` topic) and live prompts 1–2 scores. "
        "Inspect `aggregate.json` → `static_l123` for evidence strings per plugin.\n"
    )
    for pl in plugs:
        st = pl.get("static_l123") or {}
        l1 = st.get("l1_scores") or {}
        geo = l1.get("geo_ai_search", "—")
        lines.append(f"- **{pl.get('name')}** — L1 GEO/AI topic score: `{geo}`")
    lines.append("")

    lines.append("## 4. Live test highlights (L4)\n")
    lines.append("| Prompt | Best plugin | Score | Note |")
    lines.append("|---|:---:|---:|---|")
    by_idx: dict[int, list[tuple[str, float]]] = {}
    for pl in plugs:
        for m in pl.get("l4_by_prompt") or []:
            idx = int(m["prompt_index"])
            by_idx.setdefault(idx, []).append(
                (pl["name"], float(m["total"]), int(m.get("max", 13)))
            )
    for idx in sorted(by_idx.keys()):
        arr = sorted(by_idx[idx], key=lambda x: -x[1])
        best, sc, cap = arr[0]
        low = all(x[1] < 7 for x in arr)
        flag = " (all < 7)" if low else ""
        lines.append(f"| {idx} | {best} | {sc:g}/{cap} | top of run{flag} |")
    lines.append("")

    lines.append("## 5. Cross-platform portability summary\n")
    lines.append("| Plugin | L5 | Part A | Part B | Δ L4 | Part C mod | Verdict |")
    lines.append("|---|---:|---:|---:|---:|---:|---|")
    for pl in plugs:
        lb = pl.get("l5") or {}
        if pl.get("l5_100") is None:
            lines.append(f"| {pl.get('name')} | not run | — | — | — | — | — |")
            continue
        lines.append(
            f"| {pl.get('name')} | {pl.get('l5_100')} | {lb.get('part_a_100')} | "
            f"{lb.get('part_b_100')} | {lb.get('part_c_delta_l4')} | {lb.get('part_c_modifier')} | "
            f"{portability_verdict(lb)} |"
        )
    lines.append("")

    lines.append("## 6. Per-plugin cards\n")
    for pl in plugs:
        lines.append(f"### {pl.get('name')}\n")
        lines.append(
            f"- **Final:** {pl.get('final_100')} — L1 {pl.get('l1_100')}, L2 {pl.get('l2_100')}, "
            f"L3 {pl.get('l3_100')}, L4 {pl.get('l4_100')}, L5 {_show(pl.get('l5_100'))}\n"
        )
        notes = (pl.get("static_l123") or {}).get("notes") or []
        lines.append("- **Evidence notes (from static judge):**")
        for n in notes[:5]:
            lines.append(f"  - {n}")
        verdict = portability_verdict(pl["l5"]) if pl.get("l5") else "not run"
        lines.append(f"- **Portability:** {verdict}\n")

    lines.append("## 7. Recommendation\n")
    for i, pl in enumerate(plugs, start=1):
        lines.append(f"{i}. **{pl.get('name')}** — composite {pl.get('final_100')}")
    lines.append("")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
