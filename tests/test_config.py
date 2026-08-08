from pathlib import Path
import tempfile
import unittest

from codex_watch.config import ConfigurationError, Settings, load_dotenv


class ConfigTests(unittest.TestCase):
    def test_environment_settings(self) -> None:
        settings = Settings.from_environment(
            {
                "NOTIFICATION_PROVIDERS": "desktop, telegram,desktop",
                "TELEGRAM_BOT_TOKEN": "token",
                "TELEGRAM_CHAT_ID": "123",
                "CODEX_COMMAND": "codex-test",
                "CODEX_ARGS": "exec --full-auto",
            }
        )
        self.assertEqual(settings.providers, ("desktop", "telegram"))
        self.assertEqual(settings.codex_args, ("exec", "--full-auto"))
        settings.validate_provider("telegram")

    def test_missing_telegram_values_are_rejected(self) -> None:
        settings = Settings.from_environment({"NOTIFICATION_PROVIDERS": "telegram"})
        with self.assertRaises(ConfigurationError):
            settings.validate_provider("telegram")

    def test_ntfy_settings(self) -> None:
        settings = Settings.from_environment(
            {
                "NOTIFICATION_PROVIDERS": "ntfy",
                "NTFY_SERVER_URL": "https://ntfy.example/",
                "NTFY_TOPIC": "private-topic",
                "NTFY_TOKEN": "secret",
                "NTFY_PRIORITY": "high",
            }
        )
        settings.validate_provider("ntfy")
        self.assertEqual(settings.ntfy_server_url, "https://ntfy.example")
        self.assertEqual(settings.ntfy_topic, "private-topic")
        self.assertEqual(settings.ntfy_token, "secret")
        self.assertEqual(settings.ntfy_priority, "high")

    def test_missing_ntfy_topic_is_rejected(self) -> None:
        settings = Settings.from_environment({"NOTIFICATION_PROVIDERS": "ntfy"})
        with self.assertRaises(ConfigurationError):
            settings.validate_provider("ntfy")

    def test_bark_settings(self) -> None:
        settings = Settings.from_environment(
            {
                "NOTIFICATION_PROVIDERS": "bark",
                "BARK_SERVER_URL": "https://bark.example/",
                "BARK_DEVICE_KEY": "device-key",
                "BARK_LEVEL": "timeSensitive",
                "BARK_SOUND": "bell",
                "BARK_ICON": "https://example.com/icon.png",
                "BARK_GROUP": "Codex",
            }
        )
        settings.validate_provider("bark")
        self.assertEqual(settings.bark_server_url, "https://bark.example")
        self.assertEqual(settings.bark_device_key, "device-key")
        self.assertEqual(settings.bark_level, "timeSensitive")
        self.assertEqual(settings.bark_sound, "bell")
        self.assertEqual(settings.bark_icon, "https://example.com/icon.png")
        self.assertEqual(settings.bark_group, "Codex")

    def test_missing_bark_device_key_is_rejected(self) -> None:
        settings = Settings.from_environment({"NOTIFICATION_PROVIDERS": "bark"})
        with self.assertRaises(ConfigurationError):
            settings.validate_provider("bark")

    def test_dotenv_does_not_replace_existing_values(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_text('FIRST="from file"\nSECOND=two\n', encoding="utf-8")
            values = {"FIRST": "from environment"}
            load_dotenv(path, values)
        self.assertEqual(values, {"FIRST": "from environment", "SECOND": "two"})


if __name__ == "__main__":
    unittest.main()
