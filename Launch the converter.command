#!/bin/bash
# Double-click this file to launch the Batch WebP Converter.
# On first launch, it creates an isolated environment and installs Pillow.
# (Requires macOS's system Python, which ships the graphical interface.)

cd "$(dirname "$0")" || exit 1

PYSYS="/usr/bin/python3"
VENV=".venv"

if [ ! -d "$VENV" ]; then
    echo "First-time setup: creating the environment…"
    "$PYSYS" -m venv "$VENV" || { echo "Failed to create the environment."; read -r; exit 1; }
fi

PY="$VENV/bin/python3"

if ! "$PY" -c "import PIL" 2>/dev/null; then
    echo "Installing Pillow (one time only)…"
    "$PY" -m pip install --upgrade pip >/dev/null 2>&1
    "$PY" -m pip install Pillow || { echo "Failed to install Pillow."; read -r; exit 1; }
fi

# Optional drag-and-drop (never fails the launch if unavailable).
if ! "$PY" -c "import tkinterdnd2" 2>/dev/null; then
    "$PY" -m pip install tkinterdnd2 >/dev/null 2>&1 || true
fi

exec "$PY" convertisseur_webp.py
