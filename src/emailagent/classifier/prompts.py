"""Prompt templates and functions for email classification and reply generation."""

import logging
from typing import Optional

from emailagent.gmail.models import Email
from emailagent.classifier.categories import EmailCategory, parse_category
from emailagent.classifier.ollama_client import OllamaClient

logger = logging.getLogger(__name__)


# Maximum email body length to send to LLM (to avoid excessive tokens)
MAX_EMAIL_BODY_LENGTH = 5000


# Classification prompt template
CLASSIFICATION_PROMPT_TEMPLATE = """You are an email classification assistant. Analyze the following email and classify it into exactly one category.

Categories:
- Needs Reply: Email asks a question or requests input from the recipient
- Bill to Pay: Email contains an invoice, payment reminder, or billing notice
- Meeting Request: Email proposes a meeting or discusses scheduling
- Deadline/Task Assigned: Email assigns a task or mentions a deadline
- Approval Needed: Email requests approval, sign-off, or authorization
- Not Actionable: Email is informational only (newsletters, receipts, confirmations)

Email:
From: {sender}
Subject: {subject}
Body: {body}

Respond with only the category name. No explanation.
Category:"""


# Reply draft prompt template
REPLY_PROMPT_TEMPLATE = """You are a helpful email assistant. Draft a casual, friendly reply to the following email.

Original Email:
From: {sender}
Subject: {subject}
Body: {body}

Guidelines:
- Acknowledge the sender's question or request
- Keep the tone conversational and warm
- Be concise (2-4 sentences)
- Do not commit to specific dates or make promises without hedging ("I'll check and get back to you")

Draft Reply:"""


def classify_email(email: Email, ollama_client: OllamaClient) -> Optional[EmailCategory]:
    """Classify email using LLM.

    Args:
        email: Email object to classify
        ollama_client: Initialized OllamaClient

    Returns:
        EmailCategory enum, or None if classification fails
    """
    try:
        # Truncate email body if too long
        body = email.get_truncated_body(MAX_EMAIL_BODY_LENGTH)

        # Build prompt from template
        prompt = CLASSIFICATION_PROMPT_TEMPLATE.format(
            sender=email.sender,
            subject=email.subject,
            body=body,
        )

        logger.debug(f"Classifying email {email.id} from {email.sender}")

        # Call Ollama
        response = ollama_client.generate(prompt)

        if not response:
            logger.error(f"Failed to get LLM response for email {email.id}")
            return None

        # Parse response to category
        category = parse_category(response)

        logger.info(
            f"Classified email {email.id} as: {category.value} "
            f"(from: {email.sender}, subject: {email.get_truncated_subject(40)})"
        )

        return category

    except Exception as e:
        logger.error(
            f"Error classifying email {email.id}: {e}", exc_info=True
        )
        return None


def draft_reply(email: Email, ollama_client: OllamaClient) -> Optional[str]:
    """Generate draft reply using LLM.

    Args:
        email: Email object to reply to
        ollama_client: Initialized OllamaClient

    Returns:
        Draft reply body text (without disclaimer), or None if generation fails

    Note:
        The caller should prepend the AI disclaimer before creating the draft.
    """
    try:
        # Truncate email body if too long
        body = email.get_truncated_body(MAX_EMAIL_BODY_LENGTH)

        # Build prompt from template
        prompt = REPLY_PROMPT_TEMPLATE.format(
            sender=email.sender,
            subject=email.subject,
            body=body,
        )

        logger.debug(f"Generating reply draft for email {email.id}")

        # Call Ollama
        response = ollama_client.generate(prompt)

        if not response:
            logger.error(f"Failed to generate reply for email {email.id}")
            return None

        # Clean up response (remove any surrounding quotes or whitespace)
        reply_text = response.strip().strip('"').strip("'")

        logger.info(
            f"Generated reply draft for email {email.id} "
            f"(length: {len(reply_text)} chars)"
        )

        return reply_text

    except Exception as e:
        logger.error(
            f"Error generating reply for email {email.id}: {e}", exc_info=True
        )
        return None


def get_classification_prompt_preview(email: Email) -> str:
    """Get a preview of the classification prompt that would be sent to LLM.

    Useful for debugging and testing.

    Args:
        email: Email object

    Returns:
        Formatted prompt string
    """
    body = email.get_truncated_body(MAX_EMAIL_BODY_LENGTH)
    return CLASSIFICATION_PROMPT_TEMPLATE.format(
        sender=email.sender,
        subject=email.subject,
        body=body,
    )


def get_reply_prompt_preview(email: Email) -> str:
    """Get a preview of the reply prompt that would be sent to LLM.

    Useful for debugging and testing.

    Args:
        email: Email object

    Returns:
        Formatted prompt string
    """
    body = email.get_truncated_body(MAX_EMAIL_BODY_LENGTH)
    return REPLY_PROMPT_TEMPLATE.format(
        sender=email.sender,
        subject=email.subject,
        body=body,
    )


def validate_prompt_length(prompt: str, max_tokens: int = 4000) -> bool:
    """Validate that prompt is not too long for LLM.

    This is a rough estimate (4 chars ≈ 1 token for English text).

    Args:
        prompt: Prompt text
        max_tokens: Maximum allowed tokens (default 4000)

    Returns:
        True if prompt is within limits, False otherwise
    """
    estimated_tokens = len(prompt) / 4
    if estimated_tokens > max_tokens:
        logger.warning(
            f"Prompt may be too long: {estimated_tokens:.0f} estimated tokens "
            f"(limit: {max_tokens})"
        )
        return False
    return True
