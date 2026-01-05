"""Tests for utility functions."""
import pytest
from utils import normalize_string, similarity_score, validate_rss_feed


def test_normalize_string():
    """Test string normalization."""
    assert normalize_string("Hello World!") == "hello world"
    assert normalize_string("Test-String_123") == "test string 123"
    assert normalize_string("  Multiple   Spaces  ") == "multiple spaces"
    assert normalize_string(None) == ""
    assert normalize_string("") == ""


def test_similarity_score():
    """Test similarity scoring."""
    # Exact match
    assert similarity_score("Hello", "Hello") == 1.0
    
    # Similar strings
    score = similarity_score("Hello World", "Hello World!")
    assert score > 0.8
    
    # Different strings
    score = similarity_score("Hello", "Goodbye")
    assert score < 0.5
    
    # Case insensitive
    assert similarity_score("Hello", "hello") == 1.0


def test_validate_rss_feed_valid():
    """Test RSS feed validation with a known valid feed."""
    # Using a well-known podcast RSS feed
    is_valid, error = validate_rss_feed("https://feeds.npr.org/510289/podcast.xml", timeout=10)
    assert is_valid is True
    assert error is None


def test_validate_rss_feed_invalid_url():
    """Test RSS feed validation with invalid URL."""
    is_valid, error = validate_rss_feed("https://invalid-url-that-does-not-exist-12345.com/feed.xml", timeout=5)
    assert is_valid is False
    assert error is not None


def test_validate_rss_feed_timeout():
    """Test RSS feed validation timeout handling."""
    # Using a URL that will timeout (non-routable IP)
    is_valid, error = validate_rss_feed("http://192.0.2.1/feed.xml", timeout=1)
    assert is_valid is False
    assert "timeout" in error.lower() or "failed" in error.lower()
