"""Logging configuration and privacy-safe formatting."""

import logging
import re
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

from emailagent.config import LoggingConfig


class PrivacyFormatter(logging.Formatter):
    """
    Custom formatter that redacts sensitive information from log messages.

    Redacts:
    - OAuth access tokens
    - OAuth refresh tokens
    - Email body content (when logged accidentally)
    - Authorization headers
    """

    REDACT_PATTERNS = [
        # OAuth tokens in JSON responses
        (r'"access_token":\s*"[^"]*"', '"access_token": "[REDACTED]"'),
        (r'"refresh_token":\s*"[^"]*"', '"refresh_token": "[REDACTED]"'),
        (r'"id_token":\s*"[^"]*"', '"id_token": "[REDACTED]"'),
        # Authorization headers
        (r'Authorization:\s*Bearer\s+\S+', 'Authorization: Bearer [REDACTED]'),
        (r'Authorization:\s*\S+', 'Authorization: [REDACTED]'),
        # Generic token patterns
        (r'token["\s:=]+["\']?[\w\-\.]+["\']?', 'token: [REDACTED]'),
        # API keys (common patterns)
        (r'api[_-]?key["\s:=]+["\']?[\w\-]+["\']?', 'api_key: [REDACTED]'),
        # Email body content markers (if accidentally logged)
        (r'body["\s:=]+["\'][^"\']{100,}["\']', 'body: "[REDACTED]"'),
    ]

    def format(self, record: logging.LogRecord) -> str:
        """
        Format the log record and redact sensitive information.

        Args:
            record: Log record to format

        Returns:
            Formatted and redacted log message
        """
        message = super().format(record)

        # Apply all redaction patterns
        for pattern, replacement in self.REDACT_PATTERNS:
            message = re.sub(pattern, replacement, message, flags=re.IGNORECASE)

        return message


def setup_logging(config: LoggingConfig) -> None:
    """
    Configure application logging with file rotation and privacy formatting.

    Creates log directory if it doesn't exist.
    Configures both file and console handlers.
    File handler has rotation enabled.

    Args:
        config: Logging configuration
    """
    # Ensure log directory exists
    log_file = config.file_path.expanduser()
    log_file.parent.mkdir(parents=True, exist_ok=True)

    # Create privacy-safe formatter
    formatter = PrivacyFormatter(
        fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # File handler with rotation
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=config.max_bytes,
        backupCount=config.backup_count,
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(config.level)

    # Console handler (stderr)
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(config.level)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(config.level)

    # Remove existing handlers to avoid duplicates
    root_logger.handlers.clear()

    # Add handlers
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    # Reduce noise from third-party libraries
    logging.getLogger("google").setLevel(logging.WARNING)
    logging.getLogger("googleapiclient").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)

    # Log startup message
    root_logger.info(f"Logging initialized: level={config.level}, file={log_file}")
