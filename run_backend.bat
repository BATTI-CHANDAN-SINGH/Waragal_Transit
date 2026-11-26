@echo off
title AI Transportation Backend API
echo ========================================================
echo Starting AI Transportation System Backend API (FastAPI)
echo Target: Warangal, Telangana, India
echo ========================================================
cd /d "%~dp0"
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
pause
