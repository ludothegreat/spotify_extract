#!/usr/bin/env python3
"""Export Spotify playlists (music) to M3U or JSON."""
import json
import logging
import sys
from pathlib import Path
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from config import Config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def fetch_all_playlists(sp: spotipy.Spotify) -> list[dict]:
    """Fetch all user playlists."""
    playlists = []
    limit = 50
    offset = 0
    
    logger.info("Fetching playlists from Spotify...")
    
    while True:
        try:
            page = sp.current_user_playlists(limit=limit, offset=offset)
            items = page.get("items", [])
            
            for item in items:
                playlists.append({
                    "id": item["id"],
                    "name": item["name"],
                    "description": item.get("description"),
                    "public": item.get("public", False),
                    "tracks_count": item.get("tracks", {}).get("total", 0),
                    "spotify_url": item.get("external_urls", {}).get("spotify"),
                })
            
            if len(items) < limit:
                break
            offset += limit
            
        except Exception as e:
            logger.error(f"Error fetching playlists at offset {offset}: {e}")
            raise
    
    logger.info(f"Fetched {len(playlists)} playlists")
    return playlists


def fetch_playlist_tracks(sp: spotipy.Spotify, playlist_id: str) -> list[dict]:
    """Fetch all tracks from a playlist."""
    tracks = []
    limit = 100
    offset = 0
    
    while True:
        try:
            page = sp.playlist_tracks(playlist_id, limit=limit, offset=offset)
            items = page.get("items", [])
            
            for item in items:
                track = item.get("track")
                if track:
                    tracks.append({
                        "name": track["name"],
                        "artist": ", ".join([a["name"] for a in track.get("artists", [])]),
                        "album": track.get("album", {}).get("name"),
                        "duration_ms": track.get("duration_ms"),
                        "spotify_url": track.get("external_urls", {}).get("spotify"),
                    })
            
            if len(items) < limit:
                break
            offset += limit
            
        except Exception as e:
            logger.error(f"Error fetching tracks for playlist {playlist_id}: {e}")
            break
    
    return tracks


def export_m3u(playlists: list[dict], output_file: Path, sp: spotipy.Spotify) -> None:
    """Export playlists to M3U format."""
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        
        for playlist in playlists:
            f.write(f"\n#PLAYLIST:{playlist['name']}\n")
            tracks = fetch_playlist_tracks(sp, playlist["id"])
            
            for track in tracks:
                # M3U format: #EXTINF:duration,artist - title
                duration = (track.get("duration_ms", 0) // 1000) if track.get("duration_ms") else -1
                artist = track.get("artist", "Unknown")
                title = track.get("name", "Unknown")
                f.write(f"#EXTINF:{duration},{artist} - {title}\n")
                # Use Spotify URL (M3U players may not support, but it's the best we have)
                f.write(f"{track.get('spotify_url', '')}\n")
    
    logger.info(f"Exported {len(playlists)} playlists to M3U: {output_file}")


def export_json(playlists: list[dict], output_file: Path, sp: spotipy.Spotify) -> None:
    """Export playlists to JSON format."""
    result = []
    
    for playlist in playlists:
        playlist_data = playlist.copy()
        playlist_data["tracks"] = fetch_playlist_tracks(sp, playlist["id"])
        result.append(playlist_data)
    
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    logger.info(f"Exported {len(playlists)} playlists to JSON: {output_file}")


def main() -> int:
    """Main entry point."""
    import argparse
    parser = argparse.ArgumentParser(description="Export Spotify playlists")
    parser.add_argument(
        "--format",
        choices=["m3u", "json"],
        default="json",
        help="Output format (default: json)"
    )
    parser.add_argument(
        "--output",
        help="Output file path"
    )
    args = parser.parse_args()
    
    # Validate configuration
    config_errors = Config.validate()
    if config_errors:
        logger.error("Configuration errors:")
        for error in config_errors:
            logger.error(f"  - {error}")
        return 1
    
    try:
        sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
            client_id=Config.SPOTIFY_CLIENT_ID,
            client_secret=Config.SPOTIFY_CLIENT_SECRET,
            redirect_uri=Config.SPOTIFY_REDIRECT_URI,
            scope="playlist-read-private playlist-read-collaborative",
            open_browser=True,
        ))
        
        playlists = fetch_all_playlists(sp)
        
        if not playlists:
            logger.warning("No playlists found")
            return 0
        
        # Determine output file
        if args.output:
            output_file = Path(args.output)
        else:
            ext = "m3u" if args.format == "m3u" else "json"
            output_file = Path(f"spotify_playlists.{ext}")
        
        # Export
        if args.format == "m3u":
            export_m3u(playlists, output_file, sp)
        else:
            export_json(playlists, output_file, sp)
        
        return 0
        
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Spotify API error: {e}")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
