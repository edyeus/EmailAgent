"""Email processing state tracker using SQLAlchemy and SQLite."""

import logging
from datetime import datetime, timedelta
from pathlib import Path
from sqlalchemy import create_engine, Column, String, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

logger = logging.getLogger(__name__)

Base = declarative_base()


class ProcessedEmail(Base):
    """SQLAlchemy model for tracking processed emails."""

    __tablename__ = 'processed_emails'

    email_id = Column(String, primary_key=True)
    processed_at = Column(DateTime, default=datetime.utcnow)
    category = Column(String)


class StateTracker:
    """
    Tracks which emails have been processed to avoid duplicates.

    Uses SQLite database with SQLAlchemy ORM for persistent state tracking.
    """

    def __init__(self, db_path: Path):
        """
        Initialize state tracker with database connection.

        Args:
            db_path: Path to SQLite database file
        """
        # Expand user path and ensure parent directory exists
        db_path = db_path.expanduser()
        db_path.parent.mkdir(parents=True, exist_ok=True)

        # Create engine with WAL mode for better concurrency
        self.engine = create_engine(
            f'sqlite:///{db_path}',
            connect_args={'check_same_thread': False}
        )

        # Create tables if they don't exist
        Base.metadata.create_all(self.engine)

        # Create session factory
        self.Session = sessionmaker(bind=self.engine)

        logger.info(f"Initialized state tracker with database: {db_path}")

    def is_processed(self, email_id: str) -> bool:
        """
        Check if email has already been processed.

        Args:
            email_id: Gmail email ID

        Returns:
            True if email has been processed, False otherwise
        """
        session = self.Session()
        try:
            result = session.query(ProcessedEmail).filter_by(email_id=email_id).first()
            return result is not None
        except Exception as e:
            logger.error(f"Error checking if email {email_id} is processed: {e}", exc_info=True)
            return False
        finally:
            session.close()

    def mark_processed(self, email_id: str, category: str):
        """
        Mark email as processed.

        Args:
            email_id: Gmail email ID
            category: Email category as string
        """
        session = self.Session()
        try:
            processed_email = ProcessedEmail(
                email_id=email_id,
                category=category
            )
            session.add(processed_email)
            session.commit()
            logger.debug(f"Marked email {email_id} as processed (category: {category})")
        except Exception as e:
            session.rollback()
            logger.error(f"Error marking email {email_id} as processed: {e}", exc_info=True)
        finally:
            session.close()

    def cleanup_old_entries(self, days: int = 30):
        """
        Remove entries older than N days to prevent unbounded growth.

        Args:
            days: Number of days to retain entries (default: 30)
        """
        cutoff = datetime.utcnow() - timedelta(days=days)
        session = self.Session()
        try:
            deleted_count = session.query(ProcessedEmail).filter(
                ProcessedEmail.processed_at < cutoff
            ).delete()
            session.commit()
            logger.info(f"Cleaned up {deleted_count} old entries older than {days} days")
        except Exception as e:
            session.rollback()
            logger.error(f"Error cleaning up old entries: {e}", exc_info=True)
        finally:
            session.close()
