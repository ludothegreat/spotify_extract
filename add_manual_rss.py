#!/usr/bin/env python3
"""Add manual RSS feed mappings for shows."""
import json
import sys
import logging
from pathlib import Path
from config import Config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_manual_mappings() -> dict[str, dict]:
    """Load existing manual RSS mappings."""
    manual_file = Path(Config.MANUAL_RSS_MAP_FILE)
    if not manual_file.exists():
        return {}
    
    try:
        with open(manual_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
        return {}
    except Exception as e:
        logger.warning(f"Error loading manual mappings: {e}")
        return {}


def save_manual_mappings(mappings: dict[str, dict]) -> None:
    """Save manual RSS mappings to file."""
    manual_file = Path(Config.MANUAL_RSS_MAP_FILE)
    try:
        with open(manual_file, "w", encoding="utf-8") as f:
            json.dump(mappings, f, ensure_ascii=False, indent=2)
        logger.info(f"Saved {len(mappings)} manual mappings to {manual_file}")
    except Exception as e:
        logger.error(f"Error saving manual mappings: {e}")
        raise


def add_manual_rss(spotify_id: str, name: str, rss_url: str, publisher: str = "") -> None:
    """
    Add a manual RSS feed mapping.
    
    Args:
        spotify_id: Spotify show ID
        name: Show name
        rss_url: RSS feed URL
        publisher: Publisher name (optional)
    """
    mappings = load_manual_mappings()
    mappings[spotify_id] = {
        "spotify_id": spotify_id,
        "name": name,
        "publisher": publisher,
        "rss": rss_url,
        "source": "manual",
        "valid": True  # Assume valid if manually entered
    }
    save_manual_mappings(mappings)
    logger.info(f"Added manual RSS for '{name}': {rss_url}")


def main() -> int:
    """Main entry point."""
    import argparse
    parser = argparse.ArgumentParser(
        description="Add manual RSS feed mappings for Spotify shows"
    )
    parser.add_argument(
        "--spotify-id",
        required=True,
        help="Spotify show ID"
    )
    parser.add_argument(
        "--name",
        required=True,
        help="Show name"
    )
    parser.add_argument(
        "--rss",
        required=True,
        help="RSS feed URL"
    )
    parser.add_argument(
        "--publisher",
        default="",
        help="Publisher name (optional)"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all manual mappings"
    )
    parser.add_argument(
        "--remove",
        metavar="SPOTIFY_ID",
        help="Remove a manual mapping by Spotify ID"
    )
    
    args = parser.parse_args()
    
    if args.list:
        mappings = load_manual_mappings()
        if not mappings:
            print("No manual mappings found.")
            return 0
        print(f"\nManual RSS Mappings ({len(mappings)}):")
        print("=" * 80)
        for spotify_id, mapping in mappings.items():
            print(f"ID: {spotify_id}")
            print(f"  Name: {mapping.get('name', 'N/A')}")
            print(f"  RSS: {mapping.get('rss', 'N/A')}")
            print(f"  Publisher: {mapping.get('publisher', 'N/A')}")
            print()
        return 0
    
    if args.remove:
        mappings = load_manual_mappings()
        if args.remove in mappings:
            removed = mappings.pop(args.remove)
            save_manual_mappings(mappings)
            logger.info(f"Removed manual mapping for '{removed.get('name', 'N/A')}'")
            return 0
        else:
            logger.error(f"Manual mapping not found for Spotify ID: {args.remove}")
            return 1
    
    # Add new mapping
    add_manual_rss(args.spotify_id, args.name, args.rss, args.publisher)
    return 0


if __name__ == "__main__":
    sys.exit(main())
