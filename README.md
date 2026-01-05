# Spotify Podcast Export Tool

Export your saved Spotify podcasts and convert them to an OPML file for use in other podcast applications.

## Overview

This tool helps you migrate your saved Spotify podcasts to other podcast apps by:
1. Exporting your saved shows from Spotify
2. Resolving each show to its public RSS feed (via iTunes and gPodder)
3. Generating an OPML file that can be imported into most podcast apps

## Features

- **Incremental Updates**: Only resolves new shows, skipping already-mapped ones
- **RSS Validation**: Validates RSS feeds to ensure they're accessible
- **Multiple Sources**: Uses both iTunes and gPodder APIs for better coverage
- **Comprehensive Logging**: Detailed logs of the export process
- **Flexible CLI**: Skip steps, force re-resolution, customize output

## Installation

### Prerequisites

- Python 3.8 or higher
- Spotify Developer Account (for API credentials)

### Setup

1. **Clone or download this repository**

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Get Spotify API credentials:**
   - Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
   - Create a new app
   - Note your `Client ID` and `Client Secret`
   - Add `http://127.0.0.1:8888/callback` as a redirect URI

4. **Configure environment variables:**
   
   Create a `.env` file in the project directory:
   ```bash
   SPOTIFY_CLIENT_ID=your_client_id_here
   SPOTIFY_CLIENT_SECRET=your_client_secret_here
   SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback
   ```
   
   Or set them as environment variables:
   ```bash
   export SPOTIFY_CLIENT_ID=your_client_id_here
   export SPOTIFY_CLIENT_SECRET=your_client_secret_here
   ```

## Usage

### Quick Start

Run the full workflow:
```bash
python refresh.py
```

This will:
1. Export your saved shows from Spotify
2. Resolve them to RSS feeds
3. Generate `spotify_podcasts.opml`

### Individual Scripts

You can also run scripts individually:

**Export saved shows:**
```bash
python export_saved_shows.py
```
Output: `saved_shows.json`

**Resolve to RSS feeds:**
```bash
python resolve_to_rss_nokey.py
```
Options:
- `--force`: Re-resolve all shows, even if already mapped

Output: `rss_map.json`, `unresolved_shows.json`

**Generate OPML:**
```bash
python make_opml.py
```
Options:
- `--input`: Input RSS map file (default: `rss_map.json`)
- `--output`: Output OPML file (default: `spotify_podcasts.opml`)
- `--skip-invalid`: Skip invalid RSS feeds in output

### Advanced Usage

**Skip steps (use existing files):**
```bash
# Use existing saved_shows.json, skip export
python refresh.py --skip-export

# Use existing rss_map.json, skip resolution
python refresh.py --skip-resolve
```

**Force re-resolution:**
```bash
# Re-resolve all shows, even if already mapped
python refresh.py --force
```

**Custom output file:**
```bash
python refresh.py --output my_podcasts.opml
```

**Skip invalid feeds:**
```bash
python refresh.py --skip-invalid
```

**Verbose/quiet logging:**
```bash
python refresh.py --verbose  # More detailed logs
python refresh.py --quiet    # Only errors
```

## Output Files

- **`saved_shows.json`**: Raw export of your saved Spotify shows
- **`rss_map.json`**: Mapping of Spotify shows to RSS feeds
- **`unresolved_shows.json`**: Shows that couldn't be resolved to RSS feeds
- **`spotify_podcasts.opml`**: Final OPML file for import into podcast apps

## Configuration

Configuration is managed through environment variables or a `.env` file. See `.env.example` for all available options.

### Key Settings

- `SPOTIFY_CLIENT_ID`: Your Spotify app client ID (required)
- `SPOTIFY_CLIENT_SECRET`: Your Spotify app client secret (required)
- `SPOTIFY_REDIRECT_URI`: OAuth redirect URI (default: `http://127.0.0.1:8888/callback`)
- `API_DELAY`: Delay between API calls in seconds (default: `0.2`)
- `SAVED_SHOWS_FILE`: Output file for saved shows (default: `saved_shows.json`)
- `RSS_MAP_FILE`: Output file for RSS mappings (default: `rss_map.json`)
- `OPML_OUTPUT_FILE`: Output OPML file (default: `spotify_podcasts.opml`)

## How It Works

1. **Export**: Uses Spotify API to fetch all your saved podcast shows
2. **Resolution**: For each show, searches iTunes and gPodder APIs to find the public RSS feed
3. **Validation**: Validates that RSS feeds are accessible and contain valid XML
4. **OPML Generation**: Creates an OPML file with all resolved feeds

### Incremental Updates

The tool supports incremental updates:
- On subsequent runs, it checks `rss_map.json` for already-resolved shows
- Only new shows are resolved, saving time and API calls
- Use `--force` to re-resolve everything

## Troubleshooting

### Authentication Issues

**Problem**: "SPOTIFY_CLIENT_ID is not set"
- **Solution**: Set environment variables or create a `.env` file with your credentials

**Problem**: Authentication fails
- **Solution**: Verify your redirect URI matches exactly: `http://127.0.0.1:8888/callback`
- Make sure the redirect URI is added in your Spotify app settings

### Resolution Issues

**Problem**: Many shows are unresolved
- **Solution**: Some Spotify-exclusive podcasts don't have public RSS feeds
- Check `unresolved_shows.json` to see which shows couldn't be found
- You may need to manually add these to your podcast app

**Problem**: Invalid RSS feeds
- **Solution**: The tool validates feeds automatically
- Invalid feeds are marked but still included in the output
- Use `--skip-invalid` to exclude them from the OPML file

### Rate Limiting

**Problem**: API rate limiting errors
- **Solution**: Increase `API_DELAY` in your `.env` file (e.g., `API_DELAY=0.5`)

## Importing OPML

The generated OPML file can be imported into most podcast apps:

- **Pocket Casts**: Settings → Import/Export → Import OPML
- **Overcast**: Settings → Import → Choose OPML file
- **Apple Podcasts**: File → Import → Choose OPML file
- **AntennaPod**: Settings → Import/Export → Import OPML
- **gPodder**: File → Import OPML

## Limitations

- Some Spotify-exclusive podcasts don't have public RSS feeds and cannot be exported
- The tool relies on iTunes and gPodder APIs, which may not have all podcasts
- RSS feed validation may fail for feeds behind authentication or with unusual formats

## Development

### Running Tests

```bash
python -m pytest tests/
```

### Project Structure

```
.
├── export_saved_shows.py    # Export Spotify shows
├── resolve_to_rss_nokey.py  # Resolve to RSS feeds
├── make_opml.py            # Generate OPML file
├── refresh.py              # Orchestrate workflow
├── config.py               # Configuration management
├── utils.py                # Shared utilities
├── requirements.txt        # Dependencies
└── README.md              # This file
```

## License

This project is provided as-is for personal use.

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.
