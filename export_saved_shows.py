#!/usr/bin/env python3
"""Export saved Spotify podcast shows to JSON file."""
import json
import logging
import sys
from pathlib import Path
from typing import Optional
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from config import Config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def fetch_all_saved_shows(sp: spotipy.Spotify) -> list[dict]:
    """
    Fetch all saved shows from Spotify API.
    
    Args:
        sp: Authenticated Spotify client
        
    Returns:
        List of show dictionaries with metadata
    """
    shows = []
    limit = 50
    offset = 0
    
    logger.info("Starting to fetch saved shows from Spotify...")
    
    while True:
        try:
            page = sp.current_user_saved_shows(limit=limit, offset=offset)
            items = page.get("items", [])
            
            for it in items:
                s = it["show"]
                shows.append({
                    "id": s["id"],
                    "name": s["name"],
                    "publisher": s.get("publisher"),
                    "explicit": s.get("explicit"),
                    "languages": s.get("languages"),
                    "spotify_url": s.get("external_urls", {}).get("spotify"),
                    "total_episodes": s.get("total_episodes"),
                })
            
            logger.debug(f"Fetched {len(items)} shows (offset {offset})")
            
            if len(items) < limit:
                break
            offset += limit
            
        except Exception as e:
            logger.error(f"Error fetching shows at offset {offset}: {e}")
            raise
    
    logger.info(f"Successfully fetched {len(shows)} total shows")
    return shows


def main(dry_run: bool = False, batch_profile: Optional[str] = None) -> int:
    """Main entry point for export script."""
    if dry_run:
        logger.info("DRY RUN MODE: No files will be written, no API calls will be made")
        logger.info("Would fetch shows from Spotify and write to saved_shows.json")
        return 0
    
    # Validate configuration
    config_errors = Config.validate()
    if config_errors:
        logger.error("Configuration errors:")
        for error in config_errors:
            logger.error(f"  - {error}")
        logger.error("\nPlease set required environment variables or create a .env file.")
        logger.error("See .env.example for required variables.")
        return 1
    
    try:
        # Initialize Spotify client
        logger.info("Initializing Spotify authentication...")
        sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
            client_id=Config.SPOTIFY_CLIENT_ID,
            client_secret=Config.SPOTIFY_CLIENT_SECRET,
            redirect_uri=Config.SPOTIFY_REDIRECT_URI,
            scope=Config.SPOTIFY_SCOPE,
            open_browser=True,
        ))
        
        # Fetch shows
        shows = fetch_all_saved_shows(sp)
        
        if not shows:
            logger.warning("No saved shows found in your Spotify account")
            return 0
        
        # Write to file
        output_file = Path(Config.SAVED_SHOWS_FILE)
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(shows, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Exported {len(shows)} shows to {output_file}")
        if shows:
            logger.info(f"Sample: {shows[0]['name']} | {shows[0]['id']}")
        
        return 0
        
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Spotify API error: {e}")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Export saved Spotify shows")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview operations without writing files or making API calls"
    )
    parser.add_argument(
        "--batch-profile",
        help="Batch profile name (for processing multiple accounts)"
    )
    args = parser.parse_args()
    sys.exit(main(dry_run=args.dry_run, batch_profile=args.batch_profile))
