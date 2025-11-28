"""
Quick script to run ETL pipeline
"""

import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from etl.pipeline import main as etl_main

if __name__ == "__main__":
    print("NBA ETL Pipeline")
    print("=" * 60)
    etl_main()
