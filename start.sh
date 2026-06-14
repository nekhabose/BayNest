#!/usr/bin/env bash
# Convenience launcher: starts the Flask API and the Vite React dev server.
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"

echo "▶ Starting Flask API on http://localhost:5001 ..."
( cd "$ROOT/backend" && python3 app.py ) &
API_PID=$!

echo "▶ Starting React UI on http://localhost:5173 ..."
( cd "$ROOT/frontend" && npm run dev ) &
UI_PID=$!

trap "echo; echo 'Shutting down...'; kill $API_PID $UI_PID 2>/dev/null" INT TERM
wait
