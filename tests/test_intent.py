import unittest
from unittest.mock import patch

from alex import intent, pc_control


class IntentTests(unittest.TestCase):
    def test_normal_chat_is_not_captured(self):
        self.assertFalse(intent.detect_command("Kal weather kaisa hoga?").handled)

    def test_known_apps_take_priority_over_single_label_domains(self):
        command = intent.detect_command("open notepad")
        self.assertEqual(command.kind, "app")
        with patch.object(pc_control, "open_app", return_value="ok") as mocked:
            self.assertEqual(command.execute(), "ok")
            mocked.assert_called_once_with("notepad")

    def test_websites_paths_and_volume(self):
        self.assertEqual(intent.detect_command("open youtube").kind, "website")
        self.assertEqual(intent.detect_command("open https://example.com/docs").kind, "website")
        self.assertEqual(intent.detect_command(r"open C:\Users\Me\Documents").kind, "path")
        command = intent.detect_command("set volume to 42%")
        self.assertEqual(command.kind, "volume")
        with patch.object(pc_control, "set_volume", return_value="ok") as mocked:
            command.execute()
            mocked.assert_called_once_with(42)

    def test_shutdown_never_runs_without_confirmation(self):
        command = intent.detect_command("pc band karo")
        self.assertTrue(command.confirmation)
        with patch.object(pc_control, "shutdown_pc") as mocked:
            handled, reply = intent.handle_command("shutdown pc")
            self.assertTrue(handled)
            self.assertIn("confirm", reply.lower())
            mocked.assert_not_called()
            handled, _ = intent.handle_command("shutdown pc", confirmed=True)
            self.assertTrue(handled)
            mocked.assert_called_once()

    def test_unsafe_urls_are_rejected(self):
        for value in ("javascript:alert(1)", "file:///C:/Windows", "https://bad host.test"):
            self.assertIsNone(pc_control.normalize_website(value))

    def test_clear_and_help_are_local(self):
        self.assertEqual(intent.detect_command("new chat").kind, "clear_chat")
        self.assertIn("open chrome", intent.detect_command("help").reply)


if __name__ == "__main__":
    unittest.main()
