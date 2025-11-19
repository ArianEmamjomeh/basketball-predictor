"""
Data collection script for NBA game data
Fetches historical game data and team statistics
"""

import sys
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models import SessionLocal, init_db, Team, Game, TeamStats
from app.nba_api import NBAApiClient
import time


def collect_teams(db: Session, api_client: NBAApiClient):
    """Collect and store NBA team information"""
    print("Fetching NBA teams...")

    # Predefined team list (30 NBA teams)
    teams_data = [
        (1610612737, "Atlanta Hawks", "ATL", "East", "Southeast"),
        (1610612738, "Boston Celtics", "BOS", "East", "Atlantic"),
        (1610612751, "Brooklyn Nets", "BKN", "East", "Atlantic"),
        (1610612766, "Charlotte Hornets", "CHA", "East", "Southeast"),
        (1610612741, "Chicago Bulls", "CHI", "East", "Central"),
        (1610612739, "Cleveland Cavaliers", "CLE", "East", "Central"),
        (1610612742, "Dallas Mavericks", "DAL", "West", "Southwest"),
        (1610612743, "Denver Nuggets", "DEN", "West", "Northwest"),
        (1610612765, "Detroit Pistons", "DET", "East", "Central"),
        (1610612744, "Golden State Warriors", "GSW", "West", "Pacific"),
        (1610612745, "Houston Rockets", "HOU", "West", "Southwest"),
        (1610612754, "Indiana Pacers", "IND", "East", "Central"),
        (1610612746, "LA Clippers", "LAC", "West", "Pacific"),
        (1610612747, "Los Angeles Lakers", "LAL", "West", "Pacific"),
        (1610612763, "Memphis Grizzlies", "MEM", "West", "Southwest"),
        (1610612748, "Miami Heat", "MIA", "East", "Southeast"),
        (1610612749, "Milwaukee Bucks", "MIL", "East", "Central"),
        (1610612750, "Minnesota Timberwolves", "MIN", "West", "Northwest"),
        (1610612740, "New Orleans Pelicans", "NOP", "West", "Southwest"),
        (1610612752, "New York Knicks", "NYK", "East", "Atlantic"),
        (1610612760, "Oklahoma City Thunder", "OKC", "West", "Northwest"),
        (1610612753, "Orlando Magic", "ORL", "East", "Southeast"),
        (1610612755, "Philadelphia 76ers", "PHI", "East", "Atlantic"),
        (1610612756, "Phoenix Suns", "PHX", "West", "Pacific"),
        (1610612757, "Portland Trail Blazers", "POR", "West", "Northwest"),
        (1610612758, "Sacramento Kings", "SAC", "West", "Pacific"),
        (1610612759, "San Antonio Spurs", "SAS", "West", "Southwest"),
        (1610612761, "Toronto Raptors", "TOR", "East", "Atlantic"),
        (1610612762, "Utah Jazz", "UTA", "West", "Northwest"),
        (1610612764, "Washington Wizards", "WAS", "East", "Southeast"),
    ]

    added_count = 0
    for team_id, name, abbrev, conference, division in teams_data:
        # Check if team already exists
        existing_team = db.query(Team).filter(Team.team_id == team_id).first()

        if not existing_team:
            team = Team(
                team_id=team_id,
                team_name=name,
                team_abbrev=abbrev,
                conference=conference,
                division=division
            )
            db.add(team)
            added_count += 1

    db.commit()
    print(f"Added {added_count} teams to database")
    print(f"Total teams in database: {db.query(Team).count()}")


def collect_team_stats(db: Session, api_client: NBAApiClient, seasons: list):
    """Collect team statistics for specified seasons"""
    print(f"\nFetching team statistics for {len(seasons)} seasons...")

    for season in seasons:
        print(f"  Fetching stats for {season}...")

        stats_data = api_client.get_team_stats(season)

        if not stats_data:
            print(f"    Warning: No stats found for {season}")
            continue

        added_count = 0
        for stat in stats_data:
            # Find team in database
            team = db.query(Team).filter(Team.team_id == stat.get('TEAM_ID')).first()

            if not team:
                continue

            # Check if stats already exist
            existing_stats = db.query(TeamStats).filter(
                TeamStats.team_id == team.id,
                TeamStats.season == season
            ).first()

            if existing_stats:
                # Update existing stats
                existing_stats.wins = stat.get('W', 0)
                existing_stats.losses = stat.get('L', 0)
                existing_stats.win_pct = stat.get('W_PCT', 0.0)
                existing_stats.points_per_game = stat.get('PTS', 0.0)
                existing_stats.field_goal_pct = stat.get('FG_PCT', 0.0)
                existing_stats.three_point_pct = stat.get('FG3_PCT', 0.0)
                existing_stats.free_throw_pct = stat.get('FT_PCT', 0.0)
                existing_stats.assists_per_game = stat.get('AST', 0.0)
                existing_stats.rebounds_per_game = stat.get('REB', 0.0)
                existing_stats.plus_minus = stat.get('PLUS_MINUS', 0.0)
                existing_stats.updated_at = datetime.utcnow()
            else:
                # Create new stats
                team_stats = TeamStats(
                    team_id=team.id,
                    season=season,
                    wins=stat.get('W', 0),
                    losses=stat.get('L', 0),
                    win_pct=stat.get('W_PCT', 0.0),
                    points_per_game=stat.get('PTS', 0.0),
                    field_goal_pct=stat.get('FG_PCT', 0.0),
                    three_point_pct=stat.get('FG3_PCT', 0.0),
                    free_throw_pct=stat.get('FT_PCT', 0.0),
                    assists_per_game=stat.get('AST', 0.0),
                    rebounds_per_game=stat.get('REB', 0.0),
                    plus_minus=stat.get('PLUS_MINUS', 0.0)
                )
                db.add(team_stats)
                added_count += 1

        db.commit()
        print(f"    Added/updated {added_count} team stats for {season}")

        # Rate limiting
        time.sleep(1)


