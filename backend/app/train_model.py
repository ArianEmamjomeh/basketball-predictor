"""
Machine Learning model training script
Trains a model to predict NBA game outcomes
"""

import sys
import os
import pickle
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score, roc_auc_score, classification_report
from app.models import SessionLocal, Team, Game, TeamStats


def get_team_stats_at_date(db: Session, team_id: int, season: str) -> dict:
    """Get team statistics for a given season"""
    stats = db.query(TeamStats).filter(
        TeamStats.team_id == team_id,
        TeamStats.season == season
    ).first()

    if not stats:
        return {
            'win_pct': 0.5,
            'points_per_game': 100.0,
            'opp_points_per_game': 100.0,
            'field_goal_pct': 0.45,
            'three_point_pct': 0.35,
            'rebounds_per_game': 45.0,
            'assists_per_game': 25.0,
            'plus_minus': 0.0
        }

    return {
        'win_pct': stats.win_pct,
        'points_per_game': stats.points_per_game,
        'opp_points_per_game': stats.opp_points_per_game,
        'field_goal_pct': stats.field_goal_pct,
        'three_point_pct': stats.three_point_pct,
        'rebounds_per_game': stats.rebounds_per_game,
        'assists_per_game': stats.assists_per_game,
        'plus_minus': stats.plus_minus
    }


def calculate_recent_form(db: Session, team_id: int, before_date: datetime, n_games: int = 10) -> float:
    """Calculate team's recent form (win rate in last N games)"""
    # Get recent games for this team
    recent_games = db.query(Game).filter(
        ((Game.home_team_id == team_id) | (Game.away_team_id == team_id)),
        Game.game_date < before_date,
        Game.is_completed == True
    ).order_by(Game.game_date.desc()).limit(n_games).all()

    if not recent_games:
        return 0.5  # Default to 50% if no recent games

    wins = 0
    for game in recent_games:
        if game.home_team_id == team_id and game.home_win:
            wins += 1
        elif game.away_team_id == team_id and not game.home_win:
            wins += 1

    return wins / len(recent_games)


def calculate_head_to_head(db: Session, home_team_id: int, away_team_id: int, before_date: datetime, n_games: int = 5) -> float:
    """Calculate head-to-head win rate for home team"""
    h2h_games = db.query(Game).filter(
        ((Game.home_team_id == home_team_id) & (Game.away_team_id == away_team_id)) |
        ((Game.home_team_id == away_team_id) & (Game.away_team_id == home_team_id)),
        Game.game_date < before_date,
        Game.is_completed == True
    ).order_by(Game.game_date.desc()).limit(n_games).all()

    if not h2h_games:
        return 0.5  # Default to 50% if no history

    home_wins = 0
    for game in h2h_games:
        if game.home_team_id == home_team_id and game.home_win:
            home_wins += 1
        elif game.away_team_id == home_team_id and not game.home_win:
            home_wins += 1

    return home_wins / len(h2h_games)


def create_features(db: Session, game: Game) -> dict:
    """Create feature vector for a game"""

    # Get team stats
    home_stats = get_team_stats_at_date(db, game.home_team_id, game.season)
    away_stats = get_team_stats_at_date(db, game.away_team_id, game.season)

    # Calculate recent form
    home_form = calculate_recent_form(db, game.home_team_id, game.game_date)
    away_form = calculate_recent_form(db, game.away_team_id, game.game_date)

    # Calculate head-to-head
    h2h_win_rate = calculate_head_to_head(db, game.home_team_id, game.away_team_id, game.game_date)

    # Create feature dictionary
    features = {
        # Win percentages
        'home_win_pct': home_stats['win_pct'],
        'away_win_pct': away_stats['win_pct'],
        'win_pct_diff': home_stats['win_pct'] - away_stats['win_pct'],

        # Offensive stats
        'home_ppg': home_stats['points_per_game'],
        'away_ppg': away_stats['points_per_game'],
        'ppg_diff': home_stats['points_per_game'] - away_stats['points_per_game'],

        # Defensive stats
        'home_opp_ppg': home_stats['opp_points_per_game'],
        'away_opp_ppg': away_stats['opp_points_per_game'],
        'opp_ppg_diff': away_stats['opp_points_per_game'] - home_stats['opp_points_per_game'],

        # Shooting percentages
        'home_fg_pct': home_stats['field_goal_pct'],
        'away_fg_pct': away_stats['field_goal_pct'],
        'fg_pct_diff': home_stats['field_goal_pct'] - away_stats['field_goal_pct'],

        'home_3p_pct': home_stats['three_point_pct'],
        'away_3p_pct': away_stats['three_point_pct'],
        '3p_pct_diff': home_stats['three_point_pct'] - away_stats['three_point_pct'],

        # Other stats
        'home_rpg': home_stats['rebounds_per_game'],
        'away_rpg': away_stats['rebounds_per_game'],
        'rpg_diff': home_stats['rebounds_per_game'] - away_stats['rebounds_per_game'],

        'home_apg': home_stats['assists_per_game'],
        'away_apg': away_stats['assists_per_game'],
        'apg_diff': home_stats['assists_per_game'] - away_stats['assists_per_game'],

        # Plus/minus
        'home_plus_minus': home_stats['plus_minus'],
        'away_plus_minus': away_stats['plus_minus'],
        'plus_minus_diff': home_stats['plus_minus'] - away_stats['plus_minus'],

        # Recent form
        'home_form': home_form,
        'away_form': away_form,
        'form_diff': home_form - away_form,

        # Head to head
        'h2h_win_rate': h2h_win_rate,

        # Home court advantage (implicit feature, always 1 for home team)
        'home_court': 1.0
    }

    return features


