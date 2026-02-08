# Implementation Plan: AI Email Agent

**Version:** 1.0
**Date:** 2026-02-07
**Status:** Ready for Development
**Reference:** PRD v1.0

---

## Table of Contents

1. [Project Structure](#1-project-structure)
2. [Dependencies](#2-dependencies)
3. [Implementation Phases](#3-implementation-phases)
4. [Module Breakdown](#4-module-breakdown)
5. [Gmail API Integration](#5-gmail-api-integration)
6. [Ollama Integration](#6-ollama-integration)
7. [Daemon Architecture](#7-daemon-architecture)
8. [Configuration Management](#8-configuration-management)
9. [Desktop Notifications](#9-desktop-notifications)
10. [Error Handling & Logging](#10-error-handling--logging)
11. [Testing Strategy](#11-testing-strategy)
12. [Risks & Mitigations](#12-risks--mitigations)

---

## 1. Project Structure

### 1.1 Directory Layout

```
emailagent/
├── src/
│   └── emailagent/
│       ├── __init__.py                 # Package initialization
│       ├── __main__.py                 # CLI entry point
│       ├── daemon.py                   # Main daemon event loop
│       ├── config.py                   # Configuration loading/validation
│       ├── gmail/
│       │   ├── __init__.py
│       │   ├── client.py               # Gmail API wrapper
│       │   ├── auth.py                 # OAuth 2.0 authentication
│       │   └── models.py               # Email data models
│       ├── classifier/
│       │   ├── __init__.py
│       │   ├── ollama_client.py        # Ollama API client
│       │   ├── prompts.py              # Prompt templates
│       │   └── categories.py           # Category definitions
│       ├── actions/
│       │   ├── __init__.py
│       │   ├── star_handler.py         # Email starring logic
│       │   ├── draft_handler.py        # Reply draft generation
│       │   └── notifier.py             # Desktop notification handler
│       ├── state/
│       │   ├── __init__.py
│       │   └── tracker.py              # Email processing state tracking
│       └── utils/
│           ├── __init__.py
│           ├── logging.py              # Logging configuration
│           └── retry.py                # Retry/backoff utilities
├── tests/
│   ├── __init__.py
│   ├── unit/
│   │   ├── test_config.py
│   │   ├── test_classifier.py
│   │   ├── test_prompts.py
│   │   └── test_state_tracker.py
│   ├── integration/
│   │   ├── test_gmail_client.py
│   │   ├── test_ollama_client.py
│   │   └── test_end_to_end.py
│   └── fixtures/
│       ├── sample_emails.json          # Test email corpus
│       └── mock_responses.json         # Mock API responses
├── config/
│   └── config.example.yaml             # Example configuration
├── docs/
│   ├── PRD.md                          # Product requirements
│   ├── IMPLEMENTATION_PLAN.md          # This document
│   ├── SETUP.md                        # Setup instructions
│   └── TROUBLESHOOTING.md              # Common issues
├── scripts/
│   ├── setup_oauth.py                  # Interactive OAuth setup helper
│   └── test_ollama.py                  # Verify Ollama connectivity
├── .gitignore
├── pyproject.toml                      # Project metadata & dependencies
├── README.md                           # User-facing documentation
└── LICENSE                             # MIT License
```

### 1.2 User Data Directory

The application will create and use `~/.emailagent/` for user-specific data:

```
~/.emailagent/
├── config.yaml                         # User configuration
├── credentials.json                    # OAuth client credentials (user-provided)
├── token.json                          # OAuth access/refresh tokens (auto-generated)
├── state.db                            # SQLite database for tracking processed emails
├── agent.log                           # Current log file
├── agent.log.1                         # Rotated logs
├── agent.log.2
└── emailagent.pid                      # PID file for daemon instance lock
```

**File Permissions:**
- `credentials.json`: `600` (owner read/write only)
- `token.json`: `600`
- `state.db`: `600`
- `config.yaml`: `644` (owner read/write, others read)
- `*.log`: `640` (owner read/write, group read)

---

## 2. Dependencies

### 2.1 Core Dependencies

```toml
[project]
name = "emailagent"
version = "1.0.0"
description = "Privacy-first AI email agent for Gmail"
requires-python = ">=3.9"

dependencies = [
    # Gmail API
    "google-auth>=2.25.0",
    "google-auth-oauthlib>=1.2.0",
    "google-auth-httplib2>=0.2.0",
    "google-api-python-client>=2.110.0",

    # Ollama client
    "requests>=2.31.0",

    # Configuration
    "pyyaml>=6.0.1",
    "pydantic>=2.5.0",              # Config validation

    # Notifications
    "plyer>=2.1.0",                 # Cross-platform notifications

    # State management
    "sqlalchemy>=2.0.23",           # For state.db

    # Utilities
    "python-dotenv>=1.0.0",         # Environment variable support
    "tenacity>=8.2.3",              # Retry/backoff logic
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4.3",
    "pytest-cov>=4.1.0",
    "pytest-mock>=3.12.0",
    "black>=23.12.0",               # Code formatting
    "ruff>=0.1.8",                  # Linting
    "mypy>=1.7.1",                  # Type checking
    "types-requests",
    "types-pyyaml",
]

[project.scripts]
emailagent = "emailagent.__main__:main"

[build-system]
requires = ["setuptools>=68.0", "wheel"]
build-backend = "setuptools.build_meta"
```

### 2.2 External Dependencies

**Required on user's system:**
1. **Python 3.9+** (ideally 3.11+)
2. **Ollama** with Mistral 7B:
   ```bash
   curl https://ollama.ai/install.sh | sh
   ollama pull mistral:7b
   ```
3. **Gmail OAuth credentials** from Google Cloud Console

**Minimum System Requirements:**
- **RAM:** 6GB (4GB for Mistral 7B + 2GB for OS/agent)
- **Disk:** 15GB (5GB for Mistral model, 10GB for OS/logs)
- **CPU:** 4 cores recommended (2 cores minimum)
- **OS:** macOS 11+, Ubuntu 20.04+, Windows 10+

---

## 3. Implementation Phases

### Phase 1: Foundation (Week 1)
**Goal:** Basic infrastructure and Gmail connectivity

**Deliverables:**
- Project structure and dependency setup
- Configuration loading and validation (`config.py`)
- Gmail OAuth authentication flow (`gmail/auth.py`)
- Basic Gmail client with fetch capability (`gmail/client.py`)
- Logging infrastructure (`utils/logging.py`)
- CLI entry point (`__main__.py`)

**Success Criteria:**
- Can authenticate with Gmail and fetch unread emails
- Configuration file is validated on startup
- Logs are written to file with rotation

**Estimated Effort:** 2-3 days

---

### Phase 2: AI Classification (Week 1-2)
**Goal:** Ollama integration and email classification

**Deliverables:**
- Ollama client with timeout/retry logic (`classifier/ollama_client.py`)
- Classification prompts (`classifier/prompts.py`)
- Category definitions and parsing (`classifier/categories.py`)
- Unit tests for classification logic

**Success Criteria:**
- Can classify 100 test emails with prompts
- Classification parsing is robust to LLM output variations
- Ollama errors are handled gracefully

**Estimated Effort:** 3-4 days

---

### Phase 3: Core Actions (Week 2)
**Goal:** Implement starring, drafting, and notifications

**Deliverables:**
- Email starring via Gmail API (`actions/star_handler.py`)
- Draft reply generation and creation (`actions/draft_handler.py`)
- Desktop notification handler (`actions/notifier.py`)
- State tracking to avoid re-processing emails (`state/tracker.py`)

**Success Criteria:**
- Actionable emails are starred correctly
- Draft replies appear in Gmail Drafts folder
- Desktop notifications appear on macOS

**Estimated Effort:** 3-4 days

---

### Phase 4: Daemon & Event Loop (Week 2-3)
**Goal:** Continuous monitoring and orchestration

**Deliverables:**
- Main event loop with polling (`daemon.py`)
- Signal handling for graceful shutdown
- PID file management to prevent multiple instances
- Pre-filtering by Gmail category
- Rate limiting and max emails per cycle

**Success Criteria:**
- Daemon runs continuously for 24+ hours without crashes
- Handles SIGTERM/SIGINT gracefully
- Processes 200+ emails correctly in one cycle

**Estimated Effort:** 3-4 days

---

### Phase 5: Testing & Hardening (Week 3)
**Goal:** Comprehensive testing and error handling

**Deliverables:**
- Unit tests for all modules (target 80%+ coverage)
- Integration tests with mocked Gmail API
- End-to-end test with 100+ sample emails
- Error recovery testing (network failures, API errors, Ollama downtime)
- Performance testing (200 emails in <30 minutes)

**Success Criteria:**
- All tests pass on macOS, Linux (Ubuntu), Windows
- Classification accuracy ≥80% on test corpus
- No memory leaks during 24-hour daemon run

**Estimated Effort:** 4-5 days

---

### Phase 6: Documentation & Polish (Week 4)
**Goal:** User-facing documentation and final refinements

**Deliverables:**
- README.md with installation and usage instructions
- SETUP.md with OAuth setup walkthrough
- TROUBLESHOOTING.md for common issues
- Example configuration file with comments
- Interactive setup script (`scripts/setup_oauth.py`)
- Code formatting, linting, type checking

**Success Criteria:**
- Non-technical user can follow setup guide and run daemon
- All documentation is clear and accurate
- Code passes `black`, `ruff`, `mypy` checks

**Estimated Effort:** 3-4 days

---

### Total Timeline: 3-4 weeks
**Critical Path:** Phase 1 → Phase 2 → Phase 3 → Phase 4 → Phase 5 → Phase 6

---

## 4. Module Breakdown

### 4.1 `emailagent/config.py`

**Responsibility:** Load, validate, and provide configuration to all modules.

**Key Classes:**
```python
class OllamaConfig(BaseModel):
    model: str = "mistral:7b"
    api_url: str = "http://localhost:11434"
    timeout_seconds: int = 30

class GmailConfig(BaseModel):
    credentials_path: Path
    token_path: Path
    scopes: List[str] = [
        "https://www.googleapis.com/auth/gmail.modify",
        "https://www.googleapis.com/auth/gmail.compose"
    ]

class NotificationConfig(BaseModel):
    enabled: bool = True
    notify_on_needs_reply: bool = False
    rate_limit_per_minute: int = 5

class LoggingConfig(BaseModel):
    level: str = "INFO"
    file_path: Path
    max_bytes: int = 10485760  # 10MB
    backup_count: int = 5

class AdvancedConfig(BaseModel):
    process_existing_unread_on_startup: bool = False
    max_emails_per_cycle: int = 50

class Config(BaseModel):
    poll_interval_seconds: int = 120
    ollama: OllamaConfig
    gmail: GmailConfig
    notifications: NotificationConfig
    logging: LoggingConfig
    advanced: AdvancedConfig

def load_config(config_path: Path) -> Config:
    """Load and validate configuration from YAML file."""
    # Apply environment variable overrides
    # Expand ~ in paths
    # Validate required fields
    pass
```

**Interactions:**
- Used by: All modules
- Dependencies: `pyyaml`, `pydantic`, `python-dotenv`

**Error Handling:**
- Invalid YAML → Clear error message with line number
- Missing required fields → List all missing fields
- Invalid paths → Resolve and validate early

---

### 4.2 `emailagent/gmail/auth.py`

**Responsibility:** Handle OAuth 2.0 authentication flow with Gmail.

**Key Functions:**
```python
def authenticate(credentials_path: Path, token_path: Path, scopes: List[str]) -> Credentials:
    """
    Authenticate with Gmail using OAuth 2.0.

    - If token.json exists and is valid, use it
    - If token is expired, refresh it
    - If no token exists, initiate OAuth flow (browser opens)
    - Store new/refreshed token to token_path with 600 permissions
    """
    pass

def ensure_credentials_secure(token_path: Path):
    """Set file permissions to 600 for token file."""
    pass
```

**Interactions:**
- Used by: `gmail/client.py`
- Dependencies: `google-auth`, `google-auth-oauthlib`

**Error Handling:**
- Missing credentials.json → Clear instructions on how to obtain from Google Cloud Console
- OAuth consent declined → Friendly message explaining need for permissions
- Token refresh failure → Re-trigger OAuth flow

---

### 4.3 `emailagent/gmail/client.py`

**Responsibility:** Wrapper around Gmail API for fetching, starring, and drafting emails.

**Key Classes:**
```python
class Email:
    id: str
    thread_id: str
    sender: str
    subject: str
    body: str  # Plain text only
    labels: List[str]
    is_unread: bool
    snippet: str

class GmailClient:
    def __init__(self, config: GmailConfig):
        """Initialize Gmail API client with OAuth credentials."""
        pass

    def fetch_unread_emails(self, max_results: int = 50) -> List[Email]:
        """Fetch unread emails from inbox."""
        # Query: "is:unread in:inbox"
        # Parse messages to Email objects
        # Extract plain text body (prefer text/plain over text/html)
        pass

    def get_email_categories(self, email_id: str) -> List[str]:
        """Get Gmail categories for an email (CATEGORY_PROMOTIONS, etc.)."""
        pass

    def star_email(self, email_id: str):
        """Add STARRED label to email. Idempotent."""
        pass

    def create_draft_reply(self, email: Email, reply_body: str):
        """Create a draft reply in the same thread."""
        # Add disclaimer prefix
        # Use thread_id for threading
        # Set In-Reply-To and References headers
        pass
```

**Interactions:**
- Used by: `daemon.py`
- Dependencies: `google-api-python-client`, `gmail/auth.py`

**Error Handling:**
- API rate limit (429) → Exponential backoff with max 5 retries
- Network errors (500, 503) → Retry with backoff
- Invalid email ID → Log warning and skip
- HTML-only emails → Parse with simple HTML-to-text conversion (strip tags)

---

### 4.4 `emailagent/classifier/ollama_client.py`

**Responsibility:** Communicate with local Ollama server for LLM inference.

**Key Classes:**
```python
class OllamaClient:
    def __init__(self, config: OllamaConfig):
        self.base_url = config.api_url
        self.model = config.model
        self.timeout = config.timeout_seconds

    def generate(self, prompt: str) -> str:
        """
        Send prompt to Ollama and return generated text.

        POST /api/generate
        {
            "model": "mistral:7b",
            "prompt": "...",
            "stream": false
        }
        """
        pass

    def check_health(self) -> bool:
        """Verify Ollama server is reachable and model is available."""
        pass
```

**Interactions:**
- Used by: `classifier/prompts.py`
- Dependencies: `requests`, `tenacity` (for retries)

**Error Handling:**
- Connection refused → Log error, return None (daemon continues)
- Timeout (>30s) → Cancel request, log warning, return None
- Invalid JSON response → Log error, return None
- Model not found → Fail daemon startup with clear error

---

### 4.5 `emailagent/classifier/prompts.py`

**Responsibility:** Prompt engineering for classification and reply drafting.

**Key Functions:**
```python
def classify_email(email: Email, ollama_client: OllamaClient) -> Optional[EmailCategory]:
    """
    Classify email using LLM.

    - Build classification prompt from template
    - Call Ollama
    - Parse response to EmailCategory enum
    - Handle ambiguous responses (default to NOT_ACTIONABLE)
    """
    pass

def draft_reply(email: Email, ollama_client: OllamaClient) -> Optional[str]:
    """
    Generate draft reply using LLM.

    - Build reply prompt from template
    - Call Ollama
    - Return reply body (without disclaimer, added later)
    """
    pass

CLASSIFICATION_PROMPT_TEMPLATE = """
You are an email classification assistant. Analyze the following email and classify it into exactly one category.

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
Category:
"""

REPLY_PROMPT_TEMPLATE = """
You are a helpful email assistant. Draft a casual, friendly reply to the following email.

Original Email:
From: {sender}
Subject: {subject}
Body: {body}

Guidelines:
- Acknowledge the sender's question or request
- Keep the tone conversational and warm
- Be concise (2-4 sentences)
- Do not commit to specific dates or make promises without hedging ("I'll check and get back to you")

Draft Reply:
"""
```

**Interactions:**
- Used by: `daemon.py`
- Dependencies: `classifier/ollama_client.py`, `classifier/categories.py`

**Error Handling:**
- Unparseable category → Default to `NOT_ACTIONABLE`, log warning
- Empty LLM response → Return None, log error
- Very long emails (>10k chars) → Truncate body to first 5k chars before prompting

---

### 4.6 `emailagent/classifier/categories.py`

**Responsibility:** Define email categories and parsing logic.

**Key Classes:**
```python
from enum import Enum

class EmailCategory(Enum):
    NEEDS_REPLY = "Needs Reply"
    BILL_TO_PAY = "Bill to Pay"
    MEETING_REQUEST = "Meeting Request"
    DEADLINE_TASK = "Deadline/Task Assigned"
    APPROVAL_NEEDED = "Approval Needed"
    NOT_ACTIONABLE = "Not Actionable"

    @property
    def is_actionable(self) -> bool:
        return self != EmailCategory.NOT_ACTIONABLE

    @property
    def should_notify(self) -> bool:
        """High-priority categories always notify."""
        return self in [
            EmailCategory.APPROVAL_NEEDED,
            EmailCategory.DEADLINE_TASK,
            EmailCategory.MEETING_REQUEST,
            EmailCategory.BILL_TO_PAY
        ]

def parse_category(llm_output: str) -> EmailCategory:
    """
    Parse LLM output to EmailCategory.

    Handles variations:
    - "Needs Reply"
    - "needs reply"
    - "Category: Needs Reply"
    - "needs_reply"

    Returns NOT_ACTIONABLE if unparseable.
    """
    pass
```

**Interactions:**
- Used by: `classifier/prompts.py`, `daemon.py`, `actions/`

---

### 4.7 `emailagent/actions/star_handler.py`

**Responsibility:** Star actionable emails in Gmail.

**Key Functions:**
```python
def star_email_if_actionable(gmail_client: GmailClient, email_id: str, category: EmailCategory):
    """Star email if category is actionable."""
    if category.is_actionable:
        gmail_client.star_email(email_id)
        logger.info(f"Starred email {email_id} (category: {category.value})")
```

**Interactions:**
- Used by: `daemon.py`
- Dependencies: `gmail/client.py`, `classifier/categories.py`

---

### 4.8 `emailagent/actions/draft_handler.py`

**Responsibility:** Generate and create draft replies.

**Key Functions:**
```python
def create_draft_if_needed(
    gmail_client: GmailClient,
    ollama_client: OllamaClient,
    email: Email,
    category: EmailCategory
):
    """Create draft reply if category is NEEDS_REPLY."""
    if category == EmailCategory.NEEDS_REPLY:
        reply_body = draft_reply(email, ollama_client)
        if reply_body:
            disclaimer = "[Auto-drafted by AI Email Agent - please review before sending]\n\n"
            full_reply = disclaimer + reply_body
            gmail_client.create_draft_reply(email, full_reply)
            logger.info(f"Created draft for email {email.id}")
        else:
            logger.warning(f"Failed to generate draft for email {email.id}")
```

**Interactions:**
- Used by: `daemon.py`
- Dependencies: `gmail/client.py`, `classifier/prompts.py`

---

### 4.9 `emailagent/actions/notifier.py`

**Responsibility:** Send cross-platform desktop notifications.

**Key Classes:**
```python
from plyer import notification
from datetime import datetime, timedelta

class RateLimitedNotifier:
    def __init__(self, rate_limit_per_minute: int = 5):
        self.rate_limit = rate_limit_per_minute
        self.notification_times = []  # List of timestamps

    def can_send_notification(self) -> bool:
        """Check if we're within rate limit."""
        now = datetime.now()
        cutoff = now - timedelta(minutes=1)
        self.notification_times = [t for t in self.notification_times if t > cutoff]
        return len(self.notification_times) < self.rate_limit

    def send_notification(self, email: Email, category: EmailCategory):
        """Send desktop notification for high-priority email."""
        if not self.can_send_notification():
            logger.warning("Notification rate limit exceeded, skipping")
            return

        title = f"[{category.value}] New Email"
        body = f"From: {email.sender}\nSubject: {email.subject[:60]}"

        # On macOS, clicking notification opens Gmail
        # plyer limitation: no click handler on all platforms
        # Workaround: Include link in notification body
        gmail_url = f"https://mail.google.com/mail/u/0/#inbox/{email.id}"

        notification.notify(
            title=title,
            message=body,
            timeout=10  # seconds
        )

        self.notification_times.append(datetime.now())
        logger.info(f"Sent notification for email {email.id}")
```

**Interactions:**
- Used by: `daemon.py`
- Dependencies: `plyer`

**Platform Notes:**
- **macOS:** Uses `osascript` (AppleScript) via plyer
- **Linux:** Uses `notify-send` (requires `libnotify`)
- **Windows:** Uses `win10toast` via plyer

---

### 4.10 `emailagent/state/tracker.py`

**Responsibility:** Track which emails have been processed to avoid duplicates.

**Key Classes:**
```python
from sqlalchemy import create_engine, Column, String, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

Base = declarative_base()

class ProcessedEmail(Base):
    __tablename__ = 'processed_emails'

    email_id = Column(String, primary_key=True)
    processed_at = Column(DateTime, default=datetime.utcnow)
    category = Column(String)

class StateTracker:
    def __init__(self, db_path: Path):
        self.engine = create_engine(f'sqlite:///{db_path}')
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def is_processed(self, email_id: str) -> bool:
        """Check if email has already been processed."""
        session = self.Session()
        result = session.query(ProcessedEmail).filter_by(email_id=email_id).first()
        session.close()
        return result is not None

    def mark_processed(self, email_id: str, category: str):
        """Mark email as processed."""
        session = self.Session()
        session.add(ProcessedEmail(email_id=email_id, category=category))
        session.commit()
        session.close()

    def cleanup_old_entries(self, days: int = 30):
        """Remove entries older than N days to prevent unbounded growth."""
        cutoff = datetime.utcnow() - timedelta(days=days)
        session = self.Session()
        session.query(ProcessedEmail).filter(ProcessedEmail.processed_at < cutoff).delete()
        session.commit()
        session.close()
```

**Interactions:**
- Used by: `daemon.py`
- Dependencies: `sqlalchemy`

**Design Note:** SQLite is sufficient for single-user tracking. Database size will be ~1KB per 100 emails, so 1 year of 200 emails/day = ~730KB.

---

### 4.11 `emailagent/daemon.py`

**Responsibility:** Main event loop orchestrating all components.

**Key Functions:**
```python
import signal
import sys
from pathlib import Path

class EmailAgentDaemon:
    def __init__(self, config: Config):
        self.config = config
        self.running = False
        self.gmail_client = GmailClient(config.gmail)
        self.ollama_client = OllamaClient(config.ollama)
        self.notifier = RateLimitedNotifier(config.notifications.rate_limit_per_minute)
        self.state_tracker = StateTracker(Path("~/.emailagent/state.db").expanduser())

        # Register signal handlers
        signal.signal(signal.SIGTERM, self.shutdown)
        signal.signal(signal.SIGINT, self.shutdown)

    def shutdown(self, signum, frame):
        """Graceful shutdown handler."""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False

    def should_process_email(self, email: Email) -> bool:
        """Pre-filter logic: skip promotions, social, etc."""
        excluded_categories = [
            "CATEGORY_PROMOTIONS",
            "CATEGORY_SOCIAL",
            "CATEGORY_UPDATES",
            "CATEGORY_FORUMS"
        ]
        return not any(cat in email.labels for cat in excluded_categories)

    def process_email(self, email: Email):
        """Process a single email through the pipeline."""
        # 1. Classify
        category = classify_email(email, self.ollama_client)
        if not category:
            logger.warning(f"Failed to classify email {email.id}, skipping")
            return

        logger.info(f"Email {email.id} classified as: {category.value}")

        # 2. Star if actionable
        star_email_if_actionable(self.gmail_client, email.id, category)

        # 3. Draft reply if needed
        create_draft_if_needed(self.gmail_client, self.ollama_client, email, category)

        # 4. Notify if high-priority
        if self.config.notifications.enabled:
            should_notify = category.should_notify or (
                category == EmailCategory.NEEDS_REPLY and
                self.config.notifications.notify_on_needs_reply
            )
            if should_notify:
                self.notifier.send_notification(email, category)

        # 5. Mark as processed
        self.state_tracker.mark_processed(email.id, category.value)

    def run_cycle(self):
        """Execute one processing cycle."""
        logger.info("Starting processing cycle...")

        # Fetch unread emails
        emails = self.gmail_client.fetch_unread_emails(
            max_results=self.config.advanced.max_emails_per_cycle
        )
        logger.info(f"Fetched {len(emails)} unread emails")

        # Pre-filter and process
        processed_count = 0
        filtered_count = 0

        for email in emails:
            # Skip if already processed
            if self.state_tracker.is_processed(email.id):
                continue

            # Pre-filter by Gmail category
            if not self.should_process_email(email):
                filtered_count += 1
                self.state_tracker.mark_processed(email.id, "FILTERED")
                continue

            # Process email
            try:
                self.process_email(email)
                processed_count += 1
            except Exception as e:
                logger.error(f"Error processing email {email.id}: {e}", exc_info=True)
                # Continue processing other emails

        logger.info(f"Cycle complete: processed {processed_count}, filtered {filtered_count}")

    def run(self):
        """Main daemon loop."""
        logger.info("Email Agent daemon starting...")

        # Verify Ollama is reachable
        if not self.ollama_client.check_health():
            logger.error("Cannot connect to Ollama. Ensure it's running and model is pulled.")
            sys.exit(1)

        # Create PID file
        pid_file = Path("~/.emailagent/emailagent.pid").expanduser()
        if pid_file.exists():
            logger.error("PID file exists. Is another instance running?")
            sys.exit(1)

        pid_file.write_text(str(os.getpid()))

        self.running = True

        try:
            while self.running:
                try:
                    self.run_cycle()
                except Exception as e:
                    logger.error(f"Error in processing cycle: {e}", exc_info=True)

                # Sleep for poll interval
                if self.running:
                    logger.debug(f"Sleeping for {self.config.poll_interval_seconds} seconds...")
                    time.sleep(self.config.poll_interval_seconds)

        finally:
            # Cleanup
            pid_file.unlink(missing_ok=True)
            logger.info("Email Agent daemon stopped.")
```

**Interactions:**
- Uses: All modules
- Entry point: `__main__.py`

---

### 4.12 `emailagent/__main__.py`

**Responsibility:** CLI entry point and argument parsing.

**Key Functions:**
```python
import argparse
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(
        description="AI Email Agent - Privacy-first email automation"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("~/.emailagent/config.yaml").expanduser(),
        help="Path to configuration file"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable DEBUG logging"
    )
    parser.add_argument(
        "--version",
        action="version",
        version="emailagent 1.0.0"
    )

    args = parser.parse_args()

    # Load configuration
    try:
        config = load_config(args.config)
    except Exception as e:
        print(f"Error loading configuration: {e}", file=sys.stderr)
        sys.exit(1)

    # Override log level if --verbose
    if args.verbose:
        config.logging.level = "DEBUG"

    # Setup logging
    setup_logging(config.logging)

    # Run daemon
    daemon = EmailAgentDaemon(config)
    daemon.run()

if __name__ == "__main__":
    main()
```

---

### 4.13 `emailagent/utils/logging.py`

**Responsibility:** Configure logging with rotation and privacy-safe formatting.

**Key Functions:**
```python
import logging
from logging.handlers import RotatingFileHandler

def setup_logging(config: LoggingConfig):
    """Configure application logging."""
    log_file = config.file_path.expanduser()
    log_file.parent.mkdir(parents=True, exist_ok=True)

    # Create formatter with privacy redaction
    formatter = PrivacyFormatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # File handler with rotation
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=config.max_bytes,
        backupCount=config.backup_count
    )
    file_handler.setFormatter(formatter)

    # Console handler (stderr)
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setFormatter(formatter)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(config.level)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

class PrivacyFormatter(logging.Formatter):
    """Custom formatter that redacts sensitive information."""

    REDACT_PATTERNS = [
        (r'"access_token":\s*"[^"]*"', '"access_token": "[REDACTED]"'),
        (r'"refresh_token":\s*"[^"]*"', '"refresh_token": "[REDACTED]"'),
        # Add more patterns as needed
    ]

    def format(self, record):
        message = super().format(record)
        for pattern, replacement in self.REDACT_PATTERNS:
            message = re.sub(pattern, replacement, message)
        return message
```

---

### 4.14 `emailagent/utils/retry.py`

**Responsibility:** Retry logic with exponential backoff for API calls.

**Key Functions:**
```python
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)
from requests.exceptions import RequestException

def gmail_retry():
    """Retry decorator for Gmail API calls."""
    return retry(
        retry=retry_if_exception_type((RequestException, GoogleAPIError)),
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=1, min=2, max=60),
        reraise=True
    )

# Usage:
# @gmail_retry()
# def fetch_emails(...):
#     ...
```

---

## 5. Gmail API Integration

### 5.1 OAuth 2.0 Setup Steps

**Prerequisites:**
1. Create Google Cloud project at https://console.cloud.google.com
2. Enable Gmail API for the project
3. Create OAuth 2.0 credentials (Desktop app type)
4. Download `credentials.json`

**User Setup Flow:**
1. User places `credentials.json` in `~/.emailagent/`
2. User runs `emailagent` for the first time
3. Agent opens browser to Google OAuth consent page
4. User logs in and grants permissions
5. Google redirects to localhost with auth code
6. Agent exchanges auth code for access + refresh tokens
7. Agent saves tokens to `~/.emailagent/token.json` (mode 600)

**Token Refresh:**
- Access tokens expire after 1 hour
- Agent automatically refreshes using refresh token
- Refresh tokens are long-lived (no expiration if app is in production)
- If refresh fails, agent logs error and exits (user must re-authenticate)

### 5.2 Required API Scopes

```python
SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",   # Read, star emails
    "https://www.googleapis.com/auth/gmail.compose"   # Create drafts
]
```

**Why not `gmail.readonly`?** We need to star emails and create drafts, which require modify/compose permissions.

### 5.3 Gmail API Operations

**Fetch Unread Emails:**
```python
# Query: "is:unread in:inbox"
service.users().messages().list(
    userId='me',
    q='is:unread in:inbox',
    maxResults=50
).execute()

# Then fetch full message for each ID
service.users().messages().get(
    userId='me',
    id=message_id,
    format='full'
).execute()
```

**Extract Plain Text Body:**
- Gmail messages are MIME multipart
- Prefer `text/plain` parts over `text/html`
- If only HTML exists, use simple regex to strip tags: `re.sub(r'<[^>]+>', '', html_body)`

**Get Gmail Categories:**
```python
# Labels contain category information
message['labelIds']  # e.g., ['INBOX', 'CATEGORY_PROMOTIONS', 'UNREAD']
```

**Star Email:**
```python
service.users().messages().modify(
    userId='me',
    id=email_id,
    body={'addLabelIds': ['STARRED']}
).execute()
```

**Create Draft Reply:**
```python
from email.mime.text import MIMEText
import base64

# Create MIME message
message = MIMEText(reply_body)
message['to'] = original_email.sender
message['subject'] = f"Re: {original_email.subject}"
message['In-Reply-To'] = original_email.message_id  # For threading
message['References'] = original_email.message_id

# Encode
raw = base64.urlsafe_b64encode(message.as_bytes()).decode()

# Create draft
service.users().drafts().create(
    userId='me',
    body={
        'message': {
            'raw': raw,
            'threadId': original_email.thread_id  # Key for threading
        }
    }
).execute()
```

### 5.4 Rate Limiting

**Gmail API Quotas:**
- 250 quota units/user/second
- 1 billion units/day (effectively unlimited for single user)

**Quota Costs:**
- `messages.list`: 5 units
- `messages.get`: 5 units
- `messages.modify`: 5 units
- `drafts.create`: 10 units

**Expected Daily Usage (200 emails):**
- 720 polls/day (120s interval) × 5 units = 3,600 units
- 200 `messages.get` × 5 units = 1,000 units
- 100 `messages.modify` (stars) × 5 units = 500 units
- 30 `drafts.create` × 10 units = 300 units
- **Total: ~5,400 units/day** (0.0005% of daily limit)

**Implementation:**
- No explicit rate limiting needed (we're well under limits)
- Implement exponential backoff on 429 errors (using `tenacity`)

---

## 6. Ollama Integration

### 6.1 API Communication

**Ollama API Endpoint:** `http://localhost:11434/api/generate`

**Request Format:**
```python
import requests

def generate_text(prompt: str, model: str = "mistral:7b", timeout: int = 30) -> str:
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": model,
            "prompt": prompt,
            "stream": False  # Get full response at once
        },
        timeout=timeout
    )
    response.raise_for_status()
    return response.json()['response']
```

**Response Format:**
```json
{
  "model": "mistral:7b",
  "created_at": "2026-02-07T10:30:00Z",
  "response": "Needs Reply",
  "done": true
}
```

### 6.2 Prompt Engineering Strategy

**Classification Prompt:**
- **Structure:** System instruction + categories + email content + output format
- **Output format:** Single line with category name only (no explanation)
- **Consistency:** Always use exact category names to simplify parsing
- **Edge case handling:** If LLM returns invalid category, default to "Not Actionable"

**Reply Draft Prompt:**
- **Tone:** Explicitly request "casual and friendly" to avoid formal/robotic language
- **Length:** Constrain to 2-4 sentences to avoid verbose drafts
- **Safety:** Include hedging instructions ("don't commit to dates") to prevent over-promising
- **Context:** Include full original email for context

**Prompt Iteration Strategy:**
1. Start with templates in Phase 2
2. Test on 100+ sample emails
3. Identify failure modes (e.g., always classifies newsletters as "Needs Reply")
4. Refine prompts with negative examples and constraints
5. Re-test and measure accuracy

### 6.3 Error Handling

**Connection Refused:**
```python
try:
    response = requests.post(...)
except requests.ConnectionError:
    logger.error("Cannot connect to Ollama. Is it running?")
    return None  # Skip email, continue processing others
```

**Timeout:**
```python
try:
    response = requests.post(..., timeout=30)
except requests.Timeout:
    logger.warning(f"Ollama request timed out after 30s for email {email_id}")
    return None
```

**Invalid Response:**
```python
try:
    category_text = response.json()['response'].strip()
    category = parse_category(category_text)
except (KeyError, ValueError) as e:
    logger.error(f"Invalid Ollama response: {e}")
    return EmailCategory.NOT_ACTIONABLE  # Conservative default
```

### 6.4 Performance Optimization

**Expected Latency:**
- Mistral 7B on mid-tier hardware: 2-10 seconds per email
- Depends on prompt length and generation length
- Classification (short output): ~2-5 seconds
- Reply drafting (longer output): ~5-10 seconds

**Optimization Strategies:**
1. **Truncate long emails:** Limit body to first 5,000 characters
2. **Sequential processing:** Process one email at a time (no parallel LLM calls to avoid overloading Ollama)
3. **Future:** Consider batching multiple classifications into one prompt (if accuracy remains high)

**Target:** Process 200 emails in <30 minutes = 9 seconds per email on average (achievable)

---

## 7. Daemon Architecture

### 7.1 Event Loop Design

**Main Loop Structure:**
```
while running:
    try:
        # 1. Fetch emails
        emails = gmail_client.fetch_unread_emails(max_results=50)

        # 2. Filter and process
        for email in emails:
            if state_tracker.is_processed(email.id):
                continue

            if not should_process_email(email):  # Pre-filter
                state_tracker.mark_processed(email.id, "FILTERED")
                continue

            # 3. Classify
            category = classify_email(email, ollama_client)

            # 4. Take actions
            star_email_if_actionable(gmail_client, email.id, category)
            create_draft_if_needed(gmail_client, ollama_client, email, category)
            notify_if_needed(notifier, email, category)

            # 5. Mark processed
            state_tracker.mark_processed(email.id, category.value)

    except Exception as e:
        logger.error(f"Error in cycle: {e}", exc_info=True)

    # 6. Sleep
    time.sleep(poll_interval_seconds)
```

### 7.2 Graceful Shutdown

**Signal Handling:**
```python
import signal

def shutdown_handler(signum, frame):
    global running
    logger.info(f"Received signal {signum}, shutting down after current cycle...")
    running = False

signal.signal(signal.SIGTERM, shutdown_handler)
signal.signal(signal.SIGINT, shutdown_handler)  # Ctrl+C
```

**Shutdown Behavior:**
- On SIGTERM/SIGINT, set `running = False`
- Current processing cycle completes
- No new cycle starts
- PID file is deleted
- Logs "Daemon stopped"

### 7.3 Error Recovery

**Strategy:** Fail gracefully, log errors, continue processing other emails

**Error Categories:**

1. **Network Errors (Gmail API):**
   - Retry with exponential backoff (5 attempts)
   - If all retries fail, skip current cycle and wait for next poll

2. **Ollama Errors:**
   - Connection refused → Skip email, log error, continue
   - Timeout → Skip email, log warning, continue
   - Invalid response → Use default category (NOT_ACTIONABLE), log warning

3. **File System Errors:**
   - Cannot write to logs → Print to stderr, continue
   - Cannot write to state.db → Log error, skip email (avoid re-processing)

4. **Unexpected Exceptions:**
   - Catch at cycle level, log with `exc_info=True`, continue to next cycle

**No Automatic Restart:** Daemon does not auto-restart on crash. User should use systemd, launchd, or supervisord for automatic restarts.

### 7.4 State Tracking (Avoiding Re-processing)

**Problem:** Agent must not re-process the same email on every cycle.

**Solution:** SQLite database tracking processed email IDs.

**Schema:**
```sql
CREATE TABLE processed_emails (
    email_id TEXT PRIMARY KEY,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    category TEXT
);
```

**Cleanup:** Periodically delete entries older than 30 days to prevent unbounded growth.

**Edge Case:** What if user marks email as unread after processing?
- Email will be re-fetched by Gmail API
- State tracker sees it was already processed
- Email is skipped

**Future Enhancement:** Add `--reprocess` flag to clear state and re-process all unread emails.

### 7.5 PID File Management

**Purpose:** Prevent multiple daemon instances from running simultaneously.

**Implementation:**
```python
import os

pid_file = Path("~/.emailagent/emailagent.pid").expanduser()

# On startup
if pid_file.exists():
    existing_pid = int(pid_file.read_text())
    # Check if process is actually running
    try:
        os.kill(existing_pid, 0)  # Signal 0 checks existence
        logger.error(f"Another instance is running (PID {existing_pid})")
        sys.exit(1)
    except OSError:
        # Process not running, stale PID file
        logger.warning("Stale PID file found, removing")
        pid_file.unlink()

pid_file.write_text(str(os.getpid()))

# On shutdown
pid_file.unlink(missing_ok=True)
```

---

## 8. Configuration Management

### 8.1 Configuration File Format

**Location:** `~/.emailagent/config.yaml` (default)

**Example:**
```yaml
# Email Agent Configuration

# How often to check for new emails (seconds)
poll_interval_seconds: 120

# Ollama LLM settings
ollama:
  model: "mistral:7b"
  api_url: "http://localhost:11434"
  timeout_seconds: 30

# Gmail API settings
gmail:
  credentials_path: "~/.emailagent/credentials.json"
  token_path: "~/.emailagent/token.json"

# Desktop notification settings
notifications:
  enabled: true
  notify_on_needs_reply: false  # Set true to get notified for all "Needs Reply" emails
  rate_limit_per_minute: 5

# Logging settings
logging:
  level: "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
  file_path: "~/.emailagent/agent.log"
  max_bytes: 10485760  # 10MB
  backup_count: 5

# Advanced settings
advanced:
  process_existing_unread_on_startup: false
  max_emails_per_cycle: 50
```

### 8.2 Validation

**Validation Rules (using Pydantic):**
- `poll_interval_seconds`: Must be ≥30 (avoid excessive API calls)
- `ollama.model`: Non-empty string
- `gmail.credentials_path`: File must exist
- `logging.level`: Must be valid Python log level
- `notifications.rate_limit_per_minute`: Must be ≥1

**Validation Timing:** On daemon startup (fail fast)

**Error Messages:**
```
Error loading configuration: Invalid poll_interval_seconds: 10 (must be ≥30)
Error loading configuration: gmail.credentials_path does not exist: /path/to/credentials.json
```

### 8.3 Environment Variable Overrides

**Supported Variables:**
- `EMAIL_AGENT_POLL_INTERVAL`
- `EMAIL_AGENT_OLLAMA_MODEL`
- `EMAIL_AGENT_LOG_LEVEL`
- `EMAIL_AGENT_NOTIFY_ON_NEEDS_REPLY` (true/false)

**Precedence:** Environment variables > config file > defaults

**Implementation:**
```python
import os

def load_config(config_path: Path) -> Config:
    # Load from YAML
    config_dict = yaml.safe_load(config_path.read_text())

    # Apply environment variable overrides
    if poll_interval := os.getenv("EMAIL_AGENT_POLL_INTERVAL"):
        config_dict['poll_interval_seconds'] = int(poll_interval)

    if model := os.getenv("EMAIL_AGENT_OLLAMA_MODEL"):
        config_dict['ollama']['model'] = model

    # ... more overrides ...

    # Validate with Pydantic
    return Config(**config_dict)
```

---

## 9. Desktop Notifications

### 9.1 Cross-Platform Approach

**Library:** `plyer` (abstraction over platform-specific notification systems)

**Platform Support:**
- **macOS:** Uses `osascript` (AppleScript) to trigger native notifications
- **Linux:** Uses `notify-send` (requires `libnotify-bin` package)
- **Windows:** Uses `win10toast` for Windows 10+ toast notifications

### 9.2 macOS Implementation (Primary Target)

**Notification Format:**
```python
from plyer import notification

notification.notify(
    title="[Approval Needed] New Email",
    message="From: john@example.com\nSubject: Please approve Q4 budget proposal",
    app_name="Email Agent",
    timeout=10  # seconds
)
```

**macOS Notification Center Integration:**
- Notifications appear in Notification Center
- User can click to dismiss or interact
- **Limitation:** `plyer` does not support click handlers on macOS

**Workaround for Click Handler:**
- Include Gmail link in notification body (not ideal for macOS notifications)
- Future enhancement: Use `pync` (macOS-specific library) to add click handler

### 9.3 Rate Limiting

**Implementation:** Token bucket algorithm (simplified)

```python
from datetime import datetime, timedelta

class RateLimitedNotifier:
    def __init__(self, rate_limit_per_minute: int = 5):
        self.rate_limit = rate_limit_per_minute
        self.notification_times = []

    def can_send_notification(self) -> bool:
        now = datetime.now()
        cutoff = now - timedelta(minutes=1)
        # Remove notifications older than 1 minute
        self.notification_times = [t for t in self.notification_times if t > cutoff]
        return len(self.notification_times) < self.rate_limit
```

**Behavior:**
- If rate limit exceeded, log warning and skip notification
- Email is still processed (starred, drafted) even if notification is skipped

---

## 10. Error Handling & Logging

### 10.1 Error Handling Strategy

**Principle:** Errors should never crash the daemon. Log and continue.

**Error Handling Tiers:**

1. **Critical Errors (Daemon Exits):**
   - Cannot load configuration
   - Cannot connect to Ollama on startup
   - Gmail OAuth token invalid and cannot refresh
   - Another daemon instance is running (PID file conflict)

2. **Recoverable Errors (Log and Skip):**
   - Gmail API network error → Retry, then skip cycle
   - Ollama timeout on single email → Skip email, continue
   - Cannot send notification → Log warning, continue

3. **Expected Errors (Log Debug/Info):**
   - No unread emails fetched (info)
   - Email already processed (debug)

**Implementation Pattern:**
```python
try:
    risky_operation()
except SpecificError as e:
    logger.error(f"Specific error occurred: {e}")
    # Continue execution
except Exception as e:
    logger.error(f"Unexpected error: {e}", exc_info=True)
    # Log full traceback, continue
```

### 10.2 Logging Levels

**Level Usage:**
- **DEBUG:** Verbose details (every email ID, category, API response)
- **INFO:** Normal operation (daemon start/stop, cycle summary, actions taken)
- **WARNING:** Unexpected but handled (Ollama timeout, rate limit hit)
- **ERROR:** Failures (cannot classify email, API error after retries)
- **CRITICAL:** Fatal failures (cannot connect to Ollama on startup)

**Default Level:** INFO

### 10.3 Privacy-Safe Logging

**Sensitive Data to Exclude:**
- Email body content
- OAuth access tokens, refresh tokens
- Full email headers (may contain IP addresses)

**Safe to Log:**
- Email IDs (opaque strings)
- Sender email address (metadata, not content)
- Subject line (truncated to 50 chars)
- Classification category
- Counts and statistics

**Redaction Implementation:**
```python
class PrivacyFormatter(logging.Formatter):
    REDACT_PATTERNS = [
        (r'"access_token":\s*"[^"]*"', '"access_token": "[REDACTED]"'),
        (r'"refresh_token":\s*"[^"]*"', '"refresh_token": "[REDACTED]"'),
    ]

    def format(self, record):
        message = super().format(record)
        for pattern, replacement in self.REDACT_PATTERNS:
            message = re.sub(pattern, replacement, message)
        return message
```

### 10.4 Log Rotation

**Configuration:**
- Max file size: 10MB
- Backup count: 5
- Total max disk usage: 50MB (10MB × 5)

**Implementation:**
```python
from logging.handlers import RotatingFileHandler

handler = RotatingFileHandler(
    log_file_path,
    maxBytes=10_485_760,  # 10MB
    backupCount=5
)
```

**Log Files:**
```
~/.emailagent/
├── agent.log       # Current
├── agent.log.1     # Previous
├── agent.log.2
├── agent.log.3
├── agent.log.4
└── agent.log.5     # Oldest, deleted when new rotation occurs
```

---

## 11. Testing Strategy

### 11.1 Unit Tests

**Coverage Target:** 80%+ for core logic modules

**Test Files:**
- `tests/unit/test_config.py` — Configuration loading, validation, env overrides
- `tests/unit/test_classifier.py` — Category parsing, prompt generation
- `tests/unit/test_state_tracker.py` — Email tracking, cleanup
- `tests/unit/test_notifier.py` — Rate limiting logic
- `tests/unit/test_retry.py` — Exponential backoff behavior

**Example Test:**
```python
# tests/unit/test_classifier.py
import pytest
from emailagent.classifier.categories import parse_category, EmailCategory

def test_parse_category_exact_match():
    assert parse_category("Needs Reply") == EmailCategory.NEEDS_REPLY

def test_parse_category_case_insensitive():
    assert parse_category("needs reply") == EmailCategory.NEEDS_REPLY

def test_parse_category_with_prefix():
    assert parse_category("Category: Needs Reply") == EmailCategory.NEEDS_REPLY

def test_parse_category_invalid():
    assert parse_category("Unknown Category") == EmailCategory.NOT_ACTIONABLE

def test_parse_category_empty():
    assert parse_category("") == EmailCategory.NOT_ACTIONABLE
```

**Mocking:**
- Use `pytest-mock` for mocking external dependencies (Gmail API, Ollama API)
- Mock file system operations for state tracker tests

### 11.2 Integration Tests

**Test Files:**
- `tests/integration/test_gmail_client.py` — Gmail API interactions (requires test credentials)
- `tests/integration/test_ollama_client.py` — Ollama API connectivity (requires local Ollama)
- `tests/integration/test_end_to_end.py` — Full pipeline with mocked APIs

**Gmail API Testing:**
- Use a dedicated test Gmail account
- Mock API responses with `unittest.mock` or `responses` library
- Test OAuth flow with pre-generated test token

**Ollama Testing:**
- Requires Ollama running locally
- Use small/fast model for CI (e.g., `tinyllama`)
- Test classification and reply generation with known inputs

**Example Integration Test:**
```python
# tests/integration/test_ollama_client.py
import pytest
from emailagent.classifier.ollama_client import OllamaClient
from emailagent.config import OllamaConfig

@pytest.fixture
def ollama_client():
    config = OllamaConfig(model="mistral:7b", api_url="http://localhost:11434")
    return OllamaClient(config)

def test_ollama_health_check(ollama_client):
    assert ollama_client.check_health() is True

def test_ollama_generate(ollama_client):
    response = ollama_client.generate("Classify this: Please approve the budget.")
    assert response is not None
    assert len(response) > 0
```

### 11.3 End-to-End Test

**Scenario:** Process 100 diverse test emails through full pipeline

**Test Corpus:** (`tests/fixtures/sample_emails.json`)
- 10 "Needs Reply" emails
- 10 "Bill to Pay" emails
- 10 "Meeting Request" emails
- 10 "Deadline/Task Assigned" emails
- 10 "Approval Needed" emails
- 50 "Not Actionable" emails (newsletters, confirmations)

**Test Steps:**
1. Mock Gmail API to return test corpus
2. Run daemon for one cycle
3. Verify:
   - Correct number of emails processed
   - Correct classifications (≥80% accuracy)
   - Actionable emails starred
   - "Needs Reply" emails have drafts
   - Notifications sent for high-priority emails

**Implementation:**
```python
# tests/integration/test_end_to_end.py
import pytest
from unittest.mock import MagicMock
from emailagent.daemon import EmailAgentDaemon

def test_full_pipeline_with_test_corpus(mock_gmail_client, mock_ollama_client):
    # Load test emails
    test_emails = load_fixture("sample_emails.json")

    # Mock Gmail client to return test emails
    mock_gmail_client.fetch_unread_emails.return_value = test_emails

    # Mock Ollama to return correct classifications
    mock_ollama_client.generate.side_effect = lambda prompt: classify_from_fixture(prompt)

    # Run one cycle
    daemon = EmailAgentDaemon(test_config)
    daemon.gmail_client = mock_gmail_client
    daemon.ollama_client = mock_ollama_client
    daemon.run_cycle()

    # Assertions
    assert mock_gmail_client.star_email.call_count == 50  # 50 actionable emails
    assert mock_gmail_client.create_draft_reply.call_count == 10  # 10 "Needs Reply"
    # ... more assertions
```

### 11.4 Performance Testing

**Goal:** Verify 200 emails processed in <30 minutes

**Test Setup:**
- Generate 200 synthetic test emails
- Run against local Ollama with Mistral 7B
- Measure total processing time

**Success Criteria:**
- Total time <30 minutes (average <9 seconds per email)
- No memory leaks (memory usage stable over time)

**Tool:** `pytest-benchmark` or manual timing with `time.time()`

### 11.5 CI/CD Testing

**Platform:** GitHub Actions (or similar)

**Workflow:**
1. Install Python 3.9, 3.10, 3.11
2. Install dependencies
3. Run unit tests (no external dependencies)
4. Run linting (`ruff`, `black --check`)
5. Run type checking (`mypy`)
6. Generate coverage report (`pytest-cov`)

**Skipping Integration Tests in CI:**
- Integration tests requiring Ollama/Gmail are skipped in CI
- Marked with `@pytest.mark.integration`
- Run manually before release

---

## 12. Risks & Mitigations

### 12.1 Technical Risks

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| **Ollama performance too slow on user hardware** | High - User cannot process 200 emails in reasonable time | Medium | Document minimum specs (4-core CPU, 6GB RAM). Allow model swap to smaller/faster model (e.g., `tinyllama`). Provide performance benchmarking script. |
| **Classification accuracy below 80%** | High - User loses trust in system | Medium | Extensive testing with diverse email corpus. Iterative prompt engineering. Provide feedback mechanism for user to report misclassifications. |
| **Gmail API quota exceeded** | High - Agent stops processing emails | Low | Implement max_emails_per_cycle cap (50). Monitor quota usage in logs. Document quota limits in troubleshooting guide. |
| **OAuth token refresh fails** | High - Agent cannot access Gmail | Low | Graceful error with clear instructions to re-authenticate. Log detailed error message. |
| **Notification spam annoys user** | Medium - User disables notifications | Medium | Rate limiting (5/minute). Configurable notification rules. Option to disable notifications for "Needs Reply". |
| **State database corruption** | Medium - Emails re-processed | Low | Use SQLite with WAL mode (write-ahead logging). Periodic cleanup to prevent unbounded growth. Backup state.db before cleanup. |
| **Cross-platform compatibility issues** | Medium - Agent fails on Windows/Linux | Medium | Test on all platforms (macOS, Ubuntu, Windows 10). Document platform-specific setup steps (e.g., `libnotify` on Linux). |
| **Memory leak in long-running daemon** | Medium - Daemon crashes after days of uptime | Low | Monitor memory usage during testing. Use Python memory profiler. Implement periodic cleanup (e.g., clear old logs from memory). |

### 12.2 Security Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| **OAuth token theft** | High | Store tokens with 600 permissions. Document need for device security. Never log tokens. |
| **Malicious email content (XSS, injection)** | Medium | Treat email body as untrusted text. No HTML rendering. Sanitize before sending to LLM (strip control characters). |
| **LLM hallucination in draft replies** | Medium | Prepend disclaimer to all drafts. User must review before sending. Avoid committing to dates/promises in prompt. |
| **Unintended email modification** | High | Agent only stars and drafts (no deletion, archiving). Use read-modify scopes (not full access). Test thoroughly. |

### 12.3 User Experience Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| **Setup process too complex** | High - User abandons tool | Provide interactive setup script (`scripts/setup_oauth.py`). Detailed SETUP.md with screenshots. Video walkthrough (future). |
| **False positives (starring non-actionable emails)** | Medium - User ignores starred emails | Iterative prompt engineering. Provide unstar mechanism (manual). Document classification logic. |
| **False negatives (missing actionable emails)** | High - User misses important email | Conservative classification (when ambiguous, default to actionable). Provide debug mode to see all classifications. |
| **Daemon crashes silently** | High - User thinks it's running but it's not | Log daemon start/stop. Provide systemd/launchd service files for auto-restart. Add health check endpoint (future). |

### 12.4 Privacy Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| **Email content logged** | High - Privacy violation | Implement `PrivacyFormatter` to redact content. Never log email body. Audit logs before release. |
| **Telemetry added without consent** | High - Trust violation | No telemetry in v1.0. Clearly document no-telemetry policy. Open-source code for transparency. |
| **Ollama model sends data to cloud** | High - Privacy violation | Document that Ollama is fully local. Verify network traffic during testing. |

### 12.5 Mitigation Summary

**Key Mitigations to Implement:**
1. Comprehensive testing (unit, integration, e2e) before release
2. Detailed documentation (SETUP.md, TROUBLESHOOTING.md)
3. Privacy-safe logging (redact sensitive data)
4. Graceful error handling (daemon never crashes)
5. Conservative classification defaults (reduce false negatives)
6. Rate limiting and quota management
7. Secure file permissions for credentials
8. Cross-platform testing (macOS, Linux, Windows)

---

## Appendix A: File Permissions Security

**Critical Files:**
```bash
# User data directory
chmod 700 ~/.emailagent

# Credentials and tokens
chmod 600 ~/.emailagent/credentials.json
chmod 600 ~/.emailagent/token.json
chmod 600 ~/.emailagent/state.db

# Logs (readable by group for debugging)
chmod 640 ~/.emailagent/agent.log

# Config (readable by others OK)
chmod 644 ~/.emailagent/config.yaml
```

**Implementation:**
```python
import os
from pathlib import Path

def ensure_secure_permissions(file_path: Path):
    """Set file permissions to 600 (owner read/write only)."""
    os.chmod(file_path, 0o600)
```

---

## Appendix B: Sample Email Test Cases

**Test Email 1: Needs Reply**
```
From: john@example.com
Subject: Quick question about the proposal
Body: Hey, can you send me the Q4 proposal when you get a chance? Thanks!
Expected Category: Needs Reply
```

**Test Email 2: Bill to Pay**
```
From: billing@netflix.com
Subject: Your Netflix bill is ready
Body: Your monthly Netflix subscription of $15.99 is due on Feb 10, 2026.
Expected Category: Bill to Pay
```

**Test Email 3: Meeting Request**
```
From: sarah@company.com
Subject: Can we schedule a call this week?
Body: Hi, I'd love to chat about the new project. Are you available Thursday afternoon?
Expected Category: Meeting Request
```

**Test Email 4: Deadline/Task Assigned**
```
From: boss@company.com
Subject: Action needed: Finish report by Friday
Body: Please have the quarterly report ready by Friday EOD. Let me know if you need help.
Expected Category: Deadline/Task Assigned
```

**Test Email 5: Approval Needed**
```
From: finance@company.com
Subject: Please approve expense report
Body: Your approval is required for expense report #12345. Total: $450.
Expected Category: Approval Needed
```

**Test Email 6: Not Actionable**
```
From: newsletter@techcrunch.com
Subject: This week in tech
Body: Here are the top tech stories this week... [newsletter content]
Expected Category: Not Actionable
```

---

## Appendix C: Development Checklist

**Phase 1: Foundation**
- [ ] Create project structure
- [ ] Setup `pyproject.toml` with dependencies
- [ ] Implement `config.py` with Pydantic validation
- [ ] Implement `gmail/auth.py` OAuth flow
- [ ] Implement `gmail/client.py` basic fetch
- [ ] Implement `utils/logging.py` with rotation
- [ ] Implement `__main__.py` CLI entry point
- [ ] Test OAuth flow end-to-end
- [ ] Test configuration loading with various inputs

**Phase 2: AI Classification**
- [ ] Implement `classifier/ollama_client.py`
- [ ] Implement `classifier/prompts.py` with templates
- [ ] Implement `classifier/categories.py` enum and parser
- [ ] Test Ollama connectivity
- [ ] Test classification with 10 sample emails
- [ ] Iterate on prompts for accuracy
- [ ] Write unit tests for category parsing

**Phase 3: Core Actions**
- [ ] Implement `actions/star_handler.py`
- [ ] Implement `actions/draft_handler.py`
- [ ] Implement `actions/notifier.py` with rate limiting
- [ ] Implement `state/tracker.py` SQLite tracking
- [ ] Test starring emails in Gmail
- [ ] Test draft creation with threading
- [ ] Test desktop notifications on macOS
- [ ] Write unit tests for notifier rate limiting

**Phase 4: Daemon & Event Loop**
- [ ] Implement `daemon.py` main loop
- [ ] Implement signal handlers (SIGTERM, SIGINT)
- [ ] Implement PID file management
- [ ] Implement pre-filtering by Gmail category
- [ ] Implement max_emails_per_cycle limit
- [ ] Test daemon running for 24 hours
- [ ] Test graceful shutdown
- [ ] Test multiple instance prevention

**Phase 5: Testing & Hardening**
- [ ] Write unit tests (target 80% coverage)
- [ ] Write integration tests (Gmail, Ollama)
- [ ] Create test email corpus (100+ emails)
- [ ] Run end-to-end test
- [ ] Test error recovery (network failures, Ollama down)
- [ ] Performance test (200 emails in <30 minutes)
- [ ] Test on macOS, Linux, Windows
- [ ] Fix all bugs and edge cases

**Phase 6: Documentation & Polish**
- [ ] Write README.md with usage instructions
- [ ] Write SETUP.md with OAuth walkthrough
- [ ] Write TROUBLESHOOTING.md
- [ ] Create `config.example.yaml` with comments
- [ ] Write `scripts/setup_oauth.py` interactive helper
- [ ] Write `scripts/test_ollama.py` connectivity test
- [ ] Run `black` formatter on all code
- [ ] Run `ruff` linter and fix issues
- [ ] Run `mypy` and fix type errors
- [ ] Final review and QA

---

## Appendix D: Post-Launch Enhancements (Future)

**Priority 1 (v1.1):**
- Feedback mechanism: User can report misclassifications
- Confidence scores in classification logs
- Web dashboard for viewing agent activity

**Priority 2 (v1.2):**
- Thread-aware classification (analyze email in context)
- Custom categories (user-defined)
- Sandbox/dry-run mode (log actions without modifying Gmail)

**Priority 3 (v2.0):**
- Multi-account support
- Email provider support (Outlook, IMAP)
- Mobile notifications (via Pushover, etc.)
- Calendar integration (auto-accept meeting invites)

---

**End of Implementation Plan**
