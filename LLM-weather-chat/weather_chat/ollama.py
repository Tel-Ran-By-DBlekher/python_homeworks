"""HTTP client for the local Ollama chat API."""

from __future__ import annotations

import json
from typing import Any

import requests

from weather_chat.errors import ExternalServiceError


class OllamaClient:
    """Small synchronous client for Ollama's chat endpoint."""

    def __init__(
        self,
        url: str,
        model_name: str,
        timeout: float,
        session: requests.Session | None = None,
    ) -> None:
        self._url = url
        self._model_name = model_name
        self._timeout = timeout
        self._session = session or requests.Session()

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        json_mode: bool = False,
        temperature: float = 0.2,
    ) -> str:
        """Send a non-streaming chat request and return assistant text."""
        payload: dict[str, Any] = {
            "model": self._model_name,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if json_mode:
            payload["format"] = "json"

        try:
            response = self._session.post(
                self._url,
                json=payload,
                timeout=self._timeout,
            )
        except requests.RequestException as error:
            raise ExternalServiceError(
                "Не удалось подключиться к Ollama. Проверьте, что сервис запущен."
            ) from error

        if response.status_code >= 400:
            raise ExternalServiceError(
                f"Ollama вернула ошибку HTTP {response.status_code}. "
                f"Проверьте наличие модели {self._model_name}."
            )

        try:
            data = response.json()
            content = data["message"]["content"]
        except (ValueError, KeyError, TypeError) as error:
            raise ExternalServiceError("Ollama вернула некорректный ответ.") from error

        if not isinstance(content, str) or not content.strip():
            raise ExternalServiceError("Ollama вернула пустой ответ.")
        return content.strip()

    def extract_json(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        """Request and parse a JSON object from the model."""
        content = self.chat(messages, json_mode=True, temperature=0.0)
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            start = content.find("{")
            end = content.rfind("}")
            if start < 0 or end <= start:
                raise ExternalServiceError(
                    "Модель не вернула ожидаемый JSON-объект."
                )
            try:
                parsed = json.loads(content[start : end + 1])
            except json.JSONDecodeError as error:
                raise ExternalServiceError(
                    "Модель вернула некорректный JSON-объект."
                ) from error

        if not isinstance(parsed, dict):
            raise ExternalServiceError("Модель должна вернуть JSON-объект.")
        return parsed

