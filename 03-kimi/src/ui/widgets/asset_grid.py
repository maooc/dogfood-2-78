# -*- coding: utf-8 -*-
"""
素材网格/列表视图 - 支持双视图切换
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea,
    QGridLayout, QFrame, QSizePolicy, QMenu, QApplication,
    QStackedWidget
)
from PySide6.QtCore import Qt, Signal, QSize, QRect, QPoint, QTimer
from PySide6.QtGui import QPixmap, QPainter, QColor, QFont, QIcon, QMouseEvent

from src.models.asset import Asset
from typing import List, Optional
import logging

from .asset_list import AssetListView

logger = logging.getLogger(__name__)


class RatingWidget(QWidget):
    """评分组件"""
    
    rating_changed = Signal(int)
    
    def __init__(self, rating: int = 0, editable: bool = True, parent=None):
        super().__init__(parent)
        self._rating = rating
        self._editable = editable
        self._hover_rating = 0
        self.setFixedSize(90, 18)
        self.setCursor(Qt.CursorShape.PointingHandCursor if editable else Qt.CursorShape.ArrowCursor)
    
    def set_rating(self, rating: int):
        self._rating = rating
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        font = QFont("Segoe UI Emoji", 12)
        painter.setFont(font)
        
        display_rating = self._hover_rating if self._editable and self._hover_rating > 0 else self._rating
        
        for i in range(5):
            x = i * 18
            if i < display_rating:
                painter.setPen(QColor("#FBBF24"))  # 金色
                painter.drawText(x, 14, "★")
            else:
                painter.setPen(QColor("#4B5563"))  # 灰色
                painter.drawText(x, 14, "☆")
    
    def mouseMoveEvent(self, event: QMouseEvent):
        if self._editable:
            self._hover_rating = min(5, max(1, int(event.position().x() / 18) + 1))
            self.update()
    
    def leaveEvent(self, event):
        self._hover_rating = 0
        self.update()
    
    def mousePressEvent(self, event: QMouseEvent):
        if self._editable:
            rating = min(5, max(1, int(event.position().x() / 18) + 1))
            if rating == self._rating:
                rating = 0  # 点击相同评分取消
            self._rating = rating
            self.rating_changed.emit(rating)
            self.update()


class AssetCard(QFrame):
    """素材卡片"""
    
    clicked = Signal(object)  # Asset
    double_clicked = Signal(object)  # Asset
    favorite_toggled = Signal(int, bool)  # asset_id, is_favorite
    rating_changed = Signal(int, int)  # asset_id, rating
    
    def __init__(self, asset: Asset, parent=None):
        super().__init__(parent)
        self.asset = asset
        self._selected = False
        self._thumbnail_loaded = False
        
        self.setFixedSize(200, 240)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        
        self._setup_ui()
        self._update_style()
        
        # 加载缩略图
        self._load_thumbnail()
    
    def _setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        
        # 缩略图容器
        self.thumb_container = QFrame()
        self.thumb_container.setFixedSize(184, 150)
        self.thumb_container.setFrameShape(QFrame.Shape.NoFrame)
        
        thumb_layout = QVBoxLayout(self.thumb_container)
        thumb_layout.setContentsMargins(0, 0, 0, 0)
        
        # 缩略图标签
        self.thumb_label = QLabel()
        self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb_label.setScaledContents(True)
        self.thumb_label.setFixedSize(184, 150)
        thumb_layout.addWidget(self.thumb_label)
        
        # 收藏按钮（叠加在缩略图上）
        self.fav_btn = QLabel("☆")
        self.fav_btn.setParent(self.thumb_container)
        self.fav_btn.setGeometry(156, 8, 20, 20)
        self.fav_btn.setStyleSheet("""
            QLabel {
                color: #9CA3AF;
                font-size: 16px;
                background-color: rgba(0, 0, 0, 0.5);
                border-radius: 10px;
            }
            QLabel:hover {
                color: #FBBF24;
            }
        """)
        self.fav_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.fav_btn.mousePressEvent = self._on_favorite_click
        
        layout.addWidget(self.thumb_container)
        
        # 文件名
        self.name_label = QLabel(self._truncate_name(self.asset.name))
        self.name_label.setStyleSheet("""
            QLabel {
                color: #F9FAFB;
                font-size: 12px;
                background-color: transparent;
            }
        """)
        self.name_label.setToolTip(self.asset.name)
        layout.addWidget(self.name_label)
        
        # 信息行
        info_layout = QHBoxLayout()
        info_layout.setSpacing(8)
        
        # 类型图标
        type_icons = {
            'image': '🖼️',
            'video': '🎬',
            'audio': '🎵',
            'document': '📄',
            'unknown': '📎'
        }
        self.type_label = QLabel(type_icons.get(self.asset.asset_type.value, '📎'))
        self.type_label.setStyleSheet("font-size: 12px;")
        info_layout.addWidget(self.type_label)
        
        # 大小
        self.size_label = QLabel(self.asset.display_size)
        self.size_label.setStyleSheet("color: #6B7280; font-size: 11px;")
        info_layout.addWidget(self.size_label)
        
        info_layout.addStretch()
        layout.addLayout(info_layout)
        
        # 评分
        self.rating_widget = RatingWidget(self.asset.rating, editable=True)
        self.rating_widget.rating_changed.connect(self._on_rating_changed)
        layout.addWidget(self.rating_widget)
        
        # 标签预览
        if self.asset.tags:
            tags_text = " ".join([f"#{tag}" for tag in self.asset.tags[:3]])
            if len(self.asset.tags) > 3:
                tags_text += " ..."
            self.tags_label = QLabel(tags_text)
            self.tags_label.setStyleSheet("color: #6366F1; font-size: 10px;")
            self.tags_label.setWordWrap(True)
            layout.addWidget(self.tags_label)
    
    def _truncate_name(self, name: str, max_len: int = 20) -> str:
        """截断文件名"""
        if len(name) <= max_len:
            return name
        return name[:max_len-3] + "..."
    
    def _load_thumbnail(self):
        """加载缩略图"""
        if self.asset.thumbnail_path:
            pixmap = QPixmap(self.asset.thumbnail_path)
            if not pixmap.isNull():
                self.thumb_label.setPixmap(pixmap.scaled(
                    184, 150,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation
                ))
                self._thumbnail_loaded = True
                return
        
        # 显示占位符
        self._show_placeholder()
    
    def _show_placeholder(self):
        """显示占位符"""
        type_colors = {
            'image': '#10B981',
            'video': '#F59E0B',
            'audio': '#8B5CF6',
            'document': '#3B82F6',
            'unknown': '#6B7280'
        }
        color = type_colors.get(self.asset.asset_type.value, '#6B7280')
        
        self.thumb_label.setStyleSheet(f"""
            QLabel {{
                background-color: #374151;
                border-radius: 8px;
            }}
        """)
        
        # 显示类型图标
        type_icons = {
            'image': '🖼️',
            'video': '🎬',
            'audio': '🎵',
            'document': '📄',
            'unknown': '📎'
        }
        icon = type_icons.get(self.asset.asset_type.value, '📎')
        self.thumb_label.setText(f"<span style='font-size: 48px; color: {color};'>{icon}</span>")
        self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    
    def update_thumbnail(self, thumbnail_path: str):
        """更新缩略图"""
        self.asset.thumbnail_path = thumbnail_path
        self._load_thumbnail()
    
    def update_asset(self, asset: Asset):
        """更新素材数据"""
        self.asset = asset
        self.rating_widget.set_rating(asset.rating)
        self._update_favorite_icon()
    
    def _update_favorite_icon(self):
        """更新收藏图标"""
        if self.asset.is_favorite:
            self.fav_btn.setText("★")
            self.fav_btn.setStyleSheet("""
                QLabel {
                    color: #FBBF24;
                    font-size: 16px;
                    background-color: rgba(0, 0, 0, 0.5);
                    border-radius: 10px;
                }
            """)
        else:
            self.fav_btn.setText("☆")
            self.fav_btn.setStyleSheet("""
                QLabel {
                    color: #9CA3AF;
                    font-size: 16px;
                    background-color: rgba(0, 0, 0, 0.5);
                    border-radius: 10px;
                }
                QLabel:hover {
                    color: #FBBF24;
                }
            """)
    
    def _on_favorite_click(self, event):
        """收藏点击"""
        self.asset.is_favorite = not self.asset.is_favorite
        self._update_favorite_icon()
        self.favorite_toggled.emit(self.asset.id, self.asset.is_favorite)
    
    def _on_rating_changed(self, rating: int):
        """评分改变"""
        self.asset.rating = rating
        self.rating_changed.emit(self.asset.id, rating)
    
    def set_selected(self, selected: bool):
        """设置选中状态"""
        self._selected = selected
        self._update_style()
    
    def _update_style(self):
        """更新样式"""
        if self._selected:
            self.setStyleSheet("""
                AssetCard {
                    background-color: #374151;
                    border: 2px solid #6366F1;
                    border-radius: 12px;
                }
            """)
        else:
            self.setStyleSheet("""
                AssetCard {
                    background-color: #1F2937;
                    border: 2px solid transparent;
                    border-radius: 12px;
                }
                AssetCard:hover {
                    background-color: #374151;
                    border-color: #4B5563;
                }
            """)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.asset)
        elif event.button() == Qt.MouseButton.RightButton:
            self._show_context_menu(event.pos())
    
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.double_clicked.emit(self.asset)
    
    def _show_context_menu(self, pos):
        """显示右键菜单"""
        from PySide6.QtWidgets import QMenu
        
        menu = QMenu(self)
        
        # 打开
        open_action = menu.addAction("打开")
        open_action.triggered.connect(lambda: self.double_clicked.emit(self.asset))
        
        # 打开文件夹
        open_folder_action = menu.addAction("打开所在文件夹")
        open_folder_action.triggered.connect(self._open_containing_folder)
        
        menu.addSeparator()
        
        # 收藏
        fav_action = menu.addAction("取消收藏" if self.asset.is_favorite else "设为收藏")
        fav_action.triggered.connect(self._on_favorite_click)
        
        # 评分子菜单
        rating_menu = menu.addMenu("设置评分")
        for i in range(6):
            if i == 0:
                action = rating_menu.addAction("无评分")
            else:
                action = rating_menu.addAction("★" * i)
            action.triggered.connect(lambda checked, r=i: self._set_rating(r))
        
        menu.addSeparator()
        
        # 复制路径
        copy_path_action = menu.addAction("复制文件路径")
        copy_path_action.triggered.connect(self._copy_file_path)
        
        menu.exec(self.mapToGlobal(pos))
    
    def _open_containing_folder(self):
        """打开所在文件夹"""
        import os
        import platform
        import subprocess
        
        folder_path = os.path.dirname(self.asset.path)
        
        if platform.system() == 'Windows':
            subprocess.run(['explorer', '/select,', self.asset.path])
        elif platform.system() == 'Darwin':
            subprocess.run(['open', '-R', self.asset.path])
        else:
            subprocess.run(['xdg-open', folder_path])
    
    def _copy_file_path(self):
        """复制文件路径到剪贴板"""
        from PySide6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setText(self.asset.path)
    
    def _set_rating(self, rating: int):
        """设置评分"""
        self.asset.rating = rating
        self.rating_widget.set_rating(rating)
        self.rating_changed.emit(self.asset.id, rating)


class AssetGridView(QScrollArea):
    """素材网格视图"""
    
    asset_selected = Signal(object)  # Asset
    assets_selected = Signal(list)  # List[Asset]
    asset_double_clicked = Signal(object)  # Asset
    rating_changed = Signal(int, int)  # asset_id, rating
    favorite_toggled = Signal(int, bool)  # asset_id, is_favorite
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._assets: List[Asset] = []
        self._cards: dict[int, AssetCard] = {}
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
        
        # 网格布局
        self.grid_layout = QGridLayout(self.content)
        self.grid_layout.setContentsMargins(16, 16, 16, 16)
        self.grid_layout.setSpacing(16)
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
    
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
        self._refresh_grid()
    
    def _refresh_grid(self):
        """刷新网格"""
        # 清除旧卡片
        self._cards.clear()
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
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
            self.grid_layout.addWidget(empty_label, 0, 0)
            return
        
        # 计算列数
        container_width = self.viewport().width() - 32  # 减去边距
        card_width = 200 + 16  # 卡片宽度 + 间距
        cols = max(1, container_width // card_width)
        
        # 创建卡片
        for i, asset in enumerate(self._assets):
            card = AssetCard(asset)
            card.clicked.connect(self._on_card_clicked)
            card.double_clicked.connect(self.asset_double_clicked.emit)
            card.rating_changed.connect(self.rating_changed.emit)
            card.favorite_toggled.connect(self.favorite_toggled.emit)
            
            row = i // cols
            col = i % cols
            self.grid_layout.addWidget(card, row, col)
            self._cards[asset.id] = card
    
    def _on_card_clicked(self, asset: Asset):
        """卡片点击"""
        modifiers = QApplication.keyboardModifiers()
        
        if modifiers == Qt.KeyboardModifier.ControlModifier:
            # Ctrl+点击：多选
            if asset.id in self._selected_ids:
                self._selected_ids.remove(asset.id)
            else:
                self._selected_ids.add(asset.id)
        elif modifiers == Qt.KeyboardModifier.ShiftModifier:
            # Shift+点击：范围选择
            # TODO: 实现范围选择
            self._selected_ids = {asset.id}
        else:
            # 普通点击：单选
            self._selected_ids = {asset.id}
        
        # 更新选中状态
        for aid, card in self._cards.items():
            card.set_selected(aid in self._selected_ids)
        
        # 发送信号
        selected_assets = [a for a in self._assets if a.id in self._selected_ids]
        if len(selected_assets) == 1:
            self.asset_selected.emit(selected_assets[0])
        else:
            self.assets_selected.emit(selected_assets)
    
    def update_asset(self, asset: Asset):
        """更新素材显示"""
        if asset.id in self._cards:
            self._cards[asset.id].update_asset(asset)
    
    def update_thumbnail(self, asset_id: int, thumbnail_path: str):
        """更新缩略图"""
        if asset_id in self._cards:
            self._cards[asset_id].update_thumbnail(thumbnail_path)
    
    def get_selected_assets(self) -> List[Asset]:
        """获取选中的素材"""
        return [a for a in self._assets if a.id in self._selected_ids]
    
    def select_all(self):
        """全选"""
        self._selected_ids = {a.id for a in self._assets}
        for aid, card in self._cards.items():
            card.set_selected(aid in self._selected_ids)
        self.assets_selected.emit(self._assets)
    
    def resizeEvent(self, event):
        """窗口大小改变时重新布局"""
        super().resizeEvent(event)
        if self._assets:
            # 延迟刷新以避免频繁重绘
            QTimer.singleShot(100, self._refresh_grid)


class AssetGrid(QWidget):
    """素材视图容器 - 支持网格/列表切换"""
    
    asset_selected = Signal(object)  # Asset
    assets_selected = Signal(list)  # List[Asset]
    asset_double_clicked = Signal(object)  # Asset
    rating_changed = Signal(int, int)  # asset_id, rating
    favorite_toggled = Signal(int, bool)  # asset_id, is_favorite
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._view_mode = "grid"  # grid, list
        self._assets: List[Asset] = []
        
        self._setup_ui()
    
    def _setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 堆叠窗口
        self.stack = QStackedWidget()
        
        # 网格视图
        self.grid_view = AssetGridView()
        self.grid_view.asset_selected.connect(self.asset_selected.emit)
        self.grid_view.assets_selected.connect(self.assets_selected.emit)
        self.grid_view.asset_double_clicked.connect(self.asset_double_clicked.emit)
        self.grid_view.rating_changed.connect(self.rating_changed.emit)
        self.grid_view.favorite_toggled.connect(self.favorite_toggled.emit)
        self.stack.addWidget(self.grid_view)
        
        # 列表视图
        self.list_view = AssetListView()
        self.list_view.asset_selected.connect(self.asset_selected.emit)
        self.list_view.assets_selected.connect(self.assets_selected.emit)
        self.list_view.asset_double_clicked.connect(self.asset_double_clicked.emit)
        self.list_view.rating_changed.connect(self.rating_changed.emit)
        self.list_view.favorite_toggled.connect(self.favorite_toggled.emit)
        self.stack.addWidget(self.list_view)
        
        layout.addWidget(self.stack)
    
    def set_assets(self, assets: List[Asset]):
        """设置素材列表"""
        self._assets = assets
        self.grid_view.set_assets(assets)
        self.list_view.set_assets(assets)
    
    def set_view_mode(self, mode: str):
        """设置视图模式"""
        self._view_mode = mode
        if mode == "grid":
            self.stack.setCurrentIndex(0)
        else:
            self.stack.setCurrentIndex(1)
    
    def update_asset(self, asset: Asset):
        """更新素材显示"""
        self.grid_view.update_asset(asset)
        self.list_view.update_asset(asset)
    
    def update_thumbnail(self, asset_id: int, thumbnail_path: str):
        """更新缩略图"""
        self.grid_view.update_thumbnail(asset_id, thumbnail_path)
        self.list_view.update_thumbnail(asset_id, thumbnail_path)
    
    def get_selected_assets(self) -> List[Asset]:
        """获取选中的素材"""
        if self._view_mode == "grid":
            return self.grid_view.get_selected_assets()
        else:
            return self.list_view.get_selected_assets()
    
    def select_all(self):
        """全选"""
        if self._view_mode == "grid":
            self.grid_view.select_all()
        else:
            self.list_view.select_all()
