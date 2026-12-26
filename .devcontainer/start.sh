#!/usr/bin/env bash
# Starts the API and the website together. Press Ctrl+C to stop both.
set -e
cd "$(dirname "$0")/.."

if curl --silent --max-time 2 --output /dev/null http://localhost:8000/health; then
  echo "SakanDesk is already running. See the Ports tab for its address."
  exit 0
fi
if [ -n "$ANTHROPIC_API_KEY" ]; then echo "Claude key found: real answers."; else echo "No Claude key: demo mode."; fi

export INTAKE_API_KEY="${INTAKE_API_KEY:-codespace-only-key}" # Switches on the tenant page.
(cd backend && exec python -m uvicorn app.main:app --reload --port 8000) &
api=$!
trap 'kill $api 2>/dev/null' EXIT
cd frontend
# The website never needs the Claude key, so it doesn't get it.
env -u ANTHROPIC_API_KEY npm run dev
