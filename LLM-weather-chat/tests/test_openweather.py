from __future__ import annotations

import unittest
from datetime import date, datetime, timezone
from typing import Any

from weather_chat.models import Location
from weather_chat.openweather import (
    CURRENT_WEATHER_URL,
    OpenWeatherClient,
    normalize_forecast_day,
)


class FakeResponse:
    def __init__(self, data: Any, status_code: int = 200) -> None:
        self._data = data
        self.status_code = status_code

    def json(self) -> Any:
        return self._data


class FakeSession:
    def __init__(self, response: FakeResponse) -> None:
        self.response = response
        self.last_url: str | None = None
        self.last_params: dict[str, Any] | None = None

    def get(
        self, url: str, *, params: dict[str, Any], timeout: float
    ) -> FakeResponse:
        self.last_url = url
        self.last_params = params
        return self.response


class OpenWeatherTests(unittest.TestCase):
    def test_current_request_passes_key_and_metric_units(self) -> None:
        session = FakeSession(FakeResponse({"main": {"temp": 20}}))
        client = OpenWeatherClient(
            api_key="temporary-key",
            timeout=10,
            session=session,  # type: ignore[arg-type]
        )
        location = Location("Tel Aviv", "IL", None, 32.08, 34.78)

        result = client.current(location)

        self.assertEqual(result["main"]["temp"], 20)
        self.assertEqual(session.last_url, CURRENT_WEATHER_URL)
        self.assertEqual(
            session.last_params["appid"], "temporary-key"  # type: ignore[index]
        )
        self.assertEqual(session.last_params["units"], "metric")  # type: ignore[index]

    def test_normalizes_only_requested_local_forecast_day(self) -> None:
        location = Location("Seattle", "US", "Washington", 47.6, -122.3)
        first_timestamp = int(
            datetime(2026, 8, 8, 6, tzinfo=timezone.utc).timestamp()
        )
        next_day_timestamp = int(
            datetime(2026, 8, 9, 6, tzinfo=timezone.utc).timestamp()
        )
        forecast = {
            "city": {"timezone": 0},
            "list": [
                {
                    "dt": first_timestamp,
                    "main": {"temp": 15, "feels_like": 14, "humidity": 80},
                    "weather": [{"description": "rain"}],
                    "wind": {"speed": 4},
                    "pop": 0.75,
                    "rain": {"3h": 1.2},
                },
                {
                    "dt": next_day_timestamp,
                    "main": {"temp": 18},
                    "weather": [{"description": "clear"}],
                    "pop": 0,
                },
            ],
        }

        normalized = normalize_forecast_day(
            forecast, location, date(2026, 8, 8)
        )

        self.assertIsNotNone(normalized)
        assert normalized is not None
        self.assertEqual(len(normalized["three_hour_intervals"]), 1)
        self.assertEqual(
            normalized["summary"]["max_precipitation_probability_percent"], 75
        )
        self.assertEqual(normalized["summary"]["total_rain_mm"], 1.2)

    def test_reverse_geocoding_preserves_requested_coordinates(self) -> None:
        session = FakeSession(
            FakeResponse(
                [
                    {
                        "name": "Nearby place",
                        "lat": 47.61,
                        "lon": -122.33,
                        "country": "US",
                    }
                ]
            )
        )
        client = OpenWeatherClient(
            api_key="temporary-key",
            timeout=10,
            session=session,  # type: ignore[arg-type]
        )

        location = client.reverse_geocode(47.6001, -122.3001)

        self.assertEqual(location.latitude, 47.6001)
        self.assertEqual(location.longitude, -122.3001)


if __name__ == "__main__":
    unittest.main()
