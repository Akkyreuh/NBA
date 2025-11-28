"""
MongoDB Client for RAW data persistence
Stores unprocessed data with separate metadata
"""

import os
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
import pandas as pd
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import ConnectionFailure, DuplicateKeyError
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class NBAMongoClient:
    """MongoDB client for NBA raw data storage"""
    
    def __init__(self):
        # Connection parameters
        host = os.getenv("MONGO_HOST", "localhost")
        port = int(os.getenv("MONGO_PORT", 27017))
        db_name = os.getenv("MONGO_DB", "nba_datalake")
        username = os.getenv("MONGO_USER")
        password = os.getenv("MONGO_PASSWORD")
        
        # Build connection string
        if username and password:
            conn_str = f"mongodb://{username}:{password}@{host}:{port}/"
        else:
            conn_str = f"mongodb://{host}:{port}/"
        
        try:
            self.client = MongoClient(conn_str, serverSelectionTimeoutMS=5000)
            # Test connection
            self.client.admin.command('ping')
            logger.info(f"Connected to MongoDB at {host}:{port}")
        except ConnectionFailure as e:
            logger.error(f"Failed to connect to MongoDB: {str(e)}")
            logger.warning("Using mock mode - data will not be persisted")
            self.client = None
        
        self.db = self.client[db_name] if self.client else None
        
        # Collections
        self.raw_collections = {
            "games": "raw_games",
            "teams": "raw_teams",
            "players": "raw_players",
            "game_summary": "raw_game_summary",
            "line_score": "raw_line_score",
            "other_stats": "raw_other_stats",
            "play_by_play": "raw_play_by_play"
        }
        
        self.metadata_collection = "ingestion_metadata"
        
        if self.db:
            self._create_indexes()
    
    def _create_indexes(self):
        """Create indexes for efficient querying"""
        try:
            # Metadata collection indexes
            self.db[self.metadata_collection].create_index([("source_file", ASCENDING)])
            self.db[self.metadata_collection].create_index([("ingestion_timestamp", DESCENDING)])
            
            logger.info("MongoDB indexes created successfully")
        except Exception as e:
            logger.error(f"Failed to create indexes: {str(e)}")
    
    def insert_raw_data(self, collection_key: str, df: pd.DataFrame, 
                       source_file: str, batch_size: int = 1000) -> bool:
        """
        Insert raw data from DataFrame into MongoDB
        
        Args:
            collection_key: Key for collection (games, teams, etc.)
            df: DataFrame to insert
            source_file: Source file name
            batch_size: Number of documents per batch
            
        Returns:
            True if successful
        """
        if not self.db:
            logger.warning("No database connection - skipping insert")
            return False
        
        if collection_key not in self.raw_collections:
            logger.error(f"Unknown collection key: {collection_key}")
            return False
        
        collection_name = self.raw_collections[collection_key]
        collection = self.db[collection_name]
        
        try:
            logger.info(f"Inserting {len(df)} documents into {collection_name}...")
            
            # Convert DataFrame to dict records
            records = df.to_dict('records')
            
            # Add ingestion metadata to each record
            ingestion_id = f"{source_file}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            for record in records:
                record['_ingestion_id'] = ingestion_id
                record['_ingestion_timestamp'] = datetime.now()
            
            # Batch insert
            inserted_count = 0
            for i in range(0, len(records), batch_size):
                batch = records[i:i + batch_size]
                result = collection.insert_many(batch, ordered=False)
                inserted_count += len(result.inserted_ids)
                
                if (i + batch_size) % 10000 == 0:
                    logger.info(f"  Progress: {inserted_count}/{len(records)} documents inserted")
            
            logger.info(f"✓ Inserted {inserted_count} documents into {collection_name}")
            
            # Store metadata
            self._store_ingestion_metadata(
                collection_name=collection_name,
                source_file=source_file,
                ingestion_id=ingestion_id,
                document_count=inserted_count,
                columns=list(df.columns)
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to insert data into {collection_name}: {str(e)}")
            return False
    
    def _store_ingestion_metadata(self, collection_name: str, source_file: str,
                                  ingestion_id: str, document_count: int,
                                  columns: List[str]):
        """Store metadata about ingestion in separate collection"""
        metadata = {
            "ingestion_id": ingestion_id,
            "collection_name": collection_name,
            "source_file": source_file,
            "document_count": document_count,
            "columns": columns,
            "ingestion_timestamp": datetime.now(),
            "status": "completed"
        }
        
        try:
            self.db[self.metadata_collection].insert_one(metadata)
            logger.info(f"Metadata stored for ingestion {ingestion_id}")
        except Exception as e:
            logger.error(f"Failed to store metadata: {str(e)}")
    
    def get_collection_stats(self, collection_key: str) -> Dict:
        """Get statistics for a collection"""
        if not self.db:
            return {}
        
        collection_name = self.raw_collections.get(collection_key)
        if not collection_name:
            return {}
        
        collection = self.db[collection_name]
        
        stats = {
            "collection": collection_name,
            "document_count": collection.count_documents({}),
            "indexes": list(collection.list_indexes()),
        }
        
        # Get latest ingestion
        latest = self.db[self.metadata_collection].find_one(
            {"collection_name": collection_name},
            sort=[("ingestion_timestamp", DESCENDING)]
        )
        
        if latest:
            stats["latest_ingestion"] = {
                "timestamp": latest["ingestion_timestamp"],
                "source_file": latest["source_file"],
                "document_count": latest["document_count"]
            }
        
        return stats
    
    def query_raw_data(self, collection_key: str, filter_dict: Dict = None,
                      limit: int = 100) -> List[Dict]:
        """Query raw data from collection"""
        if not self.db:
            return []
        
        collection_name = self.raw_collections.get(collection_key)
        if not collection_name:
            return []
        
        collection = self.db[collection_name]
        
        filter_dict = filter_dict or {}
        cursor = collection.find(filter_dict).limit(limit)
        
        return list(cursor)
    
    def close(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")


def main():
    """Test MongoDB client"""
    client = NBAMongoClient()
    
    # Test with sample data
    sample_df = pd.DataFrame({
        "game_id": [1, 2, 3],
        "team_name": ["Lakers", "Warriors", "Celtics"],
        "score": [110, 105, 98]
    })
    
    success = client.insert_raw_data("games", sample_df, "test.csv")
    
    if success:
        stats = client.get_collection_stats("games")
        logger.info(f"Collection stats: {stats}")
    
    client.close()


if __name__ == "__main__":
    main()
