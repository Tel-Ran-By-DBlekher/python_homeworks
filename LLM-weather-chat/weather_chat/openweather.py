"""HTTP client and normalizers for OpenWeather data."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

import requests

from weather_chat.errors import ExternalServiceError, LocationNotFoundError
from weather_chat.models import Location


CURRENT_WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
GEOCODING_URL = "https://api.openweathermap.org/geo/1.0/direct"
REVERSE_GEOCODING_URL = "https://api.openweathermap.org/geo/1.0/reverse"


class OpenWeatherClient:
    """Fetch current conditions, forecasts, and geographic coordinates."""

    def __init__(
        self,
        api_key: str,
        timeout: float,
        language: str = "ru",
        session: requests.Session | None = None,
    ) -> None:
        self._api_key = api_key
        self._timeout = timeout
        self._language = language
        self._session = session or requests.Session()

    def geocode(self, query: str) -> Location:
        """Resolve a place name into one geographic location."""
        data = self._get_json(GEOCODING_URL, {"q": query, "limit": 1})
        if not isinstance(data, list) or not data:
            raise LocationNotFoundError(f"Не удалось найти место: {query}.")
        return self._location_from_mapping(data[0], fallback_name=query)

    def reverse_geocode(self, latitude: float, longitude: float) -> Location:
        """Resolve coordinates into a place name when one is available."""
        data = self._get_json(
            REVERSE_GEOCODING_URL,
            {"lat": latitude, "lon": longitude, "limit": 1},
        )
        if isinstance(data, list) and data:
            resolved = self._location_from_mapping(
                data[0], fallback_name=f"{latitude:.4f}, {longitude:.4f}"
            )
            return Location(
                name=resolved.name,
                country=resolved.country,
                state=resolved.state,
                latitude=latitude,
                longitude=longitude,
            )
        return Location(
            name=f"{latitude:.4f}, {longitude:.4f}",
            country="",
            state=None,
            latitude=latitude,
            longitude=longitude,
        )

    def current(self, location: Location) -> dict[str, Any]:
        """Fetch current conditions for a resolved location."""
        data = self._get_json(
            CURRENT_WEATHER_URL,
            {
                "lat": location.latitude,
                "lon": location.longitude,
                "units": "metric",
                "lang": self._language,
            },
        )
        if not isinstance(data, dict):
            raise ExternalServiceError("OpenWeather вернул некорректные данные.")
        return data

    def forecast(self, location: Location) -> dict[str, Any]:
        """Fetch the free five-day forecast with three-hour steps."""
        data = self._get_json(
            FORECAST_URL,
            {
                "lat": location.latitude,
                "lon": location.longitude,
                "units": "metric",
                "lang": self._language,
            },
        )
        if not isinstance(data, dict):
            raise ExternalServiceError("OpenWeather вернул некорректный прогноз.")
        return data

    def _get_json(self, url: str, params: dict[str, Any]) -> Any:
        request_params = {**params, "appid": self._api_key}
        try:
            response = self._session.get(
                url,
                params=request_params,
                timeout=self._timeout,
            )
        except requests.RequestException as error:
            raise ExternalServiceError(
                "Не удалось подключиться к OpenWeather."
            ) from error

        if response.status_code == 401:
            raise ExternalServiceError("OpenWeather отклонил API-ключ.")
        if response.status_code == 429:
            raise ExternalServiceError("Превышен лимит запросов OpenWeather.")
        if response.status_code >= 400:
            raise ExternalServiceError(
                f"OpenWeather вернул ошибку HTTP {response.status_code}."
            )
        try:
            return response.json()
        except ValueError as error:
            raise ExternalServiceError(
                "OpenWeather вернул ответ не в формате JSON."
            ) from error

    @staticmethod
    def _location_from_mapping(data: Any, fallback_name: str) -> Location:
        if not isinstance(data, dict):
            raise ExternalServiceError("Геокодер вернул некорректные данные.")
        try:
            latitude = float(data["lat"])
            longitude = float(data["lon"])
        except (KeyError, TypeError, ValueError) as error:
            raise ExternalServiceError(
                "В ответе геокодера отсутствуют координаты."
            ) from error

        local_names = data.get("local_names", {})
        localized_name = (
            local_names.get("ru") if isinstance(local_names, dict) else None
        )
        name = localized_name or data.get("name") or fallback_name
        return Location(
            name=str(name),
            country=str(data.get("country", "")),
            state=str(data["state"]) if data.get("state") else None,
            latitude=latitude,
            longitude=longitude,
        )


def normalize_current(
    data: dict[str, Any], location: Location
) -> dict[str, Any]:
    """Keep only useful current-weather fields for the language model."""
    offset = _timezone_offset(data)
    main = _mapping(data.get("main"))
    wind = _mapping(data.get("wind"))
    system = _mapping(data.get("sys"))
    rain = _mapping(data.get("rain"))
    snow = _mapping(data.get("snow"))

    return {
        "source": "OpenWeather Current Weather API",
        "kind": "current_observation",
        "location": location.display_name,
        "coordinates": {
            "latitude": location.latitude,
            "longitude": location.longitude,
        },
        "observed_at_local": _format_timestamp(data.get("dt"), offset),
        "conditions": _weather_descriptions(data.get("weather")),
        "temperature_c": main.get("temp"),
        "feels_like_c": main.get("feels_like"),
        "temperature_min_c": main.get("temp_min"),
        "temperature_max_c": main.get("temp_max"),
        "humidity_percent": main.get("humidity"),
        "pressure_hpa": main.get("pressure"),
        "wind_speed_m_s": wind.get("speed"),
        "wind_gust_m_s": wind.get("gust"),
        "wind_direction_degrees": wind.get("deg"),
        "cloudiness_percent": _mapping(data.get("clouds")).get("all"),
        "visibility_m": data.get("visibility"),
        "rain_last_1h_mm": rain.get("1h"),
        "rain_last_3h_mm": rain.get("3h"),
        "snow_last_1h_mm": snow.get("1h"),
        "snow_last_3h_mm": snow.get("3h"),
        "sunrise_local": _format_timestamp(system.get("sunrise"), offset),
        "sunset_local": _format_timestamp(system.get("sunset"), offset),
    }


def normalize_forecast_day(
    data: dict[str, Any], location: Location, target_date: date
) -> dict[str, Any] | None:
    """Select and aggregate three-hour forecast entries for one local date."""
    city = _mapping(data.get("city"))
    offset = _integer(city.get("timezone"), default=0)
    raw_entries = data.get("list")
    if not isinstance(raw_entries, list):
        raise ExternalServiceError("В прогнозе OpenWeather отсутствует список данных.")

    selected: list[dict[str, Any]] = []
    for raw_entry in raw_entries:
        if not isinstance(raw_entry, dict):
            continue
        local_time = _local_datetime(raw_entry.get("dt"), offset)
        if local_time is None or local_time.date() != target_date:
            continue

        main = _mapping(raw_entry.get("main"))
        wind = _mapping(raw_entry.get("wind"))
        selected.append(
            {
                "local_time": local_time.isoformat(timespec="minutes"),
                "conditions": _weather_descriptions(raw_entry.get("weather")),
                "temperature_c": main.get("temp"),
                "feels_like_c": main.get("feels_like"),
                "humidity_percent": main.get("humidity"),
                "precipitation_probability_percent": _percentage(
                    raw_entry.get("pop")
                ),
                "rain_3h_mm": _mapping(raw_entry.get("rain")).get("3h"),
                "snow_3h_mm": _mapping(raw_entry.get("snow")).get("3h"),
                "wind_speed_m_s": wind.get("speed"),
                "wind_gust_m_s": wind.get("gust"),
            }
        )

    if not selected:
        return None

    temperatures = [
        float(item["temperature_c"])
        for item in selected
        if isinstance(item.get("temperature_c"), (int, float))
    ]
    probabilities = [
        int(item["precipitation_probability_percent"])
        for item in selected
        if isinstance(item.get("precipitation_probability_percent"), int)
    ]

    return {
        "source": "OpenWeather 5 Day / 3 Hour Forecast API",
        "kind": "forecast",
        "location": location.display_name,
        "coordinates": {
            "latitude": location.latitude,
            "longitude": location.longitude,
        },
        "local_date": target_date.isoformat(),
        "summary": {
            "temperature_min_c": min(temperatures) if temperatures else None,
            "temperature_max_c": max(temperatures) if temperatures else None,
            "max_precipitation_probability_percent": (
                max(probabilities) if probabilities else None
            ),
            "total_rain_mm": _sum_measurements(selected, "rain_3h_mm"),
            "total_snow_mm": _sum_measurements(selected, "snow_3h_mm"),
        },
        "three_hour_intervals": selected,
    }


def local_date_for_weather(data: dict[str, Any]) -> date:
    """Return today's date at the queried location."""
    offset = _timezone_offset(data)
    local_now = datetime.now(timezone.utc).astimezone(
        timezone(timedelta(seconds=offset))
    )
    return local_now.date()


def _timezone_offset(data: dict[str, Any]) -> int:
    return _integer(data.get("timezone"), default=0)


def _mapping(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _integer(value: Any, default: int) -> int:
    if isinstance(value, bool):
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _local_datetime(value: Any, offset_seconds: int) -> datetime | None:
    if isinstance(value, bool):
        return None
    try:
        timestamp = float(value)
    except (TypeError, ValueError):
        return None
    target_timezone = timezone(timedelta(seconds=offset_seconds))
    return datetime.fromtimestamp(timestamp, timezone.utc).astimezone(target_timezone)


def _format_timestamp(value: Any, offset_seconds: int) -> str | None:
    local_time = _local_datetime(value, offset_seconds)
    return local_time.isoformat(timespec="minutes") if local_time else None


def _weather_descriptions(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [
        str(item["description"])
        for item in value
        if isinstance(item, dict) and item.get("description")
    ]


def _percentage(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        return round(float(value) * 100)
    except (TypeError, ValueError):
        return None


def _sum_measurements(items: list[dict[str, Any]], field: str) -> float:
    values = [
        float(item[field])
        for item in items
        if isinstance(item.get(field), (int, float))
    ]
    return round(sum(values), 2)
