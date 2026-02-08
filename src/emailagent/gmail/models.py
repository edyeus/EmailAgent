"""Email data models for Gmail integration."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
import re


@dataclass
class Email:
    """Represents an email message from Gmail.

    Attributes:
        id: Gmail message ID (unique identifier)
        thread_id: Gmail thread ID for conversation threading
        message_id: RFC 2822 Message-ID header (for reply threading)
        sender: Email address of the sender
        subject: Email subject line
        body: Plain text body content
        labels: List of Gmail labels (e.g., INBOX, UNREAD, CATEGORY_PROMOTIONS)
        is_unread: Whether the email is unread
        snippet: Short preview of the email content
        received_at: Timestamp when the email was received
    """

    id: str
    thread_id: str
    message_id: str
    sender: str
    subject: str
    body: str
    labels: List[str] = field(default_factory=list)
    is_unread: bool = True
    snippet: str = ""
    received_at: Optional[datetime] = None

    def __post_init__(self):
        """Validate and normalize email data after initialization."""
        # Ensure required fields are not empty
        if not self.id:
            raise ValueError("Email ID cannot be empty")
        if not self.thread_id:
            raise ValueError("Thread ID cannot be empty")
        if not self.sender:
            raise ValueError("Sender cannot be empty")

        # Normalize sender email (extract email from "Name <email>" format)
        self.sender = self._extract_email_address(self.sender)

        # Normalize subject (handle empty subjects)
        if not self.subject:
            self.subject = "(No Subject)"

    @staticmethod
    def _extract_email_address(sender: str) -> str:
        """Extract email address from sender string.

        Handles formats like:
        - "John Doe <john@example.com>" -> "john@example.com"
        - "john@example.com" -> "john@example.com"

        Args:
            sender: Sender string from email header

        Returns:
            Extracted email address
        """
        # Try to extract email from angle brackets
        match = re.search(r'<([^>]+)>', sender)
        if match:
            return match.group(1).strip()

        # If no angle brackets, assume it's already just an email
        return sender.strip()

    def has_label(self, label: str) -> bool:
        """Check if email has a specific label.

        Args:
            label: Label name to check (e.g., "STARRED", "CATEGORY_PROMOTIONS")

        Returns:
            True if email has the label, False otherwise
        """
        return label in self.labels

    def has_any_label(self, labels: List[str]) -> bool:
        """Check if email has any of the specified labels.

        Args:
            labels: List of label names to check

        Returns:
            True if email has at least one of the labels, False otherwise
        """
        return any(label in self.labels for label in labels)

    def is_in_category(self, category: str) -> bool:
        """Check if email is in a Gmail category.

        Categories are special labels like:
        - CATEGORY_PROMOTIONS
        - CATEGORY_SOCIAL
        - CATEGORY_UPDATES
        - CATEGORY_FORUMS
        - CATEGORY_PERSONAL (primary inbox)

        Args:
            category: Category name (with or without CATEGORY_ prefix)

        Returns:
            True if email is in the category, False otherwise
        """
        # Add CATEGORY_ prefix if not present
        if not category.startswith("CATEGORY_"):
            category = f"CATEGORY_{category}"

        return self.has_label(category.upper())

    def get_truncated_body(self, max_length: int = 5000) -> str:
        """Get email body truncated to maximum length.

        This is useful for LLM prompts to avoid excessive token usage.

        Args:
            max_length: Maximum number of characters to return

        Returns:
            Truncated body with ellipsis if truncated
        """
        if len(self.body) <= max_length:
            return self.body

        return self.body[:max_length] + "... [truncated]"

    def get_truncated_subject(self, max_length: int = 60) -> str:
        """Get email subject truncated to maximum length.

        Useful for notifications and logging.

        Args:
            max_length: Maximum number of characters to return

        Returns:
            Truncated subject with ellipsis if truncated
        """
        if len(self.subject) <= max_length:
            return self.subject

        return self.subject[:max_length] + "..."

    def to_dict(self) -> dict:
        """Convert email to dictionary representation.

        Returns:
            Dictionary with all email fields
        """
        return {
            "id": self.id,
            "thread_id": self.thread_id,
            "message_id": self.message_id,
            "sender": self.sender,
            "subject": self.subject,
            "body": self.body,
            "labels": self.labels,
            "is_unread": self.is_unread,
            "snippet": self.snippet,
            "received_at": self.received_at.isoformat() if self.received_at else None,
        }

    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"Email(id={self.id!r}, sender={self.sender!r}, "
            f"subject={self.get_truncated_subject(30)!r}, is_unread={self.is_unread})"
        )
