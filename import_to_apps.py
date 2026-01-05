#!/usr/bin/env python3
"""Import OPML to podcast apps via their APIs or import URLs."""
import json
import logging
import sys
import webbrowser
from pathlib import Path
from typing import Optional
from config import Config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def import_to_pocket_casts(opml_file: Path) -> int:
    """
    Import OPML to Pocket Casts.
    Note: Pocket Casts doesn't have a public API, so we open the web import page.
    """
    logger.info("Pocket Casts: Opening web import page...")
    logger.info("Please upload your OPML file at: https://www.pocketcasts.com/settings/import")
    webbrowser.open("https://www.pocketcasts.com/settings/import")
    logger.info(f"OPML file location: {opml_file.absolute()}")
    return 0


def import_to_overcast(opml_file: Path, email: Optional[str] = None) -> int:
    """
    Import OPML to Overcast.
    Note: Overcast uses email-based import.
    """
    if email:
        logger.info(f"Overcast: Sending OPML to {email}...")
        logger.info("Overcast will process the OPML file sent via email")
        # In a real implementation, you would email the file
        logger.warning("Email sending not implemented. Please manually email the OPML file.")
    else:
        logger.info("Overcast: Opening web import page...")
        logger.info("Please upload your OPML file at: https://overcast.fm/account")
        webbrowser.open("https://overcast.fm/account")
        logger.info(f"OPML file location: {opml_file.absolute()}")
    return 0


def import_to_generic_url(opml_file: Path, import_url: str) -> int:
    """
    Import OPML to a generic URL (for apps that support OPML import via URL).
    """
    logger.info(f"Opening import URL: {import_url}")
    logger.info(f"OPML file location: {opml_file.absolute()}")
    webbrowser.open(import_url)
    return 0


def main() -> int:
    """Main entry point."""
    import argparse
    parser = argparse.ArgumentParser(description="Import OPML to podcast apps")
    parser.add_argument(
        "--app",
        choices=["pocketcasts", "overcast", "generic"],
        required=True,
        help="Target podcast app"
    )
    parser.add_argument(
        "--opml-file",
        default=Config.OPML_OUTPUT_FILE,
        help=f"OPML file to import (default: {Config.OPML_OUTPUT_FILE})"
    )
    parser.add_argument(
        "--email",
        help="Email address (for Overcast)"
    )
    parser.add_argument(
        "--import-url",
        help="Import URL (for generic apps)"
    )
    args = parser.parse_args()
    
    opml_file = Path(args.opml_file)
    if not opml_file.exists():
        logger.error(f"OPML file not found: {opml_file}")
        return 1
    
    if args.app == "pocketcasts":
        return import_to_pocket_casts(opml_file)
    elif args.app == "overcast":
        return import_to_overcast(opml_file, args.email)
    elif args.app == "generic":
        if not args.import_url:
            logger.error("--import-url is required for generic apps")
            return 1
        return import_to_generic_url(opml_file, args.import_url)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
