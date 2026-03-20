import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

import asset_manager.main

if __name__ == "__main__":
    asset_manager.main.main()
