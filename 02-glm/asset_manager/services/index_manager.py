import os
from pathlib import Path
from typing import Optional, Callable, List
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import QThread, Signal, QMutex, QWaitCondition

from ..database.models import Asset
from ..database.db_manager import DatabaseManager
from .file_scanner import FileScanner
from .metadata_extractor import MetadataExtractor
from .thumbnail_generator import ThumbnailCache
from .. import config


class IndexWorker(QThread):
    progress = Signal(int, int, str)
    asset_indexed = Signal(object)
    batch_complete = Signal(int)
    error = Signal(str)
    
    def __init__(self, folder_path: str, folder_id: int, db_manager: DatabaseManager, parent=None):
        super().__init__(parent)
        self.folder_path = folder_path
        self.folder_id = folder_id
        self.db_manager = db_manager
        self.file_scanner = FileScanner()
        self._is_cancelled = False
        self._mutex = QMutex()
        self._paused = False
        self._wait_condition = QWaitCondition()
        self._batch_size = 100
    
    def run(self):
        try:
            assets_to_process = []
            total_count = 0
            processed_count = 0
            
            for asset in self.file_scanner.scan_directory(self.folder_path):
                if self._is_cancelled:
                    break
                
                self._mutex.lock()
                while self._paused:
                    self._wait_condition.wait(self._mutex)
                self._mutex.unlock()
                
                if self._is_cancelled:
                    break
                
                asset.folder_id = self.folder_id
                assets_to_process.append(asset)
                total_count += 1
                
                if len(assets_to_process) >= self._batch_size:
                    self._process_batch(assets_to_process, processed_count, total_count)
                    processed_count += len(assets_to_process)
                    assets_to_process = []
            
            if assets_to_process and not self._is_cancelled:
                self._process_batch(assets_to_process, processed_count, total_count)
            
            if not self._is_cancelled:
                self.db_manager.update_folder_scan(self.folder_id, total_count)
                self.batch_complete.emit(total_count)
                
        except Exception as e:
            self.error.emit(str(e))
    
    def _process_batch(self, assets: List[Asset], processed: int, total: int):
        for i, asset in enumerate(assets):
            if self._is_cancelled:
                break
            
            MetadataExtractor.extract(asset)
            
            asset_id = self.db_manager.add_asset(asset)
            asset.id = asset_id
            
            current = processed + i + 1
            self.progress.emit(current, total, asset.filename)
            self.asset_indexed.emit(asset)
    
    def cancel(self):
        self._is_cancelled = True
    
    def pause(self):
        self._mutex.lock()
        self._paused = True
        self._mutex.unlock()
    
    def resume(self):
        self._mutex.lock()
        self._paused = False
        self._wait_condition.wakeAll()
        self._mutex.unlock()


