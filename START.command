#!/bin/bash
set -e
cd "$(dirname "$0")"

if [ ! -d "venv" ]; then
  echo "ERROR: venv not found. Run: python3 setup.py"
  exit 1
fi

source venv/bin/activate
python run.py

echo ""
