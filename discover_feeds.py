#!/usr/bin/env python3
"""Discover similar podcasts based on current subscriptions."""
import json
import logging
import sys
from pathlib import Path
from collections import Counter
from typing import Optional
import requests
from xml.etree import ElementTree as ET
from config import Config
from utils import similarity_score

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def get_publisher_overlap(mappings: list[dict]) -> dict[str, int]:
    """Get publisher frequency from current subscriptions."""
    publishers = Counter()
    for m in mappings:
        pub = m.get("publisher")
        if pub:
            publishers[pub] += 1
    return dict(publishers.most_common())


def discover_by_publisher(publisher: str, limit: int = 10) -> list[dict]:
    """Discover podcasts by publisher using iTunes."""
    try:
        params = {
            "term": publisher,
            "country": Config.ITUNES_COUNTRY,
            "media": "podcast",
            "entity": "podcast",
            "limit": limit * 2,  # Get more to filter
        }
        response = requests.get(
            Config.ITUNES_URL,
            params=params,
            timeout=Config.ITUNES_TIMEOUT
        )
        response.raise_for_status()
        
        suggestions = []
        for item in response.json().get("results", []):
            title = item.get("collectionName") or item.get("trackName") or ""
            feed = item.get("feedUrl")
            author = item.get("artistName") or ""
            
            if feed:
                suggestions.append({
                    "name": title,
                    "publisher": author,
                    "rss": feed,
                    "source": "itunes",
                    "match_reason": f"Same publisher: {publisher}"
                })
        
        return suggestions[:limit]
    except Exception as e:
        logger.warning(f"Error discovering by publisher {publisher}: {e}")
        return []


def discover_feeds(max_suggestions: int = 20) -> int:
    """Discover similar podcasts."""
    rss_map_file = Path(Config.RSS_MAP_FILE)
    if not rss_map_file.exists():
        logger.error(f"RSS map file not found: {rss_map_file}")
        return 1
    
    try:
        with open(rss_map_file, "r", encoding="utf-8") as f:
            mappings = json.load(f)
    except Exception as e:
        logger.error(f"Error reading {rss_map_file}: {e}")
        return 1
    
    if not isinstance(mappings, list):
        logger.error("RSS map file does not contain a list")
        return 1
    
    # Get top publishers
    publisher_overlap = get_publisher_overlap(mappings)
    top_publishers = list(publisher_overlap.keys())[:5]
    
    logger.info(f"Discovering podcasts based on top publishers: {top_publishers}")
    
    suggestions = []
    seen_rss = {m.get("rss") for m in mappings if m.get("rss")}
    
    for publisher in top_publishers:
        discovered = discover_by_publisher(publisher, limit=10)
        for item in discovered:
            # Skip if already subscribed
            if item["rss"] not in seen_rss:
                suggestions.append(item)
                seen_rss.add(item["rss"])
    
    # Remove duplicates by RSS URL
    unique_suggestions = []
    seen = set()
    for s in suggestions:
        if s["rss"] not in seen:
            unique_suggestions.append(s)
            seen.add(s["rss"])
    
    # Limit results
    unique_suggestions = unique_suggestions[:max_suggestions]
    
    # Save suggestions
    output_file = Path("discovered_feeds.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(unique_suggestions, f, ensure_ascii=False, indent=2)
    
    logger.info(f"\nDiscovered {len(unique_suggestions)} podcast suggestions")
    logger.info(f"Saved to: {output_file}")
    
    # Print summary
    logger.info("\nTop suggestions:")
    for i, suggestion in enumerate(unique_suggestions[:10], 1):
        logger.info(f"  {i}. {suggestion['name']} - {suggestion['publisher']}")
        logger.info(f"     {suggestion['rss'][:60]}...")
    
    return 0


def main() -> int:
    """Main entry point."""
    import argparse
    parser = argparse.ArgumentParser(description="Discover similar podcasts")
    parser.add_argument(
        "--max-suggestions",
        type=int,
        default=20,
        help="Maximum number of suggestions (default: 20)"
    )
    args = parser.parse_args()
    
    return discover_feeds(max_suggestions=args.max_suggestions)


if __name__ == "__main__":
    sys.exit(main())
