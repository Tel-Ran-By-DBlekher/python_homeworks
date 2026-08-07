from __future__ import annotations

import unittest
from datetime import date

from weather_chat.errors import ExternalServiceError
from weather_chat.models import WeatherIntent


class WeatherIntentTests(unittest.TestCase):
    def test_parses_valid_model_output(self) -> None:
        intent = WeatherIntent.from_mapping(
            {
                "is_weather": True,
                "location": "Seattle, US",
                "latitude": None,
                "longitude": None,
                "date_kind": "relative_days",
                "days_from_today": 1,
                "weekday": None,
                "target_date": "2026-08-08",
                "time_scope": "day",
                "clarification": None,
            }
        )

        self.assertEqual(intent.location, "Seattle, US")
        self.assertEqual(intent.target_date, date(2026, 8, 8))
        self.assertEqual(intent.time_scope, "day")
        self.assertEqual(
            intent.resolve_target_date(date(2026, 8, 7)), date(2026, 8, 8)
        )

    def test_rejects_partial_coordinates(self) -> None:
        with self.assertRaises(ExternalServiceError):
            WeatherIntent.from_mapping(
                {
                    "is_weather": True,
                    "latitude": 47.6,
                    "longitude": None,
                    "date_kind": "current",
                    "time_scope": "current",
                }
            )

    def test_ignores_guessed_partial_coordinates_when_location_exists(self) -> None:
        intent = WeatherIntent.from_mapping(
            {
                "is_weather": True,
                "location": "Seattle",
                "latitude": 47.6,
                "longitude": None,
                "date_kind": "current",
                "time_scope": "current",
            }
        )

        self.assertIsNone(intent.latitude)
        self.assertIsNone(intent.longitude)

    def test_resolves_next_weekday_strictly_after_today(self) -> None:
        intent = WeatherIntent.from_mapping(
            {
                "is_weather": True,
                "location": "Stockholm",
                "latitude": None,
                "longitude": None,
                "date_kind": "weekday",
                "days_from_today": None,
                "weekday": "monday",
                "target_date": None,
                "time_scope": "day",
                "clarification": None,
            }
        )

        self.assertEqual(
            intent.resolve_target_date(date(2026, 8, 7)), date(2026, 8, 10)
        )
        self.assertEqual(
            intent.resolve_target_date(date(2026, 8, 10)), date(2026, 8, 17)
        )

    def test_normalizes_contradictory_small_model_date_fields(self) -> None:
        intent = WeatherIntent.from_mapping(
            {
                "is_weather": True,
                "location": "Stockholm",
                "date_kind": "relative_days",
                "days_from_today": 1,
                "weekday": "monday",
                "target_date": None,
                "time_scope": "current",
            }
        )

        self.assertEqual(intent.date_kind, "weekday")
        self.assertEqual(intent.time_scope, "day")
        self.assertEqual(
            intent.resolve_target_date(date(2026, 8, 7)), date(2026, 8, 10)
        )


if __name__ == "__main__":
    unittest.main()
