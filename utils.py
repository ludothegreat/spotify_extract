"""Shared utility functions for Spotify podcast export."""
import re
import logging
import hashlib
import hmac
import time
from typing import Optional
from difflib import SequenceMatcher
import requests
from xml.etree import ElementTree as ET
from config import Config

logger = logging.getLogger(__name__)


def normalize_string(s: Optional[str]) -> str:
    """
    Normalize a string for comparison by lowercasing and removing special characters.
    
    Args:
        s: Input string to normalize
        
    Returns:
        Normalized string with only alphanumeric characters and spaces
    """
    s = (s or "").lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def similarity_score(a: str, b: str) -> float:
    """
    Calculate similarity score between two strings using sequence matching.
    
    Args:
        a: First string
        b: Second string
        
    Returns:
        Similarity score between 0.0 and 1.0
    """
    norm_a = normalize_string(a)
    norm_b = normalize_string(b)
    if not norm_a and not norm_b:
        return 1.0
    if not norm_a or not norm_b:
        return 0.0
    
    # Try SequenceMatcher first
    score = SequenceMatcher(a=norm_a, b=norm_b).ratio()
    
    # Fallback to Levenshtein-like distance if score is very low
    if score < 0.3:
        # Simple character overlap check
        a_chars = set(norm_a)
        b_chars = set(norm_b)
        if a_chars and b_chars:
            overlap = len(a_chars & b_chars) / len(a_chars | b_chars)
            score = max(score, overlap * 0.5)  # Weight overlap lower
    
    return score


def validate_rss_feed(url: str, timeout: int = 10) -> tuple[bool, Optional[str]]:
    """
    Validate that an RSS feed URL is accessible and contains valid XML.
    
    Args:
        url: RSS feed URL to validate
        timeout: Request timeout in seconds
        
    Returns:
        Tuple of (is_valid, error_message). error_message is None if valid.
    """
    try:
        response = requests.get(url, timeout=timeout, allow_redirects=True)
        response.raise_for_status()
        
        # Check if content is XML
        content_type = response.headers.get("content-type", "").lower()
        if "xml" not in content_type and "rss" not in content_type:
            # Some feeds don't set proper content-type, try parsing anyway
            pass
        
        # Try to parse as XML
        try:
            ET.fromstring(response.content)
        except ET.ParseError as e:
            return False, f"Invalid XML: {str(e)}"
        
        return True, None
        
    except requests.exceptions.Timeout:
        return False, "Request timeout"
    except requests.exceptions.RequestException as e:
        return False, f"Request failed: {str(e)}"
    except Exception as e:
        logger.warning(f"Unexpected error validating RSS feed {url}: {e}")
        return False, f"Validation error: {str(e)}"


def podcast_index_lookup(show_name: str) -> Optional[str]:
    """
    Look up RSS feed using Podcast Index API.
    
    Args:
        show_name: Name of the podcast show
        
    Returns:
        RSS feed URL if found, None otherwise
    """
    if not Config.PODCAST_INDEX_API_KEY or not Config.PODCAST_INDEX_API_SECRET:
        return None
    
    try:
        # Podcast Index requires authentication via API key + secret
        api_key = Config.PODCAST_INDEX_API_KEY
        api_secret = Config.PODCAST_INDEX_API_SECRET
        
        # Generate auth header
        auth_time = int(time.time())
        auth_string = f"{api_key}{api_secret}{auth_time}"
        auth_hash = hashlib.sha1(auth_string.encode()).hexdigest()
        
        headers = {
            "User-Agent": "SpotifyPodcastExport/1.0",
            "X-Auth-Key": api_key,
            "X-Auth-Date": str(auth_time),
            "Authorization": auth_hash
        }
        
        params = {
            "q": show_name,
            "max": 10
        }
        
        response = requests.get(
            f"{Config.PODCAST_INDEX_URL}/search/byterm",
            params=params,
            headers=headers,
            timeout=Config.ITUNES_TIMEOUT
        )
        response.raise_for_status()
        
        data = response.json()
        feeds = data.get("feeds", [])
        
        if not feeds:
            return None
        
        # Return first result (Podcast Index results are usually well-ranked)
        return feeds[0].get("url")
        
    except requests.exceptions.RequestException as e:
        logger.debug(f"Podcast Index lookup failed for '{show_name}': {e}")
        return None
    except Exception as e:
        logger.debug(f"Unexpected error in Podcast Index lookup for '{show_name}': {e}")
        return None


def filter_shows(shows: list[dict], 
                 publishers: Optional[list[str]] = None,
                 languages: Optional[list[str]] = None,
                 explicit: Optional[bool] = None,
                 valid_only: Optional[bool] = None) -> list[dict]:
    """
    Filter shows based on criteria.
    
    Args:
        shows: List of show dictionaries
        publishers: List of publisher names to include (None = all)
        languages: List of language codes to include (None = all)
        explicit: Filter by explicit content (None = all)
        valid_only: Filter by validity status (None = all)
        
    Returns:
        Filtered list of shows
    """
    filtered = []
    
    for show in shows:
        # Publisher filter
        if publishers:
            pub = (show.get("publisher") or "").lower()
            if not any(p.lower() in pub for p in publishers):
                continue
        
        # Language filter
        if languages:
            show_langs = show.get("languages", [])
            if not any(lang.lower() in [l.lower() for l in show_langs] for lang in languages):
                continue
        
        # Explicit filter
        if explicit is not None:
            if show.get("explicit") != explicit:
                continue
        
        # Validity filter (for RSS mappings)
        if valid_only is not None:
            is_valid = show.get("valid", True)
            if (valid_only and not is_valid) or (not valid_only and is_valid):
                continue
        
        filtered.append(show)
    
    return filtered
