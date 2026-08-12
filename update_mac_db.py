#!/usr/bin/env python3
"""
update_mac_db.py
Creates the SQLite database from local apple_data.json file.
"""

import sqlite3
import json
import re
import os
import sys
import argparse

# Default paths
DEFAULT_DB_PATH = os.path.expanduser("~/.local/share/maclookup/apple_models.db")
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FALLBACK_JSON_PATH = os.path.join(SCRIPT_DIR, "apple_data.json")

def load_local_data():
    """Loads data from the local JSON file."""
    if not os.path.exists(FALLBACK_JSON_PATH):
        print(f"Error: Fallback file not found at {FALLBACK_JSON_PATH}")
        return {}
    
    try:
        with open(FALLBACK_JSON_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print(f"Loaded {len(data)} entries from local file.")
        return data
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in fallback file: {e}")
        return {}
    except Exception as e:
        print(f"Error reading fallback file: {e}")
        return {}

def create_db(data, db_path, verbose=False):
    """Creates or updates the SQLite database."""
    print(f"Creating database at: {db_path}")
    
    # Ensure directory exists
    db_dir = os.path.dirname(db_path)
    if db_dir and not os.path.isdir(db_dir):
        os.makedirs(db_dir, exist_ok=True)

    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    # Drop and recreate table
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
    
    # Create indexes
    c.execute("CREATE INDEX idx_a_number ON models(a_number)")
    c.execute("CREATE INDEX idx_emc ON models(emc)")
    c.execute("CREATE INDEX idx_model_id ON models(model_id)")
    c.execute("CREATE INDEX idx_apple_id ON models(apple_id)")

    count = 0
    for model_id, info in data.items():
        name = info.get("name", "Unknown")
        a_num = info.get("a_number")
        emc = info.get("emc")
        apple_id = info.get("apple_id", model_id)
        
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
    parser = argparse.ArgumentParser(description="Update the MacLookup database from local data")
    parser.add_argument("--db", type=str, help="Path to database file (default: ~/.local/share/maclookup/apple_models.db)")
    parser.add_argument("--verbose", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    db_path = args.db if args.db else DEFAULT_DB_PATH
    
    # Load local data only (skip remote sources)
    print("Loading data from local JSON file...")
    data = load_local_data()
    
    if not data:
        print("Error: No data available.")
        sys.exit(1)
        
    # Create Database
    create_db(data, db_path, verbose=args.verbose)

if __name__ == "__main__":
    main()
