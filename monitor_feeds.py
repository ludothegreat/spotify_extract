#!/usr/bin/env python3
"""Monitor RSS feed health over time."""
import json
import logging
import sys
from pathlib import Path
from datetime import datetime, UTC
from typing import Optional
from config import Config
from utils import validate_rss_feed

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_health_data() -> dict:
    """Load feed health tracking data."""
    health_file = Path(Config.FEED_HEALTH_FILE)
    if not health_file.exists():
        return {}
    
    try:
        with open(health_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"Error loading health data: {e}")
        return {}


def save_health_data(health_data: dict) -> None:
    """Save feed health tracking data."""
    health_file = Path(Config.FEED_HEALTH_FILE)
    health_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(health_file, "w", encoding="utf-8") as f:
        json.dump(health_data, f, ensure_ascii=False, indent=2)


def check_feed_health(rss_url: str, health_data: dict) -> dict:
    """
    Check health of a single feed and update tracking.
    
    Returns:
        Health status dictionary
    """
    now = datetime.now(UTC).isoformat()
    is_valid, error_msg = validate_rss_feed(rss_url, timeout=Config.RSS_VALIDATION_TIMEOUT)
    
    if rss_url not in health_data:
        health_data[rss_url] = {
            "history": [],
            "first_seen": now,
            "failure_count": 0,
            "success_count": 0
        }
    
    entry = health_data[rss_url]
    entry["last_checked"] = now
    entry["history"].append({
        "timestamp": now,
        "valid": is_valid,
        "error": error_msg
    })
    
    # Keep only last 100 checks
    if len(entry["history"]) > 100:
        entry["history"] = entry["history"][-100:]
    
    if is_valid:
        entry["success_count"] += 1
    else:
        entry["failure_count"] += 1
    
    # Calculate health score (0-100)
    total_checks = entry["success_count"] + entry["failure_count"]
    if total_checks > 0:
        entry["health_score"] = (entry["success_count"] / total_checks) * 100
    else:
        entry["health_score"] = 100.0 if is_valid else 0.0
    
    return {
        "valid": is_valid,
        "error": error_msg,
        "health_score": entry["health_score"],
        "failure_count": entry["failure_count"],
        "success_count": entry["success_count"]
    }


def monitor_all_feeds(dry_run: bool = False, alert_threshold: float = 50.0) -> int:
    """Monitor all feeds in RSS map."""
    rss_map_file = Path(Config.RSS_MAP_FILE)
    if not rss_map_file.exists():
        logger.error(f"RSS map file not found: {rss_map_file}")
        return 1
    
    try:
        with open(rss_map_file, "r", encoding="utf-8") as f:
            mappings = json.load(f)
    except Exception as e:
        logger.error(f"Error reading {rss_map_file}: {e}")
        return 1
    
    if not isinstance(mappings, list):
        logger.error("RSS map file does not contain a list")
        return 1
    
    health_data = load_health_data()
    
    broken_feeds = []
    healthy_feeds = []
    
    for i, mapping in enumerate(mappings, 1):
        rss_url = mapping.get("rss")
        name = mapping.get("name", "Unknown")
        
        if not rss_url:
            continue
        
        logger.info(f"[{i}/{len(mappings)}] Checking {name}...")
        
        if not dry_run:
            status = check_feed_health(rss_url, health_data)
            
            if status["health_score"] < alert_threshold:
                broken_feeds.append({
                    "name": name,
                    "rss": rss_url,
                    "health_score": status["health_score"],
                    "failure_count": status["failure_count"]
                })
                logger.warning(f"  ⚠ Health score: {status['health_score']:.1f}% (FAILING)")
            else:
                healthy_feeds.append({
                    "name": name,
                    "health_score": status["health_score"]
                })
                logger.info(f"  ✓ Health score: {status['health_score']:.1f}%")
        else:
            logger.info(f"  DRY RUN: Would check {rss_url}")
    
    if not dry_run:
        save_health_data(health_data)
        
        logger.info("\n" + "=" * 60)
        logger.info("Feed Health Summary:")
        logger.info(f"  Total feeds checked: {len(mappings)}")
        logger.info(f"  Healthy feeds: {len(healthy_feeds)}")
        logger.info(f"  Broken feeds (score < {alert_threshold}%): {len(broken_feeds)}")
        logger.info("=" * 60)
        
        if broken_feeds:
            logger.warning("\nBroken Feeds:")
            for feed in broken_feeds:
                logger.warning(f"  - {feed['name']}: {feed['health_score']:.1f}% ({feed['failure_count']} failures)")
    
    return 0


def main() -> int:
    """Main entry point."""
    import argparse
    parser = argparse.ArgumentParser(description="Monitor RSS feed health")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview operations without checking feeds"
    )
    parser.add_argument(
        "--alert-threshold",
        type=float,
        default=50.0,
        help="Health score threshold for alerts (default: 50.0)"
    )
    args = parser.parse_args()
    
    return monitor_all_feeds(dry_run=args.dry_run, alert_threshold=args.alert_threshold)


if __name__ == "__main__":
    sys.exit(main())
