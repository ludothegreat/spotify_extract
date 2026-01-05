"""Configuration management for Spotify podcast export tool."""
import os
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional


class Config:
    """Application configuration loaded from environment variables or defaults."""
    
    # Spotify OAuth settings
    SPOTIFY_CLIENT_ID: Optional[str] = os.getenv("SPOTIFY_CLIENT_ID")
    SPOTIFY_CLIENT_SECRET: Optional[str] = os.getenv("SPOTIFY_CLIENT_SECRET")
    SPOTIFY_REDIRECT_URI: str = os.getenv(
        "SPOTIFY_REDIRECT_URI", 
        "http://127.0.0.1:8888/callback"
    )
    SPOTIFY_SCOPE: str = "user-library-read"
    
    # File paths
    SAVED_SHOWS_FILE: str = os.getenv("SAVED_SHOWS_FILE", "saved_shows.json")
    RSS_MAP_FILE: str = os.getenv("RSS_MAP_FILE", "rss_map.json")
    UNRESOLVED_SHOWS_FILE: str = os.getenv(
        "UNRESOLVED_SHOWS_FILE", 
        "unresolved_shows.json"
    )
    OPML_OUTPUT_FILE: str = os.getenv("OPML_OUTPUT_FILE", "spotify_podcasts.opml")
    MANUAL_RSS_MAP_FILE: str = os.getenv("MANUAL_RSS_MAP_FILE", "manual_rss_map.json")
    PROGRESS_FILE: str = os.getenv("PROGRESS_FILE", "progress.json")
    FEED_HEALTH_FILE: str = os.getenv("FEED_HEALTH_FILE", "feed_health.json")
    BACKUP_DIR: str = os.getenv("BACKUP_DIR", "backups")
    
    # API settings
    API_DELAY: float = float(os.getenv("API_DELAY", "0.2"))
    ITUNES_TIMEOUT: int = int(os.getenv("ITUNES_TIMEOUT", "20"))
    GPODDER_TIMEOUT: int = int(os.getenv("GPODDER_TIMEOUT", "20"))
    RSS_VALIDATION_TIMEOUT: int = int(os.getenv("RSS_VALIDATION_TIMEOUT", "10"))
    
    # iTunes API
    ITUNES_URL: str = "https://itunes.apple.com/search"
    ITUNES_COUNTRY: str = "US"
    ITUNES_LIMIT: int = 10
    
    # gPodder API
    GPODDER_OPML: str = "http://gpodder.net/search.opml"
    
    # Podcast Index API (optional)
    PODCAST_INDEX_API_KEY: Optional[str] = os.getenv("PODCAST_INDEX_API_KEY")
    PODCAST_INDEX_API_SECRET: Optional[str] = os.getenv("PODCAST_INDEX_API_SECRET")
    PODCAST_INDEX_URL: str = "https://api.podcastindex.org/api/1.0"
    
    # Web UI settings
    WEB_UI_HOST: str = os.getenv("WEB_UI_HOST", "127.0.0.1")
    WEB_UI_PORT: int = int(os.getenv("WEB_UI_PORT", "5000"))
    
    @classmethod
    def validate(cls) -> list[str]:
        """Validate configuration and return list of missing required settings."""
        errors = []
        if not cls.SPOTIFY_CLIENT_ID:
            errors.append("SPOTIFY_CLIENT_ID is not set")
        if not cls.SPOTIFY_CLIENT_SECRET:
            errors.append("SPOTIFY_CLIENT_SECRET is not set")
        return errors
