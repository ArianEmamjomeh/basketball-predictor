# Continuous Improvement System

This document explains how to set up automatic updates so your NBA prediction model continuously improves as games are played.

## Overview

The system includes:
1. **Update Game Results** - Fetches completed game scores from NBA API
2. **Validate Predictions** - Compares predictions to actual results
3. **Update Team Statistics** - Refreshes team stats for better predictions
4. **Retrain Model** - Optionally retrains the model with new data

## Quick Start

### Manual Update

Run a quick update (updates results and validates predictions):
```bash
cd backend
venv\Scripts\activate  # Windows
# or: source venv/bin/activate  # Mac/Linux
python -m app.update_system --quick
```

Run a full update (includes team stats update):
```bash
python -m app.update_system
```

Run a full update with model retraining:
```bash
python -m app.update_system --retrain
```

### Using the API

Trigger an update via API endpoint:
```bash
# Quick update
curl -X POST http://localhost:8000/api/system/update

# Full update with retraining
curl -X POST "http://localhost:8000/api/system/update?retrain=true"
```

## What Each Update Does

### 1. Update Game Results (`update_results.py`)
- Checks games from the past 7 days (configurable)
- Fetches scores from NBA API
- Updates database with:
  - Final scores
  - Game completion status
  - Winner information

### 2. Validate Predictions (`ml_model.py`)
- Finds predictions for completed games
- Compares predicted winner vs actual winner
- Updates `is_correct` field in predictions table
- Calculates accuracy metrics

### 3. Update Team Statistics (`collect_data.py`)
- Fetches latest team stats from NBA API
- Updates win/loss records
- Updates team performance metrics
- Used for better future predictions

### 4. Retrain Model (`train_model.py`)
- Trains model on all available historical data
- Includes newly completed games
- Saves new model with updated accuracy
- Model improves as more data becomes available

## Scheduling Automatic Updates

### Option 1: Windows Task Scheduler

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger (e.g., Daily at 2:00 AM)
4. Action: Start a program
5. Program: `python`
6. Arguments: `-m app.update_system`
7. Start in: `C:\path\to\basketball-predictor\backend`
8. Add condition to run only if computer is on AC power

### Option 2: Cron Job (Linux/Mac)

Add to crontab (`crontab -e`):
```bash
# Update every day at 2 AM
0 2 * * * cd /path/to/basketball-predictor/backend && /path/to/venv/bin/python -m app.update_system

# Update every 6 hours (quick update)
0 */6 * * * cd /path/to/basketball-predictor/backend && /path/to/venv/bin/python -m app.update_system --quick
```

### Option 3: Python Script with Schedule

Create `backend/auto_update.py`:
```python
import schedule
import time
from app.update_system import quick_update, update_all

# Quick update every 6 hours
schedule.every(6).hours.do(quick_update)

# Full update with retraining once per week (Sunday at 3 AM)
schedule.every().sunday.at("03:00").do(lambda: update_all(retrain_model=True))

while True:
    schedule.run_pending()
    time.sleep(3600)  # Check every hour
```

Run it:
```bash
python auto_update.py
```

### Option 4: Render/Vercel Cron Jobs

If deployed on Render:
1. Go to your service dashboard
2. Add a Cron Job
3. Schedule: `0 2 * * *` (daily at 2 AM)
4. Command: `cd backend && python -m app.update_system`

For Vercel, use `vercel.json`:
```json
{
  "crons": [{
    "path": "/api/system/update",
    "schedule": "0 2 * * *"
  }]
}
```

## Recommended Schedule

- **Every 6 hours**: Quick update (results + validation)
- **Daily at 2 AM**: Full update (includes team stats)
- **Weekly (Sunday)**: Full update with model retraining

## Monitoring

Check update logs:
```bash
# View recent updates
python -m app.update_system --quick

# Check prediction accuracy
python -c "from app.models import SessionLocal, Prediction; from sqlalchemy import func; db = SessionLocal(); correct = db.query(func.count(Prediction.id)).filter(Prediction.is_correct == True).scalar(); total = db.query(func.count(Prediction.id)).filter(Prediction.is_correct.isnot(None)).scalar(); print(f'Accuracy: {correct/total*100:.1f}%' if total > 0 else 'No predictions yet'); db.close()"
```

## Troubleshooting

### Update fails silently
- Check NBA API is accessible
- Verify database connection
- Check logs for errors

### Scores not updating
- NBA API may be slow to update scores
- Try running update multiple times
- Check game status in API response

### Model accuracy not improving
- Ensure enough new games are being added
- Check that predictions are being validated
- Consider retraining more frequently

## API Endpoints

- `POST /api/system/update?retrain=false` - Quick update
- `POST /api/system/update?retrain=true` - Full update with retraining

## Files

- `backend/app/update_results.py` - Updates game results
- `backend/app/update_system.py` - Orchestrates all updates
- `backend/app/ml_model.py` - Validates predictions
- `backend/app/collect_data.py` - Updates team stats

## Next Steps

1. Set up scheduled updates
2. Monitor prediction accuracy over time
3. Adjust retraining frequency based on results
4. Consider A/B testing different model parameters

