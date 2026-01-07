"""
NBA API Client for fetching game data and team statistics
Uses the NBA Stats API (stats.nba.com) - no API key required
"""

import requests
import time
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import json


class NBAApiClient:
    """Client for interacting with NBA Stats API"""

    BASE_URL = "https://stats.nba.com/stats"

    # Required headers to mimic browser request
    HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'application/json',
        'Accept-Language': 'en-US,en;q=0.9',
        'Referer': 'https://www.nba.com/',
        'Origin': 'https://www.nba.com',
        'Connection': 'keep-alive',
    }

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)

    def _make_request(self, endpoint: str, params: Dict) -> Optional[Dict]:
        """Make a request to the NBA API with rate limiting"""
        url = f"{self.BASE_URL}/{endpoint}"

        try:
            # Add small delay to avoid rate limiting
            time.sleep(0.6)

            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()

            return response.json()

        except requests.exceptions.RequestException as e:
            print(f"Error fetching data from {endpoint}: {e}")
            return None

    def get_current_season(self) -> str:
        """Get current NBA season string (e.g., '2024-25')"""
        now = datetime.now()
        year = now.year

        # NBA season starts in October
        if now.month >= 10:
            return f"{year}-{str(year + 1)[-2:]}"
        else:
            return f"{year - 1}-{str(year)[-2:]}"

    def get_teams(self) -> List[Dict]:
        """Get all NBA teams"""
        endpoint = "commonTeamYears"
        params = {
            'LeagueID': '00'  # 00 = NBA
        }

        data = self._make_request(endpoint, params)

        if not data:
            return []

        # Parse the response
        teams = []
        headers = data['resultSets'][0]['headers']
        rows = data['resultSets'][0]['rowSet']

        for row in rows:
            team_dict = dict(zip(headers, row))
            teams.append(team_dict)

        return teams

    def get_team_stats(self, season: str = None) -> List[Dict]:
        """Get team statistics for a given season"""
        if not season:
            season = self.get_current_season()

        endpoint = "leaguedashteamstats"
        params = {
            'Season': season,
            'SeasonType': 'Regular Season',
            'LeagueID': '00',
            'MeasureType': 'Base',
            'PerMode': 'PerGame',
            'PlusMinus': 'N',
            'PaceAdjust': 'N',
            'Rank': 'N',
            'Outcome': '',
            'Location': '',
            'Month': '0',
            'SeasonSegment': '',
            'DateFrom': '',
            'DateTo': '',
            'OpponentTeamID': '0',
            'VsConference': '',
            'VsDivision': '',
            'GameSegment': '',
            'Period': '0',
            'LastNGames': '0'
        }

        data = self._make_request(endpoint, params)

        if not data:
            return []

        headers = data['resultSets'][0]['headers']
        rows = data['resultSets'][0]['rowSet']

        stats = []
        for row in rows:
            stat_dict = dict(zip(headers, row))
            stats.append(stat_dict)

        return stats

    def get_schedule(self, season: str = None, date_from: str = None, date_to: str = None) -> List[Dict]:
        """Get game schedule for a season or date range"""
        if not season:
            season = self.get_current_season()

        endpoint = "leaguegamelog"
        params = {
            'Season': season,
            'SeasonType': 'Regular Season',
            'LeagueID': '00',
            'PlayerOrTeam': 'T',  # T = Team
            'Counter': '0',
            'Sorter': 'DATE',
            'Direction': 'DESC'
        }

        if date_from:
            params['DateFrom'] = date_from
        if date_to:
            params['DateTo'] = date_to

        data = self._make_request(endpoint, params)

        if not data:
            return []

        headers = data['resultSets'][0]['headers']
        rows = data['resultSets'][0]['rowSet']

        games = []
        for row in rows:
            game_dict = dict(zip(headers, row))
            games.append(game_dict)

        return games

    def get_scoreboard(self, game_date: str = None) -> List[Dict]:
        """
        Get scoreboard for a specific date
        game_date format: 'YYYY-MM-DD' or 'MM/DD/YYYY'
        Returns games with scores and status
        """
        if not game_date:
            game_date = datetime.now().strftime('%m/%d/%Y')
        else:
            # Convert YYYY-MM-DD to MM/DD/YYYY if needed
            if '-' in game_date:
                dt = datetime.strptime(game_date, '%Y-%m-%d')
                game_date = dt.strftime('%m/%d/%Y')

        endpoint = "scoreboardV2"
        params = {
            'GameDate': game_date,
            'LeagueID': '00',
            'DayOffset': '0'
        }

        data = self._make_request(endpoint, params)

        if not data:
            return []

        # Extract game header information and line scores
        games = []
        game_headers = {}
        line_scores = {}
        
        if 'resultSets' in data:
            for result_set in data['resultSets']:
                if result_set['name'] == 'GameHeader':
                    headers = result_set['headers']
                    rows = result_set['rowSet']
                    for row in rows:
                        game_dict = dict(zip(headers, row))
                        game_id = game_dict.get('GAME_ID')
                        game_headers[game_id] = game_dict
                
                elif result_set['name'] == 'LineScore':
                    headers = result_set['headers']
                    rows = result_set['rowSet']
                    for row in rows:
                        score_dict = dict(zip(headers, row))
                        game_id = score_dict.get('GAME_ID')
                        if game_id not in line_scores:
                            line_scores[game_id] = []
                        line_scores[game_id].append(score_dict)

        # Combine header and score data
        for game_id, header in game_headers.items():
            game_data = header.copy()
            
            # Add score information if available
            if game_id in line_scores:
                scores = line_scores[game_id]
                for score in scores:
                    # Determine if home or away team
                    team_id = score.get('TEAM_ID')
                    if team_id == header.get('HOME_TEAM_ID'):
                        game_data['HOME_TEAM_SCORE'] = score.get('PTS')
                    elif team_id == header.get('VISITOR_TEAM_ID'):
                        game_data['VISITOR_TEAM_SCORE'] = score.get('PTS')
            
            games.append(game_data)

        return games

    def get_upcoming_games(self, days: int = 7) -> List[Dict]:
        """Get upcoming games for the next N days"""
        games = []
        today = datetime.now()

        for i in range(days):
            date = today + timedelta(days=i)
            date_str = date.strftime('%m/%d/%Y')

            day_games = self.get_scoreboard(date_str)
            games.extend(day_games)

        return games


