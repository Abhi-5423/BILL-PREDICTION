#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python3.11 -m venv backend/.venv
backend/.venv/bin/python -m pip install --upgrade pip
DISABLE_SQLALCHEMY_CEXT=1 backend/.venv/bin/pip install --no-binary=SQLAlchemy -r backend/requirements.txt
command -v npm >/dev/null || { echo "Node.js and npm are required. Install Node.js LTS, then rerun."; exit 1; }
(cd frontend && npm install)
backend/.venv/bin/python -c "from backend.app.database import Base,engine; from backend.app import models; Base.metadata.create_all(bind=engine); print('SQLite database initialized.')"
echo "Setup complete. Run ./start.sh to launch the application."
