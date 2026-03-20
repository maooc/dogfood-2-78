# -*- coding: utf-8 -*-
"""
素材列表视图
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea,
    QFrame, QSizePolicy, QHeaderView, QAbstractItemView
)
from PySide6.QtCore import Qt, Signal, QSize, QRect, QPoint, QTimer
from PySide6.QtGui import QPixmap, QPainter, QColor, QFont, QIcon, QMouseEvent

from src.models.asset import Asset
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)


class AssetListItem(QFrame):
    """素材列表项"""
    
    clicked = Signal(object)  # Asset
    double_clicked = Signal(object)  # Asset
    favorite_toggled = Signal(int, bool)  # asset_id, is_favorite
    rating_changed = Signal(int, int)  # asset_id, rating
    
    def __init__(self, asset: Asset, parent=None):
        super().__init__(parent)
        self.asset = asset
        self._selected = False
        self._thumbnail_loaded = False
        
        self.setFixedHeight(64)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        
        self._setup_ui()
        self._update_style()
        
        # 加载缩略图
        self._load_thumbnail()
    
    def _setup_ui(self):
        """设置UI"""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(12)
        
        # 缩略图
        self.thumb_label = QLabel()
        self.thumb_label.setFixedSize(48, 48)
        self.thumb_label.setScaledContents(True)
        layout.addWidget(self.thumb_label)
        
        # 文件名和类型
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        
        self.name_label = QLabel(self.asset.name)
        self.name_label.setStyleSheet("color: #F9FAFB; font-size: 13px;")
        self.name_label.setToolTip(self.asset.path)
        info_layout.addWidget(self.name_label)
        
        type_size_text = f"{self._get_type_name()} | {self.asset.display_size}"
        if self.asset.width and self.asset.height:
            type_size_text += f" | {self.asset.display_resolution}"
        if self.asset.duration:
            type_size_text += f" | {self.asset.display_duration}"
        
        self.type_label = QLabel(type_size_text)
        self.type_label.setStyleSheet("color: #6B7280; font-size: 11px;")
        info_layout.addWidget(self.type_label)
        
        layout.addLayout(info_layout, 1)
        
        # 标签
        if self.asset.tags:
            tags_text = " ".join([f"#{tag}" for tag in self.asset.tags[:3]])
            self.tags_label = QLabel(tags_text)
            self.tags_label.setStyleSheet("color: #6366F1; font-size: 11px;")
            layout.addWidget(self.tags_label)
        
        # 评分
        self.rating_label = QLabel("★" * self.asset.rating + "☆" * (5 - self.asset.rating))
        self.rating_label.setStyleSheet(f"""
            QLabel {{
                color: {'#FBBF24' if self.asset.rating > 0 else '#4B5563'};
                font-size: 12px;
                letter-spacing: 2px;
            }}
        """)
        layout.addWidget(self.rating_label)
        
        # 收藏
        self.fav_label = QLabel("★" if self.asset.is_favorite else "☆")
        self.fav_label.setStyleSheet(f"""
            QLabel {{
                color: {'#FBBF24' if self.asset.is_favorite else '#4B5563'};
                font-size: 16px;
            }}
        """)
        self.fav_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.fav_label.mousePressEvent = self._on_favorite_click
        layout.addWidget(self.fav_label)
    
    def _get_type_name(self) -> str:
        """获取类型名称"""
        type_names = {
            'image': '图片',
            'video': '视频',
            'audio': '音频',
            'document': '文档',
            'unknown': '未知'
        }
        return type_names.get(self.asset.asset_type.value, '未知')
    
    def _load_thumbnail(self):
        """加载缩略图"""
        if self.asset.thumbnail_path:
            pixmap = QPixmap(self.asset.thumbnail_path)
            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    48, 48,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation
                )
                self.thumb_label.setPixmap(scaled)
                self._thumbnail_loaded = True
                return
        
        # 显示类型图标
        type_icons = {
            'image': '🖼️',
            'video': '🎬',
            'audio': '🎵',
            'document': '📄',
            'unknown': '📎'
        }
        icon = type_icons.get(self.asset.asset_type.value, '📎')
        self.thumb_label.setText(icon)
        self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb_label.setStyleSheet("font-size: 24px;")
    
    def update_thumbnail(self, thumbnail_path: str):
        """更新缩略图"""
        self.asset.thumbnail_path = thumbnail_path
        self._load_thumbnail()
    
    def update_asset(self, asset: Asset):
        """更新素材数据"""
        self.asset = asset
        # 更新评分显示
        self.rating_label.setText("★" * asset.rating + "☆" * (5 - asset.rating))
        self.rating_label.setStyleSheet(f"""
            QLabel {{
                color: {'#FBBF24' if asset.rating > 0 else '#4B5563'};
                font-size: 12px;
                letter-spacing: 2px;
            }}
        """)
        # 更新收藏显示
        self.fav_label.setText("★" if asset.is_favorite else "☆")
        self.fav_label.setStyleSheet(f"""
            QLabel {{
                color: {'#FBBF24' if asset.is_favorite else '#4B5563'};
                font-size: 16px;
            }}
        """)
    
    def _on_favorite_click(self, event):
        """收藏点击"""
        self.asset.is_favorite = not self.asset.is_favorite
        self.fav_label.setText("★" if self.asset.is_favorite else "☆")
        self.fav_label.setStyleSheet(f"""
            QLabel {{
                color: {'#FBBF24' if self.asset.is_favorite else '#4B5563'};
                font-size: 16px;
            }}
        """)
        self.favorite_toggled.emit(self.asset.id, self.asset.is_favorite)
    
    def set_selected(self, selected: bool):
        """设置选中状态"""
        self._selected = selected
        self._update_style()
    
    def _update_style(self):
        """更新样式"""
        if self._selected:
            self.setStyleSheet("""
                AssetListItem {
                    background-color: #374151;
                    border: 1px solid #6366F1;
                    border-radius: 8px;
                }
            """)
        else:
            self.setStyleSheet("""
                AssetListItem {
                    background-color: transparent;
                    border: 1px solid transparent;
                    border-radius: 8px;
                }
                AssetListItem:hover {
                    background-color: #1F2937;
                }
            """)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.asset)
    
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.double_clicked.emit(self.asset)


class AssetListView(QScrollArea):
    """素材列表视图"""
    
    asset_selected = Signal(object)  # Asset
    assets_selected = Signal(list)  # List[Asset]
    asset_double_clicked = Signal(object)  # Asset
    rating_changed = Signal(int, int)  # asset_id, rating
    favorite_toggled = Signal(int, bool)  # asset_id, is_favorite
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._assets: List[Asset] = []
        self._items: dict[int, AssetListItem] = {}
        self._selected_ids: set[int] = set()
        
        self._setup_ui()
        self._setup_style()
    
    def _setup_ui(self):
        """设置UI"""
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFrameShape(QFrame.Shape.NoFrame)
        
        # 内容容器
        self.content = QWidget()
        self.setWidget(self.content)
        
        # 垂直布局
        self.list_layout = QVBoxLayout(self.content)
        self.list_layout.setContentsMargins(16, 16, 16, 16)
        self.list_layout.setSpacing(4)
        self.list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
    
    def _setup_style(self):
        """设置样式"""
        self.setStyleSheet("""
            QScrollArea {
                background-color: #111827;
                border: none;
            }
            
            QWidget {
                background-color: #111827;
            }
            
            QScrollBar:vertical {
                background-color: transparent;
                width: 10px;
                border-radius: 5px;
            }
            
            QScrollBar::handle:vertical {
                background-color: #4B5563;
                border-radius: 5px;
                min-height: 40px;
            }
            
            QScrollBar::handle:vertical:hover {
                background-color: #6B7280;
            }
            
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
    
    def set_assets(self, assets: List[Asset]):
        """设置素材列表"""
        self._assets = assets
        self._selected_ids.clear()
        self._refresh_list()
    
    def _refresh_list(self):
        """刷新列表"""
        # 清除旧项
        self._items.clear()
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        if not self._assets:
            # 显示空状态
            empty_label = QLabel("暂无素材\n点击右上角导入文件夹")
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_label.setStyleSheet("""
                QLabel {
                    color: #6B7280;
                    font-size: 16px;
                    padding: 100px;
                }
            """)
            self.list_layout.addWidget(empty_label)
            return
        
        # 创建列表项
        for asset in self._assets:
            item = AssetListItem(asset)
            item.clicked.connect(self._on_item_clicked)
            item.double_clicked.connect(self.asset_double_clicked.emit)
            item.favorite_toggled.connect(self.favorite_toggled.emit)
            self.list_layout.addWidget(item)
            self._items[asset.id] = item
    
    def _on_item_clicked(self, asset: Asset):
        """列表项点击"""
        from PySide6.QtWidgets import QApplication
        modifiers = QApplication.keyboardModifiers()
        
        if modifiers == Qt.KeyboardModifier.ControlModifier:
            # Ctrl+点击：多选
            if asset.id in self._selected_ids:
                self._selected_ids.remove(asset.id)
            else:
                self._selected_ids.add(asset.id)
        else:
            # 普通点击：单选
            self._selected_ids = {asset.id}
        
        # 更新选中状态
        for aid, item in self._items.items():
            item.set_selected(aid in self._selected_ids)
        
        # 发送信号
        selected_assets = [a for a in self._assets if a.id in self._selected_ids]
        if len(selected_assets) == 1:
            self.asset_selected.emit(selected_assets[0])
        else:
            self.assets_selected.emit(selected_assets)
    
    def update_asset(self, asset: Asset):
        """更新素材显示"""
        if asset.id in self._items:
            self._items[asset.id].update_asset(asset)
    
    def update_thumbnail(self, asset_id: int, thumbnail_path: str):
        """更新缩略图"""
        if asset_id in self._items:
            self._items[asset_id].update_thumbnail(thumbnail_path)
    
    def get_selected_assets(self) -> List[Asset]:
        """获取选中的素材"""
        return [a for a in self._assets if a.id in self._selected_ids]
    
    def select_all(self):
        """全选"""
        self._selected_ids = {a.id for a in self._assets}
        for aid, item in self._items.items():
            item.set_selected(aid in self._selected_ids)
        self.assets_selected.emit(self._assets)
