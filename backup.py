#!/usr/bin/env python3
"""Backup all data files."""
import json
import logging
import sys
import shutil
from pathlib import Path
from datetime import datetime, UTC
from config import Config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def backup_files() -> int:
    """Create timestamped backup of all data files."""
    backup_dir = Path(Config.BACKUP_DIR)
    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"backup_{timestamp}"
    backup_path.mkdir(parents=True, exist_ok=True)
    
    files_to_backup = [
        Config.SAVED_SHOWS_FILE,
        Config.RSS_MAP_FILE,
        Config.UNRESOLVED_SHOWS_FILE,
        Config.MANUAL_RSS_MAP_FILE,
        Config.FEED_HEALTH_FILE,
        Config.OPML_OUTPUT_FILE,
    ]
    
    backed_up = []
    for file_path in files_to_backup:
        src = Path(file_path)
        if src.exists():
            dst = backup_path / src.name
            shutil.copy2(src, dst)
            backed_up.append(file_path)
            logger.info(f"Backed up: {file_path}")
    
    # Create manifest
    manifest = {
        "timestamp": timestamp,
        "backup_path": str(backup_path),
        "files": backed_up
    }
    
    manifest_file = backup_path / "manifest.json"
    with open(manifest_file, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    
    logger.info(f"\nBackup created: {backup_path}")
    logger.info(f"Backed up {len(backed_up)} files")
    
    return 0


def main() -> int:
    """Main entry point."""
    import argparse
    parser = argparse.ArgumentParser(description="Backup all data files")
    args = parser.parse_args()
    
    return backup_files()


if __name__ == "__main__":
    sys.exit(main())
