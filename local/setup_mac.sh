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

echo "== 2/6 Gaia Sky and Blender (3D scenes)"
if [[ -d "/Applications/Gaia Sky.app" || -d "$HOME/Applications/Gaia Sky.app" ]] || command -v gaiasky >/dev/null; then
  echo "Gaia Sky already installed"
else
  # Gaia Sky's Homebrew tap is a third-party tap that Homebrew asks you to trust by hand, so it is not used here.
  echo "Gaia Sky is not installed yet. Install it by hand (guide, Gaia Sky step):"
  echo "  1) on https://gaiasky.space open Downloads and get the macOS (Apple Silicon) .dmg"
  echo "  2) drag Gaia Sky to Applications, open it once (right-click > Open if macOS warns),"
  echo "     download 'Base data' in its dataset manager, then quit it."
  echo "  Until then, 3D shots use Blender."
fi
if [[ -d /Applications/Blender.app ]]; then echo "Blender already installed"; else brew install --cask blender; fi

echo "== 3/6 Python 3.12 environment (.venv) and packages"
if [[ -x .venv/bin/python ]] && .venv/bin/python -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))'; then
  echo ".venv already exists (Python 3.12), keeping it"
else
  uv venv --clear -p 3.12 .venv
fi
uv pip install --python .venv/bin/python -r local/requirements-mac.txt

echo "   Turkish voice for Piper (LANG: tr scripts)"
.venv/bin/python -c "import sys; sys.path.insert(0, 'scripts'); import tts; tts.fetch_voice('tr_TR-fahrettin-medium')" \
  || echo "Turkish voice not downloaded now; it downloads on the first Turkish run."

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
echo "Gaia Sky: open it once by hand and download the base data in its dataset manager (see the guide), then close it."
