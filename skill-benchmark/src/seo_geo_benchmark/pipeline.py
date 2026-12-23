from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from dotenv import load_dotenv

from seo_geo_benchmark.config import ModelSpec, RunConfig
from seo_geo_benchmark.fetch import FULL_TEXT_CAP, PluginProfile, load_plugin_safe
from seo_geo_benchmark.paths import project_root
from seo_geo_benchmark.judge import (
    compute_l1_normalized,
    compute_l2_normalized,
    compute_l3_normalized,
    extract_prompt_section_md,
    judge_l4_output,
    judge_static_l123,
    l4_subtotal,
    score_answer,
    pairwise_calibrate,
)
from seo_geo_benchmark.portability import adapt_for_portability, part_c_modifier, static_portability_scan
from seo_geo_benchmark.prompts_parse import load_layer4_prompts, load_l5_prompts
from seo_geo_benchmark.providers.base import complete_message
from seo_geo_benchmark.validators import artifact_adjustment


CompleteFn = Callable[..., str]


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _read_json(path: Path) -> Any | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _l4_total_normalized(per_prompt: list[tuple[int, int]]) -> float:
    """per_prompt holds (points, max points) for each answer."""
    return 100.0 * sum(p for p, _ in per_prompt) / max(1, sum(m for _, m in per_prompt))


def _cell_score(cell: dict[str, Any], geo_relevant: bool) -> tuple[int, int]:
    return score_answer(cell.get("judge") or {}, int(cell.get("artifact_delta") or 0), geo_relevant)


