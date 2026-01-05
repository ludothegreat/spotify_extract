#!/usr/bin/env python3
"""Generate statistics and reports about podcast exports."""
import json
import logging
import sys
from pathlib import Path
from datetime import datetime, UTC
from collections import Counter
from typing import Optional
from config import Config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def calculate_statistics(rss_map_file: Path, saved_shows_file: Path, 
                        unresolved_file: Path) -> dict:
    """
    Calculate statistics from export data.
    
    Returns:
        Dictionary with statistics
    """
    stats = {
        "generated_at": datetime.now(UTC).isoformat(),
        "total_shows": 0,
        "resolved": 0,
        "unresolved": 0,
        "valid_feeds": 0,
        "invalid_feeds": 0,
        "resolution_rate": 0.0,
        "validity_rate": 0.0,
        "publishers": {},
        "languages": {},
        "sources": {},
        "top_unresolved": []
    }
    
    # Load saved shows
    try:
        with open(saved_shows_file, "r", encoding="utf-8") as f:
            saved_shows = json.load(f)
        stats["total_shows"] = len(saved_shows)
    except Exception as e:
        logger.warning(f"Error loading saved shows: {e}")
        saved_shows = []
    
    # Load RSS mappings
    try:
        with open(rss_map_file, "r", encoding="utf-8") as f:
            mappings = json.load(f)
        stats["resolved"] = len(mappings)
        
        # Count valid/invalid
        for m in mappings:
            if m.get("valid", True):
                stats["valid_feeds"] += 1
            else:
                stats["invalid_feeds"] += 1
            
            # Publisher distribution
            pub = m.get("publisher", "Unknown")
            stats["publishers"][pub] = stats["publishers"].get(pub, 0) + 1
            
            # Source distribution
            source = m.get("source", "unknown")
            stats["sources"][source] = stats["sources"].get(source, 0) + 1
    except Exception as e:
        logger.warning(f"Error loading RSS mappings: {e}")
        mappings = []
    
    # Load unresolved
    try:
        with open(unresolved_file, "r", encoding="utf-8") as f:
            unresolved = json.load(f)
        stats["unresolved"] = len(unresolved)
        
        # Top unresolved (by name)
        stats["top_unresolved"] = [
            {"name": u.get("name", "Unknown"), "publisher": u.get("publisher", "Unknown")}
            for u in unresolved[:10]
        ]
    except Exception as e:
        logger.warning(f"Error loading unresolved shows: {e}")
        unresolved = []
    
    # Language distribution from saved shows
    for show in saved_shows:
        langs = show.get("languages", [])
        for lang in langs:
            stats["languages"][lang] = stats["languages"].get(lang, 0) + 1
    
    # Calculate rates
    if stats["total_shows"] > 0:
        stats["resolution_rate"] = (stats["resolved"] / stats["total_shows"]) * 100
    if stats["resolved"] > 0:
        stats["validity_rate"] = (stats["valid_feeds"] / stats["resolved"]) * 100
    
    return stats


