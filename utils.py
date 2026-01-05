"""Shared utility functions for Spotify podcast export."""
import re
import logging
from typing import Optional
from difflib import SequenceMatcher
import requests
from xml.etree import ElementTree as ET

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
    return SequenceMatcher(a=norm_a, b=norm_b).ratio()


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
