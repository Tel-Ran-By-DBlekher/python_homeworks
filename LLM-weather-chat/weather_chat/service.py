"""Application service combining location and weather API calls."""

from __future__ import annotations

from typing import Any

from weather_chat.errors import ForecastUnavailableError, LocationNotFoundError
from weather_chat.models import Location, WeatherIntent
from weather_chat.openweather import (
    OpenWeatherClient,
    local_date_for_weather,
    normalize_current,
    normalize_forecast_day,
)


class WeatherService:
    """Resolve an intent into verified data suitable for the language model."""

    def __init__(self, client: OpenWeatherClient) -> None:
        self._client = client

    def get_data(self, intent: WeatherIntent) -> tuple[dict[str, Any], Location]:
        """Return normalized current or forecast data and its location."""
        location = self._resolve_location(intent)
        current_data = self._client.current(location)

        if intent.date_kind == "current":
            return normalize_current(current_data, location), location

        local_today = local_date_for_weather(current_data)
        target_date = intent.resolve_target_date(local_today)
        if target_date is None:
            return normalize_current(current_data, location), location
        if target_date < local_today:
            raise ForecastUnavailableError(
                "Исторические данные не поддерживаются этим приложением."
            )

        forecast_data = self._client.forecast(location)
        normalized = normalize_forecast_day(
            forecast_data, location, target_date
        )
        if normalized is None:
            raise ForecastUnavailableError(
                "Запрошенная дата отсутствует в доступном 5-дневном прогнозе "
                "OpenWeather."
            )
        return normalized, location

    def _resolve_location(self, intent: WeatherIntent) -> Location:
        if (
            intent.coordinates_explicit or not intent.location
        ) and intent.latitude is not None and intent.longitude is not None:
            return self._client.reverse_geocode(intent.latitude, intent.longitude)
        if intent.location:
            return self._client.geocode(intent.location)
        raise LocationNotFoundError("В вопросе не указано место.")
