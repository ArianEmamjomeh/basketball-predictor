"""
Script to update game results from the NBA API
Fetches completed games and updates scores/results in the database
"""

from datetime import datetime, timedelta
from app.models import SessionLocal, Team, Game
from app.nba_api import NBAApiClient
import time


def update_game_results(days_back: int = 7):
    """
    Update game results for games from the past N days
    Checks for completed games and updates scores/results
    """
    print("=" * 60)
    print("Updating Game Results")
    print("=" * 60)

    db = SessionLocal()
    api_client = NBAApiClient()

    try:
        today = datetime.now()
        updated_count = 0
        completed_count = 0

        # Check games from the past N days
        for i in range(days_back + 1):  # Include today
            date = today - timedelta(days=i)
            date_str = date.strftime('%m/%d/%Y')

            print(f"\nChecking {date.strftime('%Y-%m-%d')}...", end=" ")

            # Get scoreboard for this date
            games_data = api_client.get_scoreboard(date_str)

            if not games_data:
                print("No games found")
                continue

            print(f"Found {len(games_data)} game(s)")

            for game_data in games_data:
                game_id = game_data.get('GAME_ID')
                game_status = game_data.get('GAME_STATUS_TEXT', '')
                game_status_id = game_data.get('GAME_STATUS_ID', 0)

                # Find the game in database
                game = db.query(Game).filter(Game.game_id == game_id).first()

                if not game:
                    continue  # Game not in our database yet

                # Check if game is completed (status ID 3 = Final)
                # Also check status text for safety
                is_completed = (game_status_id == 3) or game_status in ['Final', 'Final/OT', 'Final/2OT', 'Final/3OT']

                # Get scores
                home_score = game_data.get('HOME_TEAM_SCORE')
                away_score = game_data.get('VISITOR_TEAM_SCORE')
                
                # If scores not in header, try to get from line scores (handled by improved API method)
                if home_score is None or away_score is None:
                    # Try alternative field names
                    home_score = game_data.get('HOME_TEAM_SCORE') or game_data.get('HOME_SCORE')
                    away_score = game_data.get('VISITOR_TEAM_SCORE') or game_data.get('AWAY_SCORE')

                if is_completed and not game.is_completed:
                    # Game just finished - update it
                    if home_score is not None and away_score is not None:
                        try:
                            game.home_score = int(home_score)
                            game.away_score = int(away_score)
                            game.home_win = game.home_score > game.away_score
                            game.is_completed = True
                            completed_count += 1

                            # Get team names for logging
                            home_team = db.query(Team).filter(Team.id == game.home_team_id).first()
                            away_team = db.query(Team).filter(Team.id == game.away_team_id).first()

                            if home_team and away_team:
                                winner = home_team.team_abbrev if game.home_win else away_team.team_abbrev
                                print(f"  ✓ Completed: {away_team.team_abbrev} {game.away_score} @ {home_team.team_abbrev} {game.home_score} (Winner: {winner})")
                        except (ValueError, TypeError) as e:
                            print(f"  ⚠ Error updating game {game_id}: {e}")

                elif is_completed and game.is_completed:
                    # Game already marked as completed, but check if scores need updating
                    if home_score is not None and away_score is not None:
                        try:
                            new_home_score = int(home_score)
                            new_away_score = int(away_score)
                            if game.home_score != new_home_score or game.away_score != new_away_score:
                                game.home_score = new_home_score
                                game.away_score = new_away_score
                                game.home_win = game.home_score > game.away_score
                                updated_count += 1
                                print(f"  ↻ Updated scores for game {game_id}")
                        except (ValueError, TypeError) as e:
                            print(f"  ⚠ Error updating scores for game {game_id}: {e}")

            db.commit()
            time.sleep(1)  # Rate limiting

        print("\n" + "=" * 60)
        print(f"Update Summary:")
        print(f"  - Games completed: {completed_count}")
        print(f"  - Games updated: {updated_count}")
        print("=" * 60)

        return {
            'completed': completed_count,
            'updated': updated_count
        }

    except Exception as e:
        print(f"\nError updating game results: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        return None

    finally:
        db.close()


def update_recent_games():
    """Update games from the past 3 days (most recent)"""
    return update_game_results(days_back=3)


if __name__ == "__main__":
    # Update games from the past 7 days
    update_game_results(days_back=7)

