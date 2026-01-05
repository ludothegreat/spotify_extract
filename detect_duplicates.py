#!/usr/bin/env python3
"""Detect and merge duplicate podcast entries."""
import json
import logging
import sys
from pathlib import Path
from collections import defaultdict
from config import Config
from utils import similarity_score

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def detect_duplicates(mappings: list[dict], similarity_threshold: float = 0.85) -> list[list[dict]]:
    """
    Detect duplicate entries.
    
    Returns:
        List of duplicate groups (each group is a list of duplicate mappings)
    """
    # Group by RSS URL (exact duplicates)
    by_rss = defaultdict(list)
    for m in mappings:
        rss = m.get("rss", "").strip()
        if rss:
            by_rss[rss].append(m)
    
    # Find RSS duplicates
    rss_duplicates = [group for group in by_rss.values() if len(group) > 1]
    
    # Find name-based duplicates (similar names)
    name_duplicates = []
    processed = set()
    
    for i, m1 in enumerate(mappings):
        if i in processed:
            continue
        
        name1 = m1.get("name", "").lower()
        pub1 = m1.get("publisher", "").lower()
        group = [m1]
        
        for j, m2 in enumerate(mappings[i+1:], i+1):
            if j in processed:
                continue
            
            name2 = m2.get("name", "").lower()
            pub2 = m2.get("publisher", "").lower()
            
            # Check similarity
            name_sim = similarity_score(name1, name2)
            pub_sim = similarity_score(pub1, pub2) if pub1 and pub2 else 0.0
            
            # Combined score
            combined = name_sim * 0.8 + pub_sim * 0.2
            
            if combined >= similarity_threshold:
                group.append(m2)
                processed.add(j)
        
        if len(group) > 1:
            name_duplicates.append(group)
            processed.add(i)
    
    # Combine and deduplicate groups
    all_duplicates = rss_duplicates + name_duplicates
    return all_duplicates


def merge_duplicates(duplicate_group: list[dict]) -> dict:
    """
    Merge a group of duplicates into a single entry.
    
    Returns:
        Merged mapping dictionary
    """
    if not duplicate_group:
        return {}
    
    # Use the first entry as base
    merged = duplicate_group[0].copy()
    
    # Prefer entries with more metadata
    for entry in duplicate_group[1:]:
        # Merge metadata, preferring non-empty values
        for key, value in entry.items():
            if key not in merged or not merged[key]:
                if value:
                    merged[key] = value
            elif key == "valid":
                # Prefer True if any entry is valid
                merged[key] = merged.get(key, False) or value
    
    # Add note about merged entries
    merged["merged_from"] = [e.get("spotify_id") for e in duplicate_group]
    
    return merged


def main() -> int:
    """Main entry point."""
    import argparse
    parser = argparse.ArgumentParser(description="Detect and merge duplicate podcast entries")
    parser.add_argument(
        "--merge",
        action="store_true",
        help="Automatically merge duplicates (otherwise just report)"
    )
    parser.add_argument(
        "--similarity-threshold",
        type=float,
        default=0.85,
        help="Similarity threshold for duplicate detection (default: 0.85)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview operations without writing files"
    )
    args = parser.parse_args()
    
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
    
    duplicates = detect_duplicates(mappings, args.similarity_threshold)
    
    if not duplicates:
        logger.info("No duplicates found")
        return 0
    
    logger.info(f"Found {len(duplicates)} duplicate groups:")
    for i, group in enumerate(duplicates, 1):
        logger.info(f"\nGroup {i} ({len(group)} entries):")
        for entry in group:
            logger.info(f"  - {entry.get('name')} (ID: {entry.get('spotify_id')}, RSS: {entry.get('rss', 'N/A')[:50]})")
    
    if args.merge and not args.dry_run:
        # Create set of IDs to remove
        ids_to_remove = set()
        merged_entries = []
        
        for group in duplicates:
            merged = merge_duplicates(group)
            merged_entries.append(merged)
            # Mark all but first for removal
            for entry in group[1:]:
                ids_to_remove.add(entry.get("spotify_id"))
        
        # Remove duplicates and add merged entries
        filtered = [m for m in mappings if m.get("spotify_id") not in ids_to_remove]
        
        # Add merged entries (replace first entry in each group)
        for group in duplicates:
            merged = merge_duplicates(group)
            # Find and replace first entry
            first_id = group[0].get("spotify_id")
            for i, m in enumerate(filtered):
                if m.get("spotify_id") == first_id:
                    filtered[i] = merged
                    break
        
        try:
            with open(rss_map_file, "w", encoding="utf-8") as f:
                json.dump(filtered, f, ensure_ascii=False, indent=2)
            logger.info(f"\nMerged duplicates: {len(mappings)} -> {len(filtered)} entries")
            logger.info(f"Removed {len(ids_to_remove)} duplicate entries")
        except Exception as e:
            logger.error(f"Error writing merged mappings: {e}")
            return 1
    elif args.dry_run:
        logger.info(f"\nDRY RUN: Would merge {len(duplicates)} duplicate groups")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