# Utility functions
def parse_team_abbreviation(team_name: str) -> str:
    """Parse team name to abbreviation"""
    team_abbrev_map = {
        'Atlanta Hawks': 'ATL',
        'Boston Celtics': 'BOS',
        'Brooklyn Nets': 'BKN',
        'Charlotte Hornets': 'CHA',
        'Chicago Bulls': 'CHI',
        'Cleveland Cavaliers': 'CLE',
        'Dallas Mavericks': 'DAL',
        'Denver Nuggets': 'DEN',
        'Detroit Pistons': 'DET',
        'Golden State Warriors': 'GSW',
        'Houston Rockets': 'HOU',
        'Indiana Pacers': 'IND',
        'LA Clippers': 'LAC',
        'Los Angeles Lakers': 'LAL',
        'Memphis Grizzlies': 'MEM',
        'Miami Heat': 'MIA',
        'Milwaukee Bucks': 'MIL',
        'Minnesota Timberwolves': 'MIN',
        'New Orleans Pelicans': 'NOP',
        'New York Knicks': 'NYK',
        'Oklahoma City Thunder': 'OKC',
        'Orlando Magic': 'ORL',
        'Philadelphia 76ers': 'PHI',
        'Phoenix Suns': 'PHX',
        'Portland Trail Blazers': 'POR',
        'Sacramento Kings': 'SAC',
        'San Antonio Spurs': 'SAS',
        'Toronto Raptors': 'TOR',
        'Utah Jazz': 'UTA',
        'Washington Wizards': 'WAS'
    }

    return team_abbrev_map.get(team_name, team_name)
