@echo off
echo ========================================
echo NBA Predictor - Update Game Results
echo ========================================
echo.

cd backend
call venv\Scripts\activate

echo Running quick update...
python -m app.update_system --quick

echo.
echo Update complete!
pause

