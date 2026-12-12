#!/bin/bash
# Double-click on macOS or run from a terminal in a cloned project.
set -eu
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null || ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
  echo 'AstraOS needs Python 3.10 or newer. Install Python 3 from https://www.python.org/downloads/.' >&2
  exit 1
fi
echo "Keep this window open while using AstraOS. Press Control-C to stop."
exec python3 ai/server.py --open "$@"
