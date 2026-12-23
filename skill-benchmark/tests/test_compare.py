import json

import seo_geo_benchmark.cases as K
import seo_geo_benchmark.compare as C
from seo_geo_benchmark.claude_cli import CliResult
from seo_geo_benchmark.fetch import load_plugin


def _skill(tmp_path):
    d = tmp_path / "skill"
    (d / "references").mkdir(parents=True)
    (d / "SKILL.md").write_text("---\nname: demo\n---\nRoute to references/a.md")
    (d / "references" / "a.md").write_text("Deep knowledge")
    return d


def test_compare_runs_both_arms_and_summarizes(tmp_path, monkeypatch):
    calls = []

    def fake(system, user, model, *, cwd=None, tools="", **kw):
        calls.append({"system": system, "tools": tools, "cwd": cwd})
        if "Model answer to grade" in user:
            return CliResult(json.dumps({"accuracy": 3, "completeness": 2, "actionability": 2,
                                         "format_fit": 2, "geo_awareness": 1}), 0.01, 1)
        return CliResult("An answer.", 0.02, 2)

    monkeypatch.setattr(C, "run_claude", fake)
    out = tmp_path / "out"
    cost = C.run_compare(skill=_skill(tmp_path), out=out, reps=1, jobs=1, only=[1, 4],
                         log=lambda *_: None)
    assert cost > 0
    assert len(list(out.glob("[AB]/*.json"))) == 4

    skill_calls = [c for c in calls if c["system"].startswith("---\nname: demo")]
    assert skill_calls and all(c["tools"] == C.READ_ONLY_TOOLS for c in skill_calls)
    assert (skill_calls[0]["cwd"] / "references" / "a.md").exists()
    plain = [c for c in calls if c["system"] == C.PLAIN_SYSTEM]
    assert plain and all(c["tools"] == "" for c in plain)

    text = C.summarize(out)
    assert "| 1 |" in text and "artifact checks passed | 0/1 | 0/1 |" in text
    assert "95% interval" in text and "Headline" in text
    assert (out / "results.md").exists()


def test_no_files_mode_gives_skill_md_only(tmp_path, monkeypatch):
    seen = []

    def fake(system, user, model, *, cwd=None, tools="", **kw):
        seen.append(tools)
        return CliResult(json.dumps({"accuracy": 1}), 0, 1)

    monkeypatch.setattr(C, "run_claude", fake)
    C.run_compare(skill=_skill(tmp_path), out=tmp_path / "o", reps=1, jobs=1, only=[1],
                  files=False, log=lambda *_: None)
    assert set(seen) == {""}


def test_folder_plugin_bundles_references(tmp_path):
    prof = load_plugin({"path": str(_skill(tmp_path))})
    assert prof.name == "demo"
    assert "Route to references/a.md" in prof.full_text
    assert "# FILE: references/a.md" in prof.full_text and "Deep knowledge" in prof.full_text


def test_geo_awareness_counts_only_where_relevant():
    from seo_geo_benchmark.judge import score_answer
    from seo_geo_benchmark.prompts_parse import load_layer4_prompts

    marks = {"accuracy": 3, "completeness": 3, "actionability": 3, "format_fit": 2, "geo_awareness": 2}
    assert score_answer(marks, 0, True) == (13, 13)
    assert score_answer(marks, 0, False) == (11, 11)
    assert score_answer(marks, 1, False) == (11, 11)
    assert score_answer({**marks, "accuracy": 1}, -1, False) == (8, 11)

    rel = {p.index: p.geo_relevant for p in load_layer4_prompts()}
    assert rel[1] and rel[16] and rel[10]
    assert not rel[3] and not rel[4] and not rel[8] and not rel[19]


def test_rescoring_removes_irrelevant_geo_credit(tmp_path):
    # Prompt 19 (hreflang) is not a GEO prompt: an extra GEO mention must not win it.
    base = {"accuracy": 3, "completeness": 3, "actionability": 3, "format_fit": 2}
    for arm, geo in (("A", 0), ("B", 2)):
        d = tmp_path / arm
        d.mkdir()
        (d / "p19_r1.json").write_text(json.dumps({
            "arm": arm, "prompt": 19, "title": "Prompt 19 — International: hreflang set", "rep": 1,
            "answer": "x", "judge": {**base, "geo_awareness": geo}, "artifact_delta": 0,
            "artifact_note": "n/a", "total": 11 + geo,
        }))
    text = C.summarize(tmp_path)
    assert "| 19 | International: hreflang set | 11 | 100 | 100 | +0 |" in text


def test_bootstrap_ci_brackets_the_mean():
    lo, hi = C.bootstrap_ci([1.0, 2.0, 3.0, 4.0, 5.0])
    assert lo < 3.0 < hi
    lo, hi = C.bootstrap_ci([2.0, 2.0, 2.0])
    assert lo == hi == 2.0


def test_cases_suite_runs_without_a_judge(tmp_path, monkeypatch):
    from tests.test_cases import FIXED

    def fake(system, user, model, *, cwd=None, tools="", **kw):
        assert "Model answer to grade" not in user  # no judge call for cases
        good = system != C.PLAIN_SYSTEM
        for cid, broken in K.BROKEN_FILES.items():
            if broken.strip() in user:
                return CliResult(f"```\n{FIXED[cid] if good else broken}\n```", 0.01, 1)
        raise AssertionError("unexpected prompt")

    monkeypatch.setattr(C, "run_claude", fake)
    out = tmp_path / "out"
    C.run_compare(skill=_skill(tmp_path), out=out, reps=1, jobs=1, suite="cases",
                  log=lambda *_: None)
    assert len(list(out.glob("cases/[AB]/*.json"))) == 10
    assert not list(out.glob("[AB]/p*.json"))
    text = C.summarize(out)
    assert "Fix-the-file cases" in text and "Judged questions" not in text
    assert "| c2 Product JSON-LD: fix rejected markup | 9 | 0 | 100 | +100 |" in text
