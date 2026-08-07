"""Domain models and validation helpers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Literal

from weather_chat.errors import ExternalServiceError


TimeScope = Literal["current", "day"]
DateKind = Literal["current", "relative_days", "weekday", "absolute"]

WEEKDAY_NUMBERS = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}


@dataclass(frozen=True, slots=True)
class WeatherIntent:
    """Structured weather intent extracted from a natural-language question."""

    is_weather: bool
    location: str | None
    latitude: float | None
    longitude: float | None
    date_kind: DateKind
    days_from_today: int | None
    weekday: str | None
    target_date: date | None
    time_scope: TimeScope
    clarification: str | None = None
    coordinates_explicit: bool = False

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> "WeatherIntent":
        """Validate an intent mapping returned by the language model."""
        if not isinstance(data.get("is_weather"), bool):
            raise ExternalServiceError(
                "Модель вернула некорректное описание запроса."
            )

        location_value = data.get("location")
        location = (
            location_value.strip() if isinstance(location_value, str) else None
        )
        location = location or None

        latitude = _optional_float(data.get("latitude"), "latitude")
        longitude = _optional_float(data.get("longitude"), "longitude")
        if (latitude is None) != (longitude is None):
            if location:
                latitude = longitude = None
            else:
                raise ExternalServiceError(
                    "Модель должна указать обе координаты либо название места."
                )
        if latitude is not None and not -90 <= latitude <= 90:
            if location:
                latitude = longitude = None
            else:
                raise ExternalServiceError(
                    "Широта должна быть в диапазоне от -90 до 90."
                )
        if longitude is not None and not -180 <= longitude <= 180:
            if location:
                latitude = longitude = None
            else:
                raise ExternalServiceError(
                    "Долгота должна быть в диапазоне от -180 до 180."
                )

        date_kind_value = data.get("date_kind")
        if date_kind_value is None:
            date_kind_value = "absolute" if data.get("target_date") else "current"
        if date_kind_value not in {
            "current",
            "relative_days",
            "weekday",
            "absolute",
        }:
            raise ExternalServiceError("Модель вернула неизвестный тип даты.")

        days_from_today = _optional_integer(
            data.get("days_from_today"), "days_from_today"
        )
        if days_from_today is not None and days_from_today < 0:
            raise ExternalServiceError("Смещение даты не может быть отрицательным.")

        weekday_value = data.get("weekday")
        weekday = (
            weekday_value.casefold().strip()
            if isinstance(weekday_value, str)
            else None
        )
        weekday = weekday or None
        if weekday is not None and weekday not in WEEKDAY_NUMBERS:
            raise ExternalServiceError("Модель вернула неизвестный день недели.")

        date_value = data.get("target_date")
        target_date: date | None = None
        if isinstance(date_value, str) and date_value.strip():
            try:
                target_date = date.fromisoformat(date_value.strip())
            except ValueError as error:
                raise ExternalServiceError(
                    "Модель вернула дату не в формате YYYY-MM-DD."
                ) from error

        # Prefer the more specific populated field when a small model returns
        # a contradictory date_kind value.
        if weekday is not None:
            date_kind_value = "weekday"

        if date_kind_value == "relative_days" and days_from_today is None:
            raise ExternalServiceError(
                "Модель не указала смещение относительной даты."
            )
        if date_kind_value == "weekday" and weekday is None:
            raise ExternalServiceError("Модель не указала день недели.")
        if date_kind_value == "absolute" and target_date is None:
            raise ExternalServiceError("Модель не указала абсолютную дату.")

        time_scope_value = data.get("time_scope", "current")
        if time_scope_value not in {"current", "day"}:
            raise ExternalServiceError(
                "Модель вернула неизвестный временной интервал."
            )
        if date_kind_value != "current":
            time_scope_value = "day"

        clarification_value = data.get("clarification")
        clarification = (
            clarification_value.strip()
            if isinstance(clarification_value, str)
            else None
        )

        return cls(
            is_weather=data["is_weather"],
            location=location,
            latitude=latitude,
            longitude=longitude,
            date_kind=date_kind_value,
            days_from_today=days_from_today,
            weekday=weekday,
            target_date=target_date,
            time_scope=time_scope_value,
            clarification=clarification or None,
        )

    def resolve_target_date(self, local_today: date) -> date | None:
        """Resolve a model-classified date without relying on LLM arithmetic."""
        if self.date_kind == "current":
            return None
        if self.date_kind == "relative_days":
            assert self.days_from_today is not None
            return local_today + timedelta(days=self.days_from_today)
        if self.date_kind == "weekday":
            assert self.weekday is not None
            days_ahead = (WEEKDAY_NUMBERS[self.weekday] - local_today.weekday()) % 7
            return local_today + timedelta(days=days_ahead or 7)
        return self.target_date


@dataclass(frozen=True, slots=True)
class Location:
    """A geographic location resolved by OpenWeather."""

    name: str
    country: str
    state: str | None
    latitude: float
    longitude: float

    @property
    def display_name(self) -> str:
        """Return a concise human-readable location name."""
        parts = [self.name]
        if self.state and self.state.casefold() != self.name.casefold():
            parts.append(self.state)
        if self.country:
            parts.append(self.country)
        return ", ".join(parts)


def _optional_float(value: Any, field_name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ExternalServiceError(f"Поле {field_name} должно быть числом.")
    try:
        return float(value)
    except (TypeError, ValueError) as error:
        raise ExternalServiceError(f"Поле {field_name} должно быть числом.") from error


def _optional_integer(value: Any, field_name: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ExternalServiceError(f"Поле {field_name} должно быть целым числом.")
    try:
        parsed = int(value)
    except (TypeError, ValueError) as error:
        raise ExternalServiceError(
            f"Поле {field_name} должно быть целым числом."
        ) from error
    if isinstance(value, float) and not value.is_integer():
        raise ExternalServiceError(f"Поле {field_name} должно быть целым числом.")
    return parsed
