import os
import hashlib
from pathlib import Path
from typing import Optional, Tuple, List
from concurrent.futures import ThreadPoolExecutor, as_completed

from PySide6.QtCore import QObject, Signal, QThread, QMutex, QWaitCondition
from PySide6.QtGui import QImage, QPixmap, QPainter, QColor, QFont, QFontMetrics
from PySide6.QtCore import Qt

from .. import config


class ThumbnailCache:
    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._mutex = QMutex()
    
    def get_cache_path(self, filepath: str, size: Tuple[int, int] = None) -> Path:
        if size is None:
            size = config.THUMBNAIL_SIZE
        
        file_hash = hashlib.md5(filepath.encode()).hexdigest()
        ext = Path(filepath).suffix.lower()
        cache_filename = f"{file_hash}_{size[0]}x{size[1]}.webp"
        return self.cache_dir / cache_filename
    
    def get(self, filepath: str, size: Tuple[int, int] = None) -> Optional[QPixmap]:
        cache_path = self.get_cache_path(filepath, size)
        
        self._mutex.lock()
        try:
            if cache_path.exists():
                pixmap = QPixmap()
                if pixmap.load(str(cache_path)):
                    return pixmap
        finally:
            self._mutex.unlock()
        
        return None
    
    def put(self, filepath: str, pixmap: QPixmap, size: Tuple[int, int] = None) -> str:
        cache_path = self.get_cache_path(filepath, size)
        
        self._mutex.lock()
        try:
            pixmap.save(str(cache_path), "WEBP", config.THUMBNAIL_QUALITY)
            return str(cache_path)
        finally:
            self._mutex.unlock()
    
    def exists(self, filepath: str, size: Tuple[int, int] = None) -> bool:
        return self.get_cache_path(filepath, size).exists()
    
    def clear(self):
        for file in self.cache_dir.iterdir():
            if file.is_file():
                file.unlink()
    
    def get_cache_size(self) -> int:
        total_size = 0
        for file in self.cache_dir.iterdir():
            if file.is_file():
                total_size += file.stat().st_size
        return total_size
    
    def get_cached_files(self) -> List[str]:
        return [str(f) for f in self.cache_dir.iterdir() if f.is_file()]


