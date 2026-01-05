#!/usr/bin/env python3
"""Resolve Spotify shows to RSS feeds using iTunes and gPodder APIs."""
import json
import time
import logging
import sys
import urllib.parse
from pathlib import Path
from typing import Optional
import requests
from xml.etree import ElementTree as ET
from config import Config
from utils import normalize_string, similarity_score, validate_rss_feed

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def itunes_lookup(show_name: str, publisher: Optional[str]) -> Optional[str]:
    """
    Look up RSS feed for a show using iTunes Search API.
    
    Args:
        show_name: Name of the podcast show
        publisher: Publisher name (optional, used for better matching)
        
    Returns:
        RSS feed URL if found, None otherwise
    """
    try:
        params = {
            "term": show_name,
            "country": Config.ITUNES_COUNTRY,
            "media": "podcast",
            "entity": "podcast",
            "limit": Config.ITUNES_LIMIT,
        }
        response = requests.get(
            Config.ITUNES_URL, 
            params=params, 
            timeout=Config.ITUNES_TIMEOUT
        )
        response.raise_for_status()
        
        best = None
        best_score = 0.0
        
        for item in response.json().get("results", []):
            title = item.get("collectionName") or item.get("trackName") or ""
            author = item.get("artistName") or ""
            feed = item.get("feedUrl")  # may be missing if publisher hides it
            
            if not feed:
                continue
            
            # Calculate similarity score
            score = (
                similarity_score(show_name, title) * 0.85 + 
                similarity_score(publisher or "", author) * 0.15
            )
            
            if score > best_score:
                best = feed
                best_score = score
        
        if best:
            logger.debug(f"iTunes found: {show_name} -> {best} (score: {best_score:.2f})")
        
        return best
        
    except requests.exceptions.RequestException as e:
        logger.warning(f"iTunes lookup failed for '{show_name}': {e}")
        return None
    except Exception as e:
        logger.warning(f"Unexpected error in iTunes lookup for '{show_name}': {e}")
        return None


def gpodder_lookup(show_name: str) -> Optional[str]:
    """
    Look up RSS feed for a show using gPodder search.
    
    Args:
        show_name: Name of the podcast show
        
    Returns:
        RSS feed URL if found, None otherwise
    """
    try:
        q = urllib.parse.urlencode({"q": show_name})
        url = f"{Config.GPODDER_OPML}?{q}"
        response = requests.get(url, timeout=Config.GPODDER_TIMEOUT)
        response.raise_for_status()
        
        root = ET.fromstring(response.text)
        candidates = []
        
        for outline in root.findall(".//outline"):
            title = outline.attrib.get("title") or outline.attrib.get("text") or ""
            xml_url = outline.attrib.get("xmlUrl")
            if xml_url:
                candidates.append((title, xml_url))
        
        if not candidates:
            return None
        
        # Pick best by title similarity
        best = max(candidates, key=lambda t: similarity_score(show_name, t[0]))
        logger.debug(f"gPodder found: {show_name} -> {best[1]}")
        return best[1]
        
    except requests.exceptions.RequestException as e:
        logger.warning(f"gPodder lookup failed for '{show_name}': {e}")
        return None
    except Exception as e:
        logger.warning(f"Unexpected error in gPodder lookup for '{show_name}': {e}")
        return None


def load_manual_mappings() -> dict[str, dict]:
    """
    Load manual RSS mappings from file.
    
    Returns:
        Dictionary mapping Spotify ID to manual mapping data
    """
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


def load_existing_mappings() -> dict[str, dict]:
    """
    Load existing RSS mappings from file.
    
    Returns:
        Dictionary mapping Spotify ID to mapping data
    """
    rss_map_file = Path(Config.RSS_MAP_FILE)
    if not rss_map_file.exists():
        return {}
    
    try:
        with open(rss_map_file, "r", encoding="utf-8") as f:
            mappings = json.load(f)
        # Ensure mappings is a list
        if not isinstance(mappings, list):
            logger.warning(f"RSS map file does not contain a list, got {type(mappings).__name__}")
            return {}
        # Convert list to dict keyed by spotify_id
        result = {}
        for m in mappings:
            # Ensure m is a dict before checking for spotify_id
            if not isinstance(m, dict):
                continue
            if "spotify_id" in m:
                result[m["spotify_id"]] = m
        return result
    except Exception as e:
        logger.warning(f"Error loading existing mappings: {e}")
        return {}


