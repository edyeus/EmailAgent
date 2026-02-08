"""Actions module for email processing operations."""

from emailagent.actions.star_handler import star_email_if_actionable
from emailagent.actions.draft_handler import create_draft_if_needed
from emailagent.actions.notifier import RateLimitedNotifier

__all__ = [
    "star_email_if_actionable",
    "create_draft_if_needed",
    "RateLimitedNotifier",
]
