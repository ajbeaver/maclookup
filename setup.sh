#!/bin/bash

# Configuration
SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_BIN="$HOME/.local/bin"
INSTALL_DATA_DIR="$HOME/.local/share/maclookup"
DB_NAME="apple_models.db"
DB_PATH="$INSTALL_DATA_DIR/$DB_NAME"
DATA_REPO_URL="https://github.com/ajbeaver/apple_data.git"
DATA_REPO_DIR="$INSTALL_DATA_DIR/apple_data"

echo "MacLookup Bootstrap Setup"
echo "-------------------------"

# 1. Create directories
echo "Creating directories..."
mkdir -p "$INSTALL_BIN"
mkdir -p "$INSTALL_DATA_DIR"

# 2. Clone the data repository
echo "Cloning Apple Device Identifiers dataset..."
if [ -d "$DATA_REPO_DIR" ]; then
    echo "Existing dataset found. Pulling latest changes..."
    cd "$DATA_REPO_DIR" && git pull
else
    git clone "$DATA_REPO_URL" "$DATA_REPO_DIR"
fi

if [ $? -ne 0 ]; then
    echo "Error: Failed to clone or update the data repository."
    echo "Please check your internet connection or the repository URL."
    exit 1
fi

# 3. Copy scripts
echo "Copying scripts..."
cp "$SOURCE_DIR/maclookup.py" "$INSTALL_BIN/maclookup"
cp "$SOURCE_DIR/update_mac_db.py" "$INSTALL_DATA_DIR/update_mac_db.py"

# 4. Set permissions
echo "Setting permissions..."
chmod +x "$INSTALL_BIN/maclookup"
chmod +x "$INSTALL_DATA_DIR/update_mac_db.py"

# 5. Initialize Database
echo "Initializing database from cloned data..."
# The update script will look for apple_data.json in its own directory.
# We need to ensure the path logic in update_mac_db.py points to the cloned repo or we copy the file.
# Since update_mac_db.py looks in SCRIPT_DIR, we can either copy the JSON there or update the script to look in the repo.
# Easiest approach: Copy the JSON from the repo to the script's directory so the script finds it as fallback.
cp "$DATA_REPO_DIR/apple_data.json" "$INSTALL_DATA_DIR/apple_data.json"

python3 "$INSTALL_DATA_DIR/update_mac_db.py"

if [ $? -eq 0 ]; then
    echo "Setup complete."
    echo "Database location: $DB_PATH"
    echo "Binary location: $INSTALL_BIN/maclookup"
    echo "Data source: $DATA_REPO_DIR"
    echo ""
    echo "Usage examples:"
    echo "  maclookup -a A1466"
    echo "  maclookup -a 1466"
    echo "  maclookup -e 3227"
    echo "  maclookup --update"
else
    echo "Error: Database initialization failed."
    exit 1
fi
