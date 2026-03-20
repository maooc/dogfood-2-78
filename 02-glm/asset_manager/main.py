import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from .ui import MainWindow
from .database import DatabaseManager
from .services import ThumbnailCache


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    app_dir = Path.home() / ".asset_manager"
    app_dir.mkdir(exist_ok=True)
    
    db_path = app_dir / "assets.db"
    cache_dir = app_dir / "thumbnails"
    cache_dir.mkdir(exist_ok=True)
    
    db_manager = DatabaseManager(db_path)
    thumbnail_cache = ThumbnailCache(cache_dir)
    
    window = MainWindow(db_manager, thumbnail_cache)
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
