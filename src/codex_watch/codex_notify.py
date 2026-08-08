"""Handle the JSON notification argument emitted by Codex CLI."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
import json
from pathlib import Path
import sys
from typing import Any

from codex_watch.config import ConfigurationError, Settings, load_dotenv, resolve_provider_names
from codex_watch.hook import (
    COMPLETION_MESSAGE,
    format_completion_message,
)
from codex_watch.notifier import build_providers
from codex_watch.notifier.base import (
    DeliveryResult,
    Notification,
    NotificationStatus,
    NotifierService,
)

CODEX_COMPLETE_EVENT = "agent-turn-complete"


def format_codex_completion_message(event: dict[str, Any]) -> str:
    """Format a concise completion message from the official Codex payload."""

    return format_completion_message(event, None)


def handle_codex_complete_event(
    event: dict[str, Any],
    service: NotifierService,
    *,
    title: str,
) -> list[DeliveryResult]:
    """Send one notification for a supported Codex CLI completion event."""

    if event.get("type") != CODEX_COMPLETE_EVENT:
        return []
    return service.send(
        Notification(
            title=title,
            message=format_codex_completion_message(event) or COMPLETION_MESSAGE,
            status=NotificationStatus.SUCCESS,
        )
    )


def _build_parser(default_env_file: Path) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Send notifications for Codex CLI agent-turn-complete events."
    )
    parser.add_argument("--env-file", type=Path, default=default_env_file)
    parser.add_argument(
        "--provider",
        action="append",
        help="Provider to use; defaults to NOTIFICATION_PROVIDERS from the env file.",
    )
    parser.add_argument(
        "notification_json",
        help="JSON payload appended by the Codex CLI notify command.",
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    default_env_file: Path = Path(".env"),
) -> int:
    """Run the fail-open Codex CLI notification command."""

    parser = _build_parser(default_env_file)
    args = parser.parse_args(argv)
    try:
        event = json.loads(args.notification_json)
        if not isinstance(event, dict):
            raise ValueError("notification payload must be a JSON object")
        if event.get("type") != CODEX_COMPLETE_EVENT:
            return 0

        load_dotenv(args.env_file)
        settings = Settings.from_environment()
        provider_names = resolve_provider_names(settings, args.provider)
        service = NotifierService(build_providers(settings, provider_names))
        results = handle_codex_complete_event(
            event,
            service,
            title=settings.notification_title,
        )
        for result in results:
            if not result.delivered:
                print(
                    f"Warning: {result.provider} notification failed: {result.error}",
                    file=sys.stderr,
                )
    except (ConfigurationError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Warning: Codex CLI notification skipped: {exc}", file=sys.stderr)
    except Exception as exc:
        print(f"Warning: Codex CLI notifier failed: {exc}", file=sys.stderr)

    # Notification failures must never alter a completed Codex turn's result.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
