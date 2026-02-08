"""Draft reply handler for emails needing responses."""

import logging
from emailagent.classifier.categories import EmailCategory
from emailagent.classifier.prompts import draft_reply

logger = logging.getLogger(__name__)


def create_draft_if_needed(gmail_client, ollama_client, email, category: EmailCategory):
    """
    Create draft reply if category is NEEDS_REPLY.

    Args:
        gmail_client: GmailClient instance for Gmail API operations
        ollama_client: OllamaClient instance for LLM operations
        email: Email object with email details
        category: Classified email category
    """
    if category == EmailCategory.NEEDS_REPLY:
        try:
            reply_body = draft_reply(email, ollama_client)
            if reply_body:
                disclaimer = "[Auto-drafted by AI Email Agent - please review before sending]\n\n"
                full_reply = disclaimer + reply_body
                gmail_client.create_draft_reply(email, full_reply)
                logger.info(f"Created draft for email {email.id}")
            else:
                logger.warning(f"Failed to generate draft for email {email.id}")
        except Exception as e:
            logger.error(f"Error creating draft for email {email.id}: {e}", exc_info=True)
