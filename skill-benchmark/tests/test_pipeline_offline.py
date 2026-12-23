import json
from pathlib import Path

import pytest
import yaml

from seo_geo_benchmark.config import load_config
from seo_geo_benchmark.pipeline import run_benchmark
from seo_geo_benchmark.prompts_parse import L1_DIMENSION_KEYS, L3_DIMENSION_KEYS
from seo_geo_benchmark.report import render_markdown

_RECIPE_JSON = """
```json
{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Recipe",
      "name": "Classic Tiramisu",
      "recipeYield": "8",
      "prepTime": "PT30M",
      "totalTime": "PT4H30M",
      "aggregateRating": {
        "@type": "AggregateRating",
        "ratingValue": "5",
        "reviewCount": "124"
      }
    },
    {
      "@type": "FAQPage",
      "mainEntity": [
        {
          "@type": "Question",
          "name": "Q1",
          "acceptedAnswer": {"@type": "Answer", "text": "A1"}
        }
      ]
    }
  ]
}
```
"""


def _fake_complete(provider, spec, system, user, **kwargs):
    if "l1_scores" in user and "l3_scores" in user:
        l1 = {k: 1 for k in L1_DIMENSION_KEYS}
        l3 = {k: 2 for k in L3_DIMENSION_KEYS}
        l2 = {
            "geo_ai_search": {"coverage": 2, "depth": 2, "output_quality": 2},
            "technical_seo": {"coverage": 2, "depth": 2, "output_quality": 2},
        }
        return json.dumps(
            {"l1_scores": l1, "l2_by_topic": l2, "l3_scores": l3, "notes": ["offline_fixture"]}
        )
    if "accuracy" in user and "geo_awareness" in user:
        return json.dumps(
            {
                "accuracy": 2,
                "completeness": 2,
                "actionability": 2,
                "format_fit": 1,
                "geo_awareness": 1,
                "one_line_reason": "fixture",
            }
        )
    if "json-ld" in user.lower() or "JSON-LD" in user:
        return _RECIPE_JSON
    return (
        "Offline fixture answer.\nUser-Agent: *\nDisallow: /members/\n"
        "Disallow: /checkout/\nUser-agent: Googlebot-News\nAllow: /news/\n"
        "Sitemap: https://example.com/sitemap.xml\n"
    )


@pytest.fixture
def offline_cfg_path(tmp_path):
    root = Path(__file__).resolve().parents[1]
    cfg = load_config(str(root / "config.offline.example.yaml"))
    cfg.output_dir = str(tmp_path / "runs")
    cfg.resume = False
    cfg.l5.platforms = {"claude": cfg.l5.platforms["claude"]}
    out = tmp_path / "run.yaml"
    out.write_text(yaml.safe_dump(cfg.model_dump(mode="json")), encoding="utf-8")
    return out


def test_pipeline_offline_end_to_end(offline_cfg_path, monkeypatch):
    monkeypatch.setattr("seo_geo_benchmark.judge.complete_message", _fake_complete)
    monkeypatch.setattr("seo_geo_benchmark.pipeline.complete_message", _fake_complete)

    cfg = load_config(str(offline_cfg_path))
    results = run_benchmark(cfg)
    root = Path(cfg.output_dir) / results["run_id"]
    render_markdown(results, root / "report.md")
    assert (root / "aggregate.json").exists()
    assert (root / "report.md").exists()
    assert len(results["plugins"]) == 3
    for pl in results["plugins"]:
        assert pl["final_100"] > 0


def test_pipeline_without_l5_shares_its_weight(offline_cfg_path, monkeypatch):
    monkeypatch.setattr("seo_geo_benchmark.judge.complete_message", _fake_complete)
    monkeypatch.setattr("seo_geo_benchmark.pipeline.complete_message", _fake_complete)

    cfg = load_config(str(offline_cfg_path))
    cfg.l5.platforms = {}
    results = run_benchmark(cfg)
    root = Path(cfg.output_dir) / results["run_id"]
    render_markdown(results, root / "report.md")
    for pl in results["plugins"]:
        assert pl["l5_100"] is None
        layers = [pl["l1_100"], pl["l2_100"], pl["l3_100"], pl["l4_100"]]
        assert min(layers) <= pl["final_100"] <= max(layers)
    assert "not run" in (root / "report.md").read_text()