class ThumbnailGeneratorWorker(QThread):
    thumbnail_ready = Signal(str, QPixmap)
    progress = Signal(int, int)
    finished_all = Signal()
    
    def __init__(self, filepaths: list, cache: ThumbnailCache, parent=None):
        super().__init__(parent)
        self.filepaths = filepaths
        self.cache = cache
        self._is_cancelled = False
        self._mutex = QMutex()
        self._wait_condition = QWaitCondition()
        self._paused = False
    
    def run(self):
        total = len(self.filepaths)
        
        for i, filepath in enumerate(self.filepaths):
            if self._is_cancelled:
                break
            
            self._mutex.lock()
            while self._paused:
                self._wait_condition.wait(self._mutex)
            self._mutex.unlock()
            
            if self._is_cancelled:
                break
            
            pixmap = self._generate_thumbnail(filepath)
            if pixmap and not pixmap.isNull():
                self.cache.put(filepath, pixmap)
                self.thumbnail_ready.emit(filepath, pixmap)
            
            self.progress.emit(i + 1, total)
        
        self.finished_all.emit()
    
    def _generate_thumbnail(self, filepath: str) -> Optional[QPixmap]:
        ext = Path(filepath).suffix.lower()
        
        if ext in config.SUPPORTED_IMAGE_FORMATS:
            return self._generate_image_thumbnail(filepath)
        elif ext in config.SUPPORTED_VIDEO_FORMATS:
            return self._generate_video_thumbnail(filepath)
        elif ext in config.SUPPORTED_AUDIO_FORMATS:
            return self._generate_audio_thumbnail(filepath)
        elif ext in config.SUPPORTED_DOCUMENT_FORMATS:
            return self._generate_document_thumbnail(filepath)
        
        return None
    
    def _generate_image_thumbnail(self, filepath: str) -> Optional[QPixmap]:
        try:
            pixmap = QPixmap(filepath)
            if pixmap.isNull():
                return None
            
            if pixmap.width() > config.THUMBNAIL_SIZE[0] or pixmap.height() > config.THUMBNAIL_SIZE[1]:
                pixmap = pixmap.scaled(
                    config.THUMBNAIL_SIZE[0], config.THUMBNAIL_SIZE[1],
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
            
            return pixmap
        except Exception:
            return None
    
    def _generate_video_thumbnail(self, filepath: str) -> Optional[QPixmap]:
        try:
            import subprocess
            import tempfile
            
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                tmp_path = tmp.name
            
            try:
                result = subprocess.run(
                    ['ffmpeg', '-y', '-i', filepath, '-ss', '00:00:01', 
                     '-vframes', '1', '-vf', f'scale={config.THUMBNAIL_SIZE[0]}:{config.THUMBNAIL_SIZE[1]}:force_original_aspect_ratio=decrease',
                     tmp_path],
                    capture_output=True,
                    timeout=30
                )
                
                if result.returncode == 0 and os.path.exists(tmp_path):
                    pixmap = QPixmap(tmp_path)
                    if not pixmap.isNull():
                        return pixmap
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
        except Exception:
            pass
        
        return self._create_placeholder('video')
    
    def _generate_audio_thumbnail(self, filepath: str) -> Optional[QPixmap]:
        ext = Path(filepath).suffix.lower()
        
        cover = self._extract_audio_cover(filepath)
        if cover:
            return cover
        
        return self._create_placeholder('audio')
    
    def _extract_audio_cover(self, filepath: str) -> Optional[QPixmap]:
        try:
            ext = Path(filepath).suffix.lower()
            
            if ext in ['.mp3', '.m4a']:
                return self._extract_id3_cover(filepath)
            elif ext in ['.flac']:
                return self._extract_flac_cover(filepath)
            elif ext in ['.ogg']:
                return self._extract_ogg_cover(filepath)
        except Exception:
            pass
        
        return None
    
    def _extract_id3_cover(self, filepath: str) -> Optional[QPixmap]:
        try:
            from mutagen.mp3 import MP3
            from mutagen.id3 import ID3, APIC
            
            audio = MP3(filepath, ID3=ID3)
            
            for tag in audio.tags.values():
                if isinstance(tag, APIC):
                    image_data = tag.data
                    qimg = QImage.fromData(image_data)
                    pixmap = QPixmap.fromImage(qimg)
                    
                    if not pixmap.isNull():
                        if pixmap.width() > config.THUMBNAIL_SIZE[0] or pixmap.height() > config.THUMBNAIL_SIZE[1]:
                            pixmap = pixmap.scaled(
                                config.THUMBNAIL_SIZE[0], config.THUMBNAIL_SIZE[1],
                                Qt.KeepAspectRatio,
                                Qt.SmoothTransformation
                            )
                        return pixmap
        except Exception:
            pass
        
        return None
    
    def _extract_flac_cover(self, filepath: str) -> Optional[QPixmap]:
        try:
            from mutagen.flac import FLAC
            
            audio = FLAC(filepath)
            
            if audio.pictures:
                picture = audio.pictures[0]
                image_data = picture.data
                qimg = QImage.fromData(image_data)
                pixmap = QPixmap.fromImage(qimg)
                
                if not pixmap.isNull():
                    if pixmap.width() > config.THUMBNAIL_SIZE[0] or pixmap.height() > config.THUMBNAIL_SIZE[1]:
                        pixmap = pixmap.scaled(
                            config.THUMBNAIL_SIZE[0], config.THUMBNAIL_SIZE[1],
                            Qt.KeepAspectRatio,
                            Qt.SmoothTransformation
                        )
                    return pixmap
        except Exception:
            pass
        
        return None
    
    def _extract_ogg_cover(self, filepath: str) -> Optional[QPixmap]:
        try:
            from mutagen.oggvorbis import OggVorbis
            
            audio = OggVorbis(filepath)
            
            for key, value in audio.items():
                if 'metadata_block_picture' in key.lower():
                    import base64
                    data = base64.b64decode(value[0])
                    qimg = QImage.fromData(data)
                    pixmap = QPixmap.fromImage(qimg)
                    
                    if not pixmap.isNull():
                        if pixmap.width() > config.THUMBNAIL_SIZE[0] or pixmap.height() > config.THUMBNAIL_SIZE[1]:
                            pixmap = pixmap.scaled(
                                config.THUMBNAIL_SIZE[0], config.THUMBNAIL_SIZE[1],
                                Qt.KeepAspectRatio,
                                Qt.SmoothTransformation
                            )
                        return pixmap
        except Exception:
            pass
        
        return None
    
    def _generate_document_thumbnail(self, filepath: str) -> Optional[QPixmap]:
        ext = Path(filepath).suffix.lower()
        
        if ext == '.pdf':
            return self._generate_pdf_thumbnail(filepath)
        elif ext in ['.doc', '.docx']:
            return self._create_placeholder_with_ext('document', 'DOC')
        elif ext in ['.xls', '.xlsx']:
            return self._create_placeholder_with_ext('document', 'XLS')
        elif ext in ['.ppt', '.pptx']:
            return self._create_placeholder_with_ext('document', 'PPT')
        elif ext in ['.txt', '.md']:
            return self._generate_text_thumbnail(filepath)
        
        return self._create_placeholder('document')
    
    def _generate_pdf_thumbnail(self, filepath: str) -> Optional[QPixmap]:
        try:
            import fitz
            doc = fitz.open(filepath)
            if len(doc) > 0:
                page = doc[0]
                mat = fitz.Matrix(2.0, 2.0)
                pix = page.get_pixmap(matrix=mat)
                
                img_data = pix.tobytes("png")
                
                qimg = QImage.fromData(img_data)
                pixmap = QPixmap.fromImage(qimg)
                
                if not pixmap.isNull():
                    if pixmap.width() > config.THUMBNAIL_SIZE[0] or pixmap.height() > config.THUMBNAIL_SIZE[1]:
                        pixmap = pixmap.scaled(
                            config.THUMBNAIL_SIZE[0], config.THUMBNAIL_SIZE[1],
                            Qt.KeepAspectRatio,
                            Qt.SmoothTransformation
                        )
                    return pixmap
                
                doc.close()
        except Exception:
            pass
        
        return self._create_placeholder_with_ext('document', 'PDF')
    
    def _generate_text_thumbnail(self, filepath: str) -> Optional[QPixmap]:
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read(500)
            
            pixmap = QPixmap(config.THUMBNAIL_SIZE[0], config.THUMBNAIL_SIZE[1])
            pixmap.fill(QColor(45, 45, 48))
            
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.Antialiasing)
            
            painter.setPen(QColor(200, 200, 200))
            
            font = QFont("Consolas", 8)
            painter.setFont(font)
            
            lines = content.split('\n')[:15]
            y = 20
            for line in lines:
                painter.drawText(10, y, line[:40])
                y += 14
            
            painter.end()
            
            return pixmap
        except Exception:
            pass
        
        return self._create_placeholder('document')
    
    def _create_placeholder(self, file_type: str) -> QPixmap:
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
        
        return pixmap
    
    def _create_placeholder_with_ext(self, file_type: str, ext_text: str) -> QPixmap:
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
        font.setPointSize(48)
        font.setBold(True)
        painter.setFont(font)
        
        icon = '📄'
        fm = QFontMetrics(font)
        icon_rect = fm.boundingRect(icon)
        x = (config.THUMBNAIL_SIZE[0] - icon_rect.width()) // 2
        y = config.THUMBNAIL_SIZE[1] // 2 - fm.descent() - 10
        painter.drawText(x, y, icon)
        
        painter.setPen(QColor(200, 200, 200))
        font.setPointSize(14)
        painter.setFont(font)
        fm = QFontMetrics(font)
        ext_rect = fm.boundingRect(ext_text)
        x = (config.THUMBNAIL_SIZE[0] - ext_rect.width()) // 2
        y = config.THUMBNAIL_SIZE[1] // 2 + 20
        painter.drawText(x, y, ext_text)
        
        painter.end()
        
        return pixmap
    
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


