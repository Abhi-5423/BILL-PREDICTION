@echo off
setlocal
cd /d "%~dp0"
if exist tools\node-v24.24.0-win-x64\node.exe set "PATH=%~dp0tools\node-v24.24.0-win-x64;%PATH%"
if not exist backend\.venv\Scripts\python.exe (echo Run setup.bat first.& exit /b 1)
if not exist frontend\node_modules (echo Run setup.bat first.& exit /b 1)
start "BILL PREDICTION API" powershell -NoExit -Command "Set-Location -LiteralPath '%~dp0backend'; & '.venv\Scripts\python.exe' -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
start "BILL PREDICTION WEB" powershell -NoExit -Command "Set-Location -LiteralPath '%~dp0frontend'; npm run dev"
timeout /t 3 >nul
start "" http://127.0.0.1:5173
