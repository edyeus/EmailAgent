"""Email starring handler for actionable emails."""

import logging
from emailagent.classifier.categories import EmailCategory

logger = logging.getLogger(__name__)


def star_email_if_actionable(gmail_client, email_id: str, category: EmailCategory):
    """
    Star email if category is actionable.

    Args:
        gmail_client: GmailClient instance for Gmail API operations
        email_id: Gmail email ID
        category: Classified email category
    """
    if category.is_actionable:
        try:
            gmail_client.star_email(email_id)
            logger.info(f"Starred email {email_id} (category: {category.value})")
        except Exception as e:
            logger.error(f"Failed to star email {email_id}: {e}", exc_info=True)
