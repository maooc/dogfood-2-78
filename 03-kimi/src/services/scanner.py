# -*- coding: utf-8 -*-
"""
素材扫描服务
"""

import os
from pathlib import Path
from typing import List, Set, Callable, Optional, Generator
from datetime import datetime
import mimetypes
import logging

from PySide6.QtCore import QObject, Signal, QThread

from src.models.asset import Asset, AssetType
from src.models.folder import Folder
from src.database import get_db

logger = logging.getLogger(__name__)


class ScanResult:
    """扫描结果"""
    def __init__(self):
        self.added: List[Asset] = []
        self.updated: List[Asset] = []
        self.removed: List[int] = []  # asset_ids
        self.errors: List[str] = []
        self.total_files: int = 0
        self.processed_files: int = 0


class AssetScanner(QObject):
    """素材扫描器 - 后台扫描文件夹并更新数据库"""
    
    # 信号
    scan_started = Signal(int)  # 总文件数
    scan_progress = Signal(int, str)  # 当前进度, 当前文件
    scan_completed = Signal(object)  # ScanResult
    scan_error = Signal(str)
    asset_found = Signal(object)  # Asset
    
    # 支持的文件扩展名
    SUPPORTED_EXTENSIONS = {
        # 图片
        '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.tif',
        '.svg', '.ico', '.raw', '.cr2', '.nef', '.arw',
        # 视频
        '.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v',
        '.mpg', '.mpeg', '.3gp', '.ts', '.mts', '.m2ts',
        # 音频
        '.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma', '.m4a', '.opus',
        '.aiff', '.au',
        # 文档
        '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx',
        '.txt', '.md', '.rtf', '.csv', '.json', '.xml', '.html', '.htm',
    }
    
    def __init__(self):
        super().__init__()
        self._is_scanning = False
        self._should_stop = False
        self._supported_extensions: Set[str] = self.SUPPORTED_EXTENSIONS.copy()
        self._db = get_db()
        self._total = 0
    
    def set_supported_extensions(self, extensions: List[str]):
        """设置支持的文件扩展名"""
        self._supported_extensions = set(ext.lower() for ext in extensions)
    
    def scan_folder(
        self,
        folder: Folder,
        progress_callback: Optional[Callable[[int, str], None]] = None
    ) -> ScanResult:
        """
        扫描文件夹
        
        Args:
            folder: 要扫描的文件夹
            progress_callback: 进度回调函数 (processed, current_file)
        
        Returns:
            ScanResult: 扫描结果
        """
        result = ScanResult()
        self._is_scanning = True
        self._should_stop = False
        
        try:
            folder_path = Path(folder.path)
            if not folder_path.exists():
                result.errors.append(f"文件夹不存在: {folder.path}")
                return result
            
            # 获取数据库中该文件夹的所有素材
            existing_assets_list, _ = self._db.get_assets(folder_id=folder.id, limit=1000000)
            existing_assets = {
                asset.path: asset
                for asset in existing_assets_list
            }
            current_paths: Set[str] = set()
            
            # 遍历文件
            for file_path in self._walk_files(folder_path):
                if self._should_stop:
                    break
                
                result.total_files += 1
                
                try:
                    asset = self._process_file(file_path, folder, existing_assets)
                    if asset:
                        current_paths.add(asset.path)
                        
                        if asset.id is None:
                            result.added.append(asset)
                        else:
                            result.updated.append(asset)
                        
                        # 发送信号
                        self.asset_found.emit(asset)
                
                except Exception as e:
                    result.errors.append(f"处理文件失败 {file_path}: {e}")
                
                result.processed_files += 1
                
                # 更新进度
                if progress_callback:
                    progress_callback(result.processed_files, str(file_path))
                self.scan_progress.emit(result.processed_files, str(file_path))
            
            # 找出已删除的文件
            for path, asset in existing_assets.items():
                if path not in current_paths:
                    result.removed.append(asset.id)
            
            # 更新文件夹统计
            self._update_folder_stats(folder)
            
        except Exception as e:
            logger.error(f"扫描文件夹失败: {e}")
            result.errors.append(str(e))
        
        finally:
            self._is_scanning = False
        
        return result
    
    def _walk_files(self, folder_path: Path) -> Generator[Path, None, None]:
        """遍历文件夹中的所有支持文件"""
        for root, dirs, files in os.walk(folder_path):
            if self._should_stop:
                break
            
            # 跳过隐藏文件夹和系统文件夹
            dirs[:] = [
                d for d in dirs
                if not d.startswith('.') and d not in ['__pycache__', 'node_modules']
            ]
            
            for filename in files:
                if self._should_stop:
                    break
                
                # 跳过隐藏文件
                if filename.startswith('.'):
                    continue
                
                file_path = Path(root) / filename
                
                # 检查扩展名
                if self._supported_extensions:
                    ext = file_path.suffix.lower()
                    if ext not in self._supported_extensions:
                        continue
                
                yield file_path
    
    def _process_file(
        self,
        file_path: Path,
        folder: Folder,
        existing_assets: dict
    ) -> Optional[Asset]:
        """处理单个文件"""
        path_str = str(file_path.absolute())
        stat = file_path.stat()
        
        # 检查是否已存在
        existing = existing_assets.get(path_str)
        
        if existing:
            # 检查文件是否修改
            if stat.st_mtime == existing.modified_at.timestamp():
                return existing  # 未修改，跳过
            
            # 文件已修改，更新信息
            asset = Asset.from_path(file_path, folder.path)
            asset.id = existing.id
            asset.folder_id = folder.id
            asset.imported_at = existing.imported_at
            asset.rating = existing.rating
            asset.is_favorite = existing.is_favorite
            asset.tags = existing.tags
            asset.description = existing.description
            asset.thumbnail_path = existing.thumbnail_path
            
            # 更新数据库
            self._db.update_asset(asset)
            
        else:
            # 新文件
            asset = Asset.from_path(file_path, folder.path)
            asset.folder_id = folder.id
            
            # 获取MIME类型
            mime_type, _ = mimetypes.guess_type(str(file_path))
            asset.mime_type = mime_type or ""
            
            # 提取媒体信息
            if asset.asset_type == AssetType.IMAGE:
                self._extract_image_info(asset)
            elif asset.asset_type == AssetType.VIDEO:
                self._extract_video_info(asset)
            elif asset.asset_type == AssetType.AUDIO:
                self._extract_audio_info(asset)
            elif asset.asset_type == AssetType.DOCUMENT:
                self._extract_document_info(asset)
            
            # 保存到数据库
            asset.id = self._db.create_asset(asset)
        
        return asset
    
    def _extract_image_info(self, asset: Asset):
        """提取图片信息"""
        try:
            from PIL import Image as PILImage
            with PILImage.open(asset.path) as img:
                asset.width, asset.height = img.size
        except Exception as e:
            logger.warning(f"提取图片信息失败 {asset.path}: {e}")
    
    def _extract_video_info(self, asset: Asset):
        """提取视频信息"""
        try:
            import subprocess
            import json
            
            cmd = [
                'ffprobe',
                '-v', 'error',
                '-select_streams', 'v:0',
                '-show_entries', 'stream=width,height,duration',
                '-of', 'json',
                asset.path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                data = json.loads(result.stdout)
                stream = data.get('streams', [{}])[0]
                
                asset.width = stream.get('width')
                asset.height = stream.get('height')
                
                duration_str = stream.get('duration')
                if duration_str:
                    asset.duration = float(duration_str)
        except FileNotFoundError:
            # ffprobe 未安装
            pass
        except Exception as e:
            logger.warning(f"提取视频信息失败 {asset.path}: {e}")
    
    def _extract_audio_info(self, asset: Asset):
        """提取音频信息"""
        try:
            import subprocess
            import json
            
            cmd = [
                'ffprobe',
                '-v', 'error',
                '-select_streams', 'a:0',
                '-show_entries', 'stream=duration,sample_rate,channels',
                '-show_entries', 'format=bit_rate',
                '-of', 'json',
                asset.path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                data = json.loads(result.stdout)
                stream = data.get('streams', [{}])[0]
                format_data = data.get('format', {})
                
                duration_str = stream.get('duration')
                if duration_str:
                    asset.duration = float(duration_str)
                
                # 提取更多元数据
                metadata = {}
                if 'sample_rate' in stream:
                    metadata['sample_rate'] = int(stream['sample_rate'])
                if 'channels' in stream:
                    metadata['channels'] = int(stream['channels'])
                if 'bit_rate' in format_data:
                    metadata['bit_rate'] = int(format_data['bit_rate'])
                
                # 尝试提取ID3标签
                try:
                    cmd_tags = [
                        'ffprobe',
                        '-v', 'error',
                        '-show_entries', 'format_tags',
                        '-of', 'json',
                        asset.path
                    ]
                    result_tags = subprocess.run(cmd_tags, capture_output=True, text=True, timeout=10)
                    if result_tags.returncode == 0:
                        data_tags = json.loads(result_tags.stdout)
                        tags = data_tags.get('format', {}).get('tags', {})
                        if tags:
                            metadata['title'] = tags.get('title') or tags.get('TITLE')
                            metadata['artist'] = tags.get('artist') or tags.get('ARTIST')
                            metadata['album'] = tags.get('album') or tags.get('ALBUM')
                            metadata['genre'] = tags.get('genre') or tags.get('GENRE')
                            metadata['year'] = tags.get('date') or tags.get('DATE') or tags.get('year') or tags.get('YEAR')
                except Exception as e:
                    logger.debug(f"提取音频标签失败: {e}")
                
                asset.metadata = metadata
        except FileNotFoundError:
            # ffprobe 未安装
            pass
        except Exception as e:
            logger.warning(f"提取音频信息失败 {asset.path}: {e}")
    
    def _extract_document_info(self, asset: Asset):
        """提取文档信息"""
        try:
            metadata = {}
            ext = Path(asset.path).suffix.lower()
            
            # PDF文件
            if ext == '.pdf':
                try:
                    import subprocess
                    cmd = ['pdfinfo', asset.path]
                    result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                    if result.returncode == 0:
                        for line in result.stdout.split('\n'):
                            if ':' in line:
                                key, value = line.split(':', 1)
                                key = key.strip().lower().replace(' ', '_')
                                value = value.strip()
                                if key in ['pages', 'title', 'author', 'subject', 'creator', 'producer']:
                                    metadata[key] = value
                except:
                    pass
            
            # Office文档
            elif ext in ['.docx', '.xlsx', '.pptx']:
                try:
                    from zipfile import ZipFile
                    import xml.etree.ElementTree as ET
                    
                    with ZipFile(asset.path, 'r') as z:
                        # 尝试读取核心属性
                        if 'docProps/core.xml' in z.namelist():
                            with z.open('docProps/core.xml') as f:
                                tree = ET.parse(f)
                                root = tree.getroot()
                                ns = {'cp': 'http://schemas.openxmlformats.org/package/2006/metadata/core-properties',
                                      'dc': 'http://purl.org/dc/elements/1.1/'}
                                
                                title = root.find('.//dc:title', ns)
                                if title is not None and title.text:
                                    metadata['title'] = title.text
                                
                                creator = root.find('.//dc:creator', ns)
                                if creator is not None and creator.text:
                                    metadata['author'] = creator.text
                                
                                description = root.find('.//dc:description', ns)
                                if description is not None and description.text:
                                    metadata['description'] = description.text
                        
                        # 尝试读取应用属性（包含页数等）
                        if 'docProps/app.xml' in z.namelist():
                            with z.open('docProps/app.xml') as f:
                                tree = ET.parse(f)
                                root = tree.getroot()
                                
                                # 查找页数
                                for pages in root.iter():
                                    if 'Pages' in pages.tag or 'pages' in pages.tag:
                                        if pages.text:
                                            metadata['pages'] = pages.text
                                            break
                except Exception as e:
                    logger.debug(f"提取Office文档信息失败: {e}")
            
            # 文本文件
            elif ext in ['.txt', '.md', '.csv', '.json', '.xml', '.html', '.htm']:
                try:
                    with open(asset.path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read(5000)  # 读取前5000字符
                        lines = content.split('\n')
                        metadata['line_count'] = len(lines)
                        metadata['char_count'] = len(content)
                        
                        # 提取前100字符作为预览
                        preview = content[:200].replace('\n', ' ').strip()
                        if preview:
                            metadata['preview'] = preview
                except Exception as e:
                    logger.debug(f"提取文本文件信息失败: {e}")
            
            asset.metadata = metadata
        except Exception as e:
            logger.warning(f"提取文档信息失败 {asset.path}: {e}")
    
    def _update_folder_stats(self, folder: Folder):
        """更新文件夹统计信息"""
        conn = self._db._get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT COUNT(*), COALESCE(SUM(size), 0) FROM assets WHERE folder_id = ?",
            (folder.id,)
        )
        count, total_size = cursor.fetchone()
        
        folder.asset_count = count
        folder.total_size = total_size
        folder.last_scanned_at = datetime.now()
        
        self._db.update_folder(folder)
    
    def stop(self):
        """停止扫描"""
        self._should_stop = True
    
    @property
    def is_scanning(self) -> bool:
        return self._is_scanning


class ScanWorker(QThread):
    """扫描工作线程"""
    
    scan_started = Signal(int)
    scan_progress = Signal(int, str)
    scan_completed = Signal(object)
    scan_error = Signal(str)
    asset_found = Signal(object)
    
    def __init__(self, folder: Folder, scanner: Optional[AssetScanner] = None):
        super().__init__()
        self.folder = folder
        self.scanner = scanner or AssetScanner()
        self.result: Optional[ScanResult] = None
        
        # 连接信号
        self.scanner.scan_started.connect(self.scan_started)
        self.scanner.scan_progress.connect(self.scan_progress)
        self.scanner.scan_error.connect(self.scan_error)
        self.scanner.asset_found.connect(self.asset_found)
    
    def run(self):
        """执行扫描"""
        try:
            self.result = self.scanner.scan_folder(self.folder)
            self.scan_completed.emit(self.result)
        except Exception as e:
            self.scan_error.emit(str(e))
    
    def stop(self):
        """停止扫描"""
        self.scanner.stop()
        self.wait(5000)  # 等待最多5秒
