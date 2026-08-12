#!/usr/bin/env python3
"""
maclookup.py
CLI tool to lookup Apple devices by A-Number, EMC, or Model Identifier.

Usage:
  maclookup -a A1466
  maclookup -a 1466
  maclookup -e 3059
  maclookup -u
  maclookup --db /custom/path/apple_models.db -a A1466
  maclookup MacBookAir7,2
"""

import argparse
import sqlite3
import sys
import os
import json

# Default paths
DEFAULT_DB_PATH = os.path.expanduser("~/.local/share/maclookup/apple_models.db")

def ensure_db_dir(db_path):
    """Ensures the directory for the database exists."""
    db_dir = os.path.dirname(db_path)
    if db_dir and not os.path.isdir(db_dir):
        try:
            os.makedirs(db_dir, exist_ok=True)
        except OSError as e:
            print(f"Error: Cannot create directory {db_dir}: {e}")
            sys.exit(1)
    return db_path

def get_db_connection(db_path):
    """Connects to the SQLite database."""
    if not os.path.exists(db_path):
        print(f"Error: Database not found at {db_path}")
        print("Run 'maclookup -u' to create or update the database.")
        sys.exit(1)
    
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error as e:
        print(f"Error: Failed to connect to database: {e}")
        sys.exit(1)

def lookup_by_a_number(conn, query):
    """Searches for models by A-Number. Handles 'A1466' and '1466'."""
    c = conn.cursor()
    
    # Normalize input: if it doesn't start with 'A', add it
    query_clean = query.strip().upper()
    if not query_clean.startswith('A'):
        query_clean = 'A' + query_clean
    
    # Case-insensitive match for A-Number
    c.execute("SELECT * FROM models WHERE a_number = ?", (query_clean,))
    return c.fetchall()

def lookup_by_emc(conn, query):
    """Searches for models by EMC code."""
    c = conn.cursor()
    c.execute("SELECT * FROM models WHERE emc = ?", (query.upper(),))
    return c.fetchall()

def lookup_by_model_id(conn, query):
    """Searches for models by Model Identifier (partial match)."""
    c = conn.cursor()
    c.execute("SELECT * FROM models WHERE model_id LIKE ?", (f'%{query}%',))
    return c.fetchall()

def lookup_by_apple_id(conn, query):
    """Searches for models by Apple Product ID (e.g., iPhone14,2)."""
    c = conn.cursor()
    c.execute("SELECT * FROM models WHERE apple_id = ? OR model_id = ?", (query, query))
    return c.fetchall()

def print_results(results, search_type, query):
    """Formats and prints the search results."""
    if not results:
        print(f"No models found for '{query}' ({search_type})")
        if search_type == "A-Number":
            print("Tip: Ensure the A-Number is correct (e.g., A1466 or 1466).")
        elif search_type == "EMC":
            print("Tip: Ensure the EMC code is correct (e.g., 3059).")
        return

    print(f"Found {len(results)} match(es) for '{query}' ({search_type}):")
    print("-" * 90)
    
    # Header
    print(f"{'MODEL ID':<18} | {'APPLE ID':<15} | {'A-NUMBER':<10} | {'EMC':<8} | {'YEAR':<6} | MODEL NAME")
    print("-" * 90)
    
    for row in results:
        model_id = row['model_id']
        apple_id = row['apple_id'] or "N/A"
        a_num = row['a_number'] if row['a_number'] else "N/A"
        emc = row['emc'] if row['emc'] else "N/A"
        year = row['year'] if row['year'] else "Unknown"
        name = row['marketing_name']
        
        # Truncate long names for alignment
        if len(name) > 45:
            name = name[:42] + "..."
            
        print(f"{model_id:<18} | {apple_id:<15} | {a_num:<10} | {emc:<8} | {year:<6} | {name}")
    
    print("-" * 90)

def update_database(db_path, verbose=False):
    """Triggers the database update process."""
    print("Starting database update...")
    
    # Determine the path to the update script
    # If running from installed location, we assume update_mac_db.py is next to the DB
    update_script_path = os.path.join(os.path.dirname(db_path), "update_mac_db.py")
    
    if not os.path.exists(update_script_path):
        # Fallback: try looking in the same directory as the script itself if installed globally
        script_dir = os.path.dirname(os.path.abspath(__file__))
        update_script_path = os.path.join(script_dir, "update_mac_db.py")
        
        if not os.path.exists(update_script_path):
            print("Error: update_mac_db.py not found. Cannot update database.")
            print("Ensure the update script is in the same directory as the database or the binary.")
            sys.exit(1)

    # Execute the update script
    import subprocess
    cmd = [sys.executable, update_script_path, "--db", db_path]
    if verbose:
        cmd.append("--verbose")
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=False)
        if result.returncode == 0:
            print("Database update completed successfully.")
        else:
            print("Error: Database update failed.")
            sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"Error: Update script failed with code {e.returncode}")
        sys.exit(1)
    except FileNotFoundError:
        print("Error: Python interpreter not found or update script not executable.")
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(
        description="Lookup Apple device models by A-Number, EMC, or Model Identifier.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  maclookup -a A1466
  maclookup -a 1466
  maclookup -e 3059
  maclookup MacBookAir7,2
  maclookup -u
  maclookup --db /custom/path.db -a A1234
        """
    )
    
    parser.add_argument("-a", "--a-number", type=str, help="Lookup by A-Number (e.g., A1466 or 1466)")
    parser.add_argument("-e", "--emc", type=str, help="Lookup by EMC code (e.g., 3059)")
    parser.add_argument("-u", "--update", action="store_true", help="Update the database from remote sources or fallback")
    parser.add_argument("--db", type=str, help="Path to database file (default: ~/.local/share/maclookup/apple_models.db)")
    parser.add_argument("--json", action="store_true", help="Output results as JSON")
    parser.add_argument("--verbose", action="store_true", help="Verbose output for updates")
    
    args = parser.parse_args()
    
    # Resolve DB path
    db_path = args.db if args.db else DEFAULT_DB_PATH
    db_path = ensure_db_dir(db_path)
    
    # Handle Update
    if args.update:
        update_database(db_path, verbose=args.verbose)
        return

    # Ensure DB exists before lookup
    if not args.update and not os.path.exists(db_path):
        print(f"Error: Database not found at {db_path}")
        print("Run 'maclookup -u' to create the database first.")
        sys.exit(1)

    conn = get_db_connection(db_path)
    results = []
    search_type = ""
    query = ""
    
    # Determine search type and execute
    if args.a_number:
        query = args.a_number
        search_type = "A-Number"
        results = lookup_by_a_number(conn, query)
    elif args.emc:
        query = args.emc
        search_type = "EMC"
        results = lookup_by_emc(conn, query)
    elif args.json:
        # If --json is used without a query, show all (or error)
        print("Error: --json requires a query flag (-a, -e, or model ID).")
        sys.exit(1)
    else:
        # Default: Model Identifier or Apple ID search
        if len(sys.argv) > 1 and not sys.argv[1].startswith('-'):
            query = " ".join(sys.argv[1:])
            search_type = "Model/Apple ID"
            # Try Apple ID first, then Model ID
            apple_results = lookup_by_apple_id(conn, query)
            if apple_results:
                results = apple_results
            else:
                results = lookup_by_model_id(conn, query)
        else:
            parser.print_help()
            sys.exit(0)

    # Output results
    if args.json:
        output = []
        for row in results:
            output.append(dict(row))
        print(json.dumps(output, indent=2))
    else:
        print_results(results, search_type, query)

    conn.close()

if __name__ == "__main__":
    main()
