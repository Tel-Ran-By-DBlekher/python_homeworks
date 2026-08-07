from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from weather_chat.config import DEFAULT_MODEL_NAME, DEFAULT_OLLAMA_URL, Settings
from weather_chat.errors import ConfigurationError


class SettingsTests(unittest.TestCase):
    def test_requires_openweather_api_key(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ConfigurationError):
                Settings.from_environment()

    def test_uses_documented_defaults(self) -> None:
        with patch.dict(
            os.environ, {"OPENWEATHER_API_KEY": "test-key"}, clear=True
        ):
            settings = Settings.from_environment()

        self.assertEqual(settings.ollama_url, DEFAULT_OLLAMA_URL)
        self.assertEqual(settings.model_name, DEFAULT_MODEL_NAME)
        self.assertEqual(settings.request_timeout, 120.0)


if __name__ == "__main__":
    unittest.main()
