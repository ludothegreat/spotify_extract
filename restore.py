#!/usr/bin/env python3
"""Restore from backup."""
import json
import logging
import sys
import shutil
from pathlib import Path
from config import Config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def list_backups() -> list[dict]:
    """List all available backups."""
    backup_dir = Path(Config.BACKUP_DIR)
    if not backup_dir.exists():
        return []
    
    backups = []
    for backup_path in sorted(backup_dir.iterdir(), reverse=True):
        if backup_path.is_dir() and backup_path.name.startswith("backup_"):
            manifest_file = backup_path / "manifest.json"
            if manifest_file.exists():
                try:
                    with open(manifest_file, "r", encoding="utf-8") as f:
                        manifest = json.load(f)
                    backups.append({
                        "path": backup_path,
                        "timestamp": manifest.get("timestamp"),
                        "files": manifest.get("files", [])
                    })
                except:
                    pass
    
    return backups


def restore_backup(backup_path: Path, dry_run: bool = False) -> int:
    """Restore from a backup."""
    manifest_file = backup_path / "manifest.json"
    if not manifest_file.exists():
        logger.error(f"Manifest not found in backup: {backup_path}")
        return 1
    
    try:
        with open(manifest_file, "r", encoding="utf-8") as f:
            manifest = json.load(f)
    except Exception as e:
        logger.error(f"Error reading manifest: {e}")
        return 1
    
    files = manifest.get("files", [])
    
    if dry_run:
        logger.info(f"DRY RUN: Would restore {len(files)} files from {backup_path}")
        for file_path in files:
            logger.info(f"  - {file_path}")
        return 0
    
    restored = 0
    for file_path in files:
        src = backup_path / Path(file_path).name
        dst = Path(file_path)
        
        if src.exists():
            # Backup existing file if it exists
            if dst.exists():
                backup_dst = dst.with_suffix(dst.suffix + ".bak")
                shutil.copy2(dst, backup_dst)
                logger.info(f"Backed up existing: {file_path} -> {backup_dst}")
            
            shutil.copy2(src, dst)
            restored += 1
            logger.info(f"Restored: {file_path}")
        else:
            logger.warning(f"File not found in backup: {src}")
    
    logger.info(f"\nRestored {restored} files from backup: {backup_path}")
    return 0


def main() -> int:
    """Main entry point."""
    import argparse
    parser = argparse.ArgumentParser(description="Restore from backup")
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available backups"
    )
    parser.add_argument(
        "--backup-path",
        help="Path to backup directory to restore from"
    )
    parser.add_argument(
        "--latest",
        action="store_true",
        help="Restore from latest backup"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview restore without writing files"
    )
    args = parser.parse_args()
    
    if args.list:
        backups = list_backups()
        if not backups:
            logger.info("No backups found")
            return 0
        
        logger.info("Available backups:")
        for i, backup in enumerate(backups, 1):
            logger.info(f"  {i}. {backup['timestamp']} ({len(backup['files'])} files)")
        return 0
    
    if args.latest:
        backups = list_backups()
        if not backups:
            logger.error("No backups found")
            return 1
        backup_path = backups[0]["path"]
    elif args.backup_path:
        backup_path = Path(args.backup_path)
    else:
        parser.print_help()
        return 1
    
    if not backup_path.exists():
        logger.error(f"Backup path not found: {backup_path}")
        return 1
    
    return restore_backup(backup_path, dry_run=args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
