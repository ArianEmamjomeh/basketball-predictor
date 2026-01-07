"""
ML Model module for making predictions
Loads trained model and generates predictions for games
"""

import os
import pickle
import numpy as np
from datetime import datetime
from sqlalchemy.orm import Session
from app.models import Game, Team, Prediction
from app.train_model import create_features


class NBAPredictor:
    """NBA Game Prediction Model"""

    def __init__(self, model_path: str = None):
        """Initialize the predictor with a trained model"""
        if model_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            model_path = os.path.join(base_dir, 'models', 'nba_predictor.pkl')

        self.model_path = model_path
        self.model_data = None
        self.model = None
        self.scaler = None
        self.feature_names = None
        self.model_name = None
        self.accuracy = None
        self.version = None

        self.load_model()

    def load_model(self):
        """Load the trained model from disk"""
        if not os.path.exists(self.model_path):
            raise FileNotFoundError(
                f"Model file not found: {self.model_path}\n"
                f"Please run train_model.py first to train a model."
            )

        with open(self.model_path, 'rb') as f:
            self.model_data = pickle.load(f)

        self.model = self.model_data['model']
        self.feature_names = self.model_data['feature_names']
        self.scaler = self.model_data.get('scaler', None)
        self.model_name = self.model_data.get('model_name', 'Unknown')
        self.accuracy = self.model_data.get('accuracy', 0.0)
        self.version = self.model_data.get('version', 'v1.0')

        print(f"Loaded model: {self.model_name} (Accuracy: {self.accuracy:.2%})")
        if self.scaler:
            print("Using feature scaling for predictions")

    def predict_game(self, db: Session, game: Game) -> dict:
        """
        Predict the outcome of a single game

        Returns:
            dict with prediction results including probabilities
        """
        # Create features for this game
        features = create_features(db, game)

        # Convert to numpy array in correct order
        X = np.array([features[name] for name in self.feature_names]).reshape(1, -1)

        # Scale features if scaler is available
        if self.scaler:
            X = self.scaler.transform(X)

        # Make prediction
        prediction = self.model.predict(X)[0]  # 0 = away win, 1 = home win
        probabilities = self.model.predict_proba(X)[0]

        away_win_prob = probabilities[0]
        home_win_prob = probabilities[1]

        # Determine predicted winner
        predicted_winner_id = game.home_team_id if prediction == 1 else game.away_team_id

        # Get team information
        home_team = db.query(Team).filter(Team.id == game.home_team_id).first()
        away_team = db.query(Team).filter(Team.id == game.away_team_id).first()

        result = {
            'game_id': game.id,
            'game_date': game.game_date.isoformat(),
            'home_team': {
                'id': home_team.id,
                'name': home_team.team_name,
                'abbrev': home_team.team_abbrev
            },
            'away_team': {
                'id': away_team.id,
                'name': away_team.team_name,
                'abbrev': away_team.team_abbrev
            },
            'prediction': {
                'predicted_winner_id': predicted_winner_id,
                'predicted_winner': home_team.team_name if prediction == 1 else away_team.team_name,
                'home_win_probability': float(home_win_prob),
                'away_win_probability': float(away_win_prob),
                'confidence': float(max(home_win_prob, away_win_prob))
            },
            'model_info': {
                'model_name': self.model_name,
                'version': self.version,
                'accuracy': self.accuracy
            }
        }

        return result

    def save_prediction(self, db: Session, game_id: int, prediction_result: dict):
        """Save prediction to database"""
        # Check if prediction already exists
        existing_prediction = db.query(Prediction).filter(
            Prediction.game_id == game_id
        ).first()

        if existing_prediction:
            # Update existing prediction
            existing_prediction.predicted_winner_id = prediction_result['prediction']['predicted_winner_id']
            existing_prediction.home_win_probability = prediction_result['prediction']['home_win_probability']
            existing_prediction.away_win_probability = prediction_result['prediction']['away_win_probability']
            existing_prediction.model_version = self.version
            existing_prediction.predicted_at = datetime.utcnow()
        else:
            # Create new prediction
            prediction = Prediction(
                game_id=game_id,
                predicted_winner_id=prediction_result['prediction']['predicted_winner_id'],
                home_win_probability=prediction_result['prediction']['home_win_probability'],
                away_win_probability=prediction_result['prediction']['away_win_probability'],
                model_version=self.version
            )
            db.add(prediction)

        db.commit()

    def get_model_stats(self) -> dict:
        """Get model statistics and metadata"""
        return {
            'model_name': self.model_name,
            'version': self.version,
            'accuracy': self.accuracy,
            'trained_at': self.model_data.get('trained_at', 'Unknown'),
            'num_features': len(self.feature_names),
            'feature_names': self.feature_names
        }


def validate_predictions(db: Session):
    """
    Validate existing predictions against actual game results
    Updates the is_correct field for completed games
    """
    print("Validating predictions...")

    predictions = db.query(Prediction).join(Game).filter(
        Game.is_completed == True,
        Prediction.is_correct.is_(None)
    ).all()

    correct = 0
    total = 0

    for prediction in predictions:
        game = prediction.game

        # Check if prediction was correct
        if game.home_win is not None:
            predicted_home_win = prediction.home_win_probability > 0.5
            is_correct = predicted_home_win == game.home_win

            prediction.is_correct = is_correct
            total += 1

            if is_correct:
                correct += 1

    db.commit()

    if total > 0:
        accuracy = correct / total
        print(f"Validated {total} predictions: {correct} correct ({accuracy:.2%})")
        return accuracy
    else:
        print("No predictions to validate")
        return None
