#!/usr/bin/env python3
"""REST API server for Spotify podcast export tool."""
import json
import logging
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from generate_stats import calculate_statistics
from add_manual_rss import add_manual_rss

app = FastAPI(title="Spotify Podcast Export API", version="1.0.0")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RSSRequest(BaseModel):
    rss_url: str


@app.get("/")
def root():
    """API root."""
    return {
        "name": "Spotify Podcast Export API",
        "version": "1.0.0",
        "endpoints": [
            "GET /shows",
            "POST /shows/{id}/rss",
            "GET /stats",
            "POST /export",
            "GET /health"
        ]
    }


@app.get("/shows")
def get_shows():
    """List all shows with their status."""
    try:
        rss_map_file = Path(Config.RSS_MAP_FILE)
        unresolved_file = Path(Config.UNRESOLVED_SHOWS_FILE)
        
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
        
        return {"shows": shows, "count": len(shows)}
    except Exception as e:
        logger.error(f"Error loading shows: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/shows/{show_id}/rss")
def add_show_rss(show_id: str, request: RSSRequest):
    """Add manual RSS feed for a show."""
    try:
        if add_manual_rss(show_id, request.rss_url):
            return {"success": True, "message": "RSS feed added", "show_id": show_id}
        else:
            raise HTTPException(status_code=400, detail="Failed to add RSS feed")
    except Exception as e:
        logger.error(f"Error adding RSS: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats")
def get_stats():
    """Get statistics."""
    try:
        rss_map_file = Path(Config.RSS_MAP_FILE)
        saved_shows_file = Path(Config.SAVED_SHOWS_FILE)
        unresolved_file = Path(Config.UNRESOLVED_SHOWS_FILE)
        
        stats = calculate_statistics(rss_map_file, saved_shows_file, unresolved_file)
        return stats
    except Exception as e:
        logger.error(f"Error calculating stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/export")
def trigger_export():
    """Trigger export (returns OPML file)."""
    opml_file = Path(Config.OPML_OUTPUT_FILE)
    if not opml_file.exists():
        raise HTTPException(status_code=404, detail="OPML file not found. Run export first.")
    
    return FileResponse(
        opml_file,
        media_type="application/xml",
        filename=opml_file.name
    )


@app.get("/health")
def get_health():
    """Get feed health status."""
    try:
        health_file = Path(Config.FEED_HEALTH_FILE)
        if not health_file.exists():
            return {
                "feeds": [],
                "summary": {"total": 0, "healthy": 0, "broken": 0}
            }
        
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
        
        return {
            "feeds": feeds,
            "summary": {
                "total": len(feeds),
                "healthy": healthy,
                "broken": broken
            }
        }
    except Exception as e:
        logger.error(f"Error loading health data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=Config.WEB_UI_HOST, port=Config.WEB_UI_PORT)
