#!/bin/sh
set -eu
PYTHON_BIN="${PYTHON_BIN:-python3}"
"$PYTHON_BIN" -m uvicorn app:app --host 127.0.0.1 --port 8180 > api.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT INT TERM
curl -fsS --retry 15 --retry-all-errors --retry-delay 1 http://127.0.0.1:8180/health > /dev/null
"$PYTHON_BIN" contract.py
npm test
