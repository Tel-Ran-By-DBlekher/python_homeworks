from __future__ import annotations

import unittest
from dataclasses import replace
from typing import Any

from weather_chat.models import Location, WeatherIntent
from weather_chat.service import WeatherService


class StubOpenWeatherClient:
    def __init__(self) -> None:
        self.geocode_calls = 0
        self.reverse_calls = 0

    def geocode(self, query: str) -> Location:
        self.geocode_calls += 1
        return Location(query, "US", None, 47.61, -122.33)

    def reverse_geocode(self, latitude: float, longitude: float) -> Location:
        self.reverse_calls += 1
        return Location("Point", "", None, latitude, longitude)

    def current(self, location: Location) -> dict[str, Any]:
        return {"timezone": 0, "main": {"temp": 20}}


class WeatherServiceTests(unittest.TestCase):
    def test_prefers_geocoder_for_coordinates_guessed_from_place_name(self) -> None:
        client = StubOpenWeatherClient()
        service = WeatherService(client)  # type: ignore[arg-type]
        intent = WeatherIntent.from_mapping(
            {
                "is_weather": True,
                "location": "Seattle",
                "latitude": 47.6097,
                "longitude": -122.3331,
                "date_kind": "current",
                "time_scope": "current",
            }
        )

        _, location = service.get_data(intent)

        self.assertEqual(location.name, "Seattle")
        self.assertEqual(client.geocode_calls, 1)
        self.assertEqual(client.reverse_calls, 0)

    def test_uses_coordinates_when_user_entered_them_explicitly(self) -> None:
        client = StubOpenWeatherClient()
        service = WeatherService(client)  # type: ignore[arg-type]
        intent = WeatherIntent.from_mapping(
            {
                "is_weather": True,
                "location": None,
                "latitude": 47.6001,
                "longitude": -122.3001,
                "date_kind": "current",
                "time_scope": "current",
            }
        )
        intent = replace(intent, coordinates_explicit=True)

        _, location = service.get_data(intent)

        self.assertEqual(location.latitude, 47.6001)
        self.assertEqual(client.geocode_calls, 0)
        self.assertEqual(client.reverse_calls, 1)


if __name__ == "__main__":
    unittest.main()
