# -*- coding: utf-8 -*-
"""
筛选栏 - 提供完整的素材筛选功能
"""

from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QComboBox, QPushButton, QLabel,
    QMenu, QFrame, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction

from src.models.asset import AssetType


class FilterBar(QWidget):
    """筛选栏组件"""
    
    # 信号
    filter_changed = Signal(dict)  # 筛选条件字典
    clear_filters = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._filters = {
            'types': [],
            'tags': [],
            'rating': 0,
            'date_range': None,
            'favorites_only': False,
        }
        self._active_filters = 0
        
        self._setup_ui()
        self._setup_style()
    
    def _setup_ui(self):
        """设置UI"""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 8, 16, 8)
        layout.setSpacing(12)
        
        # 筛选标签
        filter_label = QLabel("筛选:")
        filter_label.setStyleSheet("color: #9CA3AF; font-size: 13px;")
        layout.addWidget(filter_label)
        
        # 类型筛选下拉
        self.type_filter = QPushButton("类型 ▼")
        self.type_filter.setObjectName("filterBtn")
        self.type_filter.setMenu(self._create_type_menu())
        layout.addWidget(self.type_filter)
        
        # 标签筛选下拉
        self.tag_filter = QPushButton("标签 ▼")
        self.tag_filter.setObjectName("filterBtn")
        self.tag_filter.setMenu(QMenu(self))  # 占位，动态更新
        layout.addWidget(self.tag_filter)
        
        # 评分筛选下拉
        self.rating_filter = QPushButton("评分 ▼")
        self.rating_filter.setObjectName("filterBtn")
        self.rating_filter.setMenu(self._create_rating_menu())
        layout.addWidget(self.rating_filter)
        
        # 日期筛选下拉
        self.date_filter = QPushButton("日期 ▼")
        self.date_filter.setObjectName("filterBtn")
        self.date_filter.setMenu(self._create_date_menu())
        layout.addWidget(self.date_filter)
        
        # 仅收藏
        self.favorite_btn = QPushButton("⭐ 仅收藏")
        self.favorite_btn.setObjectName("filterBtn")
        self.favorite_btn.setCheckable(True)
        self.favorite_btn.clicked.connect(self._on_favorite_toggled)
        layout.addWidget(self.favorite_btn)
        
        layout.addStretch()
        
        # 清除筛选按钮
        self.clear_btn = QPushButton("清除筛选")
        self.clear_btn.setObjectName("clearBtn")
        self.clear_btn.clicked.connect(self._clear_all_filters)
        self.clear_btn.setVisible(False)
        layout.addWidget(self.clear_btn)
        
        # 活跃筛选计数
        self.filter_count_label = QLabel("")
        self.filter_count_label.setStyleSheet("""
            QLabel {
                background-color: #6366F1;
                color: white;
                border-radius: 10px;
                padding: 2px 8px;
                font-size: 11px;
                font-weight: bold;
            }
        """)
        self.filter_count_label.setVisible(False)
        layout.addWidget(self.filter_count_label)
    
    def _setup_style(self):
        """设置样式"""
        self.setStyleSheet("""
            QWidget {
                background-color: #1F2937;
                border-bottom: 1px solid #374151;
            }
            
            QPushButton#filterBtn {
                background-color: #374151;
                border: 1px solid #4B5563;
                border-radius: 6px;
                padding: 6px 12px;
                color: #D1D5DB;
                font-size: 13px;
            }
            
            QPushButton#filterBtn:hover {
                background-color: #4B5563;
                color: #F9FAFB;
            }
            
            QPushButton#filterBtn:checked {
                background-color: #6366F1;
                border-color: #6366F1;
                color: #FFFFFF;
            }
            
            QPushButton#clearBtn {
                background-color: transparent;
                border: 1px solid #EF4444;
                border-radius: 6px;
                padding: 6px 12px;
                color: #EF4444;
                font-size: 12px;
            }
            
            QPushButton#clearBtn:hover {
                background-color: #EF4444;
                color: #FFFFFF;
            }
            
            QMenu {
                background-color: #374151;
                border: 1px solid #4B5563;
                border-radius: 6px;
                padding: 4px;
            }
            
            QMenu::item {
                color: #D1D5DB;
                padding: 6px 20px;
                border-radius: 4px;
            }
            
            QMenu::item:selected {
                background-color: #6366F1;
                color: #FFFFFF;
            }
            
            QMenu::separator {
                height: 1px;
                background-color: #4B5563;
                margin: 4px 8px;
            }
        """)
    
    def _create_type_menu(self) -> QMenu:
        """创建类型筛选菜单"""
        menu = QMenu(self)
        
        self.type_actions = {}
        type_names = {
            'image': '🖼️ 图片',
            'video': '🎬 视频',
            'audio': '🎵 音频',
            'document': '📄 文档'
        }
        
        for type_val, name in type_names.items():
            action = QAction(name, self)
            action.setCheckable(True)
            action.triggered.connect(lambda checked, t=type_val: self._on_type_changed(t, checked))
            menu.addAction(action)
            self.type_actions[type_val] = action
        
        return menu
    
    def _create_rating_menu(self) -> QMenu:
        """创建评分筛选菜单"""
        menu = QMenu(self)
        
        self.rating_actions = {}
        ratings = [
            (0, "全部评分"),
            (5, "⭐⭐⭐⭐⭐ 5星"),
            (4, "⭐⭐⭐⭐☆ 4星及以上"),
            (3, "⭐⭐⭐☆☆ 3星及以上"),
            (2, "⭐⭐☆☆☆ 2星及以上"),
            (1, "⭐☆☆☆☆ 1星及以上"),
        ]
        
        for rating, name in ratings:
            action = QAction(name, self)
            action.setCheckable(True)
            if rating == 0:
                action.setChecked(True)
            action.triggered.connect(lambda checked, r=rating: self._on_rating_changed(r))
            menu.addAction(action)
            self.rating_actions[rating] = action
        
        return menu
    
    def _create_date_menu(self) -> QMenu:
        """创建日期筛选菜单"""
        menu = QMenu(self)
        
        self.date_actions = {}
        dates = [
            (None, "全部时间"),
            ('today', "今天"),
            ('week', "最近7天"),
            ('month', "最近30天"),
            ('year', "最近一年"),
        ]
        
        for date_val, name in dates:
            action = QAction(name, self)
            action.setCheckable(True)
            if date_val is None:
                action.setChecked(True)
            action.triggered.connect(lambda checked, d=date_val: self._on_date_changed(d))
            menu.addAction(action)
            self.date_actions[date_val] = action
        
        return menu
    
    def update_tag_menu(self, tags: list):
        """更新标签菜单"""
        menu = QMenu(self)
        self.tag_actions = {}
        
        # 清除标签按钮
        clear_action = QAction("清除标签筛选", self)
        clear_action.triggered.connect(lambda: self._on_tags_changed([]))
        menu.addAction(clear_action)
        menu.addSeparator()
        
        for tag in tags:
            action = QAction(f"{tag.name} ({tag.usage_count})", self)
            action.setCheckable(True)
            action.triggered.connect(lambda checked, t=tag: self._on_tag_toggled(t, checked))
            menu.addAction(action)
            self.tag_actions[tag.id] = action
        
        self.tag_filter.setMenu(menu)
    
    def _on_type_changed(self, type_val: str, checked: bool):
        """类型改变"""
        if checked:
            if type_val not in self._filters['types']:
                self._filters['types'].append(type_val)
        else:
            if type_val in self._filters['types']:
                self._filters['types'].remove(type_val)
        
        self._update_filter_button_text(self.type_filter, "类型", self._filters['types'])
        self._emit_filter_changed()
    
    def _on_tag_toggled(self, tag, checked: bool):
        """标签切换"""
        if checked:
            if tag.id not in self._filters['tags']:
                self._filters['tags'].append(tag.id)
        else:
            if tag.id in self._filters['tags']:
                self._filters['tags'].remove(tag.id)
        
        self._update_filter_button_text(self.tag_filter, "标签", self._filters['tags'])
        self._emit_filter_changed()
    
    def _on_tags_changed(self, tag_ids: list):
        """标签改变"""
        self._filters['tags'] = tag_ids
        
        # 更新菜单选中状态
        for tag_id, action in self.tag_actions.items():
            action.setChecked(tag_id in tag_ids)
        
        self._update_filter_button_text(self.tag_filter, "标签", tag_ids)
        self._emit_filter_changed()
    
    def _on_rating_changed(self, rating: int):
        """评分改变"""
        # 更新菜单选中状态
        for r, action in self.rating_actions.items():
            action.setChecked(r == rating)
        
        self._filters['rating'] = rating
        
        if rating == 0:
            self.rating_filter.setText("评分 ▼")
            self.rating_filter.setChecked(False)
        else:
            self.rating_filter.setText(f"⭐ {rating}星+ ▼")
            self.rating_filter.setChecked(True)
        
        self._emit_filter_changed()
    
    def _on_date_changed(self, date_range):
        """日期改变"""
        # 更新菜单选中状态
        for d, action in self.date_actions.items():
            action.setChecked(d == date_range)
        
        self._filters['date_range'] = date_range
        
        date_names = {
            None: "日期 ▼",
            'today': "今天 ▼",
            'week': "7天内 ▼",
            'month': "30天内 ▼",
            'year': "一年内 ▼",
        }
        self.date_filter.setText(date_names.get(date_range, "日期 ▼"))
        self.date_filter.setChecked(date_range is not None)
        
        self._emit_filter_changed()
    
    def _on_favorite_toggled(self, checked: bool):
        """收藏切换"""
        self._filters['favorites_only'] = checked
        self._emit_filter_changed()
    
    def _update_filter_button_text(self, button, prefix, items):
        """更新筛选按钮文本"""
        if not items:
            button.setText(f"{prefix} ▼")
            button.setChecked(False)
        else:
            button.setText(f"{prefix} ({len(items)}) ▼")
            button.setChecked(True)
    
    def _emit_filter_changed(self):
        """发送筛选改变信号"""
        # 计算活跃筛选数
        count = 0
        if self._filters['types']:
            count += 1
        if self._filters['tags']:
            count += 1
        if self._filters['rating'] > 0:
            count += 1
        if self._filters['date_range']:
            count += 1
        if self._filters['favorites_only']:
            count += 1
        
        self._active_filters = count
        
        # 更新清除按钮和计数
        self.clear_btn.setVisible(count > 0)
        if count > 0:
            self.filter_count_label.setText(str(count))
            self.filter_count_label.setVisible(True)
        else:
            self.filter_count_label.setVisible(False)
        
        self.filter_changed.emit(self._filters.copy())
    
    def _clear_all_filters(self):
        """清除所有筛选"""
        self._filters = {
            'types': [],
            'tags': [],
            'rating': 0,
            'date_range': None,
            'favorites_only': False,
        }
        
        # 重置UI
        self.type_filter.setText("类型 ▼")
        self.type_filter.setChecked(False)
        for action in self.type_actions.values():
            action.setChecked(False)
        
        self.tag_filter.setText("标签 ▼")
        self.tag_filter.setChecked(False)
        for action in self.tag_actions.values():
            action.setChecked(False)
        
        self._on_rating_changed(0)
        self._on_date_changed(None)
        
        self.favorite_btn.setChecked(False)
        
        self.clear_btn.setVisible(False)
        self.filter_count_label.setVisible(False)
        
        self.clear_filters.emit()
    
    def get_filters(self) -> dict:
        """获取当前筛选条件"""
        return self._filters.copy()
