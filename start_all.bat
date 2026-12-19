@echo off
echo ===================================================
echo Starting CloudPulse Agentic Support Hub (Full Stack)
echo ===================================================

echo [1/2] Starting FastAPI Backend on port 8000...
start cmd /k "cd /d %~dp0backend && .\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"

timeout /t 3 /nobreak >nul

echo [2/2] Starting React + Vite Frontend on port 5173...
start cmd /k "cd /d %~dp0frontend && npm run dev"

echo ===================================================
echo Demo is running!
echo Frontend: http://localhost:5173
echo Backend API: http://localhost:8000/docs
echo ===================================================
