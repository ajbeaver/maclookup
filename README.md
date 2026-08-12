# MacLookup

A command-line tool to lookup Apple device models by A-Number, EMC code, or Model Identifier. Data is stored in a local SQLite database with automatic updates from remote sources.

## Features

- Lookup Apple devices by A-Number (e.g., `A1466` or `1466`)
- Search by EMC code (e.g., `3059`)
- Query by Model Identifier or Apple ID (e.g., `MacBookAir7,2`)
- JSON output for programmatic use
- Automatic database updates from GitHub sources
- Fallback to local JSON if remote sources fail

## Installation

Run the setup script to install the tool and initialize the database:

```bash
chmod +x setup.sh
./setup.sh
```

This will:
- Clone the Apple device identifiers dataset
- Install the `maclookup` binary to `~/.local/bin`
- Create the database at `~/.local/share/maclookup/apple_models.db`

## Usage

Basic lookups:
```bash
maclookup -a A1466
maclookup -a 1466
maclookup -e 3059
maclookup MacBookAir7,2
```

Update the database:
```bash
maclookup --update
```

JSON output:
```bash
maclookup -a A1466 --json
```

Custom database path:
```bash
maclookup --db /path/to/custom.db -a A1466
```

## Files

- `maclookup.py` - Main CLI tool
- `update_mac_db.py` - Database update script with remote source fallback
- `setup.sh` - Bootstrap installation script
- `apple_data.json` - Local fallback data (created during setup)

## Requirements

- Python 3.6+
- Bash (for setup script)
- Git (for cloning data repository)

## Database Structure

The SQLite database contains a `models` table with the following columns:
- `model_id` - Model identifier (e.g., MacBookAir7,2)
- `marketing_name` - Human-readable model name
- `a_number` - Apple A-Number (e.g., A1466)
- `emc` - EMC code
- `apple_id` - Internal Apple identifier
- `year` - Release year (extracted from name if available)

## Data Sources

Primary source: `ajbeaver/apple_data` repository
Fallback sources: Alternative repositories and local JSON file

The tool attempts to download from remote sources in order, falling back to local data if all remote connections fail.
