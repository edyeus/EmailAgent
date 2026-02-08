"""Gmail API client for email operations."""

import logging
import base64
import re
from typing import List, Optional
from datetime import datetime
from email.mime.text import MIMEText

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from emailagent.gmail.auth import authenticate
from emailagent.gmail.models import Email

logger = logging.getLogger(__name__)


class GmailClient:
    """Client for interacting with Gmail API.

    Provides high-level methods for:
    - Fetching unread emails
    - Starring emails
    - Creating draft replies
    """

    def __init__(self, config):
        """Initialize Gmail API client with OAuth credentials.

        Args:
            config: GmailConfig object with credentials_path, token_path, and scopes
        """
        self.config = config

        # Authenticate and build Gmail API service
        logger.info("Authenticating with Gmail API...")
        creds = authenticate(
            config.credentials_path, config.token_path, config.scopes
        )

        self.service = build("gmail", "v1", credentials=creds)
        logger.info("Gmail API client initialized successfully")

    def fetch_unread_emails(self, max_results: int = 50) -> List[Email]:
        """Fetch unread emails from inbox.

        Args:
            max_results: Maximum number of emails to fetch (default 50)

        Returns:
            List of Email objects

        Raises:
            HttpError: If Gmail API request fails
        """
        try:
            logger.info(f"Fetching up to {max_results} unread emails...")

            # Query for unread emails in inbox
            # Note: category:primary is unreliable in Gmail API, so we
            # filter by labels in the daemon's should_process_email()
            query = "is:unread in:inbox"

            # List messages matching query
            results = (
                self.service.users()
                .messages()
                .list(userId="me", q=query, maxResults=max_results)
                .execute()
            )

            messages = results.get("messages", [])

            if not messages:
                logger.info("No unread emails found")
                return []

            logger.info(f"Found {len(messages)} unread emails, fetching details...")

            # Fetch full details for each message
            emails = []
            for i, msg in enumerate(messages, 1):
                try:
                    email = self._fetch_email_details(msg["id"])
                    if email:
                        emails.append(email)
                        logger.debug(
                            f"[{i}/{len(messages)}] Fetched: {email.sender} - {email.get_truncated_subject(40)}"
                        )
                except Exception as e:
                    logger.error(f"Failed to fetch email {msg['id']}: {e}")
                    # Continue processing other emails
                    continue

            logger.info(f"Successfully fetched {len(emails)} emails")
            return emails

        except HttpError as e:
            logger.error(f"Gmail API error while fetching emails: {e}")
            raise

    def _fetch_email_details(self, message_id: str) -> Optional[Email]:
        """Fetch full details for a single email.

        Args:
            message_id: Gmail message ID

        Returns:
            Email object or None if fetch fails
        """
        try:
            # Fetch full message
            msg = (
                self.service.users()
                .messages()
                .get(userId="me", id=message_id, format="full")
                .execute()
            )

            # Extract headers
            headers = {
                h["name"].lower(): h["value"] for h in msg["payload"]["headers"]
            }

            sender = headers.get("from", "")
            subject = headers.get("subject", "(No Subject)")
            message_id_header = headers.get("message-id", "")

            # Extract labels
            labels = msg.get("labelIds", [])
            is_unread = "UNREAD" in labels

            # Extract snippet
            snippet = msg.get("snippet", "")

            # Extract timestamp
            received_at = None
            if "internalDate" in msg:
                timestamp_ms = int(msg["internalDate"])
                received_at = datetime.fromtimestamp(timestamp_ms / 1000.0)

            # Extract plain text body
            body = self._extract_body(msg["payload"])

            # Create Email object
            email = Email(
                id=msg["id"],
                thread_id=msg["threadId"],
                message_id=message_id_header,
                sender=sender,
                subject=subject,
                body=body,
                labels=labels,
                is_unread=is_unread,
                snippet=snippet,
                received_at=received_at,
            )

            return email

        except Exception as e:
            logger.error(f"Error parsing email {message_id}: {e}")
            return None

    def _extract_body(self, payload: dict) -> str:
        """Extract plain text body from email payload.

        Gmail messages are MIME multipart. This method:
        1. Prefers text/plain parts over text/html
        2. Recursively searches multipart structures
        3. Falls back to stripping HTML tags if only HTML is available

        Args:
            payload: Message payload from Gmail API

        Returns:
            Plain text body content
        """
        # Try to find text/plain part first
        plain_text = self._find_part_by_type(payload, "text/plain")
        if plain_text:
            return plain_text

        # Fall back to HTML and strip tags
        html_text = self._find_part_by_type(payload, "text/html")
        if html_text:
            return self._strip_html_tags(html_text)

        # Last resort: use snippet
        logger.warning("Could not extract email body, using snippet")
        return ""

    def _find_part_by_type(self, payload: dict, mime_type: str) -> Optional[str]:
        """Recursively search for MIME part by type.

        Args:
            payload: Message payload or part
            mime_type: MIME type to search for (e.g., "text/plain")

        Returns:
            Decoded part content or None if not found
        """
        # Check if this part matches
        if payload.get("mimeType") == mime_type:
            body_data = payload.get("body", {}).get("data")
            if body_data:
                try:
                    # Decode base64url-encoded data
                    decoded = base64.urlsafe_b64decode(body_data).decode("utf-8")
                    return decoded
                except Exception as e:
                    logger.warning(f"Failed to decode body part: {e}")
                    return None

        # Recursively search parts
        if "parts" in payload:
            for part in payload["parts"]:
                result = self._find_part_by_type(part, mime_type)
                if result:
                    return result

        return None

    @staticmethod
    def _strip_html_tags(html: str) -> str:
        """Strip HTML tags to get plain text.

        This is a simple implementation that removes all HTML tags.
        More sophisticated HTML-to-text conversion could be added later.

        Args:
            html: HTML content

        Returns:
            Plain text with HTML tags removed
        """
        # Remove HTML tags
        text = re.sub(r"<[^>]+>", "", html)

        # Decode HTML entities
        text = text.replace("&nbsp;", " ")
        text = text.replace("&lt;", "<")
        text = text.replace("&gt;", ">")
        text = text.replace("&amp;", "&")
        text = text.replace("&quot;", '"')
        text = text.replace("&#39;", "'")

        # Normalize whitespace
        text = re.sub(r"\s+", " ", text)
        text = text.strip()

        return text

    def star_email(self, email_id: str) -> None:
        """Add STARRED label to email.

        This operation is idempotent - starring an already-starred email
        has no effect.

        Args:
            email_id: Gmail message ID

        Raises:
            HttpError: If Gmail API request fails
        """
        try:
            logger.debug(f"Starring email {email_id}")

            self.service.users().messages().modify(
                userId="me", id=email_id, body={"addLabelIds": ["STARRED"]}
            ).execute()

            logger.info(f"Successfully starred email {email_id}")

        except HttpError as e:
            logger.error(f"Failed to star email {email_id}: {e}")
            raise

    def create_draft_reply(self, email: Email, reply_body: str) -> None:
        """Create a draft reply in the same thread.

        The draft will appear in Gmail's Drafts folder and will be threaded
        with the original email.

        Args:
            email: Original Email object to reply to
            reply_body: Body text of the reply (should include disclaimer)

        Raises:
            HttpError: If Gmail API request fails
        """
        try:
            logger.debug(f"Creating draft reply for email {email.id}")

            # Create MIME message
            message = MIMEText(reply_body)
            message["to"] = email.sender
            message["subject"] = (
                f"Re: {email.subject}"
                if not email.subject.startswith("Re:")
                else email.subject
            )

            # Set threading headers (critical for Gmail threading)
            if email.message_id:
                message["In-Reply-To"] = email.message_id
                message["References"] = email.message_id

            # Encode message
            raw = base64.urlsafe_b64encode(message.as_bytes()).decode()

            # Create draft with thread ID for proper threading
            draft_body = {"message": {"raw": raw, "threadId": email.thread_id}}

            self.service.users().drafts().create(userId="me", body=draft_body).execute()

            logger.info(
                f"Successfully created draft reply for {email.sender} - {email.get_truncated_subject(40)}"
            )

        except HttpError as e:
            logger.error(f"Failed to create draft for email {email.id}: {e}")
            raise

    def get_email_categories(self, email_id: str) -> List[str]:
        """Get Gmail categories for an email.

        Gmail categories are special labels like:
        - CATEGORY_PROMOTIONS
        - CATEGORY_SOCIAL
        - CATEGORY_UPDATES
        - CATEGORY_FORUMS
        - CATEGORY_PERSONAL

        Args:
            email_id: Gmail message ID

        Returns:
            List of category labels (only CATEGORY_* labels)
        """
        try:
            msg = self.service.users().messages().get(
                userId="me", id=email_id, format="minimal"
            ).execute()

            labels = msg.get("labelIds", [])
            categories = [label for label in labels if label.startswith("CATEGORY_")]

            return categories

        except HttpError as e:
            logger.error(f"Failed to get categories for email {email_id}: {e}")
            return []
