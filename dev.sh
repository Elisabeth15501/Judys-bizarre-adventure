#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [ ! -d ".venv" ]; then
  echo "[dev] creating venv..."
  python3 -m venv .venv
fi
source .venv/bin/activate
python scripts/serve.py "$@"
