import os
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from alex import config, grok_client


class GroqClientTests(unittest.TestCase):
    def setUp(self):
        self.assistant = grok_client.GroqAssistant()

    def tearDown(self):
        self.assistant.close()

    def test_missing_key_has_safe_actionable_error(self):
        with patch.object(config, "get_api_key", return_value=""):
            with self.assertRaises(grok_client.AIClientError) as raised:
                self.assistant.ask("hello")
            self.assertEqual(raised.exception.code, "missing_key")

    def test_success_and_history_limit(self):
        fake = MagicMock()
        fake.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="  Theek hai!  "))]
        )
        with patch.object(config, "get_api_key", return_value="gsk_test123456789012345678"), \
             patch.object(grok_client, "_new_client", return_value=fake):
            self.assertEqual(self.assistant.ask("hello"), "Theek hai!")
            for index in range(30):
                self.assistant.ask(f"message {index}")
        self.assertLessEqual(len(self.assistant._history), 25)
        self.assertEqual(self.assistant._history[0]["role"], "system")
        self.assistant.reset()
        self.assertEqual(len(self.assistant._history), 1)

    def test_failed_turn_is_not_duplicated_in_history(self):
        fake = MagicMock()
        fake.chat.completions.create.side_effect = RuntimeError("private test detail")
        with patch.object(config, "get_api_key", return_value="gsk_test123456789012345678"), \
             patch.object(grok_client, "_new_client", return_value=fake):
            with self.assertRaises(grok_client.AIClientError) as raised:
                self.assistant.ask("hello")
        self.assertEqual(len(self.assistant._history), 1)
        self.assertNotIn("private test detail", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
