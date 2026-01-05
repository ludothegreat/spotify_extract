#!/usr/bin/env python3
"""Generate OPML file from RSS mappings."""
import json
import logging
import sys
from pathlib import Path
from datetime import datetime, UTC
from xml.sax.saxutils import escape
from config import Config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def generate_opml(input_file: Path, output_file: Path, skip_invalid: bool = False, dry_run: bool = False) -> int:
    """
    Generate OPML file from RSS mappings.
    
    Args:
        input_file: Path to rss_map.json file
        output_file: Path to output OPML file
        skip_invalid: If True, skip feeds marked as invalid
        
    Returns:
        Exit code (0 for success, 1 for error)
    """
    if not input_file.exists():
        logger.error(f"Input file not found: {input_file}")
        logger.error("Please run resolve_to_rss_nokey.py first")
        return 1
    
    try:
        with open(input_file, "r", encoding="utf-8") as f:
            items = json.load(f)
    except Exception as e:
        logger.error(f"Error reading {input_file}: {e}")
        return 1
    
    if not items:
        logger.warning("No RSS mappings found")
        return 0
    
    # Filter out invalid feeds if requested
    if skip_invalid:
        original_count = len(items)
        items = [it for it in items if it.get("valid", True)]
        skipped = original_count - len(items)
        if skipped > 0:
            logger.warning(f"Skipped {skipped} invalid RSS feeds")
    
    # Dedupe by RSS URL to avoid double imports
    seen = set()
    deduped = []
    for it in items:
        rss = it["rss"].strip()
        if rss not in seen:
            seen.add(rss)
            deduped.append(it)
    
    duplicates = len(items) - len(deduped)
    if duplicates > 0:
        logger.info(f"Removed {duplicates} duplicate RSS feeds")
    
    # Generate OPML
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%SZ")
    
    head = f"""<?xml version="1.0" encoding="UTF-8"?>
<opml version="2.0">
  <head>
    <title>Spotify podcast export</title>
    <dateCreated>{now}</dateCreated>
  </head>
  <body>
"""
    
    body_lines = []
    for it in deduped:
        name = escape(it["name"])
        rss = escape(it["rss"])
        pub = escape(it.get("publisher") or "")
        body_lines.append(
            f'    <outline type="rss" text="{name}" title="{name}" xmlUrl="{rss}" '
            + (f'category="{pub}" ' if pub else "")
            + '/>\n'
        )
    
    tail = "  </body>\n</opml>\n"
    
    if dry_run:
        logger.info(f"DRY RUN: Would write {output_file} with {len(deduped)} feeds from {len(items)} mapped items")
        logger.info("OPML preview (first 500 chars):")
        preview = head + "".join(body_lines[:3]) + tail
        logger.info(preview[:500])
        return 0
    
    try:
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(head)
            f.writelines(body_lines)
            f.write(tail)
    except Exception as e:
        logger.error(f"Error writing OPML file: {e}")
        return 1
    
    logger.info(f"Wrote {output_file} with {len(deduped)} feeds from {len(items)} mapped items")
    return 0


def main() -> int:
    """Main entry point for OPML generation."""
    import argparse
    parser = argparse.ArgumentParser(description="Generate OPML file from RSS mappings")
    parser.add_argument(
        "--input",
        default=Config.RSS_MAP_FILE,
        help=f"Input RSS map file (default: {Config.RSS_MAP_FILE})"
    )
    parser.add_argument(
        "--output",
        default=Config.OPML_OUTPUT_FILE,
        help=f"Output OPML file (default: {Config.OPML_OUTPUT_FILE})"
    )
    parser.add_argument(
        "--skip-invalid",
        action="store_true",
        help="Skip invalid RSS feeds in output"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview operations without writing files"
    )
    args = parser.parse_args()
    
    return generate_opml(
        Path(args.input),
        Path(args.output),
        skip_invalid=args.skip_invalid,
        dry_run=args.dry_run
    )


if __name__ == "__main__":
    sys.exit(main())
