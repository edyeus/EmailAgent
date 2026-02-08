"""Ollama API client for local LLM inference."""

import logging
from typing import Optional

import requests

logger = logging.getLogger(__name__)


class OllamaClient:
    """Client for communicating with local Ollama server.

    Ollama provides local LLM inference via a REST API at http://localhost:11434.
    """

    def __init__(self, config):
        """Initialize Ollama client.

        Args:
            config: OllamaConfig object with model, api_url, and timeout_seconds
        """
        self.base_url = config.api_url.rstrip("/")
        self.model = config.model
        self.timeout = config.timeout_seconds

        logger.info(
            f"Initialized Ollama client: model={self.model}, url={self.base_url}"
        )

    def generate(self, prompt: str) -> Optional[str]:
        """Send prompt to Ollama and return generated text.

        Args:
            prompt: Text prompt for the LLM

        Returns:
            Generated text response, or None if request fails

        Note:
            This method does not raise exceptions - it logs errors and returns None
            to allow the daemon to continue processing other emails.
        """
        try:
            logger.debug(f"Sending prompt to Ollama (length: {len(prompt)} chars)")

            # Prepare request
            url = f"{self.base_url}/api/generate"
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,  # Get full response at once
            }

            # Send request with timeout
            response = requests.post(url, json=payload, timeout=self.timeout)
            response.raise_for_status()

            # Parse response
            data = response.json()
            generated_text = data.get("response", "")

            if not generated_text:
                logger.warning("Ollama returned empty response")
                return None

            logger.debug(
                f"Received Ollama response (length: {len(generated_text)} chars)"
            )
            return generated_text.strip()

        except requests.ConnectionError as e:
            logger.error(
                f"Cannot connect to Ollama at {self.base_url}. "
                f"Is Ollama running? Error: {e}"
            )
            return None

        except requests.Timeout:
            logger.warning(
                f"Ollama request timed out after {self.timeout} seconds. "
                f"Consider increasing timeout or using a faster model."
            )
            return None

        except requests.RequestException as e:
            logger.error(f"Ollama request failed: {e}")
            return None

        except (KeyError, ValueError) as e:
            logger.error(f"Invalid Ollama response format: {e}")
            return None

        except Exception as e:
            logger.error(f"Unexpected error calling Ollama: {e}", exc_info=True)
            return None

    def check_health(self) -> bool:
        """Verify Ollama server is reachable and model is available.

        Returns:
            True if Ollama is healthy and model exists, False otherwise
        """
        try:
            # Check if server is reachable
            url = f"{self.base_url}/api/tags"
            response = requests.get(url, timeout=5)
            response.raise_for_status()

            # Check if our model is in the list
            data = response.json()
            models = data.get("models", [])

            model_names = [model.get("name") for model in models]

            if self.model in model_names:
                logger.info(f"Ollama health check passed: model '{self.model}' found")
                return True
            else:
                logger.error(
                    f"Ollama model '{self.model}' not found. "
                    f"Available models: {model_names}\n"
                    f"Pull the model with: ollama pull {self.model}"
                )
                return False

        except requests.ConnectionError:
            logger.error(
                f"Cannot connect to Ollama at {self.base_url}. "
                f"Is Ollama running?\n"
                f"Start Ollama with: ollama serve"
            )
            return False

        except requests.Timeout:
            logger.error(f"Ollama health check timed out")
            return False

        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
            return False

    def get_model_info(self) -> Optional[dict]:
        """Get information about the current model.

        Returns:
            Dictionary with model information, or None if request fails
        """
        try:
            url = f"{self.base_url}/api/show"
            payload = {"name": self.model}

            response = requests.post(url, json=payload, timeout=5)
            response.raise_for_status()

            return response.json()

        except Exception as e:
            logger.warning(f"Failed to get model info: {e}")
            return None
