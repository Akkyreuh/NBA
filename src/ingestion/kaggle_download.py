"""
Alternative Kaggle download using kaggle API
"""

import os
import logging
import zipfile
from pathlib import Path
from datetime import datetime
import json
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def download_nba_dataset():
    """Download NBA dataset using kaggle CLI"""
    
    data_dir = Path("./data")
    raw_dir = data_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    
    # Set Kaggle credentials
    os.environ['KAGGLE_USERNAME'] = os.getenv('KAGGLE_USERNAME', 'louisbenel')
    os.environ['KAGGLE_KEY'] = os.getenv('KAGGLE_KEY', '')
    
    logger.info("=" * 60)
    logger.info("NBA Dataset Download from Kaggle")
    logger.info("=" * 60)
    
    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
        
        api = KaggleApi()
        api.authenticate()
        
        logger.info("Authenticated with Kaggle API")
        logger.info("Downloading dataset: wyattowalsh/basketball")
        logger.info("This may take several minutes...")
        
        # Download dataset
        api.dataset_download_files(
            'wyattowalsh/basketball',
            path=str(raw_dir),
            unzip=True
        )
        
        logger.info(f"Dataset downloaded to {raw_dir}")
        
        # List downloaded files
        files = list(raw_dir.glob("*.csv"))
        logger.info(f"Downloaded {len(files)} CSV files:")
        for f in files:
            size_mb = f.stat().st_size / 1024 / 1024
            logger.info(f"  - {f.name} ({size_mb:.2f} MB)")
        
        # Save metadata
        metadata_dir = data_dir / "metadata"
        metadata_dir.mkdir(parents=True, exist_ok=True)
        
        metadata = {
            "download_timestamp": datetime.now().isoformat(),
            "dataset": "wyattowalsh/basketball",
            "files_count": len(files),
            "files": [f.name for f in files]
        }
        
        with open(metadata_dir / "download_metadata.json", 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info("=" * 60)
        logger.info("Download completed successfully!")
        logger.info("=" * 60)
        
        return True
        
    except ImportError:
        logger.error("kaggle package not installed. Installing...")
        import subprocess
        subprocess.check_call(['python', '-m', 'pip', 'install', 'kaggle'])
        logger.info("Please run the script again")
        return False
        
    except Exception as e:
        logger.error(f"Download failed: {str(e)}")
        logger.error("Make sure your Kaggle credentials are correct in .env file")
        return False


if __name__ == "__main__":
    download_nba_dataset()
