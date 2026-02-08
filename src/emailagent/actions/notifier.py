"""Desktop notification handler with rate limiting."""

import logging
import subprocess
import platform
from datetime import datetime, timedelta
from typing import List

logger = logging.getLogger(__name__)


class RateLimitedNotifier:
    """
    Desktop notification manager with token bucket rate limiting.

    Uses native OS notification mechanisms:
    - macOS: osascript (AppleScript)
    - Linux: notify-send
    - Windows: PowerShell toast
    """

    def __init__(self, rate_limit_per_minute: int = 5):
        """
        Initialize notifier with rate limit.

        Args:
            rate_limit_per_minute: Maximum number of notifications per minute
        """
        self.rate_limit = rate_limit_per_minute
        self.notification_times: List[datetime] = []
        self.platform = platform.system()

    def can_send_notification(self) -> bool:
        """
        Check if we're within rate limit using sliding window.

        Returns:
            True if notification can be sent, False if rate limit exceeded
        """
        now = datetime.now()
        cutoff = now - timedelta(minutes=1)
        self.notification_times = [t for t in self.notification_times if t > cutoff]
        return len(self.notification_times) < self.rate_limit

    def send_notification(self, email, category):
        """
        Send desktop notification for high-priority email.

        Args:
            email: Email object with email details
            category: EmailCategory enum value
        """
        if not self.can_send_notification():
            logger.warning("Notification rate limit exceeded, skipping")
            return

        try:
            title = f"[{category.value}] New Email"
            subject_preview = email.subject[:60]
            if len(email.subject) > 60:
                subject_preview += "..."

            body = f"From: {email.sender}\nSubject: {subject_preview}"

            if self.platform == "Darwin":
                self._notify_macos(title, body)
            elif self.platform == "Linux":
                self._notify_linux(title, body)
            else:
                logger.warning(f"Notifications not supported on {self.platform}")
                return

            self.notification_times.append(datetime.now())
            logger.info(f"Sent notification for email {email.id}")

        except Exception as e:
            logger.error(f"Failed to send notification for email {email.id}: {e}", exc_info=True)

    def _notify_macos(self, title: str, body: str):
        """Send notification via macOS osascript."""
        # Escape double quotes for AppleScript
        title_escaped = title.replace('"', '\\"')
        body_escaped = body.replace('"', '\\"')

        script = f'display notification "{body_escaped}" with title "{title_escaped}"'
        subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            timeout=5,
        )

    def _notify_linux(self, title: str, body: str):
        """Send notification via notify-send."""
        subprocess.run(
            ["notify-send", title, body, "-t", "10000"],
            capture_output=True,
            timeout=5,
        )
