"""Retry utilities with exponential backoff for API calls."""

from typing import Any, Callable, Type, TypeVar

from google.auth.exceptions import GoogleAuthError
from googleapiclient.errors import HttpError
from requests.exceptions import RequestException
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

T = TypeVar("T")


def gmail_retry() -> Callable[[Callable[..., T]], Callable[..., T]]:
    """
    Retry decorator for Gmail API calls.

    Retries on:
    - Network errors (RequestException)
    - Google API errors (HttpError) - typically 500, 503, 429
    - Google Auth errors (GoogleAuthError)

    Strategy:
    - Maximum 5 attempts
    - Exponential backoff: 2s, 4s, 8s, 16s, 32s
    - Max wait time: 60 seconds

    Usage:
        @gmail_retry()
        def fetch_emails(client):
            return client.users().messages().list(...).execute()

    Returns:
        Retry decorator configured for Gmail API
    """
    return retry(
        retry=retry_if_exception_type((RequestException, HttpError, GoogleAuthError)),
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=1, min=2, max=60),
        reraise=True
    )


def ollama_retry() -> Callable[[Callable[..., T]], Callable[..., T]]:
    """
    Retry decorator for Ollama API calls.

    Retries on:
    - Network errors (RequestException)

    Strategy:
    - Maximum 3 attempts (faster failure for local service)
    - Exponential backoff: 1s, 2s, 4s
    - Max wait time: 10 seconds

    Does NOT retry on:
    - Timeout errors (these are expected for slow generation)
    - HTTP 4xx errors (these are permanent failures)

    Usage:
        @ollama_retry()
        def generate_text(client, prompt):
            return client.post('/api/generate', json={'prompt': prompt})

    Returns:
        Retry decorator configured for Ollama API
    """
    def is_retryable_error(exception: BaseException) -> bool:
        """Check if the exception is retryable for Ollama."""
        if isinstance(exception, RequestException):
            # Don't retry on timeout (handled separately)
            from requests.exceptions import Timeout
            if isinstance(exception, Timeout):
                return False
            # Don't retry on 4xx errors (permanent failures)
            if hasattr(exception, 'response') and exception.response is not None:
                if 400 <= exception.response.status_code < 500:
                    return False
            return True
        return False

    return retry(
        retry=retry_if_exception_type(RequestException),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=is_retryable_error,  # type: ignore
        reraise=True
    )
