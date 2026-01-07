"""
FastAPI Backend for NBA Game Prediction Application
Provides REST API endpoints for predictions and game data
"""

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List
import os

from app.models import get_db, Team, Game, Prediction, TeamStats
from app.ml_model import NBAPredictor
from app.nba_api import NBAApiClient

# Initialize FastAPI app
app = FastAPI(
    title="NBA Game Predictor API",
    description="API for predicting NBA game outcomes using machine learning",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize predictor (lazy loading)
predictor = None


def get_predictor():
    """Get or initialize the ML predictor"""
    global predictor
    if predictor is None:
        try:
            predictor = NBAPredictor()
        except FileNotFoundError as e:
            raise HTTPException(
                status_code=503,
                detail="Model not trained yet. Please run train_model.py first."
            )
    return predictor


@app.get("/")
def root():
    """Root endpoint"""
    return {
        "message": "NBA Game Predictor API",
        "version": "1.0.0",
        "endpoints": {
            "predictions_today": "/api/predictions/today",
            "predictions_upcoming": "/api/predictions/upcoming",
            "model_stats": "/api/model/stats",
            "teams": "/api/teams"
        }
    }


@app.get("/api/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


@app.get("/api/teams")
def get_teams(db: Session = Depends(get_db)):
    """Get all NBA teams"""
    teams = db.query(Team).all()

    return {
        "count": len(teams),
        "teams": [
            {
                "id": team.id,
                "team_id": team.team_id,
                "name": team.team_name,
                "abbrev": team.team_abbrev,
                "conference": team.conference,
                "division": team.division
            }
            for team in teams
        ]
    }


@app.get("/api/teams/{team_id}/stats")
def get_team_stats(team_id: int, season: str = None, db: Session = Depends(get_db)):
    """Get team statistics"""
    # Get team
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")

    # Get current season if not specified
    if not season:
        api_client = NBAApiClient()
        season = api_client.get_current_season()

    # Get stats
    stats = db.query(TeamStats).filter(
        TeamStats.team_id == team_id,
        TeamStats.season == season
    ).first()

    if not stats:
        raise HTTPException(status_code=404, detail=f"Stats not found for {season}")

    return {
        "team": {
            "id": team.id,
            "name": team.team_name,
            "abbrev": team.team_abbrev
        },
        "season": season,
        "stats": {
            "wins": stats.wins,
            "losses": stats.losses,
            "win_pct": stats.win_pct,
            "points_per_game": stats.points_per_game,
            "opp_points_per_game": stats.opp_points_per_game,
            "field_goal_pct": stats.field_goal_pct,
            "three_point_pct": stats.three_point_pct,
            "free_throw_pct": stats.free_throw_pct,
            "assists_per_game": stats.assists_per_game,
            "rebounds_per_game": stats.rebounds_per_game,
            "plus_minus": stats.plus_minus
        }
    }


@app.get("/api/predictions/today")
def get_todays_predictions(db: Session = Depends(get_db)):
    """Get predictions for today's games"""
    pred = get_predictor()

    # Get today's date range
    today = datetime.now().date()
    tomorrow = today + timedelta(days=1)

    # Find today's games
    games = db.query(Game).filter(
        Game.game_date >= datetime.combine(today, datetime.min.time()),
        Game.game_date < datetime.combine(tomorrow, datetime.min.time()),
        Game.is_completed == False
    ).all()

    predictions = []
    for game in games:
        try:
            prediction = pred.predict_game(db, game)
            predictions.append(prediction)
        except Exception as e:
            print(f"Error predicting game {game.id}: {e}")
            continue

    return {
        "date": today.isoformat(),
        "count": len(predictions),
        "predictions": predictions
    }


@app.get("/api/predictions/upcoming")
def get_upcoming_predictions(days: int = 7, db: Session = Depends(get_db)):
    """Get predictions for upcoming games"""
    pred = get_predictor()

    # Get date range
    today = datetime.now()
    end_date = today + timedelta(days=days)

    # Find upcoming games
    games = db.query(Game).filter(
        Game.game_date >= today,
        Game.game_date <= end_date,
        Game.is_completed == False
    ).order_by(Game.game_date).all()

    predictions = []
    for game in games:
        try:
            prediction = pred.predict_game(db, game)
            predictions.append(prediction)
        except Exception as e:
            print(f"Error predicting game {game.id}: {e}")
            continue

    return {
        "date_range": {
            "start": today.date().isoformat(),
            "end": end_date.date().isoformat()
        },
        "count": len(predictions),
        "predictions": predictions
    }


@app.get("/api/game/{game_id}/prediction")
def get_game_prediction(game_id: int, db: Session = Depends(get_db)):
    """Get prediction for a specific game"""
    pred = get_predictor()

    # Find game
    game = db.query(Game).filter(Game.id == game_id).first()

    if not game:
        raise HTTPException(status_code=404, detail="Game not found")

    try:
        prediction = pred.predict_game(db, game)
        return prediction
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating prediction: {str(e)}"
        )


@app.get("/api/model/stats")
def get_model_stats(db: Session = Depends(get_db)):
    """Get model performance statistics"""
    pred = get_predictor()

    # Get model metadata
    model_info = pred.get_model_stats()

    # Get prediction accuracy from database
    total_predictions = db.query(Prediction).join(Game).filter(
        Game.is_completed == True,
        Prediction.is_correct.isnot(None)
    ).count()

    correct_predictions = db.query(Prediction).filter(
        Prediction.is_correct == True
    ).count()

    actual_accuracy = correct_predictions / total_predictions if total_predictions > 0 else None

    return {
        "model": model_info,
        "performance": {
            "training_accuracy": model_info['accuracy'],
            "actual_accuracy": actual_accuracy,
            "total_predictions": total_predictions,
            "correct_predictions": correct_predictions
        }
    }


@app.post("/api/model/retrain")
def retrain_model():
    """Trigger model retraining (admin endpoint)"""
    # In production, this should require authentication
    # For now, just return a message
    return {
        "message": "Model retraining should be done via the train_model.py script",
        "instructions": "Run: python -m app.train_model"
    }


@app.post("/api/system/update")
def trigger_update(retrain: bool = False):
    """
    Trigger system update:
    - Updates game results from NBA API
    - Validates predictions
    - Updates team statistics
    - Optionally retrains model
    
    Args:
        retrain: If True, retrain the model after updating data
    """
    from app.update_system import update_all, quick_update
    
    try:
        if retrain:
            update_all(retrain_model=True)
            return {
                "status": "success",
                "message": "Full update completed with model retraining",
                "retrained": True
            }
        else:
            quick_update()
            return {
                "status": "success",
                "message": "Quick update completed (results + validation)",
                "retrained": False
            }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error during update: {str(e)}"
        )


