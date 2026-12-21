"""Server-only model configuration. Never switch providers on failure."""

import os
from dataclasses import dataclass, field

from dotenv import dotenv_values

from .storage import ROOT


@dataclass(frozen=True)
class Provider:
    name: str
    model: str
    key: str = field(repr=False)

    @classmethod
    def from_settings(cls, settings):
        name = settings.get("LLM_PROVIDER", "openai").strip().lower()
        if name == "openrouter":
            return cls(
                "OpenRouter",
                settings.get("OPENROUTER_MODEL") or "openrouter/free",
                settings.get("OPENROUTER_API_KEY", ""),
            )
        if name == "openai":
            return cls("OpenAI", "gpt-4.1-mini", settings.get("OPENAI_API_KEY", ""))
        raise ValueError("LLM_PROVIDER must be openai or openrouter")

    def chat(self):
        if not self.key:
            raise ValueError(f"Missing {self.name} key")
        options = {
            "api_key": self.key,
            "model": self.model,
            "temperature": 0,
            "max_retries": 0,
        }
        if self.name == "OpenRouter":
            from langchain_openrouter import ChatOpenRouter

            # This integration expects milliseconds, unlike ChatOpenAI.
            return ChatOpenRouter(
                **options,
                timeout=25000,
                max_tokens=2048,
                openrouter_provider={"require_parameters": True},
            )
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(**options, timeout=20, max_tokens=800)


def server_settings():
    # Do not mutate os.environ or expand references inside credentials.
    local = dotenv_values(ROOT / ".env", interpolate=False)
    return {**{k: v for k, v in local.items() if v is not None}, **os.environ}
