"""OpenRouter provider implementation - OpenAI-compatible API.

OpenRouter proxies many open-source and commercial LLMs behind an
OpenAI-compatible endpoint. This provider is a thin wrapper around
:class:`OpenAIProvider` that only overrides the API-key environment variable,
the base URL, and the reported provider name; all request/retry/parse logic is
inherited.
"""
from __future__ import annotations

from typing import Any

from .openai_provider import OpenAIProvider


class OpenRouterProvider(OpenAIProvider):
    """OpenRouter API provider implementation (OpenAI-compatible)."""

    def __init__(
        self,
        config: dict[str, Any],
        model_name: str,
        **kwargs,
    ):
        """Initialize OpenRouter provider."""
        or_cfg = config.get("openrouter", {}) if isinstance(config, dict) else {}
        super().__init__(
            config=config,
            model_name=model_name,
            api_key_env=or_cfg.get("api_key_env", "OPENROUTER_API_KEY"),
            base_url=or_cfg.get("base_url", "https://openrouter.ai/api/v1"),
            **kwargs,
        )

    @property
    def provider_name(self) -> str:
        """Return provider name."""
        return "OpenRouter"

    @property
    def supports_thinking(self) -> bool:
        """OpenRouter models support reasoning effort but not explicit thinking mode."""
        return False
