import os
import shutil
import platform
import subprocess
from pathlib import Path
from typing import List, Callable, Optional, Tuple
from datetime import datetime

from PySide6.QtCore import QObject, Signal, QThread, QMutex

from ..database.models import Asset
from ..database.db_manager import DatabaseManager


class BatchOrganizeWorker(QThread):
    progress = Signal(int, int, str)
    file_moved = Signal(str, str)
    file_copied = Signal(str, str)
    file_deleted = Signal(str)
    error = Signal(str, str)
    batch_complete = Signal(int, int)
    
    def __init__(self, assets: List[Asset], operation: str, target_path: str = None,
                 db_manager: DatabaseManager = None, parent=None):
        super().__init__(parent)
        self.assets = assets
        self.operation = operation
        self.target_path = target_path
        self.db_manager = db_manager
        self._is_cancelled = False
        self._mutex = QMutex()
    
    def run(self):
        success_count = 0
        fail_count = 0
        total = len(self.assets)
        
        for i, asset in enumerate(self.assets):
            if self._is_cancelled:
                break
            
            self.progress.emit(i + 1, total, asset.filename)
            
            try:
                if self.operation == 'move':
                    result = self._move_file(asset)
                elif self.operation == 'copy':
                    result = self._copy_file(asset)
                elif self.operation == 'delete':
                    result = self._delete_file(asset)
                elif self.operation == 'trash':
                    result = self._trash_file(asset)
                elif self.operation == 'open_folder':
                    result = self._open_in_explorer(asset)
                else:
                    result = False
                
                if result:
                    success_count += 1
                else:
                    fail_count += 1
                    
            except Exception as e:
                fail_count += 1
                self.error.emit(asset.filename, str(e))
        
        self.batch_complete.emit(success_count, fail_count)
    
    def _move_file(self, asset: Asset) -> bool:
        if not self.target_path:
            return False
        
        target_dir = Path(self.target_path)
        target_dir.mkdir(parents=True, exist_ok=True)
        
        source_path = Path(asset.filepath)
        target_path = target_dir / source_path.name
        
        if target_path.exists():
            base = source_path.stem
            ext = source_path.suffix
            counter = 1
            while target_path.exists():
                target_path = target_dir / f"{base}_{counter}{ext}"
                counter += 1
        
        shutil.move(str(source_path), str(target_path))
        
        if self.db_manager:
            asset.filepath = str(target_path)
            asset.filename = target_path.name
            self.db_manager.update_asset(asset)
        
        self.file_moved.emit(str(source_path), str(target_path))
        return True
    
    def _copy_file(self, asset: Asset) -> bool:
        if not self.target_path:
            return False
        
        target_dir = Path(self.target_path)
        target_dir.mkdir(parents=True, exist_ok=True)
        
        source_path = Path(asset.filepath)
        target_path = target_dir / source_path.name
        
        if target_path.exists():
            base = source_path.stem
            ext = source_path.suffix
            counter = 1
            while target_path.exists():
                target_path = target_dir / f"{base}_{counter}{ext}"
                counter += 1
        
        shutil.copy2(str(source_path), str(target_path))
        self.file_copied.emit(str(source_path), str(target_path))
        return True
    
    def _delete_file(self, asset: Asset) -> bool:
        source_path = Path(asset.filepath)
        
        if source_path.exists():
            source_path.unlink()
        
        if self.db_manager:
            self.db_manager.delete_asset(asset.id)
        
        self.file_deleted.emit(str(source_path))
        return True
    
    def _trash_file(self, asset: Asset) -> bool:
        source_path = Path(asset.filepath)
        
        if not source_path.exists():
            if self.db_manager:
                self.db_manager.delete_asset(asset.id)
            return True
        
        try:
            if platform.system() == 'Windows':
                import winshell
                winshell.delete_file(str(source_path), allow_undo=True)
            elif platform.system() == 'Darwin':
                subprocess.run(['trash', str(source_path)], check=True)
            else:
                trash_dir = Path.home() / '.local' / 'share' / 'Trash' / 'files'
                trash_dir.mkdir(parents=True, exist_ok=True)
                target = trash_dir / source_path.name
                counter = 1
                while target.exists():
                    target = trash_dir / f"{source_path.stem}_{counter}{source_path.suffix}"
                    counter += 1
                shutil.move(str(source_path), str(target))
        except Exception:
            source_path.unlink()
        
        if self.db_manager:
            self.db_manager.delete_asset(asset.id)
        
        self.file_deleted.emit(str(source_path))
        return True
    
    def _open_in_explorer(self, asset: Asset) -> bool:
        source_path = Path(asset.filepath)
        
        if not source_path.exists():
            return False
        
        if platform.system() == 'Windows':
            subprocess.run(['explorer', '/select,', str(source_path)])
        elif platform.system() == 'Darwin':
            subprocess.run(['open', '-R', str(source_path)])
        else:
            subprocess.run(['xdg-open', str(source_path.parent)])
        
        return True
    
    def cancel(self):
        self._is_cancelled = True


class BatchOrganizer(QObject):
    progress = Signal(int, int, str)
    file_moved = Signal(str, str)
    file_copied = Signal(str, str)
    file_deleted = Signal(str)
    error = Signal(str, str)
    batch_complete = Signal(int, int)
    
    def __init__(self, db_manager: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self._worker = None
    
    def move_files(self, assets: List[Asset], target_path: str):
        self._start_operation(assets, 'move', target_path)
    
    def copy_files(self, assets: List[Asset], target_path: str):
        self._start_operation(assets, 'copy', target_path)
    
    def delete_files(self, assets: List[Asset]):
        self._start_operation(assets, 'delete')
    
    def trash_files(self, assets: List[Asset]):
        self._start_operation(assets, 'trash')
    
    def open_in_explorer(self, assets: List[Asset]):
        self._start_operation(assets, 'open_folder')
    
    def _start_operation(self, assets: List[Asset], operation: str, target_path: str = None):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait()
        
        self._worker = BatchOrganizeWorker(assets, operation, target_path, self.db_manager, self)
        self._worker.progress.connect(self.progress.emit)
        self._worker.file_moved.connect(self.file_moved.emit)
        self._worker.file_copied.connect(self.file_copied.emit)
        self._worker.file_deleted.connect(self.file_deleted.emit)
        self._worker.error.connect(self.error.emit)
        self._worker.batch_complete.connect(self.batch_complete.emit)
        self._worker.start()
    
    def cancel(self):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait()
    
    def is_running(self) -> bool:
        return self._worker is not None and self._worker.isRunning()
