#!/bin/bash
# Start both Aegis-8645 Backend and Frontend

echo "Starting Aegis-8645 DevOps Agent..."
echo ""

# Start backend in background
echo "Starting Backend API..."
python -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Wait for backend to start
sleep 3

# Start frontend
echo "Starting React Frontend..."
cd react-frontend
npm run dev &
FRONTEND_PID=$!

echo ""
echo "Aegis-8645 is running!"
echo "Backend API: http://localhost:8000"
echo "React Frontend: http://localhost:5173"
echo ""
echo "Press Ctrl+C to stop all services"

# Wait for user interrupt
trap "kill $BACKEND_PID $FRONTEND_PID; exit" INT
wait
