#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
[[ -x backend/.venv/bin/python && -d frontend/node_modules ]] || { echo "Run ./setup.sh first."; exit 1; }
(cd backend && .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000) &
API_PID=$!
(cd frontend && npm run dev) &
WEB_PID=$!
trap 'kill "$API_PID" "$WEB_PID" 2>/dev/null || true' EXIT INT TERM
sleep 2
python3 -c "import webbrowser; webbrowser.open('http://127.0.0.1:5173')" || true
wait
