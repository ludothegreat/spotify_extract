#!/usr/bin/env python3
"""Test Spotify authentication and API access."""
import sys
import logging
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from config import Config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main() -> int:
    """Test Spotify authentication."""
    # Validate configuration
    config_errors = Config.validate()
    if config_errors:
        logger.error("Configuration errors:")
        for error in config_errors:
            logger.error(f"  - {error}")
        logger.error("\nPlease set required environment variables or create a .env file.")
        return 1
    
    try:
        logger.info("Initializing Spotify authentication...")
        sp = spotipy.Spotify(
            auth_manager=SpotifyOAuth(
                client_id=Config.SPOTIFY_CLIENT_ID,
                client_secret=Config.SPOTIFY_CLIENT_SECRET,
                redirect_uri=Config.SPOTIFY_REDIRECT_URI,
                scope=Config.SPOTIFY_SCOPE,
                open_browser=True,
                show_dialog=True
            )
        )
        
        logger.info("Testing API access...")
        me = sp.current_user()
        shows = sp.current_user_saved_shows(limit=1)
        
        display_name = me.get('display_name') or me['id']
        logger.info(f"✓ Authenticated as: {display_name}")
        logger.info(f"✓ Saved shows: {shows['total']} total")
        
        if shows["items"]:
            s = shows["items"][0]["show"]
            logger.info(f"✓ Sample show: {s['name']} | id={s['id']}")
        else:
            logger.warning("No saved shows found")
        
        logger.info("\n✓ Authentication test successful!")
        return 0
        
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"✗ Spotify API error: {e}")
        return 1
    except Exception as e:
        logger.error(f"✗ Unexpected error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