def export_html(stats: dict, output_file: Path) -> None:
    """Export statistics as HTML."""
    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Spotify Podcast Export Statistics</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        h1 {{ color: #1DB954; }}
        .stat {{ margin: 10px 0; padding: 10px; background: #f5f5f5; border-radius: 5px; }}
        .stat-label {{ font-weight: bold; }}
        table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #1DB954; color: white; }}
    </style>
</head>
<body>
    <h1>Spotify Podcast Export Statistics</h1>
    <p>Generated: {stats['generated_at']}</p>
    
    <div class="stat">
        <div class="stat-label">Total Shows:</div>
        <div>{stats['total_shows']}</div>
    </div>
    
    <div class="stat">
        <div class="stat-label">Resolved:</div>
        <div>{stats['resolved']} ({stats['resolution_rate']:.1f}%)</div>
    </div>
    
    <div class="stat">
        <div class="stat-label">Unresolved:</div>
        <div>{stats['unresolved']}</div>
    </div>
    
    <div class="stat">
        <div class="stat-label">Valid Feeds:</div>
        <div>{stats['valid_feeds']} ({stats['validity_rate']:.1f}%)</div>
    </div>
    
    <div class="stat">
        <div class="stat-label">Invalid Feeds:</div>
        <div>{stats['invalid_feeds']}</div>
    </div>
    
    <h2>Top Publishers</h2>
    <table>
        <tr><th>Publisher</th><th>Count</th></tr>
"""
    for pub, count in sorted(stats['publishers'].items(), key=lambda x: x[1], reverse=True)[:20]:
        html += f"        <tr><td>{pub}</td><td>{count}</td></tr>\n"
    
    html += """    </table>
    
    <h2>Languages</h2>
    <table>
        <tr><th>Language</th><th>Count</th></tr>
"""
    for lang, count in sorted(stats['languages'].items(), key=lambda x: x[1], reverse=True):
        html += f"        <tr><td>{lang}</td><td>{count}</td></tr>\n"
    
    html += """    </table>
    
    <h2>Resolution Sources</h2>
    <table>
        <tr><th>Source</th><th>Count</th></tr>
"""
    for source, count in sorted(stats['sources'].items(), key=lambda x: x[1], reverse=True):
        html += f"        <tr><td>{source}</td><td>{count}</td></tr>\n"
    
    html += """    </table>
    
    <h2>Top Unresolved Shows</h2>
    <table>
        <tr><th>Name</th><th>Publisher</th></tr>
"""
    for item in stats['top_unresolved']:
        html += f"        <tr><td>{item['name']}</td><td>{item['publisher']}</td></tr>\n"
    
    html += """    </table>
</body>
</html>"""
    
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html)
    
    logger.info(f"Exported HTML statistics to {output_file}")


def export_markdown(stats: dict, output_file: Path) -> None:
    """Export statistics as Markdown."""
    lines = [
        "# Spotify Podcast Export Statistics",
        "",
        f"Generated: {stats['generated_at']}",
        "",
        "## Summary",
        "",
        f"- **Total Shows:** {stats['total_shows']}",
        f"- **Resolved:** {stats['resolved']} ({stats['resolution_rate']:.1f}%)",
        f"- **Unresolved:** {stats['unresolved']}",
        f"- **Valid Feeds:** {stats['valid_feeds']} ({stats['validity_rate']:.1f}%)",
        f"- **Invalid Feeds:** {stats['invalid_feeds']}",
        "",
        "## Top Publishers",
        "",
        "| Publisher | Count |",
        "|-----------|-------|",
    ]
    
    for pub, count in sorted(stats['publishers'].items(), key=lambda x: x[1], reverse=True)[:20]:
        lines.append(f"| {pub} | {count} |")
    
    lines.extend([
        "",
        "## Languages",
        "",
        "| Language | Count |",
        "|----------|-------|",
    ])
    
    for lang, count in sorted(stats['languages'].items(), key=lambda x: x[1], reverse=True):
        lines.append(f"| {lang} | {count} |")
    
    lines.extend([
        "",
        "## Resolution Sources",
        "",
        "| Source | Count |",
        "|--------|-------|",
    ])
    
    for source, count in sorted(stats['sources'].items(), key=lambda x: x[1], reverse=True):
        lines.append(f"| {source} | {count} |")
    
    lines.extend([
        "",
        "## Top Unresolved Shows",
        "",
        "| Name | Publisher |",
        "|------|-----------|",
    ])
    
    for item in stats['top_unresolved']:
        lines.append(f"| {item['name']} | {item['publisher']} |")
    
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    
    logger.info(f"Exported Markdown statistics to {output_file}")


def main() -> int:
    """Main entry point."""
    import argparse
    parser = argparse.ArgumentParser(description="Generate statistics and reports")
    parser.add_argument(
        "--format",
        choices=["json", "html", "markdown"],
        default="json",
        help="Output format (default: json)"
    )
    parser.add_argument(
        "--output",
        help="Output file path (default: stats.{format})"
    )
    args = parser.parse_args()
    
    rss_map_file = Path(Config.RSS_MAP_FILE)
    saved_shows_file = Path(Config.SAVED_SHOWS_FILE)
    unresolved_file = Path(Config.UNRESOLVED_SHOWS_FILE)
    
    if not rss_map_file.exists():
        logger.error(f"RSS map file not found: {rss_map_file}")
        return 1
    
    stats = calculate_statistics(rss_map_file, saved_shows_file, unresolved_file)
    
    # Determine output file
    if args.output:
        output_file = Path(args.output)
    else:
        output_file = Path(f"stats.{args.format}")
    
    # Export in requested format
    if args.format == "json":
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)
        logger.info(f"Exported JSON statistics to {output_file}")
    elif args.format == "html":
        export_html(stats, output_file)
    elif args.format == "markdown":
        export_markdown(stats, output_file)
    
    # Print summary to console
    print("\n" + "=" * 60)
    print("Statistics Summary:")
    print(f"  Total shows: {stats['total_shows']}")
    print(f"  Resolved: {stats['resolved']} ({stats['resolution_rate']:.1f}%)")
    print(f"  Unresolved: {stats['unresolved']}")
    print(f"  Valid feeds: {stats['valid_feeds']} ({stats['validity_rate']:.1f}%)")
    print(f"  Invalid feeds: {stats['invalid_feeds']}")
    print("=" * 60)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
