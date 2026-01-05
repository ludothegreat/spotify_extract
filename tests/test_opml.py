"""Tests for OPML generation."""
import json
import tempfile
from pathlib import Path
from make_opml import generate_opml


def test_generate_opml_basic():
    """Test basic OPML generation."""
    # Create test data
    test_data = [
        {
            "spotify_id": "test1",
            "name": "Test Podcast 1",
            "publisher": "Test Publisher",
            "rss": "https://example.com/feed1.xml",
            "valid": True
        },
        {
            "spotify_id": "test2",
            "name": "Test Podcast 2",
            "publisher": "",
            "rss": "https://example.com/feed2.xml",
            "valid": True
        }
    ]
    
    with tempfile.TemporaryDirectory() as tmpdir:
        input_file = Path(tmpdir) / "test_rss_map.json"
        output_file = Path(tmpdir) / "test_output.opml"
        
        # Write test data
        with open(input_file, "w", encoding="utf-8") as f:
            json.dump(test_data, f)
        
        # Generate OPML
        result = generate_opml(input_file, output_file)
        assert result == 0
        
        # Check output exists
        assert output_file.exists()
        
        # Check content
        content = output_file.read_text(encoding="utf-8")
        assert "Test Podcast 1" in content
        assert "Test Podcast 2" in content
        assert "https://example.com/feed1.xml" in content
        assert "https://example.com/feed2.xml" in content
        assert "opml" in content.lower()


def test_generate_opml_deduplication():
    """Test that duplicate RSS feeds are deduplicated."""
    test_data = [
        {
            "spotify_id": "test1",
            "name": "Podcast 1",
            "rss": "https://example.com/same-feed.xml",
            "valid": True
        },
        {
            "spotify_id": "test2",
            "name": "Podcast 2",
            "rss": "https://example.com/same-feed.xml",  # Duplicate
            "valid": True
        }
    ]
    
    with tempfile.TemporaryDirectory() as tmpdir:
        input_file = Path(tmpdir) / "test_rss_map.json"
        output_file = Path(tmpdir) / "test_output.opml"
        
        with open(input_file, "w", encoding="utf-8") as f:
            json.dump(test_data, f)
        
        result = generate_opml(input_file, output_file)
        assert result == 0
        
        # Check that feed appears only once
        content = output_file.read_text(encoding="utf-8")
        assert content.count("https://example.com/same-feed.xml") == 1


def test_generate_opml_skip_invalid():
    """Test skipping invalid feeds."""
    test_data = [
        {
            "spotify_id": "test1",
            "name": "Valid Podcast",
            "rss": "https://example.com/valid.xml",
            "valid": True
        },
        {
            "spotify_id": "test2",
            "name": "Invalid Podcast",
            "rss": "https://example.com/invalid.xml",
            "valid": False
        }
    ]
    
    with tempfile.TemporaryDirectory() as tmpdir:
        input_file = Path(tmpdir) / "test_rss_map.json"
        output_file = Path(tmpdir) / "test_output.opml"
        
        with open(input_file, "w", encoding="utf-8") as f:
            json.dump(test_data, f)
        
        # Generate with skip_invalid=True
        result = generate_opml(input_file, output_file, skip_invalid=True)
        assert result == 0
        
        content = output_file.read_text(encoding="utf-8")
        assert "Valid Podcast" in content
        assert "Invalid Podcast" not in content
