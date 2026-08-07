"""Application-specific exceptions."""


class WeatherChatError(Exception):
    """Base exception for errors that can be shown to the user."""


class ConfigurationError(WeatherChatError):
    """Raised when required application configuration is missing or invalid."""


class ExternalServiceError(WeatherChatError):
    """Raised when Ollama or OpenWeather cannot complete a request."""


class LocationNotFoundError(WeatherChatError):
    """Raised when OpenWeather cannot resolve a location."""


class ForecastUnavailableError(WeatherChatError):
    """Raised when the requested date is outside the available forecast."""

