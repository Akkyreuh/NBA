"""
NBA Stats API Ingestion (Secondary Source)
Real-time/recent data from NBA.com stats API
"""

import os
import json
import logging
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class NBAStatsAPIIngestion:
    """Ingest recent NBA data from stats.nba.com API"""
    
    BASE_URL = "https://stats.nba.com/stats"
    
    HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'application/json',
        'Referer': 'https://www.nba.com/',
        'Origin': 'https://www.nba.com'
    }
    
    ENDPOINTS = {
        "teams": "/leaguedashteamstats",
        "players": "/leaguedashplayerstats",
        "standings": "/leaguestandingsv3",
        "scoreboard": "/scoreboardv2"
    }
    
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)
        self.raw_api_dir = self.data_dir / "raw" / "api"
        self.metadata_dir = self.data_dir / "metadata" / "api"
        
        self.raw_api_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Initialized NBA API ingestion")
    
    def fetch_endpoint(self, endpoint_name: str, params: Dict = None) -> Optional[Dict]:
        """
        Fetch data from NBA Stats API endpoint
        
        Args:
            endpoint_name: Name of endpoint (teams, players, etc.)
            params: Query parameters
            
        Returns:
            JSON response or None if failed
        """
        if endpoint_name not in self.ENDPOINTS:
            logger.error(f"Unknown endpoint: {endpoint_name}")
            return None
        
        url = self.BASE_URL + self.ENDPOINTS[endpoint_name]
        
        # Default params
        default_params = {
            "Season": "2024-25",
            "SeasonType": "Regular Season",
            "LeagueID": "00"
        }
        
        if params:
            default_params.update(params)
        
        try:
            logger.info(f"Fetching {endpoint_name} from NBA API...")
            response = requests.get(url, headers=self.HEADERS, params=default_params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Successfully fetched {endpoint_name}")
            
            # Save raw JSON
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = self.raw_api_dir / f"{endpoint_name}_{timestamp}.json"
            
            with open(output_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Saved to {output_path}")
            
            # Save metadata
            metadata = {
                "endpoint": endpoint_name,
                "url": url,
                "params": default_params,
                "timestamp": datetime.now().isoformat(),
                "file_path": str(output_path),
                "response_size_bytes": len(json.dumps(data))
            }
            
            metadata_path = self.metadata_dir / f"{endpoint_name}_{timestamp}.metadata.json"
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            return data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch {endpoint_name}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error fetching {endpoint_name}: {str(e)}")
            return None
    
    def parse_resultset(self, data: Dict, result_set_index: int = 0) -> Optional[pd.DataFrame]:
        """
        Parse NBA API response into DataFrame
        
        Args:
            data: JSON response from API
            result_set_index: Index of result set to parse
            
        Returns:
            DataFrame or None
        """
        try:
            result_sets = data.get("resultSets", [])
            if not result_sets or result_set_index >= len(result_sets):
                logger.warning("No result sets found in response")
                return None
            
            result_set = result_sets[result_set_index]
            headers = result_set.get("headers", [])
            rows = result_set.get("rowSet", [])
            
            df = pd.DataFrame(rows, columns=headers)
            logger.info(f"Parsed {len(df)} rows with {len(df.columns)} columns")
            
            return df
            
        except Exception as e:
            logger.error(f"Failed to parse result set: {str(e)}")
            return None
    
    def ingest_current_season(self) -> Dict[str, pd.DataFrame]:
        """
        Ingest current season data from all endpoints
        
        Returns:
            Dictionary of DataFrames
        """
        logger.info("Ingesting current season data from NBA API...")
        
        results = {}
        
        for endpoint_name in ["teams", "players", "standings"]:
            # Rate limiting
            time.sleep(1)
            
            data = self.fetch_endpoint(endpoint_name)
            if data:
                df = self.parse_resultset(data)
                if df is not None:
                    results[endpoint_name] = df
                    
                    # Save as CSV for easy access
                    csv_path = self.raw_api_dir / f"{endpoint_name}_latest.csv"
                    df.to_csv(csv_path, index=False)
                    logger.info(f"Saved {endpoint_name} to {csv_path}")
        
        logger.info(f"API ingestion complete: {len(results)} endpoints successful")
        return results


def main():
    """Main API ingestion script"""
    logger.info("=" * 60)
    logger.info("NBA API Ingestion - Starting")
    logger.info("=" * 60)
    
    ingestion = NBAStatsAPIIngestion(data_dir="./data")
    results = ingestion.ingest_current_season()
    
    logger.info("=" * 60)
    logger.info("API Ingestion Summary:")
    for endpoint, df in results.items():
        logger.info(f"  ✓ {endpoint}: {len(df):,} rows")
    logger.info("=" * 60)
    
    return results


if __name__ == "__main__":
    main()
