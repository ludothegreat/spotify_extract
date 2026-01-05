"""Export formatters for different output formats."""
import json
import csv
import logging
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False

logger = logging.getLogger(__name__)


def export_format(items: list[dict], output_file: Path, format_type: str) -> None:
    """
    Export items to specified format.
    
    Args:
        items: List of mapping dictionaries
        output_file: Output file path
        format_type: Format type (csv, json, yaml, markdown)
    """
    format_type = format_type.lower()
    
    if format_type == "csv":
        export_csv(items, output_file)
    elif format_type == "json":
        export_json(items, output_file)
    elif format_type == "yaml":
        export_yaml(items, output_file)
    elif format_type == "markdown":
        export_markdown(items, output_file)
    else:
        raise ValueError(f"Unsupported format: {format_type}")


def export_csv(items: list[dict], output_file: Path) -> None:
    """Export to CSV format."""
    if not items:
        logger.warning("No items to export")
        return
    
    fieldnames = ["name", "rss", "publisher", "spotify_id", "source", "valid"]
    
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for item in items:
            row = {
                "name": item.get("name", ""),
                "rss": item.get("rss", ""),
                "publisher": item.get("publisher", ""),
                "spotify_id": item.get("spotify_id", ""),
                "source": item.get("source", ""),
                "valid": str(item.get("valid", True)),
            }
            writer.writerow(row)
    
    logger.info(f"Exported {len(items)} items to CSV: {output_file}")


def export_json(items: list[dict], output_file: Path) -> None:
    """Export to JSON format."""
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    
    logger.info(f"Exported {len(items)} items to JSON: {output_file}")


def export_yaml(items: list[dict], output_file: Path) -> None:
    """Export to YAML format."""
    if not YAML_AVAILABLE:
        raise ImportError("PyYAML is required for YAML export. Install with: pip install pyyaml")
    
    with open(output_file, "w", encoding="utf-8") as f:
        yaml.dump(items, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
    
    logger.info(f"Exported {len(items)} items to YAML: {output_file}")


def export_markdown(items: list[dict], output_file: Path) -> None:
    """Export to Markdown format."""
    lines = [
        "# Spotify Podcast Export",
        "",
        f"Total feeds: {len(items)}",
        "",
        "| Name | RSS URL | Publisher | Source | Valid |",
        "|------|---------|-----------|--------|-------|",
    ]
    
    for item in items:
        name = item.get("name", "")
        rss = item.get("rss", "")
        publisher = item.get("publisher", "")
        source = item.get("source", "")
        valid = "✓" if item.get("valid", True) else "✗"
        
        lines.append(f"| {name} | {rss} | {publisher} | {source} | {valid} |")
    
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    
    logger.info(f"Exported {len(items)} items to Markdown: {output_file}")
