#!/usr/bin/env bash
# Build and package the binary with its shared resources. No global terminal changes.
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname -- "$SCRIPT_DIR")"
PREFIX="${PREFIX:-$HOME/.local}"
cd "$PROJECT_DIR"
cargo build --release
mkdir -p "$PREFIX/bin" "$PREFIX/share/sislabforge"
cp target/release/sislabforge "$PREFIX/bin/sislabforge"
cp -R scripts assets skills "$PREFIX/share/sislabforge/"
cp LICENSE "$PREFIX/share/sislabforge/"
echo "Instalado en $PREFIX/bin/sislabforge"
echo "Dependencias Python: python3 -m pip install -r $PREFIX/share/sislabforge/scripts/requirements.txt"
echo "Para capturas: Alacritty, fish y COSMIC/cosmic-screenshot, Hyprland/grim o Xvfb/xdotool/ImageMagick."
echo "Para PDF: LibreOffice. La configuración existente de Alacritty y fish se conserva."
