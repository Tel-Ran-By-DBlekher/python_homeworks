from __future__ import annotations

import unittest
from typing import Any

from weather_chat.chat import WeatherChatSession


class StubOllama:
    def __init__(self, intent: dict[str, Any], answer: str) -> None:
        self.intent = intent
        self.answer_text = answer
        self.chat_calls = 0

    def extract_json(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        return self.intent

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        json_mode: bool = False,
        temperature: float = 0.2,
    ) -> str:
        self.chat_calls += 1
        return self.answer_text


class StubWeatherService:
    def __init__(self) -> None:
        self.calls = 0

    def get_data(self, intent: Any) -> Any:
        self.calls += 1
        raise AssertionError("Weather API must not be called")


class WeatherChatSessionTests(unittest.TestCase):
    def test_off_topic_question_is_answered_without_weather_api(self) -> None:
        ollama = StubOllama(
            {
                "is_weather": False,
                "location": None,
                "latitude": None,
                "longitude": None,
                "date_kind": "current",
                "days_from_today": None,
                "weekday": None,
                "target_date": None,
                "time_scope": "current",
                "clarification": None,
            },
            "Я отвечаю только на вопросы о погоде.",
        )
        weather = StubWeatherService()
        chat = WeatherChatSession(ollama, weather)  # type: ignore[arg-type]

        answer = chat.answer("Кто написал Войну и мир?")

        self.assertEqual(answer, "Я отвечаю только на вопросы о погоде.")
        self.assertEqual(weather.calls, 0)
        self.assertEqual(ollama.chat_calls, 1)
        self.assertEqual(len(chat.history), 2)

    def test_missing_location_uses_clarification_without_weather_api(self) -> None:
        ollama = StubOllama(
            {
                "is_weather": True,
                "location": None,
                "latitude": None,
                "longitude": None,
                "date_kind": "relative_days",
                "days_from_today": 1,
                "weekday": None,
                "target_date": "2026-08-08",
                "time_scope": "day",
                "clarification": "Для какого города нужен прогноз?",
            },
            "unused",
        )
        weather = StubWeatherService()
        chat = WeatherChatSession(ollama, weather)  # type: ignore[arg-type]

        answer = chat.answer("Будет ли завтра дождь?")

        self.assertEqual(answer, "Для какого города нужен прогноз?")
        self.assertEqual(weather.calls, 0)
        self.assertEqual(ollama.chat_calls, 0)


if __name__ == "__main__":
    unittest.main()
