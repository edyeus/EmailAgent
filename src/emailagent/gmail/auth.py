"""OAuth 2.0 authentication for Gmail API."""

import os
import logging
from pathlib import Path
from typing import List

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

logger = logging.getLogger(__name__)


def authenticate(
    credentials_path: Path, token_path: Path, scopes: List[str]
) -> Credentials:
    """Authenticate with Gmail using OAuth 2.0.

    This function handles the complete OAuth flow:
    1. If token.json exists and is valid, use it
    2. If token is expired but refreshable, refresh it
    3. If no valid token exists, initiate OAuth flow (opens browser)
    4. Save new/refreshed token to token_path with secure permissions

    Args:
        credentials_path: Path to OAuth client credentials (credentials.json)
        token_path: Path to store access/refresh tokens (token.json)
        scopes: List of OAuth scopes to request

    Returns:
        Valid Google OAuth credentials

    Raises:
        FileNotFoundError: If credentials.json doesn't exist
        ValueError: If credentials are invalid or OAuth flow fails
    """
    # Validate that credentials file exists
    if not credentials_path.exists():
        raise FileNotFoundError(
            f"Gmail credentials file not found: {credentials_path}\n\n"
            "To set up Gmail OAuth credentials:\n"
            "1. Go to https://console.cloud.google.com\n"
            "2. Create a new project or select existing one\n"
            "3. Enable Gmail API for the project\n"
            "4. Create OAuth 2.0 credentials (Desktop app type)\n"
            "5. Download credentials.json and place it at:\n"
            f"   {credentials_path}"
        )

    creds = None

    # Load existing token if it exists
    if token_path.exists():
        try:
            logger.info(f"Loading existing OAuth token from {token_path}")
            creds = Credentials.from_authorized_user_file(str(token_path), scopes)
            logger.info("Successfully loaded existing token")
        except Exception as e:
            logger.warning(f"Failed to load existing token: {e}")
            # Token file is corrupt, will need to re-authenticate
            creds = None

    # If no valid credentials, try to refresh or initiate OAuth flow
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            # Token expired but we have a refresh token
            try:
                logger.info("Access token expired, attempting to refresh...")
                creds.refresh(Request())
                logger.info("Successfully refreshed access token")
            except Exception as e:
                logger.error(f"Failed to refresh token: {e}")
                logger.info("Will need to re-authenticate via OAuth flow")
                creds = None

        # If we still don't have valid credentials, initiate OAuth flow
        if not creds or not creds.valid:
            logger.info("Initiating OAuth 2.0 flow (browser will open)...")

            try:
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(credentials_path), scopes
                )
                # Run local server to receive OAuth callback
                # Port 0 means use any available port
                creds = flow.run_local_server(port=0)
                logger.info("OAuth flow completed successfully")
            except Exception as e:
                raise ValueError(
                    f"OAuth flow failed: {e}\n\n"
                    "Possible issues:\n"
                    "- Browser didn't open or OAuth consent was declined\n"
                    "- Network connectivity issues\n"
                    "- Invalid credentials.json file\n"
                    "Please try again and ensure you approve the OAuth consent."
                )

        # Save the credentials for next run
        try:
            logger.info(f"Saving OAuth token to {token_path}")

            # Ensure parent directory exists
            token_path.parent.mkdir(parents=True, exist_ok=True)

            # Write token file
            token_path.write_text(creds.to_json())

            # Set secure permissions (owner read/write only)
            ensure_credentials_secure(token_path)

            logger.info("Token saved successfully with secure permissions")
        except Exception as e:
            logger.error(f"Failed to save token: {e}")
            # Don't fail here - we have valid credentials in memory
            # User will just need to re-authenticate next time

    return creds


def ensure_credentials_secure(file_path: Path) -> None:
    """Set secure file permissions for credential files.

    Sets permissions to 600 (owner read/write only) to protect
    sensitive OAuth tokens and credentials.

    Args:
        file_path: Path to credential file

    Note:
        On Windows, this function does nothing as Windows uses a different
        permission model. Users should ensure the file is in a secure location.
    """
    # Skip on Windows (different permission model)
    if os.name == "nt":
        logger.debug("Skipping file permission check on Windows")
        return

    try:
        # Set permissions to 600 (owner read/write only)
        os.chmod(file_path, 0o600)
        logger.debug(f"Set secure permissions (600) for {file_path}")
    except Exception as e:
        logger.warning(f"Failed to set secure permissions for {file_path}: {e}")
        # Don't fail - this is a security best practice but not critical


def validate_token_file(token_path: Path) -> bool:
    """Validate that token file exists and has secure permissions.

    Args:
        token_path: Path to token file

    Returns:
        True if token file is valid and secure, False otherwise
    """
    if not token_path.exists():
        logger.debug(f"Token file does not exist: {token_path}")
        return False

    # Check permissions on Unix-like systems
    if os.name != "nt":
        try:
            stat_info = token_path.stat()
            mode = stat_info.st_mode & 0o777

            # Warn if permissions are too open (not 600)
            if mode != 0o600:
                logger.warning(
                    f"Token file has insecure permissions: {oct(mode)}. "
                    f"Expected 600. Run: chmod 600 {token_path}"
                )
                return False
        except Exception as e:
            logger.warning(f"Failed to check token file permissions: {e}")

    return True
