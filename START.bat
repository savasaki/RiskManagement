@echo off
title Risk Management Server

echo.
echo  ==========================================
echo    Risk Management System
echo    Starting server...
echo  ==========================================
echo.

cd /d "%~dp0"

echo [1/2] Installing dependencies...
pip install -r requirements.txt -q 2>nul
if errorlevel 1 (
    pip3 install -r requirements.txt -q 2>nul
)

echo [2/2] Starting server...
echo.
echo  Web UI:      http://localhost:8000
echo  Swagger API: http://localhost:8000/docs
echo.
echo  Press Ctrl+C or close this window to stop
echo  ------------------------------------------
echo.

start http://localhost:8000

python -m uvicorn main:app --reload --port 8000 --no-use-colors 2>nul
if errorlevel 1 (
    uvicorn main:app --reload --port 8000 --no-use-colors
)

pause
