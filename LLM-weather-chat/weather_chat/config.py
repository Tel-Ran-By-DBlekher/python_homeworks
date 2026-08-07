"""Environment-based application configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass

from weather_chat.errors import ConfigurationError


DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
DEFAULT_MODEL_NAME = "phi3.5:3.8b"


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime settings loaded from environment variables."""

    openweather_api_key: str
    ollama_url: str = DEFAULT_OLLAMA_URL
    model_name: str = DEFAULT_MODEL_NAME
    openweather_lang: str = "ru"
    request_timeout: float = 120.0

    @classmethod
    def from_environment(cls) -> "Settings":
        """Create settings without persisting secrets to disk."""
        api_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
        if not api_key:
            raise ConfigurationError(
                "Не задана переменная окружения OPENWEATHER_API_KEY."
            )

        timeout_text = os.getenv("REQUEST_TIMEOUT", "120").strip()
        try:
            timeout = float(timeout_text)
        except ValueError as error:
            raise ConfigurationError(
                "REQUEST_TIMEOUT должен быть положительным числом."
            ) from error

        if timeout <= 0:
            raise ConfigurationError(
                "REQUEST_TIMEOUT должен быть положительным числом."
            )

        return cls(
            openweather_api_key=api_key,
            ollama_url=os.getenv("OLLAMA_URL", DEFAULT_OLLAMA_URL).strip()
            or DEFAULT_OLLAMA_URL,
            model_name=os.getenv("OLLAMA_MODEL", DEFAULT_MODEL_NAME).strip()
            or DEFAULT_MODEL_NAME,
            openweather_lang=os.getenv("OPENWEATHER_LANG", "ru").strip() or "ru",
            request_timeout=timeout,
        )