def run_benchmark(
    cfg: RunConfig,
    complete_fn: CompleteFn | None = None,
) -> dict[str, Any]:
    # Load project .env regardless of current working directory
    load_dotenv(project_root() / ".env")
    run_id = cfg.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    root = Path(cfg.output_dir) / run_id
    root.mkdir(parents=True, exist_ok=True)

    def call(provider: str, spec: ModelSpec, system: str, user: str) -> str:
        if complete_fn is not None:
            return complete_fn(provider, spec, system, user)
        kwargs: dict[str, Any] = {}
        if provider == "openai_compatible":
            kwargs["l5_compat"] = (
                cfg.l5.openai_compatible.base_url,
                cfg.l5.openai_compatible.api_key_env,
            )
        return complete_message(provider, spec, system, user, **kwargs)

    plugins: list[PluginProfile] = [load_plugin_safe(e) for e in cfg.plugins]
    _write_json(root / "plugins.json", [asdict(p) for p in plugins])

    layer4_prompts = load_layer4_prompts()
    l5_prompts = load_l5_prompts()
    assert len(layer4_prompts) >= 15, f"expected at least 15 L4 prompts, got {len(layer4_prompts)}"

    results: dict[str, Any] = {
        "run_id": run_id,
        "plugins": [],
        "layer4_highlights": [],
        "pairwise": [],
    }

    judge_spec = cfg.judge
    j_prov = judge_spec.provider

    for pi, prof in enumerate(plugins):
        pid = f"p{pi}"
        pdir = root / pid
        pdir.mkdir(parents=True, exist_ok=True)
        plug_out: dict[str, Any] = {
            "id": pid,
            "name": prof.name,
            "source_url": prof.source_url,
            "fetch_error": prof.fetch_error,
        }

        if prof.fetch_error or not prof.core_instructions.strip():
            plug_out["l1_100"] = 0.0
            plug_out["l2_100"] = 0.0
            plug_out["l3_100"] = 0.0
            plug_out["l4_100"] = 0.0
            plug_out["l5_100"] = 0.0
            plug_out["final_100"] = 0.0
            plug_out["error"] = prof.fetch_error or "empty instructions"
            results["plugins"].append(plug_out)
            continue

        static_path = pdir / "static_l123.json"
        if cfg.resume and static_path.exists():
            static = _read_json(static_path)
        else:
            raw = judge_static_l123(
                prof.name, prof.full_text or prof.core_instructions, j_prov, judge_spec
            )
            _write_json(static_path, raw)
            static = raw

        l1 = static.get("l1_scores") or {}
        l2 = static.get("l2_by_topic") or {}
        l3 = static.get("l3_scores") or {}
        l1_100 = compute_l1_normalized({k: int(v) for k, v in l1.items()})
        l2_100 = compute_l2_normalized(
            {k: {kk: int(vv) for kk, vv in v.items()} for k, v in l2.items()}
        )
        l3_100 = compute_l3_normalized({k: int(v) for k, v in l3.items()})

        plug_out["l1_100"] = round(l1_100, 2)
        plug_out["l2_100"] = round(l2_100, 2)
        plug_out["l3_100"] = round(l3_100, 2)
        plug_out["static_l123"] = static

        # L4
        l4_spec = cfg.l4
        l4_prov = l4_spec.provider
        per_prompt_scores: list[tuple[int, int]] = []
        per_prompt_meta: list[dict[str, Any]] = []

        for tp in layer4_prompts:
            cache = pdir / f"l4_p{tp.index}.json"
            excerpt = extract_prompt_section_md(tp.index)
            if cfg.resume and cache.exists():
                cell = _read_json(cache)
                assert cell is not None
            else:
                ans = call(
                    l4_prov,
                    l4_spec,
                    # No tools here, so a skill given as a folder is sent whole.
                    (prof.full_text or prof.core_instructions)[:FULL_TEXT_CAP],
                    tp.user_message,
                )
                scores = judge_l4_output(
                    plugin_name=prof.name,
                    prompt_index=tp.index,
                    prompt_title=tp.title,
                    user_message=tp.user_message,
                    model_answer=ans,
                    test_prompts_excerpt=excerpt[:20000],
                    judge_provider=j_prov,
                    judge_spec=judge_spec,
                )
                sub = l4_subtotal(scores)
                adj, adj_note = artifact_adjustment(tp.index, ans)
                total = max(0, min(13, sub + adj))
                cell = {
                    "answer": ans,
                    "judge": scores,
                    "subtotal": sub,
                    "artifact_delta": adj,
                    "artifact_note": adj_note,
                    "total": total,
                }
                _write_json(cache, cell)
            pts, cap = _cell_score(cell, tp.geo_relevant)
            per_prompt_scores.append((pts, cap))
            per_prompt_meta.append(
                {
                    "prompt_index": tp.index,
                    "total": pts,
                    "max": cap,
                    "subtotal": cell.get("subtotal"),
                    "artifact_note": cell.get("artifact_note"),
                }
            )

        l4_100 = _l4_total_normalized(per_prompt_scores)
        plug_out["l4_100"] = round(l4_100, 2)
        plug_out["l4_by_prompt"] = per_prompt_meta

        # L5 is skipped when no platforms are configured; its weight is shared
        # out across the other layers.
        if not cfg.l5.platforms:
            w = cfg.weights
            rest = w["l1"] + w["l2"] + w["l3"] + w["l4"]
            final = (
                w["l1"] * l1_100 + w["l2"] * l2_100 + w["l3"] * l3_100 + w["l4"] * l4_100
            ) / rest
            plug_out["l5_100"] = None
            plug_out["final_100"] = round(final, 2)
            results["plugins"].append(plug_out)
            continue

        scan = static_portability_scan(prof.core_instructions)
        part_a_100 = 100.0 * scan.score_0_to_3 / 3.0

        l5_cells: list[dict[str, Any]] = []
        for plat_name, plat_spec in cfg.l5.platforms.items():
            use_raw = plat_name.lower() == "claude"
            system = (
                prof.raw_text[:240000]
                if use_raw
                else adapt_for_portability(prof.core_instructions, prof.raw_text)[:240000]
            )
            for tp in l5_prompts:
                cpath = pdir / f"l5_{plat_name}_prompt{tp.index}.json"
                if cfg.resume and cpath.exists():
                    cell = _read_json(cpath)
                else:
                    ans = call(plat_spec.provider, plat_spec, system, tp.user_message)
                    excerpt = extract_prompt_section_md(tp.index)
                    scores = judge_l4_output(
                        plugin_name=prof.name,
                        prompt_index=tp.index,
                        prompt_title=tp.title,
                        user_message=tp.user_message,
                        model_answer=ans,
                        test_prompts_excerpt=excerpt[:20000],
                        judge_provider=j_prov,
                        judge_spec=judge_spec,
                    )
                    sub = l4_subtotal(scores)
                    adj, adj_note = artifact_adjustment(tp.index, ans)
                    total = max(0, min(13, sub + adj))
                    cell = {
                        "answer": ans,
                        "judge": scores,
                        "subtotal": sub,
                        "artifact_delta": adj,
                        "artifact_note": adj_note,
                        "total": total,
                    }
                    _write_json(cpath, cell)
                assert cell is not None
                pts, cap = _cell_score(cell, tp.geo_relevant)
                l5_cells.append(
                    {
                        "platform": plat_name,
                        "prompt_index": tp.index,
                        "total": pts,
                        "max": cap,
                    }
                )

        # Part B: all platforms × 5 prompts
        part_b_100 = 100.0 * sum(c["total"] for c in l5_cells) / max(
            1, sum(c["max"] for c in l5_cells)
        )

        non_claude = [c for c in l5_cells if c["platform"].lower() != "claude"]
        if non_claude:
            cross_avg_100 = 100.0 * sum(c["total"] for c in non_claude) / sum(
                c["max"] for c in non_claude
            )
        else:
            cross_avg_100 = part_b_100

        delta = l4_100 - cross_avg_100
        pc = part_c_modifier(delta)
        l5_100 = 0.3 * part_a_100 + 0.5 * part_b_100 + 0.2 * pc

        plug_out["l5"] = {
            "static_scan": asdict(scan),
            "part_a_100": round(part_a_100, 2),
            "part_b_100": round(part_b_100, 2),
            "part_c_delta_l4": round(delta, 2),
            "part_c_modifier": round(pc, 2),
            "l5_100": round(l5_100, 2),
            "cells": l5_cells,
        }
        plug_out["l5_100"] = round(l5_100, 2)

        w = cfg.weights
        final = (
            w["l1"] * l1_100
            + w["l2"] * l2_100
            + w["l3"] * l3_100
            + w["l4"] * l4_100
            + w["l5"] * l5_100
        )
        plug_out["final_100"] = round(final, 2)
        results["plugins"].append(plug_out)

    # Optional pairwise calibration
    thr = cfg.pairwise_threshold
    if thr is not None:
        by_prompt: dict[int, list[tuple[str, float, str]]] = {}
        for pl in results["plugins"]:
            if "l4_by_prompt" not in pl:
                continue
            for m in pl["l4_by_prompt"]:
                idx = m["prompt_index"]
                by_prompt.setdefault(idx, []).append(
                    (pl["name"], float(m["total"]), pl["id"])
                )
        for idx, arr in by_prompt.items():
            arr.sort(key=lambda x: -x[1])
            if len(arr) < 2:
                continue
            if arr[0][1] - arr[1][1] < thr:
                continue
            # load answers from disk
            top_ids = [arr[0][2], arr[1][2]]
            answers = []
            for tid in top_ids:
                cpath = root / tid / f"l4_p{idx}.json"
                answers.append(_read_json(cpath) or {})
            a0 = str(answers[0].get("answer", ""))
            a1 = str(answers[1].get("answer", ""))
            user_msg = next(p.user_message for p in layer4_prompts if p.index == idx)
            pw = pairwise_calibrate(
                answer_a=a0,
                answer_b=a1,
                label_a=arr[0][0],
                label_b=arr[1][0],
                user_message=user_msg,
                judge_provider=j_prov,
                judge_spec=judge_spec,
            )
            results["pairwise"].append({"prompt": idx, "result": pw})

    results["plugins"].sort(key=lambda x: -float(x.get("final_100", 0)))
    _write_json(root / "aggregate.json", results)
    return results
