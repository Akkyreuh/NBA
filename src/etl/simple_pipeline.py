"""
Simplified ETL Pipeline - CSV only (no databases required)
"""

import logging
from pathlib import Path
from datetime import datetime
import pandas as pd
import numpy as np

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SimpleNBAETL:
    """Simplified ETL pipeline using only CSV files"""
    
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)
        self.raw_dir = self.data_dir / "raw" / "csv"
        self.processed_dir = self.data_dir / "processed"
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("Simple ETL Pipeline initialized")
    
    def load_csv(self, filename: str, nrows=None) -> pd.DataFrame:
        """Load CSV file"""
        filepath = self.raw_dir / filename
        if not filepath.exists():
            logger.warning(f"File not found: {filepath}")
            return pd.DataFrame()
        
        try:
            logger.info(f"Loading {filename}...")
            df = pd.read_csv(filepath, nrows=nrows)
            logger.info(f"Loaded {len(df):,} rows from {filename}")
            return df
        except Exception as e:
            logger.error(f"Error loading {filename}: {e}")
            return pd.DataFrame()
    
    def clean_teams(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean teams data"""
        if df.empty:
            return df
        
        logger.info("Cleaning teams data...")
        df_clean = df.copy()
        
        # Remove duplicates
        if 'id' in df_clean.columns:
            df_clean = df_clean.drop_duplicates(subset=['id'], keep='last')
        
        logger.info(f"Cleaned {len(df_clean)} teams")
        return df_clean
    
    def clean_games(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean games data"""
        if df.empty:
            return df
        
        logger.info("Cleaning games data...")
        df_clean = df.copy()
        
        # Convert dates
        if 'game_date' in df_clean.columns:
            df_clean['game_date'] = pd.to_datetime(df_clean['game_date'], errors='coerce')
        
        # Remove duplicates
        if 'game_id' in df_clean.columns:
            df_clean = df_clean.drop_duplicates(subset=['game_id'], keep='last')
        
        # Remove nulls in critical columns
        df_clean = df_clean.dropna(subset=['game_id'])
        
        logger.info(f"Cleaned {len(df_clean):,} games")
        return df_clean
    
    def clean_players(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean players data"""
        if df.empty:
            return df
        
        logger.info("Cleaning players data...")
        df_clean = df.copy()
        
        # Remove duplicates
        if 'id' in df_clean.columns:
            df_clean = df_clean.drop_duplicates(subset=['id'], keep='last')
        
        logger.info(f"Cleaned {len(df_clean):,} players")
        return df_clean
    
    def create_team_stats(self, games_df: pd.DataFrame, teams_df: pd.DataFrame) -> pd.DataFrame:
        """Create team statistics"""
        if games_df.empty or teams_df.empty:
            return pd.DataFrame()
        
        logger.info("Creating team statistics...")
        
        stats_list = []
        
        for team_id in teams_df['id'].unique() if 'id' in teams_df.columns else []:
            # Home games
            home_games = games_df[games_df['home_team_id'] == team_id] if 'home_team_id' in games_df.columns else pd.DataFrame()
            # Away games  
            away_games = games_df[games_df['visitor_team_id'] == team_id] if 'visitor_team_id' in games_df.columns else pd.DataFrame()
            
            if len(home_games) == 0 and len(away_games) == 0:
                continue
            
            stats = {
                'team_id': team_id,
                'total_games': len(home_games) + len(away_games),
                'home_games': len(home_games),
                'away_games': len(away_games)
            }
            
            # Calculate wins
            if 'pts_home' in home_games.columns and 'pts_away' in home_games.columns:
                stats['home_wins'] = len(home_games[home_games['pts_home'] > home_games['pts_away']])
            else:
                stats['home_wins'] = 0
            
            if 'pts_home' in away_games.columns and 'pts_away' in away_games.columns:
                stats['away_wins'] = len(away_games[away_games['pts_away'] > away_games['pts_home']])
            else:
                stats['away_wins'] = 0
            
            stats['total_wins'] = stats['home_wins'] + stats['away_wins']
            stats['win_percentage'] = stats['total_wins'] / stats['total_games'] if stats['total_games'] > 0 else 0
            
            stats_list.append(stats)
        
        df_stats = pd.DataFrame(stats_list)
        logger.info(f"Created stats for {len(df_stats)} teams")
        return df_stats
    
    def create_home_court_stats(self, games_df: pd.DataFrame) -> pd.DataFrame:
        """Analyze home court advantage"""
        if games_df.empty:
            return pd.DataFrame()
        
        logger.info("Analyzing home court advantage...")
        
        if 'pts_home' not in games_df.columns or 'pts_away' not in games_df.columns:
            return pd.DataFrame()
        
        games_with_scores = games_df.dropna(subset=['pts_home', 'pts_away'])
        
        if len(games_with_scores) == 0:
            return pd.DataFrame()
        
        home_wins = len(games_with_scores[games_with_scores['pts_home'] > games_with_scores['pts_away']])
        total_games = len(games_with_scores)
        
        stats = pd.DataFrame([{
            'total_games': total_games,
            'home_wins': home_wins,
            'away_wins': total_games - home_wins,
            'home_win_percentage': (home_wins / total_games * 100) if total_games > 0 else 0
        }])
        
        logger.info(f"Home court advantage: {stats['home_win_percentage'].iloc[0]:.2f}%")
        return stats
    
    def run(self):
        """Run the ETL pipeline"""
        logger.info("=" * 60)
        logger.info("Starting NBA ETL Pipeline")
        logger.info("=" * 60)
        
        # Load data
        teams_df = self.load_csv("team.csv")
        games_df = self.load_csv("game.csv")
        players_df = self.load_csv("player.csv")
        
        if teams_df.empty and games_df.empty:
            logger.error("No data files found!")
            return False
        
        # Clean data
        teams_clean = self.clean_teams(teams_df)
        games_clean = self.clean_games(games_df)
        players_clean = self.clean_players(players_df)
        
        # Save cleaned data
        if not teams_clean.empty:
            teams_clean.to_csv(self.processed_dir / "teams_clean.csv", index=False)
            logger.info("Saved teams_clean.csv")
        
        if not games_clean.empty:
            games_clean.to_csv(self.processed_dir / "games_clean.csv", index=False)
            logger.info("Saved games_clean.csv")
        
        if not players_clean.empty:
            players_clean.to_csv(self.processed_dir / "players_clean.csv", index=False)
            logger.info("Saved players_clean.csv")
        
        # Create aggregations
        team_stats = self.create_team_stats(games_clean, teams_clean)
        if not team_stats.empty:
            team_stats.to_csv(self.processed_dir / "team_stats.csv", index=False)
            logger.info("Saved team_stats.csv")
        
        home_court_stats = self.create_home_court_stats(games_clean)
        if not home_court_stats.empty:
            home_court_stats.to_csv(self.processed_dir / "home_court_advantage.csv", index=False)
            logger.info("Saved home_court_advantage.csv")
        
        logger.info("=" * 60)
        logger.info("ETL Pipeline Completed Successfully!")
        logger.info("=" * 60)
        
        # Summary
        logger.info("\nProcessed Data Summary:")
        logger.info(f"  Teams: {len(teams_clean):,}")
        logger.info(f"  Games: {len(games_clean):,}")
        logger.info(f"  Players: {len(players_clean):,}")
        
        return True


def main():
    """Main entry point"""
    etl = SimpleNBAETL(data_dir="./data")
    etl.run()


if __name__ == "__main__":
    main()
