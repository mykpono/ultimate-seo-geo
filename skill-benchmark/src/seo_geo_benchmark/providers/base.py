from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
import os
from typing import Protocol

from seo_geo_benchmark.config import ModelSpec


@dataclass
class Provider(ABC):
    @abstractmethod
    def complete(self, system: str, user: str, spec: ModelSpec) -> str:
        raise NotImplementedError


class SupportsEnv(Protocol):
    def complete(self, system: str, user: str, spec: ModelSpec) -> str: ...


def _temperature(spec: ModelSpec, default: float = 0.2) -> float:
    return spec.temperature if spec.temperature is not None else default


def _max_tokens(spec: ModelSpec, default: int = 4096) -> int:
    return spec.max_tokens if spec.max_tokens is not None else default


class AnthropicProvider(Provider):
    def complete(self, system: str, user: str, spec: ModelSpec) -> str:
        from anthropic import Anthropic

        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. Add it to a .env file in the benchmark "
                "project root (same folder as pyproject.toml) or export it in your shell."
            )
        client = Anthropic(api_key=key)
        msg = client.messages.create(
            model=spec.model,
            max_tokens=_max_tokens(spec, 8192),
            temperature=_temperature(spec, 0.2),
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        parts = []
        for b in msg.content:
            if b.type == "text":
                parts.append(b.text)
        return "".join(parts)


class OpenAIProvider(Provider):
    def complete(self, system: str, user: str, spec: ModelSpec) -> str:
        from openai import OpenAI

        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OPENAI_API_KEY is not set")
        client = OpenAI(api_key=key)
        # Reasoning models reject max_tokens and a custom temperature, so a temperature
        # is only sent when the config sets one.
        sampling = {} if spec.temperature is None else {"temperature": spec.temperature}
        r = client.chat.completions.create(
            model=spec.model,
            max_completion_tokens=_max_tokens(spec, 8192),
            **sampling,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return r.choices[0].message.content or ""


class GeminiProvider(Provider):
    def complete(self, system: str, user: str, spec: ModelSpec) -> str:
        import httpx

        key = os.environ.get("GOOGLE_API_KEY")
        if not key:
            raise RuntimeError("GOOGLE_API_KEY is not set")
        model = spec.model
        if not model.startswith("models/"):
            model_id = model
        else:
            model_id = model.removeprefix("models/")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "temperature": _temperature(spec, 0.2),
                "maxOutputTokens": _max_tokens(spec, 8192),
            },
        }
        with httpx.Client(timeout=120.0) as client:
            r = client.post(url, params={"key": key}, json=body)
            r.raise_for_status()
            data = r.json()
        try:
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as e:
            raise RuntimeError(f"Unexpected Gemini response: {data}") from e


class OpenAICompatibleProvider(Provider):
    def __init__(self, base_url: str, api_key_env: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key_env = api_key_env

    def complete(self, system: str, user: str, spec: ModelSpec) -> str:
        from openai import OpenAI

        key = os.environ.get(self.api_key_env)
        if not key:
            raise RuntimeError(f"{self.api_key_env} is not set")
        client = OpenAI(api_key=key, base_url=self.base_url)
        r = client.chat.completions.create(
            model=spec.model,
            temperature=_temperature(spec, 0.2),
            max_tokens=_max_tokens(spec, 8192),
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return r.choices[0].message.content or ""


class ClaudeCLIProvider(Provider):
    """No API key: answers through the signed-in `claude` command-line tool, no tools."""

    def complete(self, system: str, user: str, spec: ModelSpec) -> str:
        from seo_geo_benchmark.claude_cli import run_claude

        return run_claude(system, user, spec.model).text


def get_provider(name: str, l5_compat: tuple[str, str] | None = None) -> Provider:
    n = name.lower().strip()
    if n == "claude_cli":
        return ClaudeCLIProvider()
    if n == "anthropic":
        return AnthropicProvider()
    if n == "openai":
        return OpenAIProvider()
    if n == "gemini":
        return GeminiProvider()
    if n == "openai_compatible":
        if not l5_compat:
            base = os.environ.get("OPENAI_COMPATIBLE_BASE_URL", "")
            env = "OPENAI_COMPATIBLE_API_KEY"
        else:
            base, env = l5_compat
        if not base:
            raise RuntimeError("openai_compatible requires base_url in config.l5.openai_compatible")
        return OpenAICompatibleProvider(base, env)
    raise ValueError(f"Unknown provider: {name}")


def complete_message(
    provider_name: str,
    spec: ModelSpec,
    system: str,
    user: str,
    *,
    l5_compat: tuple[str, str] | None = None,
) -> str:
    p = get_provider(
        provider_name,
        l5_compat=l5_compat if provider_name == "openai_compatible" else None,
    )
    return p.complete(system, user, spec)