class ThumbnailGenerator(QObject):
    thumbnail_ready = Signal(str, QPixmap)
    batch_progress = Signal(int, int)
    batch_finished = Signal()
    
    def __init__(self, cache: ThumbnailCache, parent=None):
        super().__init__(parent)
        self.cache = cache
        self._worker = None
        self._pending_files = []
    
    def generate_single(self, filepath: str) -> Optional[QPixmap]:
        cached = self.cache.get(filepath)
        if cached:
            return cached
        
        ext = Path(filepath).suffix.lower()
        
        if ext in config.SUPPORTED_IMAGE_FORMATS:
            pixmap = QPixmap(filepath)
            if not pixmap.isNull():
                if pixmap.width() > config.THUMBNAIL_SIZE[0] or pixmap.height() > config.THUMBNAIL_SIZE[1]:
                    pixmap = pixmap.scaled(
                        config.THUMBNAIL_SIZE[0], config.THUMBNAIL_SIZE[1],
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation
                    )
                self.cache.put(filepath, pixmap)
                return pixmap
        
        return None
    
    def generate_batch(self, filepaths: list):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait()
        
        files_to_generate = [
            fp for fp in filepaths 
            if not self.cache.exists(fp)
        ]
        
        if not files_to_generate:
            self.batch_finished.emit()
            return
        
        self._worker = ThumbnailGeneratorWorker(files_to_generate, self.cache, self)
        self._worker.thumbnail_ready.connect(self.thumbnail_ready.emit)
        self._worker.progress.connect(self.batch_progress.emit)
        self._worker.finished_all.connect(self.batch_finished.emit)
        self._worker.start()
    
    def cancel_batch(self):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait()
    
    def is_running(self) -> bool:
        return self._worker is not None and self._worker.isRunning()
    
    def get_cache_stats(self) -> dict:
        return {
            'cache_size': self.cache.get_cache_size(),
            'cached_files': len(self.cache.get_cached_files())
        }
