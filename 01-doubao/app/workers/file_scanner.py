import os
from pathlib import Path
from datetime import datetime
from PySide6.QtCore import QThread, Signal, QObject
from typing import List, Dict, Any
from ..database.db_manager import DatabaseManager
from ..utils.file_utils import (
    get_file_type, get_file_hash, get_image_dimensions, 
    get_thumbnail_path, generate_thumbnail, extract_metadata,
    get_file_extension, get_mime_type
)

class FileScanner(QThread):
    """文件扫描工作线程"""
    file_found = Signal(dict)  # 发现文件信号
    progress_updated = Signal(int, int)  # 进度更新 (当前, 总数)
    scan_finished = Signal(int)  # 扫描完成 (新增文件数)
    error_occurred = Signal(str)  # 错误信号
    
    def __init__(self, folder_path: str, parent=None):
        super().__init__(parent)
        self.folder_path = folder_path
        self.db = DatabaseManager()
        self.thumbnail_dir = Path.home() / ".material_library" / "thumbnails"
        self.thumbnail_dir.mkdir(parents=True, exist_ok=True)
        self.is_running = True
    
    def stop(self):
        self.is_running = False
    
    def run(self):
        """扫描文件夹（优化版 - 支持大量文件高效处理）"""
        try:
            folder = Path(self.folder_path)
            if not folder.exists() or not folder.is_dir():
                self.error_occurred.emit(f"无效的文件夹路径: {self.folder_path}")
                return
            
            # 添加文件夹到数据库
            folder_id = self.db.add_folder(str(folder), folder.name)
            
            # 第一步：快速统计文件总数（用于进度显示）
            total_files = 0
            for root, _, files in os.walk(self.folder_path):
                if not self.is_running:
                    break
                total_files += len(files)
            
            if total_files == 0:
                self.scan_finished.emit(0)
                return
            
            # 预获取所有已存在的文件路径（减少数据库查询次数）
            existing_paths = set(self.db.get_all_file_paths())
            
            new_files_count = 0
            processed_files = 0
            batch_materials = []
            batch_size = 50  # 批量插入大小
            
            # 第二步：流式处理文件（不预先收集所有文件到内存）
            for root, _, files in os.walk(self.folder_path):
                if not self.is_running:
                    break
                
                for file in files:
                    if not self.is_running:
                        break
                    
                    processed_files += 1
                    self.progress_updated.emit(processed_files, total_files)
                    
                    file_path = Path(root) / file
                    file_path_str = str(file_path)
                    
                    # 检查文件是否已存在
                    if file_path_str in existing_paths:
                        continue
                    
                    file_type = get_file_type(file_path_str)
                    if file_type == 'other':
                        continue
                    
                    # 获取文件信息
                    try:
                        stat = file_path.stat()
                    except (OSError, PermissionError):
                        continue
                    
                    width, height = None, None
                    
                    # 提取元数据
                    try:
                        metadata = extract_metadata(file_path_str)
                        type_specific = metadata.get('type_specific', {})
                    except Exception:
                        type_specific = {}
                    
                    if file_type == 'image':
                        try:
                            width, height = get_image_dimensions(file_path_str)
                            if not width and type_specific:
                                width = type_specific.get('width')
                                height = type_specific.get('height')
                        except Exception:
                            pass
                    
                    # 生成缩略图路径
                    thumb_path = get_thumbnail_path(str(self.thumbnail_dir), file_path_str)
                    
                    material_data = {
                        'file_path': file_path_str,
                        'file_name': file_path.name,
                        'file_type': file_type,
                        'file_size': stat.st_size,
                        'created_at': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                        'updated_at': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        'thumbnail_path': thumb_path,
                        'width': width,
                        'height': height,
                        'duration': type_specific.get('duration'),
                        'folder_id': folder_id,
                        'last_accessed': None,
                        'file_extension': get_file_extension(file_path_str),
                        'mime_type': get_mime_type(file_path_str),
                        'bitrate': type_specific.get('bitrate'),
                        'sample_rate': type_specific.get('sample_rate'),
                        'channels': type_specific.get('channels'),
                        'page_count': type_specific.get('page_count'),
                        'author': type_specific.get('author'),
                        'title': type_specific.get('title'),
                        'album': type_specific.get('album'),
                        'genre': type_specific.get('genre')
                    }
                    
                    # 添加到批量列表
                    batch_materials.append(material_data)
                    new_files_count += 1
                    
                    # 发送文件发现信号用于UI更新
                    self.file_found.emit(material_data)
                    
                    # 批量插入数据库
                    if len(batch_materials) >= batch_size:
                        self.db.add_materials_batch(batch_materials)
                        batch_materials = []
            
            # 处理剩余的批量数据
            if batch_materials:
                self.db.add_materials_batch(batch_materials)
            
            self.scan_finished.emit(new_files_count)
            
        except Exception as e:
            self.error_occurred.emit(str(e))

class ThumbnailGenerator(QThread):
    """缩略图生成工作线程（优化版 - 支持批量处理和性能控制）"""
    thumbnail_generated = Signal(str, str)  # file_path, thumbnail_path
    progress_updated = Signal(int, int)  # 进度更新
    generation_finished = Signal()  # 完成信号
    batch_completed = Signal(int)  # 批量完成信号（用于UI增量更新）
    
    def __init__(self, files: List[Dict[str, Any]], parent=None, batch_size: int = 50):
        super().__init__(parent)
        self.files = files
        self.db = None  # 延迟初始化数据库连接
        self.is_running = True
        self.batch_size = batch_size  # 每批处理的文件数
        self.processed_count = 0
    
    def stop(self):
        self.is_running = False
    
    def run(self):
        # 在工作线程中初始化数据库连接
        self.db = DatabaseManager()
        total = len(self.files)
        
        # 分批处理，避免内存溢出
        for batch_start in range(0, total, self.batch_size):
            if not self.is_running:
                break
            
            batch_end = min(batch_start + self.batch_size, total)
            batch_files = self.files[batch_start:batch_end]
            
            for i, file_info in enumerate(batch_files):
                if not self.is_running:
                    break
                
                current_pos = batch_start + i + 1
                self.progress_updated.emit(current_pos, total)
                
                file_path = file_info.get('file_path')
                thumb_path = file_info.get('thumbnail_path')
                
                if not file_path or not thumb_path:
                    continue
                
                # 检查缩略图是否已存在
                if os.path.exists(thumb_path):
                    continue
                
                # 生成缩略图
                try:
                    success = generate_thumbnail(file_path, thumb_path)
                    if success:
                        # 更新数据库中的缩略图路径状态
                        material = self.db.get_material_by_path(file_path)
                        if material:
                            self.db.update_material(material['id'], {'thumbnail_path': thumb_path})
                        self.thumbnail_generated.emit(file_path, thumb_path)
                except Exception as e:
                    print(f"生成缩略图失败 {file_path}: {e}")
                    continue
            
            self.processed_count = batch_end
            self.batch_completed.emit(self.processed_count)
        
        # 关闭数据库连接
        if self.db:
            self.db.close()
        
        self.generation_finished.emit()
