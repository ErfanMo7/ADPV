#!/bin/bash
set -euo pipefail

# Start backend from this repository root using venv + .env if available.
ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

if [ -d "venv" ]; then
  source "venv/bin/activate"
fi

if [ -f ".env" ]; then
  set -a
  source ".env"
  set +a
fi

if [ -z "${OPENAI_API_KEY:-}" ]; then
  echo "ERROR: OPENAI_API_KEY is not set."
  echo "Set it in .env or export it in your shell, then retry."
  exit 1
fi

echo "Starting backend server on http://localhost:8002 ..."
python main.py






