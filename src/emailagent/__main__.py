"""CLI entry point for the AI Email Agent."""

import argparse
import sys
from pathlib import Path

from emailagent.config import load_config
from emailagent.utils.logging import setup_logging
from emailagent.daemon import EmailAgentDaemon


def main():
    """Main entry point for the email agent daemon."""
    parser = argparse.ArgumentParser(
        description="AI Email Agent - Privacy-first email automation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  emailagent                                    # Run with default config
  emailagent --config /path/to/config.yaml     # Run with custom config
  emailagent --verbose                          # Run with DEBUG logging

For setup instructions, see: ~/.emailagent/README.md
        """
    )

    parser.add_argument(
        "--config",
        type=Path,
        default=Path("~/.emailagent/config.yaml").expanduser(),
        help="Path to configuration file (default: ~/.emailagent/config.yaml)"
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
    except FileNotFoundError as e:
        print(f"Error: Configuration file not found: {args.config}", file=sys.stderr)
        print(f"\nPlease create a configuration file at {args.config}", file=sys.stderr)
        print("See config/config.example.yaml for a template.", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error loading configuration: {e}", file=sys.stderr)
        sys.exit(1)

    # Override log level if --verbose flag is set
    if args.verbose:
        config.logging.level = "DEBUG"

    # Setup logging
    try:
        setup_logging(config.logging)
    except Exception as e:
        print(f"Error setting up logging: {e}", file=sys.stderr)
        sys.exit(1)

    # Run daemon
    try:
        daemon = EmailAgentDaemon(config)
        daemon.run()
    except KeyboardInterrupt:
        print("\nShutdown requested by user.")
        sys.exit(0)
    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
