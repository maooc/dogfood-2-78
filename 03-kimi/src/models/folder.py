# -*- coding: utf-8 -*-
"""
文件夹/库数据模型
"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any


@dataclass
class Folder:
    """素材库文件夹数据类"""
    
    id: Optional[int] = None
    name: str = ""
    path: str = ""
    description: str = ""
    
    # 统计信息
    asset_count: int = 0
    total_size: int = 0
    
    # 配置
    auto_scan: bool = True  # 自动扫描新文件
    scan_interval: int = 300  # 扫描间隔（秒）
    
    # 系统字段
    is_active: bool = True
    
    # 时间戳
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    last_scanned_at: Optional[datetime] = None
    
    # 额外配置（JSON存储）
    config: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def folder_path(self) -> Path:
        """获取文件夹路径对象"""
        return Path(self.path)
    
    @property
    def exists(self) -> bool:
        """检查文件夹是否存在"""
        return self.folder_path.exists()
    
    @property
    def display_size(self) -> str:
        """获取格式化的大小显示"""
        size = self.total_size
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} PB"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'path': self.path,
            'description': self.description,
            'asset_count': self.asset_count,
            'total_size': self.total_size,
            'auto_scan': self.auto_scan,
            'scan_interval': self.scan_interval,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'last_scanned_at': self.last_scanned_at.isoformat() if self.last_scanned_at else None,
            'config': self.config,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Folder":
        """从字典创建实例"""
        folder = cls(
            id=data.get('id'),
            name=data.get('name', ''),
            path=data.get('path', ''),
            description=data.get('description', ''),
            asset_count=data.get('asset_count', 0),
            total_size=data.get('total_size', 0),
            auto_scan=data.get('auto_scan', True),
            scan_interval=data.get('scan_interval', 300),
            is_active=data.get('is_active', True),
            config=data.get('config', {}),
        )
        
        # 解析时间戳
        for field_name in ['created_at', 'updated_at', 'last_scanned_at']:
            if data.get(field_name):
                try:
                    setattr(folder, field_name, datetime.fromisoformat(data[field_name]))
                except (ValueError, TypeError):
                    pass
        
        return folder
    
    @classmethod
    def from_path(cls, folder_path: str | Path, name: Optional[str] = None) -> "Folder":
        """从路径创建实例"""
        path = Path(folder_path)
        
        if not path.exists():
            raise FileNotFoundError(f"文件夹不存在: {folder_path}")
        
        if not path.is_dir():
            raise NotADirectoryError(f"不是文件夹: {folder_path}")
        
        return cls(
            name=name or path.name,
            path=str(path.absolute()),
        )
