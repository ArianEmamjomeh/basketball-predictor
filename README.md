# NBA Game Prediction Application

An MVP application that predicts NBA game outcomes using machine learning and historical data.

## Overview

This application uses machine learning to predict the outcomes of NBA games. It analyzes historical game data, team statistics, recent form, and head-to-head records to generate predictions with confidence levels.

## Features

- Predicts win probabilities for upcoming NBA games
- Uses machine learning (scikit-learn) trained on historical data
- REST API for predictions
- Simple web interface to view predictions

## Tech Stack

**Backend:**
- Python 3.x
- FastAPI
- scikit-learn
- SQLite
- pandas

**Frontend:**
- React
- Vite

## Setup

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create a virtual environment:
```bash
python -m venv venv
```

3. Activate the virtual environment:
- Windows: `venv\Scripts\activate`
- Mac/Linux: `source venv/bin/activate`

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Initialize database (first time only):
```bash
python -m app.models
```

6. Run data collection (first time only):
```bash
python -m app.collect_data
```

7. Train the model (first time only):
```bash
python -m app.train_model
```

8. Add upcoming games (optional):
```bash
python -m app.add_upcoming_games
```

9. Start the API server:
```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

The app will be available at `http://localhost:5173`

## API Endpoints

- `GET /api/predictions/today` - Get predictions for today's games
- `GET /api/predictions/upcoming` - Get predictions for upcoming games (next 7 days)
- `GET /api/predictions/results` - Get past predictions with actual results
- `GET /api/model/stats` - Get model performance statistics
- `POST /api/system/update` - Trigger system update (updates results, validates predictions)
- `POST /api/system/update?retrain=true` - Full update with model retraining

## Continuous Improvement

The system can automatically update game results and improve over time:

**Quick Update** (updates results and validates predictions):
```bash
cd backend
venv\Scripts\activate  # Windows
python -m app.update_system --quick
```

**Full Update with Retraining**:
```bash
python -m app.update_system --retrain
```

**Via API**:
```bash
# Quick update
curl -X POST http://localhost:8000/api/system/update

# Full update with retraining
curl -X POST "http://localhost:8000/api/system/update?retrain=true"
```

Set up scheduled updates using Windows Task Scheduler or cron jobs to run these commands automatically.

## Project Structure

```
basketball-predictor/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI application
│   │   ├── models.py            # Database models
│   │   ├── ml_model.py          # ML model logic
│   │   ├── nba_api.py           # NBA API client
│   │   ├── collect_data.py      # Data collection script
│   │   ├── train_model.py       # Model training script
│   │   ├── add_upcoming_games.py # Add upcoming games
│   │   ├── update_results.py    # Update game results
│   │   └── update_system.py     # Full update system
│   ├── data/                    # SQLite database
│   ├── models/                  # Trained ML models
│   └── requirements.txt
├── frontend/
│   └── src/
├── update-games.bat             # Windows update script
└── README.md
```

## Model Performance

Target accuracy: 60-65% (typical for NBA prediction models)

## Deployment

- Backend: Render (free tier)
- Frontend: Vercel (free tier)

## License

MIT