@app.get("/api/games/recent")
def get_recent_games(limit: int = 20, db: Session = Depends(get_db)):
    """Get recent completed games"""
    games = db.query(Game).filter(
        Game.is_completed == True
    ).order_by(Game.game_date.desc()).limit(limit).all()

    results = []
    for game in games:
        home_team = db.query(Team).filter(Team.id == game.home_team_id).first()
        away_team = db.query(Team).filter(Team.id == game.away_team_id).first()

        results.append({
            "game_id": game.id,
            "game_date": game.game_date.isoformat(),
            "home_team": {
                "name": home_team.team_name,
                "abbrev": home_team.team_abbrev,
                "score": game.home_score
            },
            "away_team": {
                "name": away_team.team_name,
                "abbrev": away_team.team_abbrev,
                "score": game.away_score
            },
            "winner": home_team.team_name if game.home_win else away_team.team_name
        })

    return {
        "count": len(results),
        "games": results
    }


@app.get("/api/predictions/results")
def get_prediction_results(limit: int = 50, db: Session = Depends(get_db)):
    """Get past predictions with actual results to show model performance"""
    from app.models import Prediction
    
    # Get completed games that have already happened (past games only)
    now = datetime.now()
    games = db.query(Game).join(Prediction, Game.id == Prediction.game_id, isouter=True).filter(
        Game.is_completed == True,
        Game.home_win.isnot(None),
        Game.game_date < now  # Only include games that have already happened
    ).order_by(Game.game_date.desc()).limit(limit).all()

    results = []
    pred = get_predictor()
    
    for game in games:
        home_team = db.query(Team).filter(Team.id == game.home_team_id).first()
        away_team = db.query(Team).filter(Team.id == game.away_team_id).first()

        if not home_team or not away_team:
            continue

        # Determine actual winner
        actual_winner = home_team.team_name if game.home_win else away_team.team_name
        
        # Use stored prediction if available, otherwise generate one
        stored_prediction = db.query(Prediction).filter(Prediction.game_id == game.id).first()
        
        if stored_prediction:
            # Use stored prediction (made before the game)
            predicted_winner_team = db.query(Team).filter(Team.id == stored_prediction.predicted_winner_id).first()
            predicted_winner = predicted_winner_team.team_name if predicted_winner_team else "Unknown"
            home_win_prob = stored_prediction.home_win_probability
            away_win_prob = stored_prediction.away_win_probability
            confidence = max(home_win_prob, away_win_prob)
            is_correct = stored_prediction.is_correct if stored_prediction.is_correct is not None else (actual_winner == predicted_winner)
        else:
            # Generate retrospective prediction (for display purposes only)
            try:
                prediction_data = pred.predict_game(db, game)
                predicted_winner = prediction_data['prediction']['predicted_winner']
                home_win_prob = prediction_data['prediction']['home_win_probability']
                away_win_prob = prediction_data['prediction']['away_win_probability']
                confidence = prediction_data['prediction']['confidence']
                is_correct = (actual_winner == predicted_winner)
            except Exception as e:
                print(f"Error predicting game {game.id}: {e}")
                continue

        results.append({
            "game_id": game.id,
            "game_date": game.game_date.isoformat(),
            "home_team": {
                "name": home_team.team_name,
                "abbrev": home_team.team_abbrev,
                "score": game.home_score
            },
            "away_team": {
                "name": away_team.team_name,
                "abbrev": away_team.team_abbrev,
                "score": game.away_score
            },
            "actual_winner": actual_winner,
            "predicted_winner": predicted_winner,
            "home_win_probability": float(home_win_prob),
            "away_win_probability": float(away_win_prob),
            "confidence": float(confidence),
            "is_correct": is_correct
        })

    # Calculate accuracy
    correct = sum(1 for r in results if r['is_correct'])
    total = len(results)
    accuracy = correct / total if total > 0 else 0

    return {
        "count": total,
        "correct": correct,
        "accuracy": accuracy,
        "results": results
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
