# -*- coding: utf-8 -*-
"""
应用配置管理
"""

import json
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Dict, Any, List


@dataclass
class Config:
    """应用配置类"""
    
    # 应用设置
    app_name: str = "AssetVault"
    version: str = "1.0.0"
    
    # 界面设置
    theme: str = "dark"  # dark, light
    sidebar_width: int = 240
    detail_panel_width: int = 320
    thumbnail_size: int = 200
    grid_spacing: int = 16
    
    # 缩略图设置
    thumbnail_quality: int = 85
    max_thumbnail_dimension: int = 400
    
    # 扫描设置
    auto_scan_interval: int = 300  # 秒
    supported_extensions: List[str] = field(default_factory=lambda: [
        # 图片
        '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg', '.tiff', '.tif', '.raw', '.cr2', '.nef',
        # 视频
        '.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm', '.m4v', '.mpg', '.mpeg', '.3gp',
        # 音频
        '.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma', '.m4a', '.opus',
        # 文档
        '.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt', '.xls', '.xlsx', '.ppt', '.pptx', '.csv', '.md'
    ])
    
    # 性能设置
    max_concurrent_thumbnails: int = 4
    thumbnail_cache_size: int = 500  # MB
    
    # 快捷键
    shortcuts: Dict[str, str] = field(default_factory=lambda: {
        "import_folder": "Ctrl+O",
        "quick_import": "Ctrl+Shift+O",
        "search": "Ctrl+F",
        "favorite": "Ctrl+D",
        "delete": "Delete",
        "select_all": "Ctrl+A",
        "refresh": "F5",
        "settings": "Ctrl+,",
    })
    
    _instance = None
    _config_path: Path = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        # 配置文件路径
        self._config_path = Path.home() / ".assetvault" / "config.json"
        self._config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 加载配置
        self._load()
        self._initialized = True
    
    def _load(self):
        """从文件加载配置"""
        if self._config_path.exists():
            try:
                with open(self._config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # 更新配置值
                    for key, value in data.items():
                        if hasattr(self, key):
                            setattr(self, key, value)
            except Exception as e:
                print(f"加载配置失败: {e}")
    
    def save(self):
        """保存配置到文件"""
        try:
            with open(self._config_path, 'w', encoding='utf-8') as f:
                json.dump(asdict(self), f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存配置失败: {e}")
    
    def get(self, key: str, default=None):
        """获取配置值"""
        return getattr(self, key, default)
    
    def set(self, key: str, value: Any):
        """设置配置值"""
        if hasattr(self, key):
            setattr(self, key, value)
            self.save()
