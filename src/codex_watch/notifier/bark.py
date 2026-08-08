"""Bark notification provider for iPhone and Apple Watch delivery."""

from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from codex_watch.notifier.base import Notification, NotificationError, NotificationProvider


class BarkNotifier(NotificationProvider):
    """Publish notifications through Bark's V2 ``POST /push`` API."""

    def __init__(
        self,
        server_url: str,
        device_key: str,
        *,
        level: str = "active",
        sound: str | None = None,
        icon: str | None = None,
        group: str = "Codex Watch",
        timeout: float = 10.0,
    ) -> None:
        self.server_url = server_url.rstrip("/")
        self.device_key = device_key
        self.level = level
        self.sound = sound
        self.icon = icon
        self.group = group
        self.timeout = timeout

    @property
    def name(self) -> str:
        return "bark"

    def _redact_device_key(self, value: str) -> str:
        return value.replace(self.device_key, "[REDACTED]") if self.device_key else value

    def send(self, notification: Notification) -> None:
        parsed_url = urlsplit(self.server_url)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            raise NotificationError("BARK_SERVER_URL must be an HTTP or HTTPS URL")
        if not self.device_key:
            raise NotificationError("BARK_DEVICE_KEY must not be empty")

        payload = {
            "device_key": self.device_key,
            "title": notification.title,
            "body": notification.message,
            "level": self.level,
            "group": self.group,
        }
        if self.sound:
            payload["sound"] = self.sound
        if self.icon:
            payload["icon"] = self.icon

        request = Request(
            f"{self.server_url}/push",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json; charset=utf-8"},
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:  # noqa: S310
                response_body = response.read()
        except HTTPError as exc:
            detail = self._redact_device_key(exc.read().decode("utf-8", errors="replace"))
            raise NotificationError(f"Bark returned HTTP {exc.code}: {detail}") from exc
        except URLError as exc:
            raise NotificationError(f"Could not reach Bark: {exc.reason}") from exc
        except OSError as exc:
            raise NotificationError(f"Bark request failed: {exc}") from exc

        try:
            result = json.loads(response_body.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            return
        if isinstance(result, dict) and result.get("code") not in {None, 200}:
            detail = self._redact_device_key(str(result.get("message") or result))
            raise NotificationError(f"Bark rejected the notification: {detail}")
