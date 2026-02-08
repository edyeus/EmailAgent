"""Email classification module using local LLM (Ollama)."""

from emailagent.classifier.categories import EmailCategory, parse_category
from emailagent.classifier.ollama_client import OllamaClient
from emailagent.classifier.prompts import classify_email, draft_reply

__all__ = [
    "EmailCategory",
    "parse_category",
    "OllamaClient",
    "classify_email",
    "draft_reply",
]
