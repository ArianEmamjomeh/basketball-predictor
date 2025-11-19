# Quick Start Guide

Get your NBA Game Predictor up and running in minutes!

## Prerequisites

- Python 3.11+ installed
- Node.js 18+ installed (for frontend)
- Git

## Step 1: Clone and Setup

```bash
cd basketball-predictor
```

## Step 2: Backend Setup

### 2.1 Create Virtual Environment

**Windows:**
```bash
cd backend
python -m venv venv
venv\Scripts\activate
```

**Mac/Linux:**
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
```

### 2.2 Install Dependencies

```bash
pip install -r requirements.txt
```

### 2.3 Initialize Database

```bash
python -m app.models
```

You should see: "Database initialized successfully!"

### 2.4 Collect NBA Data

This step fetches historical NBA game data (takes 2-5 minutes):

```bash
python -m app.collect_data
```

Expected output:
```
Fetching NBA teams...
Added 30 teams to database
Fetching team statistics for 3 seasons...
Fetching game data for 3 seasons...
Data collection completed successfully!
```

### 2.5 Train the ML Model

```bash
python -m app.train_model
```

Expected output:
```
Training model...
Logistic Regression Results:
  Accuracy: 0.6234 (62.34%)
Model saved to: ../models/nba_predictor.pkl
```

### 2.6 Start the API Server

```bash
uvicorn app.main:app --reload
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
```

Test it by visiting: http://localhost:8000 in your browser

## Step 3: Frontend Setup

Open a **new terminal window** (keep the backend running):

### 3.1 Navigate to Frontend

```bash
cd frontend
```

### 3.2 Install Dependencies

```bash
npm install
```

### 3.3 Start Development Server

```bash
npm run dev
```

You should see:
```
  VITE ready in 500 ms

  ➜  Local:   http://localhost:5173/
```

### 3.4 Open the App

Visit http://localhost:5173 in your browser!

## What You Should See

1. **Header**: "NBA Game Predictor" with model accuracy
2. **Toggle Buttons**: "Today's Games" and "Upcoming Games"
3. **Game Cards**: Showing predictions for NBA games with:
   - Team matchups
   - Win probabilities for each team
   - Predicted winner
   - Confidence level

## Troubleshooting

### Backend Issues

**Error: "No module named 'app'"**
- Make sure you're in the `backend` directory
- Make sure your virtual environment is activated

**Error: "Model not trained yet"**
- Run: `python -m app.train_model`

**Error: "No training data available"**
- Run: `python -m app.collect_data` first

**NBA API errors/timeouts:**
- This is normal - the NBA API can be slow or rate-limited
- The script will retry automatically
- Wait a few minutes and try again

### Frontend Issues

**Error: "Failed to fetch predictions"**
- Make sure the backend is running on port 8000
- Check that you can access http://localhost:8000/api/health

**Error: "Cannot find module 'axios'"**
- Run: `npm install` in the frontend directory

**Blank page or errors:**
- Check browser console for errors (F12)
- Make sure both backend and frontend are running

### "No games scheduled" Message

This is normal if:
- It's NBA off-season (June-September)
- No games are scheduled for today
- Try clicking "Upcoming Games" to see future predictions

## Testing the API Directly

You can test the API endpoints using your browser or curl:

```bash
# Get all teams
curl http://localhost:8000/api/teams

# Get today's predictions
curl http://localhost:8000/api/predictions/today

# Get upcoming predictions
curl http://localhost:8000/api/predictions/upcoming

# Get model stats
curl http://localhost:8000/api/model/stats
```

## Next Steps

1. **Explore the code**: Check out the different files to understand how it works
2. **Improve the model**: Try different ML algorithms or features
3. **Add features**: Score predictions, player stats, betting odds, etc.
4. **Deploy**: Follow [DEPLOYMENT.md](DEPLOYMENT.md) to deploy to production
5. **Customize**: Change the UI, add your team's colors, etc.

## Data Updates

To keep predictions fresh:

```bash
# Update team stats and recent games
cd backend
python -m app.collect_data

# Retrain model with new data
python -m app.train_model

# Restart the API server
# Press Ctrl+C and run:
uvicorn app.main:app --reload
```

## Need Help?

- Check the main [README.md](README.md) for detailed documentation
- Review [DEPLOYMENT.md](DEPLOYMENT.md) for deployment instructions
- Open an issue on GitHub if you encounter problems

## Development Tips

- **Backend**: Changes require restarting the server (unless using `--reload`)
- **Frontend**: Changes auto-reload thanks to Vite's HMR
- **Database**: Located at `backend/data/nba_predictions.db`
- **Model**: Located at `backend/models/nba_predictor.pkl`

Enjoy predicting NBA games! 🏀
