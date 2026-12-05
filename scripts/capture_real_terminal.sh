#!/usr/bin/env bash
# Compatibility entrypoint. Uses configured Alacritty + fish, with completion tracking.
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$SCRIPT_DIR/labforge.py" capture --command "$1" --out "$2" --cwd "${STARTDIR:-$PWD}" --timeout "${CAPTURE_TIMEOUT:-120}"
