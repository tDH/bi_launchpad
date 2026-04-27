#!/usr/bin/env bash
set -euo pipefail

# Run the API and the web dev server side-by-side.
( cd api && .venv/bin/uvicorn abi_launchpad.main:app --reload --port 8000 ) &
API_PID=$!
( cd web && npm run dev ) &
WEB_PID=$!

trap "kill $API_PID $WEB_PID" EXIT
wait
