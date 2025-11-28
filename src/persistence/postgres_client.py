"""
PostgreSQL Client for PROCESSED data persistence
Stores cleaned and indexed data for analytics
"""

import os
import logging
from typing import Dict, List, Optional
from datetime import datetime
import pandas as pd
from sqlalchemy import create_engine, text, inspect, MetaData, Table, Column, Integer, String, Float, DateTime, Boolean, Index
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class NBAPostgresClient:
    """PostgreSQL client for NBA processed data"""
    
    def __init__(self):
        # Connection parameters
        host = os.getenv("POSTGRES_HOST", "localhost")
        port = os.getenv("POSTGRES_PORT", "5432")
        database = os.getenv("POSTGRES_DB", "nba_analytics")
        username = os.getenv("POSTGRES_USER", "postgres")
        password = os.getenv("POSTGRES_PASSWORD", "password")
        
        # Create connection string
        conn_str = f"postgresql://{username}:{password}@{host}:{port}/{database}"
        
        try:
            self.engine = create_engine(conn_str, echo=False)
            # Test connection
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info(f"Connected to PostgreSQL at {host}:{port}/{database}")
        except SQLAlchemyError as e:
            logger.error(f"Failed to connect to PostgreSQL: {str(e)}")
            logger.warning("Using mock mode - data will not be persisted")
            self.engine = None
        
        self.metadata = MetaData()
        
        if self.engine:
            self._create_schema()
    
    def _create_schema(self):
        """Create database schema with proper indexes"""
        try:
            with self.engine.connect() as conn:
                # Create tables
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS teams (
                        team_id INTEGER PRIMARY KEY,
                        team_name VARCHAR(100),
                        abbreviation VARCHAR(10),
                        city VARCHAR(100),
                        state VARCHAR(50),
                        year_founded INTEGER,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS players (
                        player_id INTEGER PRIMARY KEY,
                        player_name VARCHAR(200),
                        team_id INTEGER,
                        position VARCHAR(10),
                        height VARCHAR(10),
                        weight FLOAT,
                        birth_date DATE,
                        country VARCHAR(100),
                        draft_year INTEGER,
                        draft_round INTEGER,
                        draft_number INTEGER,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (team_id) REFERENCES teams(team_id)
                    )
                """))
                
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS games (
                        game_id VARCHAR(50) PRIMARY KEY,
                        season INTEGER,
                        game_date DATE,
                        home_team_id INTEGER,
                        away_team_id INTEGER,
                        home_team_score INTEGER,
                        away_team_score INTEGER,
                        game_status VARCHAR(50),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (home_team_id) REFERENCES teams(team_id),
                        FOREIGN KEY (away_team_id) REFERENCES teams(team_id)
                    )
                """))
                
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS player_game_stats (
                        id SERIAL PRIMARY KEY,
                        game_id VARCHAR(50),
                        player_id INTEGER,
                        team_id INTEGER,
                        minutes_played FLOAT,
                        points INTEGER,
                        assists INTEGER,
                        rebounds INTEGER,
                        steals INTEGER,
                        blocks INTEGER,
                        turnovers INTEGER,
                        field_goals_made INTEGER,
                        field_goals_attempted INTEGER,
                        three_pointers_made INTEGER,
                        three_pointers_attempted INTEGER,
                        free_throws_made INTEGER,
                        free_throws_attempted INTEGER,
                        plus_minus INTEGER,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (game_id) REFERENCES games(game_id),
                        FOREIGN KEY (player_id) REFERENCES players(player_id),
                        FOREIGN KEY (team_id) REFERENCES teams(team_id)
                    )
                """))
                
                # Create indexes
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_games_season ON games(season)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_games_date ON games(game_date)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_games_home_team ON games(home_team_id)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_games_away_team ON games(away_team_id)"))
                
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_players_team ON players(team_id)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_players_name ON players(player_name)"))
                
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_stats_game ON player_game_stats(game_id)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_stats_player ON player_game_stats(player_id)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_stats_team ON player_game_stats(team_id)"))
                
                conn.commit()
                
                logger.info("PostgreSQL schema created successfully")
                
        except SQLAlchemyError as e:
            logger.error(f"Failed to create schema: {str(e)}")
    
    def insert_dataframe(self, table_name: str, df: pd.DataFrame, 
                        if_exists: str = 'append') -> bool:
        """
        Insert DataFrame into PostgreSQL table
        
        Args:
            table_name: Target table name
            df: DataFrame to insert
            if_exists: 'append', 'replace', or 'fail'
            
        Returns:
            True if successful
        """
        if not self.engine:
            logger.warning("No database connection - skipping insert")
            return False
        
        try:
            logger.info(f"Inserting {len(df)} rows into {table_name}...")
            
            # Add created_at if not present
            if 'created_at' not in df.columns:
                df = df.copy()
                df['created_at'] = datetime.now()
            
            # Insert data
            df.to_sql(
                table_name,
                self.engine,
                if_exists=if_exists,
                index=False,
                method='multi',
                chunksize=1000
            )
            
            logger.info(f"✓ Inserted {len(df)} rows into {table_name}")
            return True
            
        except SQLAlchemyError as e:
            logger.error(f"Failed to insert into {table_name}: {str(e)}")
            return False
    
    def execute_query(self, query: str, params: Dict = None) -> pd.DataFrame:
        """Execute SQL query and return DataFrame"""
        if not self.engine:
            return pd.DataFrame()
        
        try:
            with self.engine.connect() as conn:
                result = pd.read_sql(text(query), conn, params=params)
            return result
        except SQLAlchemyError as e:
            logger.error(f"Query failed: {str(e)}")
            return pd.DataFrame()
    
    def get_table_stats(self, table_name: str) -> Dict:
        """Get statistics for a table"""
        if not self.engine:
            return {}
        
        try:
            with self.engine.connect() as conn:
                # Row count
                count_result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
                row_count = count_result.scalar()
                
                # Column info
                inspector = inspect(self.engine)
                columns = inspector.get_columns(table_name)
                indexes = inspector.get_indexes(table_name)
                
                return {
                    "table": table_name,
                    "row_count": row_count,
                    "columns": [col['name'] for col in columns],
                    "indexes": [idx['name'] for idx in indexes]
                }
        except SQLAlchemyError as e:
            logger.error(f"Failed to get stats for {table_name}: {str(e)}")
            return {}
    
    def close(self):
        """Close database connection"""
        if self.engine:
            self.engine.dispose()
            logger.info("PostgreSQL connection closed")


def main():
    """Test PostgreSQL client"""
    client = NBAPostgresClient()
    
    # Test with sample data
    sample_teams = pd.DataFrame({
        "team_id": [1, 2, 3],
        "team_name": ["Los Angeles Lakers", "Golden State Warriors", "Boston Celtics"],
        "abbreviation": ["LAL", "GSW", "BOS"],
        "city": ["Los Angeles", "San Francisco", "Boston"],
        "state": ["CA", "CA", "MA"],
        "year_founded": [1947, 1946, 1946]
    })
    
    success = client.insert_dataframe("teams", sample_teams, if_exists='replace')
    
    if success:
        stats = client.get_table_stats("teams")
        logger.info(f"Table stats: {stats}")
        
        # Query test
        result = client.execute_query("SELECT * FROM teams LIMIT 5")
        logger.info(f"Query result:\n{result}")
    
    client.close()


if __name__ == "__main__":
    main()
