#!/usr/bin/env python3
"""Migration assistant for tracking podcast app migrations."""
import json
import logging
import sys
from pathlib import Path
from datetime import datetime, UTC
from typing import Optional
from config import Config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


MIGRATION_FILE = "migration_status.json"


def load_migration_status() -> dict:
    """Load migration status."""
    migration_file = Path(MIGRATION_FILE)
    if not migration_file.exists():
        return {}
    
    try:
        with open(migration_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"Error loading migration status: {e}")
        return {}


def save_migration_status(status: dict) -> None:
    """Save migration status."""
    migration_file = Path(MIGRATION_FILE)
    with open(migration_file, "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False, indent=2)


def track_migration(target_app: str, opml_file: Path) -> int:
    """Track a migration to a target app."""
    status = load_migration_status()
    
    if target_app not in status:
        status[target_app] = {
            "migrations": [],
            "created_at": datetime.now(UTC).isoformat()
        }
    
    migration = {
        "timestamp": datetime.now(UTC).isoformat(),
        "opml_file": str(opml_file),
        "status": "initiated"
    }
    
    status[target_app]["migrations"].append(migration)
    status[target_app]["last_migration"] = migration["timestamp"]
    
    save_migration_status(status)
    
    logger.info(f"Tracked migration to {target_app}")
    logger.info(f"OPML file: {opml_file}")
    
    return 0


def generate_migration_report() -> int:
    """Generate migration report."""
    status = load_migration_status()
    
    if not status:
        logger.info("No migration history found")
        return 0
    
    logger.info("\n" + "=" * 60)
    logger.info("Migration Report")
    logger.info("=" * 60)
    
    for app, data in status.items():
        logger.info(f"\n{app}:")
        logger.info(f"  Created: {data.get('created_at', 'Unknown')}")
        logger.info(f"  Last migration: {data.get('last_migration', 'Never')}")
        logger.info(f"  Total migrations: {len(data.get('migrations', []))}")
    
    return 0


def main() -> int:
    """Main entry point."""
    import argparse
    parser = argparse.ArgumentParser(description="Migration assistant")
    parser.add_argument(
        "--track",
        help="Track migration to target app"
    )
    parser.add_argument(
        "--opml-file",
        default=Config.OPML_OUTPUT_FILE,
        help=f"OPML file used for migration (default: {Config.OPML_OUTPUT_FILE})"
    )
    parser.add_argument(
        "--report",
        action="store_true",
        help="Generate migration report"
    )
    args = parser.parse_args()
    
    if args.track:
        opml_file = Path(args.opml_file)
        if not opml_file.exists():
            logger.error(f"OPML file not found: {opml_file}")
            return 1
        return track_migration(args.track, opml_file)
    elif args.report:
        return generate_migration_report()
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
