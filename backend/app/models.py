"""
Database models for NBA game prediction application
Using SQLAlchemy ORM with SQLite
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

# Database setup
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')
os.makedirs(DATA_DIR, exist_ok=True)

DATABASE_URL = f"sqlite:///{os.path.join(DATA_DIR, 'nba_predictions.db')}"

engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Team(Base):
    """NBA Team model"""
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, unique=True, index=True)  # NBA API team ID
    team_name = Column(String, nullable=False)
    team_abbrev = Column(String(3), nullable=False)
    conference = Column(String)
    division = Column(String)

    # Relationships
    home_games = relationship("Game", foreign_keys="Game.home_team_id", back_populates="home_team")
    away_games = relationship("Game", foreign_keys="Game.away_team_id", back_populates="away_team")

    def __repr__(self):
        return f"<Team {self.team_abbrev} - {self.team_name}>"


class Game(Base):
    """NBA Game model"""
    __tablename__ = "games"

    id = Column(Integer, primary_key=True, index=True)
    game_id = Column(String, unique=True, index=True)  # NBA API game ID
    game_date = Column(DateTime, nullable=False, index=True)
    season = Column(String, nullable=False)  # e.g., "2024-25"

    # Teams
    home_team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    away_team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)

    # Scores (nullable for future games)
    home_score = Column(Integer, nullable=True)
    away_score = Column(Integer, nullable=True)

    # Game status
    is_completed = Column(Boolean, default=False)
    home_win = Column(Boolean, nullable=True)  # True if home team won

    # Relationships
    home_team = relationship("Team", foreign_keys=[home_team_id], back_populates="home_games")
    away_team = relationship("Team", foreign_keys=[away_team_id], back_populates="away_games")
    prediction = relationship("Prediction", back_populates="game", uselist=False)

    def __repr__(self):
        return f"<Game {self.game_id}: {self.away_team.team_abbrev} @ {self.home_team.team_abbrev}>"


class TeamStats(Base):
    """Team statistics for a given season"""
    __tablename__ = "team_stats"

    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    season = Column(String, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow)

    # Record
    wins = Column(Integer, default=0)
    losses = Column(Integer, default=0)
    win_pct = Column(Float, default=0.0)

    # Offensive stats
    points_per_game = Column(Float, default=0.0)
    field_goal_pct = Column(Float, default=0.0)
    three_point_pct = Column(Float, default=0.0)
    free_throw_pct = Column(Float, default=0.0)
    assists_per_game = Column(Float, default=0.0)
    rebounds_per_game = Column(Float, default=0.0)

    # Defensive stats
    opp_points_per_game = Column(Float, default=0.0)
    steals_per_game = Column(Float, default=0.0)
    blocks_per_game = Column(Float, default=0.0)

    # Advanced stats
    plus_minus = Column(Float, default=0.0)

    def __repr__(self):
        return f"<TeamStats {self.team_id} - {self.season}: {self.wins}-{self.losses}>"


class Prediction(Base):
    """Game prediction model"""
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    game_id = Column(Integer, ForeignKey("games.id"), nullable=False, unique=True)

    # Prediction results
    predicted_winner_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    home_win_probability = Column(Float, nullable=False)  # 0.0 to 1.0
    away_win_probability = Column(Float, nullable=False)  # 0.0 to 1.0

    # Model info
    model_version = Column(String, default="v1.0")
    predicted_at = Column(DateTime, default=datetime.utcnow)

    # Validation (after game is played)
    is_correct = Column(Boolean, nullable=True)

    # Relationships
    game = relationship("Game", back_populates="prediction")
    predicted_winner = relationship("Team", foreign_keys=[predicted_winner_id])

    def __repr__(self):
        return f"<Prediction for Game {self.game_id}: {self.home_win_probability:.2%}>"


# Database initialization
def init_db():
    """Create all tables in the database"""
    Base.metadata.create_all(bind=engine)
    print("Database initialized successfully!")


def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


if __name__ == "__main__":
    # Initialize database when run directly
    init_db()
