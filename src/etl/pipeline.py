"""
ETL Pipeline: Extract from MongoDB RAW → Transform → Load to PostgreSQL
"""

import os
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import pandas as pd
import numpy as np
from dotenv import load_dotenv

# Import our clients
import sys
sys.path.append(str(Path(__file__).parent.parent))
from persistence.mongodb_client import NBAMongoClient
from persistence.postgres_client import NBAPostgresClient

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class NBAETLPipeline:
    """Main ETL pipeline for NBA data"""
    
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)
        self.raw_dir = self.data_dir / "raw"
        self.processed_dir = self.data_dir / "processed"
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize clients (will work in mock mode if DBs not available)
        self.mongo_client = NBAMongoClient()
        self.postgres_client = NBAPostgresClient()
        
        logger.info("ETL Pipeline initialized")
    
    def extract_from_csv(self, file_name: str) -> Optional[pd.DataFrame]:
        """Extract data from CSV file"""
        # Check in csv subdirectory first
        file_path = self.raw_dir / "csv" / file_name
        if not file_path.exists():
            file_path = self.raw_dir / file_name
        
        if not file_path.exists():
            logger.warning(f"File not found: {file_path}")
            return None
        
        try:
            logger.info(f"Extracting data from {file_name}...")
            df = pd.read_csv(file_path)
            logger.info(f"Extracted {len(df)} rows from {file_name}")
            return df
        except Exception as e:
            logger.error(f"Failed to extract {file_name}: {str(e)}")
            return None
    
    def clean_teams_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and transform teams data"""
        logger.info("Cleaning teams data...")
        
        df_clean = df.copy()
        
        # Select and rename columns
        column_mapping = {
            'id': 'team_id',
            'full_name': 'team_name',
            'abbreviation': 'abbreviation',
            'nickname': 'nickname',
            'city': 'city',
            'state': 'state',
            'year_founded': 'year_founded'
        }
        
        # Keep only columns that exist
        available_cols = {k: v for k, v in column_mapping.items() if k in df_clean.columns}
        df_clean = df_clean[[col for col in available_cols.keys()]]
        df_clean = df_clean.rename(columns=available_cols)
        
        # Remove duplicates
        df_clean = df_clean.drop_duplicates(subset=['team_id'], keep='last')
        
        # Handle missing values
        df_clean = df_clean.fillna({
            'city': 'Unknown',
            'state': 'Unknown',
            'year_founded': 0
        })
        
        logger.info(f"Cleaned teams data: {len(df_clean)} teams")
        return df_clean
    
    def clean_players_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and transform players data"""
        logger.info("Cleaning players data...")
        
        df_clean = df.copy()
        
        # Select relevant columns
        cols_to_keep = ['id', 'full_name', 'first_name', 'last_name', 
                       'is_active', 'team_id', 'position', 'height', 
                       'weight', 'birth_date', 'country', 
                       'draft_year', 'draft_round', 'draft_number']
        
        available_cols = [col for col in cols_to_keep if col in df_clean.columns]
        df_clean = df_clean[available_cols]
        
        # Rename
        df_clean = df_clean.rename(columns={
            'id': 'player_id',
            'full_name': 'player_name'
        })
        
        # Remove duplicates
        if 'player_id' in df_clean.columns:
            df_clean = df_clean.drop_duplicates(subset=['player_id'], keep='last')
        
        # Convert dates
        if 'birth_date' in df_clean.columns:
            df_clean['birth_date'] = pd.to_datetime(df_clean['birth_date'], errors='coerce')
        
        # Handle missing values
        numeric_cols = ['weight', 'draft_year', 'draft_round', 'draft_number']
        for col in numeric_cols:
            if col in df_clean.columns:
                df_clean[col] = pd.to_numeric(df_clean[col], errors='coerce')
        
        logger.info(f"Cleaned players data: {len(df_clean)} players")
        return df_clean
    
    def clean_games_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and transform games data"""
        logger.info("Cleaning games data...")
        
        df_clean = df.copy()
        
        # Select relevant columns
        cols_to_keep = ['game_id', 'season', 'game_date', 
                       'home_team_id', 'visitor_team_id',
                       'home_team_score', 'visitor_team_score',
                       'season_type', 'playoff']
        
        available_cols = [col for col in cols_to_keep if col in df_clean.columns]
        df_clean = df_clean[available_cols]
        
        # Rename
        df_clean = df_clean.rename(columns={
            'visitor_team_id': 'away_team_id',
            'visitor_team_score': 'away_team_score'
        })
        
        # Convert dates
        if 'game_date' in df_clean.columns:
            df_clean['game_date'] = pd.to_datetime(df_clean['game_date'], errors='coerce')
        
        # Add game status
        df_clean['game_status'] = 'Final'
        
        # Remove duplicates
        if 'game_id' in df_clean.columns:
            df_clean = df_clean.drop_duplicates(subset=['game_id'], keep='last')
        
        # Remove rows with missing critical data
        df_clean = df_clean.dropna(subset=['game_id'])
        
        logger.info(f"Cleaned games data: {len(df_clean)} games")
        return df_clean
    
    def create_aggregations(self, games_df: pd.DataFrame, teams_df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """Create analytical aggregations"""
        logger.info("Creating aggregations...")
        
        aggregations = {}
        
        # 1. Team season statistics
        if 'season' in games_df.columns and 'home_team_id' in games_df.columns:
            team_stats = []
            
            for team_id in teams_df['team_id'].unique():
                # Home games
                home_games = games_df[games_df['home_team_id'] == team_id]
                # Away games
                away_games = games_df[games_df['away_team_id'] == team_id]
                
                if len(home_games) > 0 or len(away_games) > 0:
                    stats = {
                        'team_id': team_id,
                        'total_games': len(home_games) + len(away_games),
                        'home_games': len(home_games),
                        'away_games': len(away_games),
                        'home_wins': len(home_games[home_games['home_team_score'] > home_games['away_team_score']]) if 'home_team_score' in home_games.columns else 0,
                        'away_wins': len(away_games[away_games['away_team_score'] > away_games['home_team_score']]) if 'away_team_score' in away_games.columns else 0,
                    }
                    stats['total_wins'] = stats['home_wins'] + stats['away_wins']
                    stats['win_percentage'] = stats['total_wins'] / stats['total_games'] if stats['total_games'] > 0 else 0
                    
                    team_stats.append(stats)
            
            aggregations['team_season_stats'] = pd.DataFrame(team_stats)
            logger.info(f"Created team season stats: {len(team_stats)} teams")
        
        # 2. Home court advantage analysis
        if 'home_team_score' in games_df.columns and 'away_team_score' in games_df.columns:
            games_with_scores = games_df.dropna(subset=['home_team_score', 'away_team_score'])
            
            home_wins = len(games_with_scores[games_with_scores['home_team_score'] > games_with_scores['away_team_score']])
            total_games = len(games_with_scores)
            
            home_court_stats = pd.DataFrame([{
                'total_games': total_games,
                'home_wins': home_wins,
                'away_wins': total_games - home_wins,
                'home_win_percentage': home_wins / total_games if total_games > 0 else 0
            }])
            
            aggregations['home_court_advantage'] = home_court_stats
            logger.info("Created home court advantage stats")
        
        return aggregations
    
    def run_full_pipeline(self):
        """Run complete ETL pipeline"""
        logger.info("=" * 60)
        logger.info("Starting Full ETL Pipeline")
        logger.info("=" * 60)
        
        # Extract
        teams_raw = self.extract_from_csv("team.csv")
        players_raw = self.extract_from_csv("player.csv")
        games_raw = self.extract_from_csv("game.csv")
        
        if teams_raw is None or games_raw is None:
            logger.error("Failed to extract required data files")
            return False
        
        # Transform
        teams_clean = self.clean_teams_data(teams_raw)
        games_clean = self.clean_games_data(games_raw)
        
        if players_raw is not None:
            players_clean = self.clean_players_data(players_raw)
        else:
            players_clean = None
        
        # Save processed data
        teams_clean.to_csv(self.processed_dir / "teams_clean.csv", index=False)
        games_clean.to_csv(self.processed_dir / "games_clean.csv", index=False)
        if players_clean is not None:
            players_clean.to_csv(self.processed_dir / "players_clean.csv", index=False)
        
        logger.info("Saved cleaned data to processed directory")
        
        # Create aggregations
        aggregations = self.create_aggregations(games_clean, teams_clean)
        
        for name, df in aggregations.items():
            df.to_csv(self.processed_dir / f"{name}.csv", index=False)
            logger.info(f"Saved aggregation: {name}")
        
        # Load to PostgreSQL (if available)
        if self.postgres_client.engine:
            logger.info("Loading data to PostgreSQL...")
            
            self.postgres_client.insert_dataframe("teams", teams_clean, if_exists='replace')
            self.postgres_client.insert_dataframe("games", games_clean, if_exists='replace')
            
            if players_clean is not None:
                self.postgres_client.insert_dataframe("players", players_clean, if_exists='replace')
            
            logger.info("Data loaded to PostgreSQL")
        
        logger.info("=" * 60)
        logger.info("ETL Pipeline Completed Successfully")
        logger.info("=" * 60)
        
        return True
    
    def close(self):
        """Close all connections"""
        self.mongo_client.close()
        self.postgres_client.close()


def main():
    """Main ETL execution"""
    pipeline = NBAETLPipeline(data_dir="./data")
    
    try:
        success = pipeline.run_full_pipeline()
        if success:
            logger.info("✓ ETL pipeline completed successfully")
        else:
            logger.error("✗ ETL pipeline failed")
    finally:
        pipeline.close()


if __name__ == "__main__":
    main()
