"""Main daemon orchestrating email agent operations."""

import logging
import os
import signal
import sys
import time
from pathlib import Path

from emailagent.config import Config
from emailagent.gmail.client import GmailClient
from emailagent.classifier.ollama_client import OllamaClient
from emailagent.classifier.prompts import classify_email
from emailagent.classifier.categories import EmailCategory
from emailagent.actions.star_handler import star_email_if_actionable
from emailagent.actions.draft_handler import create_draft_if_needed
from emailagent.actions.notifier import RateLimitedNotifier
from emailagent.state.tracker import StateTracker

logger = logging.getLogger(__name__)


class EmailAgentDaemon:
    """
    Main daemon for the AI Email Agent.

    Orchestrates all components: Gmail API, Ollama classification, actions,
    and state tracking in a continuous event loop.
    """

    def __init__(self, config: Config):
        """
        Initialize daemon with configuration.

        Args:
            config: Application configuration object
        """
        self.config = config
        self.running = False

        # Initialize components
        self.gmail_client = GmailClient(config.gmail)
        self.ollama_client = OllamaClient(config.ollama)
        self.notifier = RateLimitedNotifier(config.notifications.rate_limit_per_minute)
        self.state_tracker = StateTracker(Path("~/.emailagent/state.db"))

        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGTERM, self.shutdown)
        signal.signal(signal.SIGINT, self.shutdown)

        logger.info("Email Agent daemon initialized")

    def shutdown(self, signum, frame):
        """
        Graceful shutdown handler for SIGTERM/SIGINT.

        Args:
            signum: Signal number
            frame: Current stack frame
        """
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False

    def should_process_email(self, email) -> bool:
        """
        Pre-filter logic: skip promotional, social, and other low-priority emails.

        Args:
            email: Email object with labels

        Returns:
            True if email should be processed, False if it should be filtered out
        """
        excluded_categories = [
            "CATEGORY_PROMOTIONS",
            "CATEGORY_SOCIAL",
            "CATEGORY_UPDATES",
            "CATEGORY_FORUMS"
        ]
        return not any(cat in email.labels for cat in excluded_categories)

    def process_email(self, email):
        """
        Process a single email through the complete pipeline.

        Pipeline stages:
        1. Classify with Ollama
        2. Star if actionable
        3. Create draft if needs reply
        4. Send notification if high-priority
        5. Mark as processed in state tracker

        Args:
            email: Email object to process
        """
        try:
            # Stage 1: Classify
            category = classify_email(email, self.ollama_client)
            if not category:
                logger.warning(f"Failed to classify email {email.id}, skipping")
                return

            logger.info(f"Email {email.id} classified as: {category.value}")

            # Stage 2: Star if actionable
            star_email_if_actionable(self.gmail_client, email.id, category)

            # Stage 3: Draft reply if needed
            create_draft_if_needed(self.gmail_client, self.ollama_client, email, category)

            # Stage 4: Notify if high-priority
            if self.config.notifications.enabled:
                should_notify = category.should_notify or (
                    category == EmailCategory.NEEDS_REPLY and
                    self.config.notifications.notify_on_needs_reply
                )
                if should_notify:
                    self.notifier.send_notification(email, category)

            # Stage 5: Mark as processed
            self.state_tracker.mark_processed(email.id, category.value)

        except Exception as e:
            logger.error(f"Error processing email {email.id}: {e}", exc_info=True)

    def run_cycle(self):
        """Execute one processing cycle: fetch and process unread emails."""
        logger.info("Starting processing cycle...")

        try:
            # Fetch unread emails
            emails = self.gmail_client.fetch_unread_emails(
                max_results=self.config.advanced.max_emails_per_cycle
            )
            logger.info(f"Fetched {len(emails)} unread emails")

            # Pre-filter and process
            processed_count = 0
            filtered_count = 0
            skipped_count = 0

            for email in emails:
                # Skip if already processed
                if self.state_tracker.is_processed(email.id):
                    skipped_count += 1
                    continue

                # Log email details for debugging
                categories = [l for l in email.labels if l.startswith("CATEGORY_")]
                logger.info(
                    f"[EMAIL] \"{email.subject}\" | from: {email.sender} | "
                    f"categories: {categories or ['PRIMARY']}"
                )

                # Pre-filter by Gmail category
                if not self.should_process_email(email):
                    filtered_count += 1
                    self.state_tracker.mark_processed(email.id, "FILTERED")
                    logger.info(f"  -> FILTERED (non-primary category)")
                    continue

                # Process email through pipeline
                logger.info(f"  -> PROCESSING with Ollama...")
                self.process_email(email)
                processed_count += 1

            logger.info(
                f"Cycle complete: processed {processed_count}, "
                f"filtered {filtered_count}, skipped {skipped_count}"
            )

        except Exception as e:
            logger.error(f"Error in processing cycle: {e}", exc_info=True)

    def run(self):
        """Main daemon loop: continuous email processing."""
        logger.info("Email Agent daemon starting...")

        # Verify Ollama is reachable
        if not self.ollama_client.check_health():
            logger.error(
                "Cannot connect to Ollama. Ensure it's running and model is pulled.\n"
                "Run: ollama pull mistral:7b"
            )
            sys.exit(1)

        # Manage PID file to prevent multiple instances
        pid_file = Path("~/.emailagent/emailagent.pid").expanduser()

        if pid_file.exists():
            # Check if process is actually running (handle stale PID files)
            try:
                existing_pid = int(pid_file.read_text().strip())
                os.kill(existing_pid, 0)  # Signal 0 checks existence without killing
                logger.error(
                    f"Another instance is running (PID {existing_pid}). "
                    "Stop it first or remove stale PID file."
                )
                sys.exit(1)
            except (OSError, ValueError):
                # Process not running, stale PID file
                logger.warning("Stale PID file found, removing")
                pid_file.unlink()

        # Write current PID
        pid_file.write_text(str(os.getpid()))
        logger.info(f"PID file created: {pid_file}")

        self.running = True

        try:
            while self.running:
                try:
                    self.run_cycle()
                except Exception as e:
                    logger.error(f"Error in processing cycle: {e}", exc_info=True)

                # Sleep for poll interval (check running flag to allow fast shutdown)
                if self.running:
                    logger.debug(f"Sleeping for {self.config.poll_interval_seconds} seconds...")
                    time.sleep(self.config.poll_interval_seconds)

        finally:
            # Cleanup PID file
            pid_file.unlink(missing_ok=True)
            logger.info("Email Agent daemon stopped.")
