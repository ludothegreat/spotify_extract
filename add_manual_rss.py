#!/usr/bin/env python3
"""Add manual RSS feed mappings for Spotify shows."""
import json
import logging
import sys
from pathlib import Path
from typing import Optional
from config import Config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_manual_mappings() -> dict[str, str]:
    """
    Load existing manual RSS mappings.
    
    Returns:
        Dictionary mapping Spotify ID to RSS URL
    """
    manual_file = Path(Config.MANUAL_RSS_MAP_FILE)
    if not manual_file.exists():
        return {}
    
    try:
        with open(manual_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
        # Legacy format: list of mappings
        if isinstance(data, list):
            return {m["spotify_id"]: m["rss"] for m in data if "spotify_id" in m and "rss" in m}
        return {}
    except Exception as e:
        logger.warning(f"Error loading manual mappings: {e}")
        return {}


def save_manual_mappings(mappings: dict[str, str]) -> None:
    """Save manual RSS mappings to file."""
    manual_file = Path(Config.MANUAL_RSS_MAP_FILE)
    manual_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(manual_file, "w", encoding="utf-8") as f:
        json.dump(mappings, f, ensure_ascii=False, indent=2)
    
    logger.info(f"Saved {len(mappings)} manual RSS mappings to {manual_file}")


def add_manual_rss(spotify_id: str, rss_url: str, show_name: Optional[str] = None) -> bool:
    """
    Add a manual RSS mapping.
    
    Args:
        spotify_id: Spotify show ID
        rss_url: RSS feed URL
        show_name: Optional show name for logging
        
    Returns:
        True if added successfully, False otherwise
    """
    mappings = load_manual_mappings()
    
    if spotify_id in mappings:
        logger.warning(f"Show {show_name or spotify_id} already has manual RSS mapping")
        response = input(f"Overwrite existing mapping? (y/N): ").strip().lower()
        if response != 'y':
            return False
    
    mappings[spotify_id] = rss_url
    save_manual_mappings(mappings)
    
    name_str = f" ({show_name})" if show_name else ""
    logger.info(f"Added manual RSS mapping for {spotify_id}{name_str}: {rss_url}")
    return True


def interactive_add() -> int:
    """Interactive mode for adding manual RSS feeds."""
    saved_shows_file = Path(Config.SAVED_SHOWS_FILE)
    if not saved_shows_file.exists():
        logger.error(f"Saved shows file not found: {saved_shows_file}")
        logger.error("Please run export_saved_shows.py first")
        return 1
    
    try:
        with open(saved_shows_file, "r", encoding="utf-8") as f:
            shows = json.load(f)
    except Exception as e:
        logger.error(f"Error reading {saved_shows_file}: {e}")
        return 1
    
    if not shows:
        logger.warning("No shows found")
        return 0
    
    manual_mappings = load_manual_mappings()
    unresolved = [s for s in shows if s["id"] not in manual_mappings]
    
    if not unresolved:
        logger.info("All shows already have manual RSS mappings")
        return 0
    
    logger.info(f"Found {len(unresolved)} shows without manual RSS mappings")
    logger.info("Enter RSS URL for each show (or press Enter to skip)")
    
    added = 0
    for show in unresolved:
        print(f"\nShow: {show['name']}")
        print(f"  ID: {show['id']}")
        print(f"  Publisher: {show.get('publisher', 'Unknown')}")
        
        rss_url = input("RSS URL (or Enter to skip): ").strip()
        if not rss_url:
            logger.info("Skipped")
            continue
        
        if add_manual_rss(show["id"], rss_url, show["name"]):
            added += 1
    
    logger.info(f"\nAdded {added} manual RSS mappings")
    return 0


def main() -> int:
    """Main entry point."""
    import argparse
    parser = argparse.ArgumentParser(
        description="Add manual RSS feed mappings for Spotify shows"
    )
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Interactive mode: step through unresolved shows"
    )
    parser.add_argument(
        "--spotify-id",
        help="Spotify show ID"
    )
    parser.add_argument(
        "--rss-url",
        help="RSS feed URL"
    )
    parser.add_argument(
        "--show-name",
        help="Show name (for logging only)"
    )
    
    args = parser.parse_args()
    
    if args.interactive:
        return interactive_add()
    
    if args.spotify_id and args.rss_url:
        if add_manual_rss(args.spotify_id, args.rss_url, args.show_name):
            return 0
        return 1
    
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
