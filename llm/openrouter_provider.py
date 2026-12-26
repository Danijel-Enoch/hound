"""OpenRouter provider implementation - OpenAI-compatible API."""
from __future__ import annotations

from .openai_provider import OpenAIProvider


class OpenRouterProvider(OpenAIProvider):
    """OpenRouter API provider implementation (OpenAI-compatible)."""
    
    def __init__(
        self, 
        config: dict[str, Any], 
        model_name: str,
        timeout: int = 120,
        retries: int = 3,
        backoff_min: float = 2.0,
        backoff_max: float = 8.0,
        reasoning_effort: str | None = None,
        text_verbosity: str | None = None,
        **kwargs
    ):
        """Initialize OpenRouter provider."""
        super().__init__(
            config=config,
            model_name=model_name,
            timeout=timeout,
            retries=retries,
            backoff_min=backoff_min,
            backoff_max=backoff_max,
            reasoning_effort=reasoning_effort,
            text_verbosity=text_verbosity,
            api_key_env=config.get("openrouter", {}).get("api_key_env", "OPENROUTER_API_KEY"),
            base_url="https://openrouter.ai/api/v1",
        )
    
    @property
    def provider_name(self) -> str:
        """Return provider name."""
        return "OpenRouter"
    
    @property
    def supports_thinking(self) -> bool:
        """OpenRouter models may support reasoning effort but not explicit thinking mode."""
        return False