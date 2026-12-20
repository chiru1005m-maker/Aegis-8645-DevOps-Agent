@echo off
echo Starting Aegis-8645 DevOps Agent...

echo Starting Backend API...
start "Aegis Backend" cmd /c "python -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000"

echo Starting React Frontend...
start "Aegis Frontend" cmd /c "cd react-frontend && npm run dev"

echo.
echo Both services are starting up!
echo Backend API: http://localhost:8000
echo React Frontend: http://localhost:5173
echo.
