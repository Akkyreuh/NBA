"""
Quick script to run data ingestion
"""

import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from ingestion.kaggle_ingestion import main as kaggle_main

if __name__ == "__main__":
    print("NBA Data Ingestion")
    print("=" * 60)
    kaggle_main()
