"""Configuration loading and validation."""

import os
from pathlib import Path
from typing import List

import yaml
from pydantic import BaseModel, Field, field_validator, model_validator


class OllamaConfig(BaseModel):
    """Ollama LLM configuration."""

    model: str = Field(default="mistral:7b", description="Ollama model to use")
    api_url: str = Field(default="http://localhost:11434", description="Ollama API URL")
    timeout_seconds: int = Field(default=30, ge=5, description="Request timeout in seconds")


class GmailConfig(BaseModel):
    """Gmail API configuration."""

    credentials_path: Path = Field(
        default=Path("~/.emailagent/credentials.json"),
        description="Path to OAuth credentials JSON"
    )
    token_path: Path = Field(
        default=Path("~/.emailagent/token.json"),
        description="Path to OAuth token JSON"
    )
    scopes: List[str] = Field(
        default=[
            "https://www.googleapis.com/auth/gmail.modify",
            "https://www.googleapis.com/auth/gmail.compose"
        ],
        description="Gmail API scopes"
    )

    @field_validator("credentials_path", "token_path", mode="before")
    @classmethod
    def expand_path(cls, v: str | Path) -> Path:
        """Expand user home directory in paths."""
        return Path(v).expanduser()


class NotificationConfig(BaseModel):
    """Desktop notification configuration."""

    enabled: bool = Field(default=True, description="Enable desktop notifications")
    notify_on_needs_reply: bool = Field(
        default=False,
        description="Send notification for 'Needs Reply' emails"
    )
    rate_limit_per_minute: int = Field(
        default=5,
        ge=1,
        description="Maximum notifications per minute"
    )


class LoggingConfig(BaseModel):
    """Logging configuration."""

    level: str = Field(default="INFO", description="Log level")
    file_path: Path = Field(
        default=Path("~/.emailagent/agent.log"),
        description="Log file path"
    )
    max_bytes: int = Field(default=10485760, ge=1024, description="Max log file size in bytes")
    backup_count: int = Field(default=5, ge=0, description="Number of backup log files")

    @field_validator("level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is valid."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
        return v_upper

    @field_validator("file_path", mode="before")
    @classmethod
    def expand_path(cls, v: str | Path) -> Path:
        """Expand user home directory in paths."""
        return Path(v).expanduser()


class AdvancedConfig(BaseModel):
    """Advanced configuration options."""

    process_existing_unread_on_startup: bool = Field(
        default=False,
        description="Process all existing unread emails on startup"
    )
    max_emails_per_cycle: int = Field(
        default=50,
        ge=1,
        le=500,
        description="Maximum emails to process per cycle"
    )
    state_db_path: Path = Field(
        default=Path("~/.emailagent/state.db"),
        description="Path to state database"
    )
    state_cleanup_days: int = Field(
        default=30,
        ge=1,
        description="Days to keep processed email records"
    )

    @field_validator("state_db_path", mode="before")
    @classmethod
    def expand_path(cls, v: str | Path) -> Path:
        """Expand user home directory in paths."""
        return Path(v).expanduser()


class Config(BaseModel):
    """Main configuration model."""

    poll_interval_seconds: int = Field(
        default=120,
        ge=30,
        description="Polling interval in seconds"
    )
    ollama: OllamaConfig = Field(default_factory=OllamaConfig)
    gmail: GmailConfig = Field(default_factory=GmailConfig)
    notifications: NotificationConfig = Field(default_factory=NotificationConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    advanced: AdvancedConfig = Field(default_factory=AdvancedConfig)

    @model_validator(mode="after")
    def validate_credentials_exist(self) -> "Config":
        """Validate that credentials file exists if not token path."""
        # Only check credentials_path exists if token_path doesn't exist
        # This allows first-time setup where token will be created
        if not self.gmail.token_path.exists() and not self.gmail.credentials_path.exists():
            raise ValueError(
                f"Gmail credentials file not found at {self.gmail.credentials_path}. "
                "Please download credentials.json from Google Cloud Console."
            )
        return self


def load_config(config_path: Path) -> Config:
    """
    Load and validate configuration from YAML file.

    Supports environment variable overrides:
    - EMAIL_AGENT_POLL_INTERVAL: Override poll_interval_seconds
    - EMAIL_AGENT_OLLAMA_MODEL: Override ollama.model
    - EMAIL_AGENT_OLLAMA_API_URL: Override ollama.api_url
    - EMAIL_AGENT_LOG_LEVEL: Override logging.level
    - EMAIL_AGENT_NOTIFY_ON_NEEDS_REPLY: Override notifications.notify_on_needs_reply

    Args:
        config_path: Path to YAML configuration file

    Returns:
        Validated Config object

    Raises:
        FileNotFoundError: If config file doesn't exist
        ValueError: If configuration is invalid
        yaml.YAMLError: If YAML is malformed
    """
    config_path = config_path.expanduser()

    if not config_path.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {config_path}\n"
            f"Please create it or use the example: config/config.example.yaml"
        )

    # Load YAML
    with open(config_path, "r") as f:
        config_dict = yaml.safe_load(f) or {}

    # Apply environment variable overrides
    if poll_interval := os.getenv("EMAIL_AGENT_POLL_INTERVAL"):
        config_dict["poll_interval_seconds"] = int(poll_interval)

    if "ollama" not in config_dict:
        config_dict["ollama"] = {}
    if model := os.getenv("EMAIL_AGENT_OLLAMA_MODEL"):
        config_dict["ollama"]["model"] = model
    if api_url := os.getenv("EMAIL_AGENT_OLLAMA_API_URL"):
        config_dict["ollama"]["api_url"] = api_url

    if "logging" not in config_dict:
        config_dict["logging"] = {}
    if log_level := os.getenv("EMAIL_AGENT_LOG_LEVEL"):
        config_dict["logging"]["level"] = log_level

    if "notifications" not in config_dict:
        config_dict["notifications"] = {}
    if notify_on_needs_reply := os.getenv("EMAIL_AGENT_NOTIFY_ON_NEEDS_REPLY"):
        config_dict["notifications"]["notify_on_needs_reply"] = (
            notify_on_needs_reply.lower() in ("true", "1", "yes")
        )

    # Validate and return
    try:
        return Config(**config_dict)
    except Exception as e:
        raise ValueError(f"Invalid configuration: {e}") from e
