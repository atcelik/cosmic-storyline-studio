#!/usr/bin/env bash
# One-time setup on an Apple Silicon Mac. Run from the project folder:  bash local/setup_mac.sh
# Needs Homebrew (https://brew.sh). Safe to run again: it skips what is already installed.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ "$(uname -s)" != "Darwin" || "$(uname -m)" != "arm64" ]]; then
  echo "This script is for an Apple Silicon Mac (M1/M2/M3/M4)."; exit 1
fi
if ! command -v brew >/dev/null; then
  echo "Homebrew is missing. Install it first (see the guide, step 1), then run this script again."; exit 1
fi

echo "== 1/6 Homebrew packages: ffmpeg, espeak-ng, uv"
brew install ffmpeg espeak-ng uv

echo "== 2/6 Blender and Celestia (3D scenes)"
if [[ -d /Applications/Blender.app ]]; then echo "Blender already installed"; else brew install --cask blender; fi
if [[ -d /Applications/Celestia.app ]]; then echo "Celestia already installed"
else brew install --cask celestia || echo "Celestia could not be installed by Homebrew: download it from celestiaproject.space (see the guide). Without it, 3D shots use Blender."; fi

echo "== 3/6 Python 3.12 environment (.venv) and packages"
uv venv -p 3.12 .venv
uv pip install --python .venv/bin/python -r local/requirements-mac.txt

echo "== 4/6 mflux (FLUX.2 klein text-to-image on the Mac GPU)"
uv tool install --upgrade mflux
uv tool update-shell || true          # puts ~/.local/bin on PATH for new Terminal windows
export PATH="$HOME/.local/bin:$PATH"

echo "== 5/6 Mac settings"
if [[ ! -f config.local.json ]]; then
  cat > config.local.json <<'JSON'
{
  "font_path": "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
  "card_fonts": {
    "brand": "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "title": "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "sub": "/System/Library/Fonts/Supplemental/Arial.ttf",
    "source": "/System/Library/Fonts/Supplemental/Arial.ttf"
  }
}
JSON
fi
[[ -f studio.json ]] || cp studio.example.json studio.json

echo "== 6/6 Check"
.venv/bin/python studio.py doctor
.venv/bin/python -m pytest tests/test_local.py -q || true
echo
echo "Setup finished. Every new Terminal window: cd to this folder, then:  source .venv/bin/activate"
