#!/usr/bin/env python3
"""Export episode-level metadata from RSS feeds."""
import json
import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional
import requests
from xml.etree import ElementTree as ET
from config import Config
from export_formats import export_format

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def parse_episodes(rss_url: str, max_episodes: Optional[int] = None) -> list[dict]:
    """
    Parse episodes from RSS feed.
    
    Returns:
        List of episode dictionaries
    """
    try:
        response = requests.get(rss_url, timeout=Config.RSS_VALIDATION_TIMEOUT, allow_redirects=True)
        response.raise_for_status()
        
        root = ET.fromstring(response.content)
        
        # Find channel/item elements (RSS 2.0) or feed/entry (Atom)
        channel = root.find("channel")
        if channel is None:
            # Try Atom format
            channel = root
        
        episodes = []
        items = channel.findall("item") or channel.findall("{http://www.w3.org/2005/Atom}entry")
        
        for item in items[:max_episodes] if max_episodes else items:
            episode = {}
            
            # Title
            title_elem = item.find("title")
            if title_elem is not None:
                episode["title"] = (title_elem.text or "").strip()
            
            # Date
            date_elem = item.find("pubDate") or item.find("published")
            if date_elem is not None:
                episode["date"] = (date_elem.text or "").strip()
            
            # Description
            desc_elem = item.find("description") or item.find("summary")
            if desc_elem is not None:
                episode["description"] = (desc_elem.text or "").strip()
            
            # URL
            link_elem = item.find("link")
            if link_elem is not None:
                episode["url"] = (link_elem.text or link_elem.get("href") or "").strip()
            
            # Duration
            duration_elem = item.find("{http://www.itunes.com/dtds/podcast-1.0.dtd}duration")
            if duration_elem is not None:
                episode["duration"] = (duration_elem.text or "").strip()
            
            if episode.get("title"):
                episodes.append(episode)
        
        return episodes
        
    except Exception as e:
        logger.warning(f"Error parsing episodes from {rss_url}: {e}")
        return []


def export_episodes(format_type: str = "json", max_episodes_per_feed: Optional[int] = None) -> int:
    """Export episodes from all RSS feeds."""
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
    
    all_episodes = []
    
    for i, mapping in enumerate(mappings, 1):
        rss_url = mapping.get("rss")
        show_name = mapping.get("name", "Unknown")
        
        if not rss_url:
            continue
        
        logger.info(f"[{i}/{len(mappings)}] Parsing episodes from {show_name}...")
        episodes = parse_episodes(rss_url, max_episodes_per_feed)
        
        for episode in episodes:
            episode["show_name"] = show_name
            episode["show_publisher"] = mapping.get("publisher")
            episode["rss_url"] = rss_url
            all_episodes.append(episode)
        
        logger.info(f"  Found {len(episodes)} episodes")
    
    if not all_episodes:
        logger.warning("No episodes found")
        return 0
    
    # Determine output file
    ext = format_type.lower()
    output_file = Path(f"episodes.{ext}")
    
    # Export
    try:
        export_format(all_episodes, output_file, format_type)
        logger.info(f"Exported {len(all_episodes)} episodes to {output_file}")
        return 0
    except Exception as e:
        logger.error(f"Error exporting episodes: {e}")
        return 1


def main() -> int:
    """Main entry point."""
    import argparse
    parser = argparse.ArgumentParser(description="Export episode-level metadata")
    parser.add_argument(
        "--format",
        choices=["json", "csv", "markdown"],
        default="json",
        help="Output format (default: json)"
    )
    parser.add_argument(
        "--max-episodes",
        type=int,
        help="Maximum episodes per feed (default: all)"
    )
    args = parser.parse_args()
    
    return export_episodes(format_type=args.format, max_episodes_per_feed=args.max_episodes)


if __name__ == "__main__":
    sys.exit(main())
