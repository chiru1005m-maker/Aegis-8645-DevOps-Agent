@echo off
REM Start Aegis-8645 Backend API (Windows)

echo Starting Aegis-8645 Backend API...
echo API will be available at http://localhost:8000
echo API Documentation: http://localhost:8000/docs
echo.

python -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000 --reload
