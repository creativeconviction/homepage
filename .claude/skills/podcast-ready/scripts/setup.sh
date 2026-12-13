#!/usr/bin/env bash
# One-time setup: ffmpeg + a venv with faster-whisper. Usage: setup.sh VENV_DIR
set -e
VENV=${1:-.venv-podcast}
command -v ffmpeg >/dev/null || { apt-get install -y ffmpeg >/dev/null 2>&1 || brew install ffmpeg; }
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install -q faster-whisper numpy
echo "ready: $VENV/bin/python"
