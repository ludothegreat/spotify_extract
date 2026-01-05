#!/usr/bin/env python3
"""Enrich RSS mappings with metadata from RSS feeds."""
import json
import logging
import sys
from pathlib import Path
from typing import Optional
import requests
from xml.etree import ElementTree as ET
from config import Config
from utils import validate_rss_feed

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def parse_rss_metadata(rss_url: str) -> Optional[dict]:
    """
    Parse RSS feed to extract metadata.
    
    Returns:
        Dictionary with metadata or None if parsing fails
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
        
        metadata = {}
        
        # Description
        desc_elem = channel.find("description") or channel.find("subtitle")
        if desc_elem is not None:
            metadata["description"] = (desc_elem.text or "").strip()
        
        # Artwork
        image_elem = channel.find("image")
        if image_elem is not None:
            url_elem = image_elem.find("url")
            if url_elem is not None:
                metadata["artwork_url"] = (url_elem.text or "").strip()
        
        # Try iTunes namespace for artwork
        for ns in ["{http://www.itunes.com/dtds/podcast-1.0.dtd}", ""]:
            image_elem = channel.find(f"{ns}image")
            if image_elem is not None:
                href = image_elem.get("href")
                if href:
                    metadata["artwork_url"] = href
                    break
        
        # Episode count (count items)
        items = channel.findall("item") or channel.findall("{http://www.w3.org/2005/Atom}entry")
        metadata["episode_count"] = len(items)
        
        # Last update date
        last_build = channel.find("lastBuildDate") or channel.find("pubDate") or channel.find("updated")
        if last_build is not None:
            metadata["last_updated"] = (last_build.text or "").strip()
        
        return metadata
        
    except Exception as e:
        logger.debug(f"Error parsing RSS metadata from {rss_url}: {e}")
        return None


def enrich_mappings(dry_run: bool = False) -> int:
    """Enrich RSS mappings with metadata."""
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
    
    enriched_count = 0
    for i, mapping in enumerate(mappings, 1):
        rss_url = mapping.get("rss")
        if not rss_url:
            continue
        
        # Skip if already enriched
        if "description" in mapping or "artwork_url" in mapping:
            continue
        
        logger.info(f"[{i}/{len(mappings)}] Enriching {mapping.get('name', 'Unknown')}...")
        
        if not dry_run:
            metadata = parse_rss_metadata(rss_url)
            if metadata:
                mapping.update(metadata)
                enriched_count += 1
                logger.info(f"  ✓ Added metadata: {list(metadata.keys())}")
            else:
                logger.warning(f"  ✗ Could not extract metadata")
        else:
            logger.info(f"  DRY RUN: Would enrich {rss_url}")
    
    if not dry_run and enriched_count > 0:
        try:
            with open(rss_map_file, "w", encoding="utf-8") as f:
                json.dump(mappings, f, ensure_ascii=False, indent=2)
            logger.info(f"\nEnriched {enriched_count} mappings and saved to {rss_map_file}")
        except Exception as e:
            logger.error(f"Error writing enriched mappings: {e}")
            return 1
    elif dry_run:
        logger.info(f"\nDRY RUN: Would enrich {len(mappings)} mappings")
    
    return 0


def main() -> int:
    """Main entry point."""
    import argparse
    parser = argparse.ArgumentParser(description="Enrich RSS mappings with metadata")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview operations without writing files"
    )
    args = parser.parse_args()
    
    return enrich_mappings(dry_run=args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