def save_progress(current_index: int, mapped: list, unresolved: list, invalid_feeds: list) -> None:
    """Save progress to file for resume capability."""
    progress_file = Path(Config.PROGRESS_FILE)
    try:
        with open(progress_file, "w", encoding="utf-8") as f:
            json.dump({
                "current_index": current_index,
                "mapped": mapped,
                "unresolved": unresolved,
                "invalid_feeds": invalid_feeds,
                "timestamp": time.time()
            }, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.warning(f"Error saving progress: {e}")


def load_progress() -> Optional[dict]:
    """Load progress from file."""
    progress_file = Path(Config.PROGRESS_FILE)
    if not progress_file.exists():
        return None
    
    try:
        with open(progress_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"Error loading progress: {e}")
        return None


def clear_progress() -> None:
    """Clear progress file."""
    progress_file = Path(Config.PROGRESS_FILE)
    if progress_file.exists():
        try:
            progress_file.unlink()
        except Exception as e:
            logger.warning(f"Error clearing progress: {e}")


def main(force: bool = False, dry_run: bool = False, resume: bool = False, interactive: bool = False) -> int:
    """
    Main entry point for RSS resolution script.
    
    Args:
        force: If True, re-resolve all shows even if already mapped
        dry_run: If True, preview operations without writing files or making API calls
        resume: If True, resume from last saved progress
        interactive: If True, prompt for manual RSS entry for unresolved shows
        
    Returns:
        Exit code (0 for success, 1 for error)
    """
    if dry_run:
        logger.info("DRY RUN MODE: No files will be written, no API calls will be made")
    
    saved_shows_file = Path(Config.SAVED_SHOWS_FILE)
    if not saved_shows_file.exists():
        logger.error(f"Input file not found: {saved_shows_file}")
        logger.error("Please run export_saved_shows.py first")
        return 1
    
    try:
        with open(saved_shows_file, "r", encoding="utf-8") as f:
            shows = json.load(f)
    except Exception as e:
        logger.error(f"Error reading {saved_shows_file}: {e}")
        return 1
    
    if not shows:
        logger.warning("No shows to process")
        return 0
    
    # Load manual RSS mappings (check these first)
    manual_mappings = load_manual_mappings()
    logger.info(f"Loaded {len(manual_mappings)} manual RSS mappings")
    
    # Load existing mappings for incremental updates
    existing_mappings = {} if force else load_existing_mappings()
    logger.info(f"Loaded {len(existing_mappings)} existing mappings")
    
    # Resume from progress if requested
    start_index = 0
    mapped = []
    unresolved = []
    invalid_feeds = []
    
    if resume:
        progress = load_progress()
        if progress:
            start_index = progress.get("current_index", 0)
            mapped = progress.get("mapped", [])
            unresolved = progress.get("unresolved", [])
            invalid_feeds = progress.get("invalid_feeds", [])
            logger.info(f"Resuming from index {start_index} (already processed {len(mapped)} shows)")
        else:
            logger.warning("No progress file found, starting from beginning")
    
    skipped = 0
    
    try:
        for i, show in enumerate(shows[start_index:], start_index + 1):
            show_id = show["id"]
            name = show["name"]
            pub = show.get("publisher") or ""
            
            # Check if already mapped (incremental update)
            if not force and show_id in existing_mappings:
                existing = existing_mappings[show_id].copy()
                if "valid" not in existing:
                    existing["valid"] = True
                mapped.append(existing)
                skipped += 1
                logger.debug(f"[{i}/{len(shows)}] ⊘ {name} -> already mapped")
                if not dry_run:
                    save_progress(i, mapped, unresolved, invalid_feeds)
                continue
            
            # Check manual RSS mappings first (before API calls)
            feed = None
            if show_id in manual_mappings:
                manual = manual_mappings[show_id]
                feed = manual.get("rss")
                logger.info(f"[{i}/{len(shows)}] 📝 {name} -> {feed} (manual)")
            elif not dry_run:
                # Try to resolve RSS feed via APIs
                feed = itunes_lookup(name, pub)
                if not feed:
                    try:
                        feed = gpodder_lookup(name)
                    except Exception as e:
                        logger.debug(f"gPodder lookup exception for '{name}': {e}")
                        feed = None
            
            # Interactive mode: prompt for unresolved shows
            if not feed and interactive:
                print(f"\n[{i}/{len(shows)}] Unresolved: {name}")
                print(f"  Publisher: {pub}")
                response = input("  Enter RSS URL (or 's' to skip, 'q' to quit): ").strip()
                if response.lower() == 'q':
                    logger.info("User quit interactive mode")
                    break
                elif response.lower() == 's' or not response:
                    feed = None
                else:
                    feed = response
                    # Save to manual mappings
                    if not dry_run:
                        from add_manual_rss import add_manual_rss
                        add_manual_rss(show_id, name, feed, pub)
                        manual_mappings[show_id] = {
                            "spotify_id": show_id,
                            "name": name,
                            "publisher": pub,
                            "rss": feed,
                            "source": "manual",
                            "valid": True
                        }
            
            if feed:
                # Validate RSS feed (skip in dry-run or if manual and trusted)
                is_valid = True
                error_msg = None
                if not dry_run and show_id not in manual_mappings:
                    is_valid, error_msg = validate_rss_feed(
                        feed, 
                        timeout=Config.RSS_VALIDATION_TIMEOUT
                    )
                elif show_id in manual_mappings:
                    # Trust manual entries, but optionally validate
                    if not dry_run:
                        is_valid, error_msg = validate_rss_feed(
                            feed,
                            timeout=Config.RSS_VALIDATION_TIMEOUT
                        )
                
                mapping = {
                    "spotify_id": show_id,
                    "name": name,
                    "publisher": pub,
                    "rss": feed,
                    "source": "manual" if show_id in manual_mappings else "itunes+gpodder",
                    "valid": is_valid,
                }
                
                if not is_valid:
                    invalid_feeds.append({"name": name, "rss": feed, "error": error_msg})
                    logger.warning(f"[{i}/{len(shows)}] ⚠ {name} -> {feed} (invalid: {error_msg})")
                else:
                    logger.info(f"[{i}/{len(shows)}] ✓ {name} -> {feed}")
                
                mapped.append(mapping)
            else:
                unresolved.append(show)
                logger.warning(f"[{i}/{len(shows)}] ? {name} -> no public RSS found")
            
            # Save progress after each show (unless dry-run)
            if not dry_run:
                save_progress(i, mapped, unresolved, invalid_feeds)
            
            # Rate limiting (skip in dry-run)
            if not dry_run:
                time.sleep(Config.API_DELAY)
    
    except KeyboardInterrupt:
        logger.info("\nInterrupted by user")
        if not dry_run:
            save_progress(i, mapped, unresolved, invalid_feeds)
            logger.info(f"Progress saved. Resume with --resume flag")
        return 1
    
    # Write outputs (skip in dry-run)
    if not dry_run:
        try:
            with open(Config.RSS_MAP_FILE, "w", encoding="utf-8") as f:
                json.dump(mapped, f, ensure_ascii=False, indent=2)
            with open(Config.UNRESOLVED_SHOWS_FILE, "w", encoding="utf-8") as f:
                json.dump(unresolved, f, ensure_ascii=False, indent=2)
            clear_progress()  # Clear progress on successful completion
        except Exception as e:
            logger.error(f"Error writing output files: {e}")
            return 1
    else:
        logger.info("\nDRY RUN: Would write:")
        logger.info(f"  - {len(mapped)} mappings to {Config.RSS_MAP_FILE}")
        logger.info(f"  - {len(unresolved)} unresolved shows to {Config.UNRESOLVED_SHOWS_FILE}")
    
    # Summary
    logger.info("")
    logger.info("=" * 60)
    logger.info("Resolution Summary:")
    logger.info(f"  Total shows: {len(shows)}")
    logger.info(f"  Successfully resolved: {len([m for m in mapped if m.get('valid', True)])}")
    logger.info(f"  Skipped (already mapped): {skipped}")
    logger.info(f"  Invalid RSS feeds: {len(invalid_feeds)}")
    logger.info(f"  Unresolved: {len(unresolved)}")
    logger.info("=" * 60)
    
    if invalid_feeds:
        logger.warning("\nInvalid RSS feeds:")
        for item in invalid_feeds:
            logger.warning(f"  - {item['name']}: {item['error']}")
    
    return 0


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Resolve Spotify shows to RSS feeds")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force re-resolution of all shows, even if already mapped"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview operations without writing files or making API calls"
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume from last saved progress"
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Interactive mode: prompt for manual RSS entry for unresolved shows"
    )
    args = parser.parse_args()
    
    sys.exit(main(force=args.force, dry_run=args.dry_run, resume=args.resume, interactive=args.interactive))
