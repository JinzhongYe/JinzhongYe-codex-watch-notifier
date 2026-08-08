import io
from pathlib import Path
import unittest
from unittest.mock import patch

from codex_watch.codex_notify import (
    format_codex_completion_message,
    handle_codex_complete_event,
    main,
)
from codex_watch.notifier.base import Notification, NotificationProvider, NotifierService


class RecordingProvider(NotificationProvider):
    def __init__(self) -> None:
        self.notifications: list[Notification] = []

    @property
    def name(self) -> str:
        return "recording"

    def send(self, notification: Notification) -> None:
        self.notifications.append(notification)


class CodexNotifyTests(unittest.TestCase):
    def test_completion_event_includes_result_project_and_directory(self) -> None:
        provider = RecordingProvider()
        event = {
            "type": "agent-turn-complete",
            "cwd": "/Users/me/Code/watch-project",
            "input-messages": ["Add macOS completion notifications"],
            "last-assistant-message": "Implemented and tested.",
        }

        results = handle_codex_complete_event(
            event,
            NotifierService([provider]),
            title="Codex Watch",
        )

        self.assertTrue(results[0].delivered)
        notification = provider.notifications[0]
        self.assertEqual(notification.title, "Codex Watch")
        self.assertIn("Implemented and tested.", notification.message)
        self.assertNotIn("Add macOS completion notifications", notification.message)
        self.assertIn("Project: watch-project", notification.message)
        self.assertIn("Directory: /Users/me/Code/watch-project", notification.message)

    def test_non_completion_event_is_ignored(self) -> None:
        provider = RecordingProvider()
        results = handle_codex_complete_event(
            {"type": "unknown"},
            NotifierService([provider]),
            title="Codex Watch",
        )
        self.assertEqual(results, [])
        self.assertEqual(provider.notifications, [])

    def test_assistant_message_is_used_as_result(self) -> None:
        message = format_codex_completion_message(
            {
                "type": "agent-turn-complete",
                "last-assistant-message": "The requested change is complete.",
            }
        )
        self.assertEqual(message, "The requested change is complete.")

    def test_missing_assistant_message_does_not_fall_back_to_prompt(self) -> None:
        message = format_codex_completion_message(
            {
                "type": "agent-turn-complete",
                "input-messages": ["Do not show this task in the completion alert"],
            }
        )
        self.assertEqual(message, "Codex 任务已完成")

    @patch("codex_watch.codex_notify.build_providers")
    def test_main_loads_event_and_sends(self, build: object) -> None:
        provider = RecordingProvider()
        build.return_value = [provider]
        payload = (
            '{"type":"agent-turn-complete","cwd":"/tmp/project",'
            '"input-messages":["Notify me when Codex finishes"]}'
        )
        with patch.dict(
            "os.environ",
            {"NOTIFICATION_PROVIDERS": "desktop", "CODEX_WATCH_TITLE": "Codex 完成"},
            clear=True,
        ):
            result = main(["--env-file", str(Path("missing.env")), payload])
        self.assertEqual(result, 0)
        self.assertEqual(len(provider.notifications), 1)
        self.assertEqual(provider.notifications[0].title, "Codex 完成")

    def test_malformed_payload_fails_open(self) -> None:
        error = io.StringIO()
        with patch("sys.stderr", error):
            result = main(["not-json"])
        self.assertEqual(result, 0)
        self.assertIn("notification skipped", error.getvalue())


if __name__ == "__main__":
    unittest.main()