class ThumbnailIndexWorker(QThread):
    progress = Signal(int, int, str)
    thumbnail_ready = Signal(str, str)
    batch_complete = Signal()
    error = Signal(str)
    
    def __init__(self, assets: List[Asset], thumbnail_cache: ThumbnailCache, db_manager: DatabaseManager, parent=None):
        super().__init__(parent)
        self.assets = assets
        self.thumbnail_cache = thumbnail_cache
        self.db_manager = db_manager
        self._is_cancelled = False
    
    def run(self):
        try:
            total = len(self.assets)
            
            for i, asset in enumerate(self.assets):
                if self._is_cancelled:
                    break
                
                self.progress.emit(i + 1, total, asset.filename)
                
                thumbnail_path = self._generate_and_cache_thumbnail(asset)
                
                if thumbnail_path:
                    self.thumbnail_ready.emit(asset.filepath, thumbnail_path)
                    
                    asset.thumbnail_path = thumbnail_path
                    self.db_manager.update_asset(asset)
            
            self.batch_complete.emit()
            
        except Exception as e:
            self.error.emit(str(e))
    
    def _generate_and_cache_thumbnail(self, asset: Asset) -> Optional[str]:
        from PySide6.QtGui import QPixmap
        from PySide6.QtCore import Qt
        
        ext = Path(asset.filepath).suffix.lower()
        
        if ext in config.SUPPORTED_IMAGE_FORMATS:
            return self._generate_image_thumbnail(asset)
        elif ext in config.SUPPORTED_VIDEO_FORMATS:
            return self._generate_video_thumbnail(asset)
        elif ext in config.SUPPORTED_AUDIO_FORMATS:
            return self._generate_audio_thumbnail(asset)
        elif ext in config.SUPPORTED_DOCUMENT_FORMATS:
            return self._generate_document_thumbnail(asset)
        
        return None
    
    def _generate_image_thumbnail(self, asset: Asset) -> Optional[str]:
        from PySide6.QtGui import QPixmap
        from PySide6.QtCore import Qt
        
        try:
            pixmap = QPixmap(asset.filepath)
            if pixmap.isNull():
                return None
            
            if pixmap.width() > config.THUMBNAIL_SIZE[0] or pixmap.height() > config.THUMBNAIL_SIZE[1]:
                pixmap = pixmap.scaled(
                    config.THUMBNAIL_SIZE[0], config.THUMBNAIL_SIZE[1],
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
            
            return self.thumbnail_cache.put(asset.filepath, pixmap)
        except Exception:
            return None
    
    def _generate_video_thumbnail(self, asset: Asset) -> Optional[str]:
        from PySide6.QtGui import QPixmap, QPainter, QColor, QFont, QFontMetrics
        from PySide6.QtCore import Qt
        
        try:
            import subprocess
            import tempfile
            
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                tmp_path = tmp.name
            
            try:
                result = subprocess.run(
                    ['ffmpeg', '-y', '-i', asset.filepath, '-ss', '00:00:01',
                     '-vframes', '1', '-vf', f'scale={config.THUMBNAIL_SIZE[0]}:{config.THUMBNAIL_SIZE[1]}:force_original_aspect_ratio=decrease',
                     tmp_path],
                    capture_output=True,
                    timeout=30
                )
                
                if result.returncode == 0 and os.path.exists(tmp_path):
                    pixmap = QPixmap(tmp_path)
                    if not pixmap.isNull():
                        return self.thumbnail_cache.put(asset.filepath, pixmap)
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
        except Exception:
            pass
        
        return self._create_placeholder_thumbnail(asset, 'video')
    
    def _generate_audio_thumbnail(self, asset: Asset) -> Optional[str]:
        return self._create_placeholder_thumbnail(asset, 'audio')
    
    def _generate_document_thumbnail(self, asset: Asset) -> Optional[str]:
        ext = Path(asset.filepath).suffix.lower()
        
        if ext == '.pdf':
            return self._generate_pdf_thumbnail(asset)
        
        return self._create_placeholder_thumbnail(asset, 'document')
    
    def _generate_pdf_thumbnail(self, asset: Asset) -> Optional[str]:
        from PySide6.QtGui import QPixmap, QPainter, QColor, QFont, QFontMetrics
        from PySide6.QtCore import Qt
        
        try:
            import fitz
            doc = fitz.open(asset.filepath)
            if len(doc) > 0:
                page = doc[0]
                mat = fitz.Matrix(2.0, 2.0)
                pix = page.get_pixmap(matrix=mat)
                
                img_data = pix.tobytes("png")
                
                from PySide6.QtGui import QImage
                qimg = QImage.fromData(img_data)
                pixmap = QPixmap.fromImage(qimg)
                
                if not pixmap.isNull():
                    if pixmap.width() > config.THUMBNAIL_SIZE[0] or pixmap.height() > config.THUMBNAIL_SIZE[1]:
                        pixmap = pixmap.scaled(
                            config.THUMBNAIL_SIZE[0], config.THUMBNAIL_SIZE[1],
                            Qt.KeepAspectRatio,
                            Qt.SmoothTransformation
                        )
                    return self.thumbnail_cache.put(asset.filepath, pixmap)
                
                doc.close()
        except Exception:
            pass
        
        return self._create_placeholder_thumbnail(asset, 'document')
    
    def _create_placeholder_thumbnail(self, asset: Asset, file_type: str) -> str:
        from PySide6.QtGui import QPixmap, QPainter, QColor, QFont, QFontMetrics
        from PySide6.QtCore import Qt
        
        pixmap = QPixmap(config.THUMBNAIL_SIZE[0], config.THUMBNAIL_SIZE[1])
        pixmap.fill(QColor(45, 45, 48))
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        
        colors = {
            'video': QColor(237, 125, 49),
            'audio': QColor(255, 192, 0),
            'document': QColor(112, 48, 160),
            'unknown': QColor(128, 128, 128)
        }
        
        color = colors.get(file_type, colors['unknown'])
        painter.setPen(color)
        
        font = QFont()
        font.setPointSize(32)
        font.setBold(True)
        painter.setFont(font)
        
        icons = {
            'video': '▶',
            'audio': '♪',
            'document': '📄',
            'unknown': '?'
        }
        
        text = icons.get(file_type, '?')
        fm = QFontMetrics(font)
        text_rect = fm.boundingRect(text)
        x = (config.THUMBNAIL_SIZE[0] - text_rect.width()) // 2
        y = (config.THUMBNAIL_SIZE[1] + text_rect.height()) // 2 - fm.descent()
        
        painter.drawText(x, y, text)
        painter.end()
        
        return self.thumbnail_cache.put(asset.filepath, pixmap)
    
    def cancel(self):
        self._is_cancelled = True


class IndexManager:
    def __init__(self, db_manager: DatabaseManager, thumbnail_cache: ThumbnailCache):
        self.db_manager = db_manager
        self.thumbnail_cache = thumbnail_cache
        self._index_worker = None
        self._thumbnail_worker = None
        self._pending_thumbnails = []
        self._thumbnail_queue_size = 50
        self._max_thumbnail_workers = 3
        self._active_thumbnail_workers = []
    
    def start_indexing(self, folder_path: str, folder_id: int,
                       progress_callback: Callable = None,
                       asset_callback: Callable = None,
                       complete_callback: Callable = None,
                       error_callback: Callable = None):
        
        if self._index_worker and self._index_worker.isRunning():
            self._index_worker.cancel()
            self._index_worker.wait()
        
        self._pending_thumbnails = []
        
        self._index_worker = IndexWorker(folder_path, folder_id, self.db_manager)
        
        if progress_callback:
            self._index_worker.progress.connect(progress_callback)
        if asset_callback:
            self._index_worker.asset_indexed.connect(asset_callback)
        if complete_callback:
            self._index_worker.batch_complete.connect(complete_callback)
        if error_callback:
            self._index_worker.error.connect(error_callback)
        
        self._index_worker.asset_indexed.connect(self._queue_thumbnail)
        
        self._index_worker.start()
    
    def _queue_thumbnail(self, asset: Asset):
        self._pending_thumbnails.append(asset)
        
        if len(self._pending_thumbnails) >= self._thumbnail_queue_size:
            self._process_thumbnail_queue()
    
    def _process_thumbnail_queue(self):
        if not self._pending_thumbnails:
            return
        
        assets = self._pending_thumbnails[:self._thumbnail_queue_size]
        self._pending_thumbnails = self._pending_thumbnails[self._thumbnail_queue_size:]
        
        self._active_thumbnail_workers = [w for w in self._active_thumbnail_workers if w.isRunning()]
        
        if len(self._active_thumbnail_workers) >= self._max_thumbnail_workers:
            self._active_thumbnail_workers[0].wait()
        
        worker = ThumbnailIndexWorker(assets, self.thumbnail_cache, self.db_manager)
        self._active_thumbnail_workers.append(worker)
        worker.start()
    
    def cancel_indexing(self):
        if self._index_worker and self._index_worker.isRunning():
            self._index_worker.cancel()
            self._index_worker.wait()
        
        for worker in self._active_thumbnail_workers:
            if worker.isRunning():
                worker.cancel()
                worker.wait()
        
        if self._thumbnail_worker and self._thumbnail_worker.isRunning():
            self._thumbnail_worker.cancel()
            self._thumbnail_worker.wait()
    
    def is_indexing(self) -> bool:
        if self._index_worker and self._index_worker.isRunning():
            return True
        
        for worker in self._active_thumbnail_workers:
            if worker.isRunning():
                return True
        
        return False
    
    def finalize(self):
        if self._pending_thumbnails:
            self._process_thumbnail_queue()
        
        for worker in self._active_thumbnail_workers:
            if worker.isRunning():
                worker.wait()
    
    def get_pending_count(self) -> int:
        return len(self._pending_thumbnails)
    
    def set_thumbnail_queue_size(self, size: int):
        self._thumbnail_queue_size = max(10, min(200, size))
