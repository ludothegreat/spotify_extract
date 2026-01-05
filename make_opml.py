#!/usr/bin/env python3
"""Generate OPML file from RSS mappings."""
import json
import logging
import sys
from pathlib import Path
from datetime import datetime, UTC
from xml.sax.saxutils import escape
from config import Config
from export_formats import export_format
from utils import filter_shows
from typing import Optional
import re

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def generate_opml(input_file: Path, output_file: Path, skip_invalid: bool = False, dry_run: bool = False, 
                 format_type: str = "opml",
                 filter_publishers: Optional[list[str]] = None,
                 filter_languages: Optional[list[str]] = None,
                 filter_explicit: Optional[bool] = None,
                 include_shows: Optional[list[str]] = None,
                 exclude_shows: Optional[list[str]] = None,
                 group_by: Optional[str] = None) -> int:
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
    
    # Apply filters
    if filter_publishers or filter_languages or filter_explicit is not None:
        original_count = len(items)
        items = filter_shows(items, publishers=filter_publishers, languages=filter_languages, 
                            explicit=filter_explicit, valid_only=None)
        logger.info(f"Filtered items: {len(items)}/{original_count} remaining")
    
    # Apply include/exclude patterns
    if include_shows or exclude_shows:
        original_count = len(items)
        filtered = []
        for item in items:
            show_name = item.get("name", "").lower()
            show_id = item.get("spotify_id", "").lower()
            
            # Check exclude patterns first
            if exclude_shows:
                excluded = False
                for pattern in exclude_shows:
                    if re.search(pattern.lower(), show_name) or re.search(pattern.lower(), show_id):
                        excluded = True
                        break
                if excluded:
                    continue
            
            # Check include patterns
            if include_shows:
                included = False
                for pattern in include_shows:
                    if re.search(pattern.lower(), show_name) or re.search(pattern.lower(), show_id):
                        included = True
                        break
                if not included:
                    continue
            
            filtered.append(item)
        items = filtered
        logger.info(f"After include/exclude: {len(items)}/{original_count} remaining")
    
    if not items:
        logger.warning("No items remaining after filtering")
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
    
    # Export in requested format
    if format_type.lower() != "opml":
        if dry_run:
            logger.info(f"DRY RUN: Would export {len(deduped)} feeds to {output_file} in {format_type} format")
            return 0
        try:
            export_format(deduped, output_file, format_type)
            logger.info(f"Exported {len(deduped)} feeds to {output_file} in {format_type} format")
            return 0
        except Exception as e:
            logger.error(f"Error exporting to {format_type}: {e}")
            return 1
    
    # Generate OPML (default)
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
    
    # Group by category if requested
    if group_by:
        grouped = {}
        for it in deduped:
            if group_by == "publisher":
                key = it.get("publisher") or "Unknown"
            elif group_by == "language":
                # Get first language from saved shows if available
                key = "Unknown"
                # Try to find language from saved shows
                saved_shows_file = Path(Config.SAVED_SHOWS_FILE)
                if saved_shows_file.exists():
                    try:
                        with open(saved_shows_file, "r", encoding="utf-8") as f:
                            saved_shows = json.load(f)
                            for show in saved_shows:
                                if show.get("id") == it.get("spotify_id"):
                                    langs = show.get("languages", [])
                                    key = langs[0] if langs else "Unknown"
                                    break
                    except:
                        pass
            else:
                # Custom tags/category
                key = it.get("category") or it.get("tag") or "Uncategorized"
            
            if key not in grouped:
                grouped[key] = []
            grouped[key].append(it)
        
        # Generate grouped OPML
        for category, items in sorted(grouped.items()):
            cat_escaped = escape(str(category))
            body_lines.append(f'    <outline text="{cat_escaped}" title="{cat_escaped}">\n')
            for it in items:
                name = escape(it["name"])
                rss = escape(it["rss"])
                pub = escape(it.get("publisher") or "")
                body_lines.append(
                    f'      <outline type="rss" text="{name}" title="{name}" xmlUrl="{rss}" '
                    + (f'category="{pub}" ' if pub else "")
                    + '/>\n'
                )
            body_lines.append('    </outline>\n')
    else:
        # Flat structure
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
    parser.add_argument(
        "--format",
        choices=["opml", "csv", "json", "yaml", "markdown"],
        default="opml",
        help="Output format (default: opml)"
    )
    parser.add_argument(
        "--filter-publisher",
        help="Comma-separated list of publisher names to include"
    )
    parser.add_argument(
        "--filter-language",
        help="Comma-separated list of language codes to include"
    )
    parser.add_argument(
        "--filter-explicit",
        choices=["true", "false"],
        help="Filter by explicit content (true/false)"
    )
    parser.add_argument(
        "--include-shows",
        help="Comma-separated regex patterns for show names/IDs to include"
    )
    parser.add_argument(
        "--exclude-shows",
        help="Comma-separated regex patterns for show names/IDs to exclude"
    )
    parser.add_argument(
        "--group-by",
        choices=["publisher", "language"],
        help="Group OPML entries by category (publisher or language)"
    )
    args = parser.parse_args()
    
    filter_publishers = [p.strip() for p in args.filter_publisher.split(",")] if args.filter_publisher else None
    filter_languages = [l.strip() for l in args.filter_language.split(",")] if args.filter_language else None
    filter_explicit = args.filter_explicit == "true" if args.filter_explicit else None
    include_shows = [p.strip() for p in args.include_shows.split(",")] if args.include_shows else None
    exclude_shows = [p.strip() for p in args.exclude_shows.split(",")] if args.exclude_shows else None
    
    return generate_opml(
        Path(args.input),
        Path(args.output),
        skip_invalid=args.skip_invalid,
        dry_run=args.dry_run,
        format_type=args.format,
        filter_publishers=filter_publishers,
        filter_languages=filter_languages,
        filter_explicit=filter_explicit,
        include_shows=include_shows,
        exclude_shows=exclude_shows,
        group_by=args.group_by
    )


if __name__ == "__main__":
    sys.exit(main())
