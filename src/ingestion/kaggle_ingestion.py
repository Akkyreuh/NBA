"""
NBA Dataset Ingestion from Kaggle
Resilient batch ingestion with retry logic and checkpointing
"""

import os
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import pandas as pd
import kagglehub
from kagglehub import KaggleDatasetAdapter
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class NBAKaggleIngestion:
    """Handles NBA dataset ingestion from Kaggle with resilience"""
    
    DATASET_NAME = "wyattowalsh/basketball"
    
    # Main files to ingest
    TARGET_FILES = [
        "game.csv",
        "team.csv", 
        "player.csv",
        "game_summary.csv",
        "line_score.csv",
        "other_stats.csv",
        "play_by_play.csv"
    ]
    
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)
        self.raw_dir = self.data_dir / "raw"
        self.metadata_dir = self.data_dir / "metadata"
        self.checkpoint_file = self.metadata_dir / "ingestion_checkpoint.json"
        
        # Create directories
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Initialized ingestion with data_dir: {self.data_dir}")
    
    def load_checkpoint(self) -> Dict:
        """Load ingestion checkpoint"""
        if self.checkpoint_file.exists():
            with open(self.checkpoint_file, 'r') as f:
                return json.load(f)
        return {"completed_files": [], "last_run": None}
    
    def save_checkpoint(self, checkpoint: Dict):
        """Save ingestion checkpoint"""
        checkpoint["last_run"] = datetime.now().isoformat()
        with open(self.checkpoint_file, 'w') as f:
            json.dump(checkpoint, f, indent=2)
        logger.info(f"Checkpoint saved: {len(checkpoint['completed_files'])} files completed")
    
    def ingest_file(self, file_name: str, force: bool = False) -> Optional[pd.DataFrame]:
        """
        Ingest a single file from Kaggle dataset
        
        Args:
            file_name: Name of the file to ingest
            force: Force re-download even if already exists
            
        Returns:
            DataFrame if successful, None otherwise
        """
        checkpoint = self.load_checkpoint()
        
        # Skip if already completed and not forcing
        if file_name in checkpoint["completed_files"] and not force:
            logger.info(f"Skipping {file_name} (already ingested)")
            output_path = self.raw_dir / file_name
            if output_path.exists():
                return pd.read_csv(output_path)
            return None
        
        try:
            logger.info(f"Downloading {file_name} from Kaggle...")
            
            # Download using kagglehub
            df = kagglehub.load_dataset(
                KaggleDatasetAdapter.PANDAS,
                self.DATASET_NAME,
                file_name
            )
            
            # Save raw copy
            output_path = self.raw_dir / file_name
            df.to_csv(output_path, index=False)
            logger.info(f"Saved {file_name} to {output_path} ({len(df)} rows)")
            
            # Save metadata
            metadata = {
                "file_name": file_name,
                "rows": len(df),
                "columns": len(df.columns),
                "column_names": list(df.columns),
                "ingestion_timestamp": datetime.now().isoformat(),
                "file_size_bytes": output_path.stat().st_size,
                "source": "kaggle",
                "dataset": self.DATASET_NAME
            }
            
            metadata_path = self.metadata_dir / f"{file_name}.metadata.json"
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            # Update checkpoint
            checkpoint["completed_files"].append(file_name)
            self.save_checkpoint(checkpoint)
            
            return df
            
        except Exception as e:
            logger.error(f"Failed to ingest {file_name}: {str(e)}")
            return None
    
    def ingest_all(self, force: bool = False) -> Dict[str, pd.DataFrame]:
        """
        Ingest all target files
        
        Args:
            force: Force re-download of all files
            
        Returns:
            Dictionary mapping file names to DataFrames
        """
        logger.info(f"Starting ingestion of {len(self.TARGET_FILES)} files...")
        
        results = {}
        for file_name in self.TARGET_FILES:
            df = self.ingest_file(file_name, force=force)
            if df is not None:
                results[file_name] = df
        
        logger.info(f"Ingestion complete: {len(results)}/{len(self.TARGET_FILES)} files successful")
        return results
    
    def get_ingestion_summary(self) -> Dict:
        """Get summary of ingestion status"""
        checkpoint = self.load_checkpoint()
        
        summary = {
            "total_files": len(self.TARGET_FILES),
            "completed_files": len(checkpoint["completed_files"]),
            "pending_files": [f for f in self.TARGET_FILES if f not in checkpoint["completed_files"]],
            "last_run": checkpoint.get("last_run"),
            "files_metadata": []
        }
        
        # Load metadata for completed files
        for file_name in checkpoint["completed_files"]:
            metadata_path = self.metadata_dir / f"{file_name}.metadata.json"
            if metadata_path.exists():
                with open(metadata_path, 'r') as f:
                    summary["files_metadata"].append(json.load(f))
        
        return summary


def main():
    """Main ingestion script"""
    logger.info("=" * 60)
    logger.info("NBA Dataset Ingestion - Starting")
    logger.info("=" * 60)
    
    # Initialize ingestion
    ingestion = NBAKaggleIngestion(data_dir="./data")
    
    # Show current status
    summary = ingestion.get_ingestion_summary()
    logger.info(f"Status: {summary['completed_files']}/{summary['total_files']} files completed")
    
    if summary['pending_files']:
        logger.info(f"Pending files: {summary['pending_files']}")
    
    # Ingest all files
    results = ingestion.ingest_all(force=False)
    
    # Final summary
    logger.info("=" * 60)
    logger.info("Ingestion Summary:")
    for file_name, df in results.items():
        logger.info(f"  ✓ {file_name}: {len(df):,} rows, {len(df.columns)} columns")
    logger.info("=" * 60)
    
    return results


if __name__ == "__main__":
    main()
