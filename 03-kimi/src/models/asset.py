# -*- coding: utf-8 -*-
"""
素材数据模型
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from pathlib import Path
from typing import List, Optional, Dict, Any
import hashlib


class AssetType(Enum):
    """素材类型枚举"""
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    DOCUMENT = "document"
    UNKNOWN = "unknown"
    
    @classmethod
    def from_extension(cls, ext: str) -> "AssetType":
        """根据文件扩展名判断类型"""
        ext = ext.lower().lstrip('.')
        
        image_exts = {'jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp', 'svg', 'ico', 'tiff', 'tif', 'raw', 'cr2', 'nef'}
        video_exts = {'mp4', 'avi', 'mov', 'mkv', 'flv', 'wmv', 'webm', 'm4v', 'mpg', 'mpeg', '3gp'}
        audio_exts = {'mp3', 'wav', 'flac', 'aac', 'ogg', 'wma', 'm4a', 'opus'}
        doc_exts = {'pdf', 'doc', 'docx', 'txt', 'rtf', 'odt', 'xls', 'xlsx', 'ppt', 'pptx', 'csv', 'md'}
        
        if ext in image_exts:
            return cls.IMAGE
        elif ext in video_exts:
            return cls.VIDEO
        elif ext in audio_exts:
            return cls.AUDIO
        elif ext in doc_exts:
            return cls.DOCUMENT
        else:
            return cls.UNKNOWN


@dataclass
class Asset:
    """素材数据类"""
    
    # 基本信息
    id: Optional[int] = None
    name: str = ""
    path: str = ""
    relative_path: str = ""
    
    # 文件信息
    size: int = 0
    extension: str = ""
    asset_type: AssetType = AssetType.UNKNOWN
    mime_type: str = ""
    
    # 内容标识
    checksum: str = ""
    
    # 元数据
    width: Optional[int] = None
    height: Optional[int] = None
    duration: Optional[float] = None  # 音视频时长（秒）
    
    # 用户数据
    rating: int = 0  # 0-5星评分
    is_favorite: bool = False
    tags: List[str] = field(default_factory=list)
    description: str = ""
    
    # 系统字段
    folder_id: Optional[int] = None
    thumbnail_path: Optional[str] = None
    
    # 时间戳
    created_at: datetime = field(default_factory=datetime.now)
    modified_at: datetime = field(default_factory=datetime.now)
    imported_at: datetime = field(default_factory=datetime.now)
    last_accessed_at: Optional[datetime] = None
    
    # 额外元数据（JSON存储）
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """初始化后处理"""
        if isinstance(self.asset_type, str):
            self.asset_type = AssetType(self.asset_type)
    
    @property
    def file_path(self) -> Path:
        """获取文件路径对象"""
        return Path(self.path)
    
    @property
    def exists(self) -> bool:
        """检查文件是否存在"""
        return self.file_path.exists()
    
    @property
    def display_size(self) -> str:
        """获取格式化的大小显示"""
        size = self.size
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} PB"
    
    @property
    def display_resolution(self) -> str:
        """获取分辨率显示"""
        if self.width and self.height:
            return f"{self.width} × {self.height}"
        return "-"
    
    @property
    def display_duration(self) -> str:
        """获取时长显示"""
        if self.duration is None:
            return "-"
        
        total_seconds = int(self.duration)
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        
        if hours > 0:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes}:{seconds:02d}"
    
    def calculate_checksum(self) -> str:
        """计算文件MD5校验和"""
        if not self.exists:
            return ""
        
        hash_md5 = hashlib.md5()
        try:
            with open(self.path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            self.checksum = hash_md5.hexdigest()
            return self.checksum
        except Exception:
            return ""
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'path': self.path,
            'relative_path': self.relative_path,
            'size': self.size,
            'extension': self.extension,
            'asset_type': self.asset_type.value,
            'mime_type': self.mime_type,
            'checksum': self.checksum,
            'width': self.width,
            'height': self.height,
            'duration': self.duration,
            'rating': self.rating,
            'is_favorite': self.is_favorite,
            'tags': self.tags,
            'description': self.description,
            'folder_id': self.folder_id,
            'thumbnail_path': self.thumbnail_path,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'modified_at': self.modified_at.isoformat() if self.modified_at else None,
            'imported_at': self.imported_at.isoformat() if self.imported_at else None,
            'last_accessed_at': self.last_accessed_at.isoformat() if self.last_accessed_at else None,
            'metadata': self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Asset":
        """从字典创建实例"""
        asset = cls(
            id=data.get('id'),
            name=data.get('name', ''),
            path=data.get('path', ''),
            relative_path=data.get('relative_path', ''),
            size=data.get('size', 0),
            extension=data.get('extension', ''),
            asset_type=AssetType(data.get('asset_type', 'unknown')),
            mime_type=data.get('mime_type', ''),
            checksum=data.get('checksum', ''),
            width=data.get('width'),
            height=data.get('height'),
            duration=data.get('duration'),
            rating=data.get('rating', 0),
            is_favorite=data.get('is_favorite', False),
            tags=data.get('tags', []),
            description=data.get('description', ''),
            folder_id=data.get('folder_id'),
            thumbnail_path=data.get('thumbnail_path'),
            metadata=data.get('metadata', {}),
        )
        
        # 解析时间戳
        for field_name in ['created_at', 'modified_at', 'imported_at', 'last_accessed_at']:
            if data.get(field_name):
                try:
                    setattr(asset, field_name, datetime.fromisoformat(data[field_name]))
                except (ValueError, TypeError):
                    pass
        
        return asset
    
    @classmethod
    def from_path(cls, file_path: str | Path, base_path: Optional[str] = None) -> "Asset":
        """从文件路径创建实例"""
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        stat = path.stat()
        extension = path.suffix.lower().lstrip('.')
        
        # 计算相对路径
        relative_path = ""
        if base_path:
            try:
                relative_path = str(path.relative_to(base_path))
            except ValueError:
                relative_path = path.name
        
        return cls(
            name=path.name,
            path=str(path.absolute()),
            relative_path=relative_path,
            size=stat.st_size,
            extension=extension,
            asset_type=AssetType.from_extension(extension),
            modified_at=datetime.fromtimestamp(stat.st_mtime),
            created_at=datetime.fromtimestamp(stat.st_ctime),
        )
