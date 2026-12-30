"""What the OpenAI provider sends. No network: the client is a stand-in."""

from types import SimpleNamespace

import openai
import pytest

from seo_geo_benchmark.config import ModelSpec
from seo_geo_benchmark.providers.base import OpenAIProvider


@pytest.fixture
def sent(monkeypatch):
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        message = SimpleNamespace(content="answer")
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    monkeypatch.setattr(openai, "OpenAI", lambda **_: client)
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    return calls


def test_openai_request_fits_reasoning_models(sent):
    spec = ModelSpec(provider="openai", model="gpt-6-luna", max_tokens=1024)
    assert OpenAIProvider().complete("system", "user", spec) == "answer"
    assert sent[0]["max_completion_tokens"] == 1024
    assert "max_tokens" not in sent[0]
    assert "temperature" not in sent[0]


def test_openai_temperature_is_sent_when_the_config_sets_it(sent):
    spec = ModelSpec(provider="openai", model="gpt-6-luna", temperature=0.0)
    OpenAIProvider().complete("system", "user", spec)
    assert sent[0]["temperature"] == 0.0
