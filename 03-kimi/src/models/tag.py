# -*- coding: utf-8 -*-
"""
标签数据模型
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any


@dataclass
class Tag:
    """标签数据类"""
    
    id: Optional[int] = None
    name: str = ""
    color: str = "#6366F1"  # 默认靛蓝色
    description: str = ""
    
    # 统计
    usage_count: int = 0
    
    # 系统字段
    is_system: bool = False  # 系统标签不可删除
    
    # 时间戳
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    # 额外元数据
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # 预定义颜色选项
    COLOR_PALETTE = [
        "#EF4444",  # 红色
        "#F97316",  # 橙色
        "#F59E0B",  # 琥珀色
        "#84CC16",  # 黄绿色
        "#22C55E",  # 绿色
        "#10B981",  # 翠绿色
        "#14B8A6",  # 青色
        "#06B6D4",  # 天蓝色
        "#0EA5E9",  # 浅蓝色
        "#3B82F6",  # 蓝色
        "#6366F1",  # 靛蓝色
        "#8B5CF6",  # 紫色
        "#A855F7",  # 紫罗兰色
        "#D946EF",  # 品红色
        "#EC4899",  # 粉色
        "#F43F5E",  # 玫瑰色
        "#6B7280",  # 灰色
        "#374151",  # 深灰色
    ]
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'color': self.color,
            'description': self.description,
            'usage_count': self.usage_count,
            'is_system': self.is_system,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'metadata': self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Tag":
        """从字典创建实例"""
        tag = cls(
            id=data.get('id'),
            name=data.get('name', ''),
            color=data.get('color', '#6366F1'),
            description=data.get('description', ''),
            usage_count=data.get('usage_count', 0),
            is_system=data.get('is_system', False),
            metadata=data.get('metadata', {}),
        )
        
        # 解析时间戳
        for field_name in ['created_at', 'updated_at']:
            if data.get(field_name):
                try:
                    setattr(tag, field_name, datetime.fromisoformat(data[field_name]))
                except (ValueError, TypeError):
                    pass
        
        return tag
    
    @staticmethod
    def get_color_for_name(name: str) -> str:
        """根据名称获取一个一致的颜色"""
        import hashlib
        hash_val = int(hashlib.md5(name.encode()).hexdigest(), 16)
        return Tag.COLOR_PALETTE[hash_val % len(Tag.COLOR_PALETTE)]
