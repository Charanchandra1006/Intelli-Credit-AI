@echo off

echo Starting Intelli-Credit FastAPI Backend...
start cmd /k "cd /d d:\AI_Engine && python main.py"

echo Starting Intelli-Credit Next.js Frontend...
start cmd /k "cd /d d:\AI_Engine\frontend && npm run dev"
:: python -m uvicorn main:app --reload
echo Both systems are booting up!
echo The Frontend will be available at: http://localhost:3000
echo The Backend API will be available at: http://localhost:8000
pause
