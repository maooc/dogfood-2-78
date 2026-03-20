from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from enum import Enum


class AssetType(Enum):
    IMAGE = 'image'
    VIDEO = 'video'
    AUDIO = 'audio'
    DOCUMENT = 'document'
    UNKNOWN = 'unknown'


@dataclass
class Category:
    id: Optional[int] = None
    name: str = ""
    parent_id: Optional[int] = None
    color: str = "#5B9BD5"
    icon: str = ""
    sort_order: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


@dataclass
class Tag:
    id: Optional[int] = None
    name: str = ""
    color: str = "#808080"
    usage_count: int = 0
    created_at: Optional[datetime] = None


@dataclass
class AssetTag:
    id: Optional[int] = None
    asset_id: int = 0
    tag_id: int = 0
    created_at: Optional[datetime] = None


@dataclass
class Collection:
    id: Optional[int] = None
    name: str = ""
    description: str = ""
    cover_asset_id: Optional[int] = None
    is_smart: bool = False
    smart_filter: str = ""
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


@dataclass
class Folder:
    id: Optional[int] = None
    path: str = ""
    name: str = ""
    is_watched: bool = True
    last_scan_at: Optional[datetime] = None
    file_count: int = 0
    created_at: Optional[datetime] = None


@dataclass
class Asset:
    id: Optional[int] = None
    filename: str = ""
    filepath: str = ""
    file_size: int = 0
    file_type: str = "unknown"
    mime_type: str = ""
    width: Optional[int] = None
    height: Optional[int] = None
    duration: Optional[float] = None
    fps: Optional[float] = None
    bitrate: Optional[int] = None
    thumbnail_path: Optional[str] = None
    category_id: Optional[int] = None
    folder_id: Optional[int] = None
    rating: int = 0
    is_favorite: bool = False
    description: str = ""
    metadata: str = ""
    hash_md5: str = ""
    hash_perceptual: str = ""
    created_at: Optional[datetime] = None
    modified_at: Optional[datetime] = None
    imported_at: Optional[datetime] = None
    last_accessed_at: Optional[datetime] = None
    tags: List[Tag] = field(default_factory=list)
    
    @property
    def display_name(self) -> str:
        return self.filename
    
    @property
    def file_extension(self) -> str:
        if '.' in self.filename:
            return self.filename.rsplit('.', 1)[-1].lower()
        return ""
    
    @property
    def file_size_display(self) -> str:
        size = self.file_size
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} PB"
    
    @property
    def resolution_display(self) -> str:
        if self.width and self.height:
            return f"{self.width} x {self.height}"
        return ""
    
    @property
    def duration_display(self) -> str:
        if self.duration:
            hours = int(self.duration // 3600)
            minutes = int((self.duration % 3600) // 60)
            seconds = int(self.duration % 60)
            if hours > 0:
                return f"{hours}:{minutes:02d}:{seconds:02d}"
            return f"{minutes}:{seconds:02d}"
        return ""