def prepare_training_data(db: Session):
    """Prepare training data from completed games"""
    print("Preparing training data from completed games...")

    # Get all completed games
    completed_games = db.query(Game).filter(
        Game.is_completed == True,
        Game.home_win.isnot(None)
    ).all()

    print(f"Found {len(completed_games)} completed games")

    # Create features and labels
    X = []
    y = []

    for i, game in enumerate(completed_games):
        if i % 100 == 0:
            print(f"  Processing game {i}/{len(completed_games)}...")

        features = create_features(db, game)
        X.append(list(features.values()))
        y.append(1 if game.home_win else 0)

    # Convert to numpy arrays
    X = np.array(X)
    y = np.array(y)

    # Get feature names
    feature_names = list(create_features(db, completed_games[0]).keys())

    print(f"Created dataset with {len(X)} samples and {len(feature_names)} features")
    print(f"Home team wins: {sum(y)} ({sum(y)/len(y)*100:.1f}%)")

    return X, y, feature_names


def train_model(X, y, feature_names):
    """Train and evaluate the model"""
    print("\nTraining model...")

    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print(f"Training set: {len(X_train)} samples")
    print(f"Test set: {len(X_test)} samples")

    # Scale features for better convergence
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # Train multiple models with improved hyperparameters
    models = {
        'Logistic Regression': {
            'model': LogisticRegression(max_iter=5000, random_state=42, solver='lbfgs'),
            'use_scaling': True
        },
        'Random Forest': {
            'model': RandomForestClassifier(n_estimators=200, random_state=42, max_depth=15, min_samples_split=5),
            'use_scaling': False
        },
        'Gradient Boosting': {
            'model': GradientBoostingClassifier(n_estimators=100, random_state=42, max_depth=5, learning_rate=0.1),
            'use_scaling': False
        }
    }

    best_model = None
    best_scaler = None
    best_score = 0
    best_name = ""

    for name, model_config in models.items():
        print(f"\nTraining {name}...")
        model = model_config['model']
        use_scaling = model_config['use_scaling']
        
        if use_scaling:
            model.fit(X_train_scaled, y_train)
            y_pred = model.predict(X_test_scaled)
            y_pred_proba = model.predict_proba(X_test_scaled)[:, 1]
        else:
            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)
            y_pred_proba = model.predict_proba(X_test)[:, 1]

        # Evaluation
        accuracy = accuracy_score(y_test, y_pred)
        precision = precision_score(y_test, y_pred)
        recall = recall_score(y_test, y_pred)
        roc_auc = roc_auc_score(y_test, y_pred_proba)

        print(f"\n{name} Results:")
        print(f"  Accuracy:  {accuracy:.4f} ({accuracy*100:.2f}%)")
        print(f"  Precision: {precision:.4f}")
        print(f"  Recall:    {recall:.4f}")
        print(f"  ROC-AUC:   {roc_auc:.4f}")

        if accuracy > best_score:
            best_score = accuracy
            best_model = model
            best_scaler = scaler if use_scaling else None
            best_name = name

    print(f"\nBest model: {best_name} with accuracy {best_score:.4f}")

    # Feature importance (if available)
    if hasattr(best_model, 'feature_importances_'):
        print("\nTop 10 Most Important Features:")
        importances = best_model.feature_importances_
        indices = np.argsort(importances)[::-1][:10]

        for i, idx in enumerate(indices, 1):
            print(f"  {i}. {feature_names[idx]}: {importances[idx]:.4f}")

    return best_model, best_name, best_score, best_scaler


def save_model(model, model_name, accuracy, feature_names, scaler=None):
    """Save the trained model to disk"""
    print("\nSaving model...")

    # Create models directory
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    models_dir = os.path.join(base_dir, 'models')
    os.makedirs(models_dir, exist_ok=True)

    # Save model
    model_path = os.path.join(models_dir, 'nba_predictor.pkl')

    model_data = {
        'model': model,
        'model_name': model_name,
        'accuracy': accuracy,
        'feature_names': feature_names,
        'scaler': scaler,
        'trained_at': datetime.now().isoformat(),
        'version': 'v1.1'
    }

    with open(model_path, 'wb') as f:
        pickle.dump(model_data, f)

    print(f"Model saved to: {model_path}")

    # Also save metadata as text
    metadata_path = os.path.join(models_dir, 'model_info.txt')
    with open(metadata_path, 'w') as f:
        f.write(f"NBA Game Prediction Model\n")
        f.write(f"=" * 50 + "\n")
        f.write(f"Model Type: {model_name}\n")
        f.write(f"Accuracy: {accuracy:.4f} ({accuracy*100:.2f}%)\n")
        f.write(f"Features: {len(feature_names)}\n")
        f.write(f"Trained: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Version: v1.0\n")

    print(f"Model metadata saved to: {metadata_path}")


def main():
    """Main training function"""
    print("=" * 60)
    print("NBA Game Prediction Model Training")
    print("=" * 60)

    # Get database session
    db = SessionLocal()

    try:
        # Prepare data
        X, y, feature_names = prepare_training_data(db)

        if len(X) == 0:
            print("\nError: No training data available!")
            print("Please run collect_data.py first to gather historical game data.")
            return

        # Train model
        model, model_name, accuracy, scaler = train_model(X, y, feature_names)

        # Save model
        save_model(model, model_name, accuracy, feature_names, scaler)

        print("\n" + "=" * 60)
        print("Model training completed successfully!")
        print("=" * 60)

    except Exception as e:
        print(f"\nError during model training: {e}")
        import traceback
        traceback.print_exc()

    finally:
        db.close()


if __name__ == "__main__":
    main()
