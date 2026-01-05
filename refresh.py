#!/usr/bin/env python3
"""Orchestrate the full Spotify podcast export workflow."""
import subprocess
import sys
import logging
import argparse
from datetime import datetime, UTC
from pathlib import Path
from config import Config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def run_command(cmd: list[str], description: str) -> int:
    """
    Run a command and handle errors.
    
    Args:
        cmd: Command to run as list of strings
        description: Description of what the command does
        
    Returns:
        Exit code (0 for success, non-zero for error)
    """
    logger.info(f"\n{'=' * 60}")
    logger.info(f"Running: {description}")
    logger.info(f"Command: {' '.join(cmd)}")
    logger.info('=' * 60)
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=False)
        return result.returncode
    except subprocess.CalledProcessError as e:
        logger.error(f"Command failed with exit code {e.returncode}")
        return e.returncode
    except FileNotFoundError:
        logger.error(f"Command not found: {cmd[0]}")
        logger.error("Make sure Python is installed and in your PATH")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error running command: {e}")
        return 1


def main() -> int:
    """Main entry point for refresh script."""
    parser = argparse.ArgumentParser(
        description="Export Spotify saved podcasts and generate OPML file",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Full export and resolution
  python refresh.py
  
  # Skip Spotify export (use existing saved_shows.json)
  python refresh.py --skip-export
  
  # Skip RSS resolution (use existing rss_map.json)
  python refresh.py --skip-resolve
  
  # Force re-resolution of all shows
  python refresh.py --force
  
  # Custom output file
  python refresh.py --output my_podcasts.opml
        """
    )
    parser.add_argument(
        "--skip-export",
        action="store_true",
        help="Skip Spotify export step (use existing saved_shows.json)"
    )
    parser.add_argument(
        "--skip-resolve",
        action="store_true",
        help="Skip RSS resolution step (use existing rss_map.json)"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force re-resolution of all shows"
    )
    parser.add_argument(
        "--output",
        default=Config.OPML_OUTPUT_FILE,
        help=f"Output OPML file path (default: {Config.OPML_OUTPUT_FILE})"
    )
    parser.add_argument(
        "--skip-invalid",
        action="store_true",
        help="Skip invalid RSS feeds in OPML output"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging"
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Suppress non-error output"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview operations without writing files or making API calls"
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume from last saved progress (for resolve step)"
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Interactive mode: prompt for manual RSS entry for unresolved shows"
    )
    
    args = parser.parse_args()
    
    # Set logging level
    if args.quiet:
        logging.getLogger().setLevel(logging.ERROR)
    elif args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    logger.info("Starting Spotify podcast export workflow")
    logger.info(f"Started at {datetime.now(UTC).strftime('%Y-%m-%d %H:%M:%SZ')}")
    
    # Step 1: Export saved shows
    if not args.skip_export:
        cmd = [sys.executable, "export_saved_shows.py"]
        if args.dry_run:
            cmd.append("--dry-run")
        exit_code = run_command(cmd, "Exporting saved shows from Spotify")
        if exit_code != 0:
            logger.error("Export step failed")
            return exit_code
    else:
        saved_shows_file = Path(Config.SAVED_SHOWS_FILE)
        if not saved_shows_file.exists():
            logger.error(f"Saved shows file not found: {saved_shows_file}")
            logger.error("Cannot skip export step without existing file")
            return 1
        logger.info("Skipping export step (using existing saved_shows.json)")
    
    # Step 2: Resolve to RSS
    if not args.skip_resolve:
        cmd = [sys.executable, "resolve_to_rss_nokey.py"]
        if args.force:
            cmd.append("--force")
        if args.dry_run:
            cmd.append("--dry-run")
        if args.resume:
            cmd.append("--resume")
        if args.interactive:
            cmd.append("--interactive")
        exit_code = run_command(cmd, "Resolving shows to RSS feeds")
        if exit_code != 0:
            logger.error("Resolution step failed")
            return exit_code
    else:
        rss_map_file = Path(Config.RSS_MAP_FILE)
        if not rss_map_file.exists():
            logger.error(f"RSS map file not found: {rss_map_file}")
            logger.error("Cannot skip resolve step without existing file")
            return 1
        logger.info("Skipping resolve step (using existing rss_map.json)")
    
    # Step 3: Generate OPML
    cmd = [sys.executable, "make_opml.py", "--output", args.output]
    if args.skip_invalid:
        cmd.append("--skip-invalid")
    if args.dry_run:
        cmd.append("--dry-run")
    exit_code = run_command(cmd, "Generating OPML file")
    if exit_code != 0:
        logger.error("OPML generation step failed")
        return exit_code
    
    # Success summary
    logger.info("")
    logger.info("=" * 60)
    logger.info("Workflow completed successfully!")
    logger.info(f"Finished at {datetime.now(UTC).strftime('%Y-%m-%d %H:%M:%SZ')}")
    logger.info(f"Output file: {args.output}")
    logger.info("=" * 60)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())