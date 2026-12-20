@echo off
setlocal
cd /d "%~dp0"
echo Setting up BILL PREDICTION...
if exist tools\node-v24.24.0-win-x64\node.exe set "PATH=%~dp0tools\node-v24.24.0-win-x64;%PATH%"
python -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 11) else 1)"
if errorlevel 1 (echo Python 3.11 is required. Install Python 3.11 and rerun this script.& exit /b 1)
if not exist backend\.venv python -m venv backend\.venv
call backend\.venv\Scripts\activate.bat
python -m pip install --upgrade pip
set DISABLE_SQLALCHEMY_CEXT=1
pip install --no-binary=SQLAlchemy -r backend\requirements.txt
where npm >nul 2>nul
if errorlevel 1 (echo Node.js and npm are required for the frontend. Install the current LTS release from https://nodejs.org and rerun this script.& exit /b 1)
cd frontend
call npm install
cd ..
python -c "from backend.app.database import Base,engine; from backend.app import models; Base.metadata.create_all(bind=engine); print('SQLite database initialized.')"
echo Setup complete. Run start.bat to launch the application.
