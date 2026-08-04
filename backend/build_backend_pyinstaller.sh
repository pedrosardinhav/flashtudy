#!/usr/bin/env bash
# Builds the Python backend into a single executable using PyInstaller (POSIX)
# Requires: pip install pyinstaller

set -e
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DB_PATH="$ROOT_DIR/data/flashstudy.db"
OUT_NAME="flashstudy_backend"

pyinstaller --onefile --add-data "$DB_PATH:data" --name "$OUT_NAME" "$ROOT_DIR/backend/flask_app.py"

if [ -f "dist/$OUT_NAME" ]; then
  echo "Copying dist/$OUT_NAME to backend/$OUT_NAME"
  cp "dist/$OUT_NAME" "backend/$OUT_NAME"
else
  echo "Build failed: dist/$OUT_NAME not found"
  exit 1
fi

echo "Done."
