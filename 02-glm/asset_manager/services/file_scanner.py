import os
import mimetypes
from pathlib import Path
from typing import List, Optional, Callable, Generator
from datetime import datetime

from .. import config
from ..database.models import Asset


class FileScanner:
    def __init__(self):
        self.supported_formats = config.ALL_SUPPORTED_FORMATS
        self.type_mapping = config.FILE_TYPE_MAPPING
    
    def scan_directory(self, 
                       directory: str, 
                       recursive: bool = True,
                       progress_callback: Optional[Callable[[int, int], None]] = None) -> Generator[Asset, None, int]:
        directory_path = Path(directory)
        if not directory_path.exists():
            return 0
        
        all_files = list(self._collect_files(directory_path, recursive))
        total_files = len(all_files)
        processed = 0
        
        for file_path in all_files:
            asset = self._create_asset_from_file(file_path, directory_path)
            if asset:
                yield asset
                processed += 1
                if progress_callback:
                    progress_callback(processed, total_files)
        
        return processed
    
    def _collect_files(self, directory: Path, recursive: bool) -> Generator[Path, None, None]:
        if recursive:
            for root, dirs, files in os.walk(directory):
                for filename in files:
                    file_path = Path(root) / filename
                    if self._is_supported(file_path):
                        yield file_path
        else:
            for item in directory.iterdir():
                if item.is_file() and self._is_supported(item):
                    yield item
    
    def _is_supported(self, file_path: Path) -> bool:
        ext = file_path.suffix.lower()
        return ext in self.supported_formats
    
    def _create_asset_from_file(self, file_path: Path, base_directory: Path) -> Optional[Asset]:
        try:
            stat = file_path.stat()
            ext = file_path.suffix.lower()
            
            asset = Asset(
                filename=file_path.name,
                filepath=str(file_path.absolute()),
                file_size=stat.st_size,
                file_type=self.type_mapping.get(ext, 'unknown'),
                mime_type=self._get_mime_type(file_path),
                created_at=datetime.fromtimestamp(stat.st_ctime),
                modified_at=datetime.fromtimestamp(stat.st_mtime)
            )
            
            return asset
        except (OSError, PermissionError):
            return None
    
    def _get_mime_type(self, file_path: Path) -> str:
        mime_type, _ = mimetypes.guess_type(str(file_path))
        return mime_type or 'application/octet-stream'
    
    def get_file_count(self, directory: str, recursive: bool = True) -> int:
        directory_path = Path(directory)
        if not directory_path.exists():
            return 0
        return len(list(self._collect_files(directory_path, recursive)))
    
    def check_file_exists(self, filepath: str) -> bool:
        return Path(filepath).exists()
    
    def get_missing_files(self, filepaths: List[str]) -> List[str]:
        return [fp for fp in filepaths if not self.check_file_exists(fp)]
