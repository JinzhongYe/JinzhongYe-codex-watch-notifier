import io
from email.header import decode_header, make_header
import json
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

from codex_watch.notifier.base import (
    Notification,
    NotificationError,
    NotificationProvider,
    NotificationStatus,
    NotifierService,
)
from codex_watch.notifier.bark import BarkNotifier
from codex_watch.notifier.ntfy import NtfyNotifier
from codex_watch.notifier.telegram import TelegramNotifier


class StubProvider(NotificationProvider):
    def __init__(self, should_fail: bool = False) -> None:
        self.should_fail = should_fail

    @property
    def name(self) -> str:
        return "stub"

    def send(self, notification: Notification) -> None:
        if self.should_fail:
            raise RuntimeError("delivery failed")


class NotifierTests(unittest.TestCase):
    def test_service_isolates_provider_failure(self) -> None:
        results = NotifierService([StubProvider(True), StubProvider(False)]).send(
            Notification("title", "message")
        )
        self.assertFalse(results[0].delivered)
        self.assertTrue(results[1].delivered)

    def test_dry_run_does_not_call_provider(self) -> None:
        provider = MagicMock(spec=StubProvider)
        provider.name = "stub"
        with patch("sys.stdout", new_callable=io.StringIO) as output:
            results = NotifierService([provider]).send(
                Notification("title", "message"), dry_run=True
            )
        provider.send.assert_not_called()
        self.assertIn("[dry-run] stub", output.getvalue())
        self.assertTrue(results[0].delivered)

    @patch("codex_watch.notifier.telegram.urlopen")
    def test_telegram_posts_message(self, urlopen: MagicMock) -> None:
        response = MagicMock()
        response.read.return_value = b'{"ok": true}'
        urlopen.return_value.__enter__.return_value = response
        TelegramNotifier("secret", "123").send(Notification("Codex Watch", "done"))
        request = urlopen.call_args.args[0]
        self.assertEqual(request.method, "POST")
        self.assertIn(b"chat_id=123", request.data)
        self.assertIn(b"done", request.data)

    @patch("codex_watch.notifier.ntfy.urlopen")
    def test_ntfy_posts_message(self, urlopen: MagicMock) -> None:
        response = MagicMock()
        response.read.return_value = b'{"id": "message-id"}'
        urlopen.return_value.__enter__.return_value = response

        NtfyNotifier(
            "https://ntfy.example/",
            "private-topic",
            token="secret",
            priority="high",
        ).send(Notification("Codex Watch", "Codex completed!"))

        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "https://ntfy.example/private-topic")
        self.assertEqual(request.method, "POST")
        self.assertEqual(request.data.decode("utf-8"), "Codex completed!")
        self.assertEqual(request.get_header("Authorization"), "Bearer secret")
        self.assertEqual(request.get_header("X-priority"), "high")

    @patch("codex_watch.notifier.bark.urlopen")
    def test_bark_posts_v2_json_message(self, urlopen: MagicMock) -> None:
        response = MagicMock()
        response.read.return_value = b'{"code": 200, "message": "success"}'
        urlopen.return_value.__enter__.return_value = response

        BarkNotifier(
            "https://bark.example/",
            "device-key",
            level="timeSensitive",
            sound="bell",
            icon="https://example.com/icon.png",
            group="Codex",
        ).send(Notification("Codex Watch", "任务完成"))

        request = urlopen.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(request.full_url, "https://bark.example/push")
        self.assertEqual(request.method, "POST")
        self.assertEqual(payload["device_key"], "device-key")
        self.assertEqual(payload["body"], "任务完成")
        self.assertEqual(payload["level"], "timeSensitive")
        self.assertEqual(payload["sound"], "bell")
        self.assertEqual(payload["icon"], "https://example.com/icon.png")

    @patch("codex_watch.notifier.bark.urlopen")
    def test_bark_redacts_device_key_from_http_errors(self, urlopen: MagicMock) -> None:
        error_body = io.BytesIO(b'{"message":"unknown device-key"}')
        http_error = HTTPError(
            "https://bark.example/push",
            400,
            "Bad Request",
            {},
            error_body,
        )
        self.addCleanup(http_error.close)
        urlopen.side_effect = http_error

        with self.assertRaises(NotificationError) as raised:
            BarkNotifier("https://bark.example", "device-key").send(
                Notification("Codex Watch", "done")
            )

        self.assertNotIn("device-key", str(raised.exception))
        self.assertIn("[REDACTED]", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
