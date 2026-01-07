# Start Backend Server
Write-Host "Starting NBA Predictor Backend..." -ForegroundColor Green
cd backend
.\venv\Scripts\Activate.ps1
Write-Host "Starting server on http://localhost:8000" -ForegroundColor Cyan
uvicorn app.main:app --reload

