#!/usr/bin/env bash
# Start the Multi-Channel Listing Generator
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Create virtual environment if missing
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate and install deps
source venv/bin/activate
pip install -q -r requirements.txt

# Create instance directory
mkdir -p instance

# Launch
echo "Starting Multi-Channel Listing Generator on port 8031..."
exec uvicorn app:app --host 0.0.0.0 --port 8031 --reload
