#!/bin/bash
set -eu
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null || ! python3 -c 'import sys;sys.exit(sys.version_info<(3,12))'; then
  echo 'Python 3.12以降を https://www.python.org/downloads/macos/ からインストールし、このファイルを開き直してください。'; read -r -p 'Returnで閉じる ' _; exit 1
fi
project_dir="$(pwd)"
private_dir="${PHOTOMI_PRIVATE_DIR:-${project_dir}-private}"
if [ ! -x "$private_dir/.venv/bin/python" ]; then python3 -m venv "$private_dir/.venv"; fi
if ! "$private_dir/.venv/bin/python" -c 'from PIL import Image,ImageCms; from PIL import features; assert features.check("webp")' 2>/dev/null; then
  "$private_dir/.venv/bin/python" -m pip install -r studio/requirements.txt
fi
exec "$private_dir/.venv/bin/python" studio/server.py
