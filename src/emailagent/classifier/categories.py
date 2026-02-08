"""Email category definitions and parsing logic."""

import logging
import re
from enum import Enum

logger = logging.getLogger(__name__)


class EmailCategory(Enum):
    """Email classification categories.

    Each category represents a type of actionable or non-actionable email.
    """

    NEEDS_REPLY = "Needs Reply"
    BILL_TO_PAY = "Bill to Pay"
    MEETING_REQUEST = "Meeting Request"
    DEADLINE_TASK = "Deadline/Task Assigned"
    APPROVAL_NEEDED = "Approval Needed"
    NOT_ACTIONABLE = "Not Actionable"

    @property
    def is_actionable(self) -> bool:
        """Check if this category represents an actionable email.

        Returns:
            True if actionable, False for informational emails
        """
        return self != EmailCategory.NOT_ACTIONABLE

    @property
    def should_notify(self) -> bool:
        """Check if this category should trigger desktop notifications.

        High-priority categories always trigger notifications:
        - Approval Needed
        - Deadline/Task Assigned
        - Meeting Request
        - Bill to Pay

        "Needs Reply" can be configured separately via config.

        Returns:
            True if this category should always notify
        """
        return self in [
            EmailCategory.APPROVAL_NEEDED,
            EmailCategory.DEADLINE_TASK,
            EmailCategory.MEETING_REQUEST,
            EmailCategory.BILL_TO_PAY,
        ]

    def __str__(self) -> str:
        """String representation (category value)."""
        return self.value


def parse_category(llm_output: str) -> EmailCategory:
    """Parse LLM output to EmailCategory enum.

    This function handles various LLM output formats:
    - Exact match: "Needs Reply"
    - Case insensitive: "needs reply"
    - With prefix: "Category: Needs Reply"
    - With underscores: "needs_reply"
    - Abbreviated: "bill"

    If the output cannot be parsed, defaults to NOT_ACTIONABLE for safety.

    Args:
        llm_output: Raw text output from LLM

    Returns:
        Parsed EmailCategory (defaults to NOT_ACTIONABLE if unparseable)
    """
    if not llm_output:
        logger.warning("Empty LLM output, defaulting to NOT_ACTIONABLE")
        return EmailCategory.NOT_ACTIONABLE

    # Normalize: strip whitespace, lowercase
    normalized = llm_output.strip().lower()

    # Remove common prefixes
    normalized = re.sub(r"^(category|classification):\s*", "", normalized)

    # Replace underscores with spaces
    normalized = normalized.replace("_", " ")

    # Try exact match with category values (case insensitive)
    for category in EmailCategory:
        if category.value.lower() == normalized:
            logger.debug(f"Parsed category: {category.value} (exact match)")
            return category

    # Try partial match (for abbreviated outputs)
    category_map = {
        "needs reply": EmailCategory.NEEDS_REPLY,
        "need reply": EmailCategory.NEEDS_REPLY,
        "reply": EmailCategory.NEEDS_REPLY,
        "bill to pay": EmailCategory.BILL_TO_PAY,
        "bill": EmailCategory.BILL_TO_PAY,
        "payment": EmailCategory.BILL_TO_PAY,
        "invoice": EmailCategory.BILL_TO_PAY,
        "meeting request": EmailCategory.MEETING_REQUEST,
        "meeting": EmailCategory.MEETING_REQUEST,
        "schedule": EmailCategory.MEETING_REQUEST,
        "deadline": EmailCategory.DEADLINE_TASK,
        "task assigned": EmailCategory.DEADLINE_TASK,
        "task": EmailCategory.DEADLINE_TASK,
        "approval needed": EmailCategory.APPROVAL_NEEDED,
        "approval": EmailCategory.APPROVAL_NEEDED,
        "approve": EmailCategory.APPROVAL_NEEDED,
        "not actionable": EmailCategory.NOT_ACTIONABLE,
        "informational": EmailCategory.NOT_ACTIONABLE,
        "newsletter": EmailCategory.NOT_ACTIONABLE,
        "promotional": EmailCategory.NOT_ACTIONABLE,
    }

    for key, category in category_map.items():
        if key in normalized:
            logger.debug(f"Parsed category: {category.value} (partial match: '{key}')")
            return category

    # If no match found, default to NOT_ACTIONABLE
    logger.warning(
        f"Could not parse category from LLM output: '{llm_output}'. "
        f"Defaulting to NOT_ACTIONABLE"
    )
    return EmailCategory.NOT_ACTIONABLE


def get_all_categories() -> list:
    """Get list of all category names.

    Returns:
        List of category value strings
    """
    return [category.value for category in EmailCategory]


def get_actionable_categories() -> list:
    """Get list of all actionable category names.

    Returns:
        List of actionable category value strings
    """
    return [
        category.value for category in EmailCategory if category.is_actionable
    ]


def get_notification_categories() -> list:
    """Get list of categories that trigger notifications.

    Returns:
        List of category value strings that should notify
    """
    return [
        category.value for category in EmailCategory if category.should_notify
    ]
