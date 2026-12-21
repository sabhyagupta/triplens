from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from trip import providers
from trip.agent import Models
from trip.api import create_app
from trip.engine import Hosted
from trip.providers import Provider


def test_environment_precedence(tmp_path, monkeypatch):
    monkeypatch.setattr(providers, "ROOT", tmp_path)
    (tmp_path / ".env").write_text(
        "LLM_PROVIDER=openai\nOPENROUTER_API_KEY=private-test-key\nTRIPLENS_AI=1\n"
    )
    monkeypatch.setenv("LLM_PROVIDER", "openrouter")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    monkeypatch.delenv("TRIPLENS_AI", raising=False)
    settings = providers.server_settings()
    provider = Provider.from_settings(settings)
    assert settings["TRIPLENS_AI"] == "1"
    assert provider.name == "OpenRouter" and provider.model == "openrouter/free"
    assert provider.key == "private-test-key" and provider.key not in repr(provider)
    with TestClient(
        create_app(tmp_path / "health.db", ai=True, provider=provider)
    ) as c:
        health = c.get("/health")
        assert health.json()["provider"] == "OpenRouter" and health.json()["configured"]
        assert provider.key not in health.text


def test_missing_router_key_does_not_switch(tmp_path):
    provider = Provider.from_settings(
        {"LLM_PROVIDER": "openrouter", "OPENAI_API_KEY": "other"}
    )
    with pytest.raises(ValueError, match="Missing OpenRouter"):
        provider.chat()
    with TestClient(create_app(tmp_path / "db", ai=True, provider=provider)) as c:
        answer = c.post(
            "/ask", json={"ai": True, "question": "Trip Jan26-Jan31 $4000"}
        ).json()
        assert "missing" in answer["fallback"] and answer["budget"]["amount"] == 4000
        assert not c.get("/health").json()["configured"]
    with pytest.raises(ValueError, match="LLM_PROVIDER"):
        Provider.from_settings({"LLM_PROVIDER": "bad"})


def test_provider_switch():
    selected = Provider.from_settings({"OPENAI_API_KEY": "test"})
    assert selected.name == "OpenAI"
    assert selected.chat().model_name == "gpt-4.1-mini"
    router = Provider.from_settings(
        {
            "LLM_PROVIDER": "OpenRouter",
            "OPENROUTER_MODEL": "custom/model:free",
            "OPENROUTER_API_KEY": "dummy",
        }
    )
    chat = router.chat()
    assert chat.model_name == "custom/model:free" and chat.max_retries == 0
    assert (
        chat.request_timeout == 25000 and chat.openrouter_provider["require_parameters"]
    )
    models = Models(router)
    assert models.label == "OpenRouter"
    for chain, schema in [(models.parse, "Intent"), (models.generate, "Draft")]:
        fmt = chain.steps[1].kwargs["response_format"]
        assert fmt["type"] == "json_schema" and fmt["json_schema"]["name"] == schema


def test_hosted_selection_uses_router():
    provider = Provider.from_settings(
        {"LLM_PROVIDER": "openrouter", "OPENROUTER_API_KEY": "dummy"}
    )
    with (
        patch("langchain_pinecone.PineconeEmbeddings"),
        patch("pinecone.Pinecone") as pc,
        patch("langchain_pinecone.PineconeVectorStore"),
        patch(
            "trip.providers.server_settings", return_value={"PINECONE_API_KEY": "test"}
        ),
    ):
        info = pc.return_value.describe_index.return_value
        info.dimension, info.metric, info.status = 1024, "cosine", {"ready": True}
        index = pc.return_value.Index.return_value
        index.describe_index_stats.return_value = {
            "namespaces": {
                "hawaii-whole-multilingual-e5-large-e3b0c44298fc": {"vector_count": 0}
            }
        }
        hosted = Hosted({}, provider)
        assert hosted.chain.steps[1].bound.model_name == "openrouter/free"
        assert (
            hosted.chain.steps[1].kwargs["response_format"]["json_schema"]["name"]
            == "Selection"
        )