def collect_games(db: Session, api_client: NBAApiClient, seasons: list):
    """Collect historical game data for specified seasons"""
    print(f"\nFetching game data for {len(seasons)} seasons...")

    for season in seasons:
        print(f"  Fetching games for {season}...")

        games_data = api_client.get_schedule(season)

        if not games_data:
            print(f"    Warning: No games found for {season}")
            continue

        # Process games (they come as individual team game logs)
        games_dict = {}

        for game_log in games_data:
            game_id = game_log.get('GAME_ID')

            if game_id not in games_dict:
                games_dict[game_id] = {
                    'game_id': game_id,
                    'game_date': game_log.get('GAME_DATE'),
                    'matchup': game_log.get('MATCHUP'),
                    'teams': []
                }

            games_dict[game_id]['teams'].append({
                'team_id': game_log.get('TEAM_ID'),
                'team_abbrev': game_log.get('TEAM_ABBREVIATION'),
                'is_home': '@' not in game_log.get('MATCHUP', ''),
                'score': game_log.get('PTS'),
                'win': game_log.get('WL') == 'W'
            })

        # Save games to database
        added_count = 0
        for game_id, game_info in games_dict.items():
            # Skip if we don't have both teams
            if len(game_info['teams']) != 2:
                continue

            # Check if game already exists
            existing_game = db.query(Game).filter(Game.game_id == game_id).first()
            if existing_game:
                continue

            # Determine home and away teams
            home_team_info = next((t for t in game_info['teams'] if t['is_home']), None)
            away_team_info = next((t for t in game_info['teams'] if not t['is_home']), None)

            if not home_team_info or not away_team_info:
                continue

            # Find teams in database
            home_team = db.query(Team).filter(Team.team_id == home_team_info['team_id']).first()
            away_team = db.query(Team).filter(Team.team_id == away_team_info['team_id']).first()

            if not home_team or not away_team:
                continue

            # Parse game date
            try:
                game_date = datetime.strptime(game_info['game_date'], '%Y-%m-%d')
            except:
                try:
                    game_date = datetime.strptime(game_info['game_date'], '%b %d, %Y')
                except:
                    continue

            # Create game record
            game = Game(
                game_id=game_id,
                game_date=game_date,
                season=season,
                home_team_id=home_team.id,
                away_team_id=away_team.id,
                home_score=home_team_info['score'],
                away_score=away_team_info['score'],
                is_completed=True,
                home_win=home_team_info['win']
            )

            db.add(game)
            added_count += 1

        db.commit()
        print(f"    Added {added_count} games for {season}")

        # Rate limiting
        time.sleep(1)


def main():
    """Main data collection function"""
    print("=" * 60)
    print("NBA Data Collection Script")
    print("=" * 60)

    # Initialize database
    print("\nInitializing database...")
    init_db()

    # Create API client
    api_client = NBAApiClient()

    # Get database session
    db = SessionLocal()

    try:
        # Step 1: Collect teams
        collect_teams(db, api_client)

        # Step 2: Collect team statistics for recent seasons
        current_season = api_client.get_current_season()
        seasons = [
            '2022-23',
            '2023-24',
            current_season
        ]

        collect_team_stats(db, api_client, seasons)

        # Step 3: Collect historical games
        collect_games(db, api_client, seasons)

        print("\n" + "=" * 60)
        print("Data collection completed successfully!")
        print("=" * 60)

        # Print summary
        print(f"\nDatabase Summary:")
        print(f"  Teams: {db.query(Team).count()}")
        print(f"  Team Stats Records: {db.query(TeamStats).count()}")
        print(f"  Games: {db.query(Game).count()}")

    except Exception as e:
        print(f"\nError during data collection: {e}")
        import traceback
        traceback.print_exc()

    finally:
        db.close()


if __name__ == "__main__":
    main()
