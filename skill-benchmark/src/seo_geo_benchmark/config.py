from __future__ import annotations

from typing import Any

import yaml
from pydantic import BaseModel, Field, field_validator


class ModelSpec(BaseModel):
    provider: str
    model: str
    temperature: float | None = None
    max_tokens: int | None = None


class OpenAICompatibleConfig(BaseModel):
    base_url: str = ""
    api_key_env: str = "OPENAI_COMPATIBLE_API_KEY"


class L5Config(BaseModel):
    platforms: dict[str, ModelSpec] = Field(default_factory=dict)
    openai_compatible: OpenAICompatibleConfig = Field(default_factory=OpenAICompatibleConfig)


class RunConfig(BaseModel):
    run_id: str | None = None
    plugins: list[dict[str, Any]] = Field(default_factory=list)
    weights: dict[str, float] = Field(
        default_factory=lambda: {
            "l1": 0.20,
            "l2": 0.25,
            "l3": 0.15,
            "l4": 0.25,
            "l5": 0.15,
        }
    )
    judge: ModelSpec = Field(
        default_factory=lambda: ModelSpec(provider="anthropic", model="claude-sonnet-5-5")
    )
    l4: ModelSpec = Field(
        default_factory=lambda: ModelSpec(provider="anthropic", model="claude-sonnet-5-5")
    )
    l5: L5Config = Field(default_factory=L5Config)
    pairwise_threshold: float | None = None
    resume: bool = True
    output_dir: str = "runs"
    use_case: str | None = None

    @field_validator("plugins")
    @classmethod
    def at_least_one_plugin(cls, v: list) -> list:
        if not v:
            raise ValueError("config must include at least one plugin entry")
        return v

    @field_validator("weights")
    @classmethod
    def weights_sum(cls, w: dict[str, float]) -> dict[str, float]:
        s = sum(w.values())
        if abs(s - 1.0) > 0.001:
            raise ValueError(f"weights must sum to 1.0, got {s}")
        return w


def load_config(path: str) -> RunConfig:
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    return RunConfig.model_validate(raw)
