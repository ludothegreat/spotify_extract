#!/usr/bin/env python3
"""Web UI for Spotify podcast export tool."""
import json
import logging
from pathlib import Path
from flask import Flask, render_template, jsonify, request, send_file
from config import Config
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from generate_stats import calculate_statistics
from add_manual_rss import load_manual_mappings, save_manual_mappings, add_manual_rss

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')

# Get project root directory (parent of web_ui)
PROJECT_ROOT = Path(__file__).parent.parent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@app.route('/')
def index():
    """Main dashboard."""
    return render_template('index.html')


@app.route('/api/shows')
def get_shows():
    """Get all shows with their status."""
    try:
        rss_map_file = PROJECT_ROOT / Config.RSS_MAP_FILE
        saved_shows_file = PROJECT_ROOT / Config.SAVED_SHOWS_FILE
        unresolved_file = PROJECT_ROOT / Config.UNRESOLVED_SHOWS_FILE
        
        shows = []
        
        # Load resolved shows
        if rss_map_file.exists():
            with open(rss_map_file, "r", encoding="utf-8") as f:
                mappings = json.load(f)
                for m in mappings:
                    shows.append({
                        "id": m.get("spotify_id"),
                        "name": m.get("name"),
                        "publisher": m.get("publisher"),
                        "rss": m.get("rss"),
                        "status": "resolved",
                        "valid": m.get("valid", True),
                        "source": m.get("source", "unknown")
                    })
        
        # Load unresolved shows
        if unresolved_file.exists():
            with open(unresolved_file, "r", encoding="utf-8") as f:
                unresolved = json.load(f)
                for u in unresolved:
                    shows.append({
                        "id": u.get("id"),
                        "name": u.get("name"),
                        "publisher": u.get("publisher"),
                        "rss": None,
                        "status": "unresolved",
                        "valid": None,
                        "source": None
                    })
        
        return jsonify({"shows": shows})
    except Exception as e:
        logger.error(f"Error loading shows: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/stats')
def get_stats():
    """Get statistics."""
    try:
        rss_map_file = PROJECT_ROOT / Config.RSS_MAP_FILE
        saved_shows_file = PROJECT_ROOT / Config.SAVED_SHOWS_FILE
        unresolved_file = PROJECT_ROOT / Config.UNRESOLVED_SHOWS_FILE
        
        stats = calculate_statistics(rss_map_file, saved_shows_file, unresolved_file)
        return jsonify(stats)
    except Exception as e:
        logger.error(f"Error calculating stats: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/shows/<show_id>/rss', methods=['POST'])
def add_rss(show_id):
    """Add manual RSS feed for a show."""
    try:
        data = request.json or {}
        rss_url = data.get("rss_url")
        
        if not rss_url:
            return jsonify({"error": "rss_url is required"}), 400
        
        # Get show name for logging
        show_name = None
        saved_shows_file = PROJECT_ROOT / Config.SAVED_SHOWS_FILE
        if saved_shows_file.exists():
            try:
                with open(saved_shows_file, "r", encoding="utf-8") as f:
                    saved_shows = json.load(f)
                    for show in saved_shows:
                        if show.get("id") == show_id:
                            show_name = show.get("name")
                            break
            except:
                pass
        
        if add_manual_rss(show_id, rss_url, show_name):
            return jsonify({"success": True, "message": "RSS feed added"})
        else:
            return jsonify({"error": "Failed to add RSS feed"}), 400
    except Exception as e:
        logger.error(f"Error adding RSS: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/export')
def export_opml():
    """Download OPML file."""
    opml_file = PROJECT_ROOT / Config.OPML_OUTPUT_FILE
    if not opml_file.exists():
        return jsonify({"error": "OPML file not found. Please run export first."}), 404
    
    return send_file(str(opml_file.absolute()), as_attachment=True, mimetype='application/xml')


@app.route('/api/health')
def get_health():
    """Get feed health status."""
    try:
        health_file = PROJECT_ROOT / Config.FEED_HEALTH_FILE
        if not health_file.exists():
            return jsonify({"feeds": [], "summary": {"total": 0, "healthy": 0, "broken": 0}})
        
        with open(health_file, "r", encoding="utf-8") as f:
            health_data = json.load(f)
        
        feeds = []
        healthy = 0
        broken = 0
        
        for rss_url, data in health_data.items():
            score = data.get("health_score", 100.0)
            feeds.append({
                "rss": rss_url,
                "health_score": score,
                "last_checked": data.get("last_checked"),
                "failure_count": data.get("failure_count", 0)
            })
            if score >= 50.0:
                healthy += 1
            else:
                broken += 1
        
        return jsonify({
            "feeds": feeds,
            "summary": {
                "total": len(feeds),
                "healthy": healthy,
                "broken": broken
            }
        })
    except Exception as e:
        logger.error(f"Error loading health data: {e}")
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    app.run(host=Config.WEB_UI_HOST, port=Config.WEB_UI_PORT, debug=True)
