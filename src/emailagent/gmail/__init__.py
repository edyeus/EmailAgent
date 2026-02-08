"""Gmail API integration module."""

from emailagent.gmail.models import Email
from emailagent.gmail.client import GmailClient
from emailagent.gmail.auth import authenticate, ensure_credentials_secure

__all__ = [
    "Email",
    "GmailClient",
    "authenticate",
    "ensure_credentials_secure",
]
