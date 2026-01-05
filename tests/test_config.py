"""Tests for configuration management."""
import os
import pytest
from config import Config


def test_config_defaults():
    """Test that config has sensible defaults."""
    assert Config.SPOTIFY_REDIRECT_URI == "http://127.0.0.1:8888/callback"
    assert Config.SPOTIFY_SCOPE == "user-library-read"
    assert Config.SAVED_SHOWS_FILE == "saved_shows.json"
    assert Config.RSS_MAP_FILE == "rss_map.json"
    assert Config.OPML_OUTPUT_FILE == "spotify_podcasts.opml"
    assert Config.API_DELAY == 0.2
    assert Config.ITUNES_TIMEOUT == 20


def test_config_validate():
    """Test configuration validation."""
    # Save original values
    original_id = Config.SPOTIFY_CLIENT_ID
    original_secret = Config.SPOTIFY_CLIENT_SECRET
    
    # Test with missing credentials
    Config.SPOTIFY_CLIENT_ID = None
    Config.SPOTIFY_CLIENT_SECRET = None
    errors = Config.validate()
    assert len(errors) == 2
    assert "SPOTIFY_CLIENT_ID" in errors[0]
    assert "SPOTIFY_CLIENT_SECRET" in errors[1]
    
    # Test with credentials set
    Config.SPOTIFY_CLIENT_ID = "test_id"
    Config.SPOTIFY_CLIENT_SECRET = "test_secret"
    errors = Config.validate()
    assert len(errors) == 0
    
    # Restore original values
    Config.SPOTIFY_CLIENT_ID = original_id
    Config.SPOTIFY_CLIENT_SECRET = original_secret
