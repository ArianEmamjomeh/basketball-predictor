"""
Script to add upcoming NBA games to the database
Run this to get predictions for future games
"""

from datetime import datetime, timedelta
from app.models import SessionLocal, Team, Game
from app.nba_api import NBAApiClient
import time


def add_upcoming_games(days: int = 7):
    """Add upcoming games for the next N days"""
    print("=" * 60)
    print("Adding Upcoming NBA Games")
    print("=" * 60)

    db = SessionLocal()
    api_client = NBAApiClient()

    try:
        today = datetime.now()
        season = api_client.get_current_season()

        print(f"\nFetching games for the next {days} days...")
        print(f"Season: {season}\n")

        total_added = 0

        for i in range(days):
            date = today + timedelta(days=i)
            date_str = date.strftime('%m/%d/%Y')

            print(f"Checking {date.strftime('%Y-%m-%d')}...", end=" ")

            # Get games for this date
            games = api_client.get_scoreboard(date_str)

            if not games:
                print("No games")
                continue

            print(f"Found {len(games)} game(s)")

            for game_data in games:
                game_id = game_data.get('GAME_ID')

                # Check if game already exists
                existing = db.query(Game).filter(Game.game_id == game_id).first()
                if existing:
                    continue

                # Get home and away team IDs from the game data
                home_team_id = game_data.get('HOME_TEAM_ID')
                away_team_id = game_data.get('VISITOR_TEAM_ID')

                # Find teams in database
                home_team = db.query(Team).filter(Team.team_id == home_team_id).first()
                away_team = db.query(Team).filter(Team.team_id == away_team_id).first()

                if not home_team or not away_team:
                    print(f"  Warning: Teams not found for game {game_id}")
                    continue

                # Parse game date
                game_date_str = game_data.get('GAME_DATE_EST')
                try:
                    game_date = datetime.strptime(game_date_str, '%Y-%m-%dT%H:%M:%S')
                except:
                    game_date = date

                # Create game record
                try:
                    game = Game(
                        game_id=game_id,
                        game_date=game_date,
                        season=season,
                        home_team_id=home_team.id,
                        away_team_id=away_team.id,
                        home_score=None,  # Future game, no score yet
                        away_score=None,
                        is_completed=False,  # Important: mark as not completed
                        home_win=None
                    )

                    db.add(game)
                    db.commit()  # Commit immediately to avoid duplicates
                    total_added += 1

                    print(f"  Added: {away_team.team_abbrev} @ {home_team.team_abbrev}")
                except Exception as e:
                    db.rollback()
                    # Silently skip duplicates or other errors
                    continue

            # Rate limiting
            time.sleep(1)

        print("\n" + "=" * 60)
        print(f"Successfully added {total_added} upcoming games!")
        print("=" * 60)
        print("\nYou can now:")
        print("1. Refresh your web app to see predictions")
        print("2. Or restart the backend server")

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()

    finally:
        db.close()


if __name__ == "__main__":
    # Add games for the next 14 days
    add_upcoming_games(days=14)
