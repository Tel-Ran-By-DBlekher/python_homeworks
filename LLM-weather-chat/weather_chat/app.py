"""Console entry point and dependency wiring."""

from __future__ import annotations

import sys

from weather_chat.chat import WeatherChatSession
from weather_chat.config import Settings
from weather_chat.errors import ConfigurationError, WeatherChatError
from weather_chat.ollama import OllamaClient
from weather_chat.openweather import OpenWeatherClient
from weather_chat.service import WeatherService


EXIT_COMMANDS = {"/exit", "exit", "quit", "выход"}


def build_chat(settings: Settings) -> WeatherChatSession:
    """Build application services from validated settings."""
    ollama = OllamaClient(
        url=settings.ollama_url,
        model_name=settings.model_name,
        timeout=settings.request_timeout,
    )
    openweather = OpenWeatherClient(
        api_key=settings.openweather_api_key,
        timeout=settings.request_timeout,
        language=settings.openweather_lang,
    )
    return WeatherChatSession(ollama, WeatherService(openweather))


def run_console(chat: WeatherChatSession) -> None:
    """Run a labeled console conversation until the user exits."""
    print("Погодный чат. Для выхода введите: выход")
    while True:
        try:
            user_text = input("\nПользователь: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nЗавершение работы.")
            return

        if not user_text:
            continue
        if user_text.casefold() in EXIT_COMMANDS:
            print("Завершение работы. Контекст диалога удален.")
            return

        try:
            answer = chat.answer(user_text)
        except WeatherChatError as error:
            print(f"Система: {error}")
            continue
        print(f"Модель: {answer}")


def main() -> None:
    """Load configuration and start the console application."""
    _configure_output_encoding()
    try:
        settings = Settings.from_environment()
    except ConfigurationError as error:
        print(f"Ошибка конфигурации: {error}")
        return
    run_console(build_chat(settings))


def _configure_output_encoding() -> None:
    """Prevent model text from crashing legacy Windows console encodings."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")
