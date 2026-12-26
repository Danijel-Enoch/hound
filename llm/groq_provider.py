"""Groq provider implementation - OpenAI-compatible API.

Groq serves open-source LLMs (Llama, Mixtral, etc.) behind an OpenAI-compatible
endpoint. This provider is a thin wrapper around :class:`OpenAIProvider` that
only overrides the API-key environment variable, the base URL, and the reported
provider name; all request/retry/parse logic is inherited.
"""
from __future__ import annotations

from typing import Any

from .openai_provider import OpenAIProvider


class GroqProvider(OpenAIProvider):
    """Groq API provider implementation (OpenAI-compatible)."""

    def __init__(
        self,
        config: dict[str, Any],
        model_name: str,
        **kwargs,
    ):
        """Initialize Groq provider."""
        groq_cfg = config.get("groq", {}) if isinstance(config, dict) else {}
        super().__init__(
            config=config,
            model_name=model_name,
            api_key_env=groq_cfg.get("api_key_env", "GROQ_API_KEY"),
            base_url=groq_cfg.get("base_url", "https://api.groq.com/openai/v1"),
            **kwargs,
        )

    @property
    def provider_name(self) -> str:
        """Return provider name."""
        return "Groq"

    @property
    def supports_thinking(self) -> bool:
        """Groq models support reasoning effort but not explicit thinking mode."""
        return False
