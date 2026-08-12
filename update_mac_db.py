#!/usr/bin/env python3
"""
update_mac_db.py
Downloads Apple device data from the primary 'ajbeaver/apple_data' repository.
If remote sources fail, it loads data from a local 'apple_data.json' file.
"""

import sqlite3
import json
import urllib.request
import re
import os
import sys
import argparse

# Default paths
DEFAULT_DB_PATH = os.path.expanduser("~/.local/share/maclookup/apple_models.db")
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FALLBACK_JSON_PATH = os.path.join(SCRIPT_DIR, "apple_data.json")

# Remote Data Sources
# Primary: Your new repository
# Secondary: The original source (fallback if your repo is down)
REMOTE_SOURCES = [
    "https://raw.githubusercontent.com/ajbeaver/apple_data/main/apple_data.json",
    "https://raw.githubusercontent.com/kyle-seongwoo-jun/apple-device-identifiers/refs/heads/main/mac-device-identifiers.json",
    "https://raw.githubusercontent.com/kyle-seongwoo-jun/apple-device-identifiers/main/mac-device-identifiers.json",
]

def load_fallback_data():
    """Loads data from the local JSON file."""
    if not os.path.exists(FALLBACK_JSON_PATH):
        print(f"Warning: Fallback file not found at {FALLBACK_JSON_PATH}")
        return {}
    
    try:
        with open(FALLBACK_JSON_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print(f"Loaded {len(data)} entries from local fallback file.")
        return data
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in fallback file: {e}")
        return {}
    except Exception as e:
        print(f"Error reading fallback file: {e}")
        return {}

def download_json(url):
    """Attempts to download JSON from a URL."""
    print(f"Trying: {url}")
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15) as response:
            raw_data = response.read().decode('utf-8')
            data = json.loads(raw_data)
            if isinstance(data, dict):
                print(f"Success! Downloaded {len(data)} entries from {url}")
                return data
            else:
                print(f"Error: Data from {url} is not a dictionary (got {type(data)}).")
                return None
    except Exception as e:
        print(f"Failed: {e}")
        return None

def merge_data(remote_data, fallback_data):
    """Merges remote data into fallback data, prioritizing remote data if available."""
    # Start with fallback to ensure we have a base
    merged = dict(fallback_data)
    
    if remote_data:
        for key, value in remote_data.items():
            if isinstance(value, dict):
                # Normalize remote data structure (handle your new format)
                name = value.get("name") or value.get("marketing_name") or value.get("identifier") or "Unknown"
                a_num = value.get("a_number")
                emc = value.get("emc")
                apple_id = value.get("apple_id") or key
                
                if key in merged:
                    # Update existing if remote has better data
                    if a_num: merged[key]["a_number"] = a_num
                    if emc: merged[key]["emc"] = emc
                    if name != "Unknown": merged[key]["name"] = name
                else:
                    merged[key] = {
                        "name": name,
                        "a_number": a_num,
                        "emc": emc,
                        "apple_id": apple_id
                    }
            elif isinstance(value, str):
                # Handle simple {id: name} maps if the source format varies
                if key in merged:
                    merged[key]["name"] = value
                else:
                    merged[key] = {
                        "name": value,
                        "a_number": None,
                        "emc": None,
                        "apple_id": key
                    }
    return merged

def create_db(merged_data, db_path, verbose=False):
    """Creates or updates the SQLite database."""
    print(f"Creating database at: {db_path}")
    
    # Ensure directory exists
    db_dir = os.path.dirname(db_path)
    if db_dir and not os.path.isdir(db_dir):
        os.makedirs(db_dir, exist_ok=True)

    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    c.execute("DROP TABLE IF EXISTS models")
    c.execute("""
        CREATE TABLE models (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            model_id TEXT UNIQUE,
            marketing_name TEXT,
            a_number TEXT,
            emc TEXT,
            apple_id TEXT,
            year TEXT
        )
    """)
    
    c.execute("CREATE INDEX idx_a_number ON models(a_number)")
    c.execute("CREATE INDEX idx_emc ON models(emc)")
    c.execute("CREATE INDEX idx_model_id ON models(model_id)")
    c.execute("CREATE INDEX idx_apple_id ON models(apple_id)")

    count = 0
    for model_id, info in merged_data.items():
        name = info.get("name", "Unknown")
        a_num = info.get("a_number")
        emc = info.get("emc")
        apple_id = info.get("apple_id")
        
        year = None
        if name and isinstance(name, str):
            match = re.search(r"\b(199[0-9]|20[0-9]{2})\b", name)
            if match:
                year = match.group(1)
        
        c.execute("""
            INSERT OR REPLACE INTO models (model_id, marketing_name, a_number, emc, apple_id, year) 
            VALUES (?, ?, ?, ?, ?, ?)
        """, (model_id, name, a_num, emc, apple_id, year))
        count += 1
        
    conn.commit()
    conn.close()
    print(f"Database created/updated with {count} models.")
    print(f"Location: {db_path}")

def main():
    parser = argparse.ArgumentParser(description="Update the MacLookup database from ajbeaver/apple_data")
    parser.add_argument("--db", type=str, help="Path to database file (default: ~/.local/share/maclookup/apple_models.db)")
    parser.add_argument("--force-fallback", action="store_true", help="Force use of local fallback data only")
    parser.add_argument("--verbose", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    db_path = args.db if args.db else DEFAULT_DB_PATH
    
    # 1. Try to download remote data (prioritizing ajbeaver/apple_data)
    remote_data = None
    if not args.force_fallback:
        for url in REMOTE_SOURCES:
            remote_data = download_json(url)
            if remote_data:
                break
    
    # 2. Load fallback data
    fallback_data = load_fallback_data()
    if not fallback_data and not remote_data:
        print("Error: No data sources available (remote failed and no local fallback).")
        sys.exit(1)
    
    # 3. Merge data
    print("Merging data sources...")
    final_data = merge_data(remote_data, fallback_data)
    
    if not final_data:
        print("Error: Merged data is empty.")
        sys.exit(1)
        
    # 4. Create Database
    create_db(final_data, db_path, verbose=args.verbose)

if __name__ == "__main__":
    main()
