import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from alex import config


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"ALEX_DATA_DIR": self.temp.name}, clear=False)
        self.env.start()
        os.environ.pop("GROQ_API_KEY", None)
        os.environ.pop("GROK_API_KEY", None)

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def test_no_key_is_shipped_or_required(self):
        self.assertFalse(config.has_api_key())
        self.assertIsNone(config.credential_source())

    def test_credential_roundtrip_and_removal(self):
        key = "gsk_" + "aB345678901234567890"
        config.save_api_key(key)
        self.assertEqual(config.get_api_key(), key)
        self.assertNotIn(key, config.settings_path().read_text() if config.settings_path().exists() else "")
        config.clear_api_key()
        self.assertFalse(config.has_api_key())

    def test_environment_key_takes_priority(self):
        config.save_api_key("gsk_" + "stored123456789012345")
        with patch.dict(os.environ, {"GROQ_API_KEY": "gsk_env123456789012345678"}):
            self.assertEqual(config.get_api_key(), "gsk_env123456789012345678")
            self.assertEqual(config.credential_source(), "environment")

    def test_invalid_keys_are_rejected(self):
        for bad in ("", "sk-test", "gsk_short", "gsk_has spaces1234567890"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                config.validate_api_key(bad)

    def test_settings_validation_and_corrupt_file_fallback(self):
        settings = config.AppSettings(model="custom/model", voice_replies=False, voice_language="en-PK", speech_rate=999)
        config.save_settings(settings)
        loaded = config.load_settings()
        self.assertEqual(loaded.model, "custom/model")
        self.assertFalse(loaded.voice_replies)
        self.assertEqual(loaded.speech_rate, 260)
        config.settings_path().write_text("{broken", encoding="utf-8")
        self.assertEqual(config.load_settings(), config.AppSettings())


if __name__ == "__main__":
    unittest.main()
