import os
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QGridLayout, QScrollArea, QFrame,
                               QLabel, QSizePolicy, QHBoxLayout, QPushButton, QInputDialog, QMessageBox)
from PySide6.QtCore import Signal, Qt, QSize, QMimeData, QUrl
from PySide6.QtGui import QPixmap, QIcon, QDrag, QFont, QFontMetrics

from ..utils.file_utils import format_file_size

class MaterialItemWidget(QWidget):
    """素材项组件（网格视图）"""
    clicked = Signal(dict)
    double_clicked = Signal(dict)
    
    def __init__(self, material: dict, parent=None, show_checkbox=False):
        super().__init__(parent)
        self.material = material
        self.is_selected = False
        self.show_checkbox = show_checkbox
        self.init_ui()
    
    def init_ui(self):
        self.setFixedSize(160, 180)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        
        # 缩略图容器
        thumb_container = QFrame()
        thumb_container.setFixedSize(144, 120)
        thumb_container.setStyleSheet("""
            QFrame {
                background: #f1f5f9;
                border-radius: 8px;
                overflow: hidden;
            }
        """)
        
        thumb_layout = QVBoxLayout(thumb_container)
        thumb_layout.setContentsMargins(0, 0, 0, 0)
        
        # 勾选框（批量选择模式）
        if self.show_checkbox:
            self.checkbox_label = QLabel("☐")
            self.checkbox_label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
            self.checkbox_label.setStyleSheet("""
                QLabel {
                    font-size: 18px;
                    padding: 4px;
                    color: white;
                    background: rgba(0,0,0,0.3);
                    border-radius: 4px;
                    margin: 4px;
                }
            """)
            thumb_layout.addWidget(self.checkbox_label, 0, Qt.AlignTop | Qt.AlignLeft)
        
        # 缩略图
        self.thumb_label = QLabel()
        self.thumb_label.setAlignment(Qt.AlignCenter)
        self.load_thumbnail()
        thumb_layout.addWidget(self.thumb_label)
        
        # 类型标识
        type_icon = QLabel(self.get_type_icon())
        type_icon.setAlignment(Qt.AlignTop | Qt.AlignRight)
        type_icon.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 16px;
                padding: 4px;
                background: rgba(0,0,0,0.3);
                border-radius: 4px;
            }
        """)
        thumb_layout.addWidget(type_icon, 0, Qt.AlignTop | Qt.AlignRight)
        
        # 收藏标识
        if self.material.get('is_favorite'):
            fav_icon = QLabel("⭐")
            fav_icon.setAlignment(Qt.AlignTop | Qt.AlignLeft)
            fav_icon.setStyleSheet("""
                QLabel {
                    font-size: 14px;
                    padding: 4px;
                }
            """)
            # 如果有勾选框，调整收藏标识位置
            if self.show_checkbox:
                fav_icon.setAlignment(Qt.AlignBottom | Qt.AlignLeft)
            thumb_layout.addWidget(fav_icon, 0, Qt.AlignTop | Qt.AlignLeft)
        
        layout.addWidget(thumb_container)
        
        # 文件名
        name_label = QLabel(self.material['file_name'])
        name_label.setAlignment(Qt.AlignCenter)
        name_label.setWordWrap(True)
        name_label.setMaximumWidth(144)
        name_label.setStyleSheet("""
            QLabel {
                color: #334155;
                font-size: 12px;
            }
        """)
        
        # 自动省略过长的文件名
        fm = QFontMetrics(name_label.font())
        elided_name = fm.elidedText(self.material['file_name'], Qt.ElideMiddle, 140)
        name_label.setText(elided_name)
        
        layout.addWidget(name_label)
        
        # 文件大小
        size_label = QLabel(format_file_size(self.material['file_size']))
        size_label.setAlignment(Qt.AlignCenter)
        size_label.setStyleSheet("""
            QLabel {
                color: #64748b;
                font-size: 11px;
            }
        """)
        layout.addWidget(size_label)
        
        # 更新选中状态样式
        self.update_style()
    
    def get_type_icon(self) -> str:
        """获取类型图标"""
        file_type = self.material['file_type']
        icons = {
            'image': '🖼️',
            'video': '🎬',
            'audio': '🎵',
            'document': '📄'
        }
        return icons.get(file_type, '📁')
    
    def load_thumbnail(self):
        """加载缩略图"""
        thumb_path = self.material.get('thumbnail_path', '')
        if thumb_path and os.path.exists(thumb_path):
            pixmap = QPixmap(thumb_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(
                    144, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                self.thumb_label.setPixmap(scaled_pixmap)
                return
        
        # 使用默认占位图
        self.thumb_label.setText(self.get_type_icon())
        self.thumb_label.setStyleSheet("""
            QLabel {
                font-size: 48px;
                color: #94a3b8;
            }
        """)
    
    def update_thumbnail(self, thumb_path: str):
        """更新缩略图"""
        if os.path.exists(thumb_path):
            pixmap = QPixmap(thumb_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(
                    144, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                self.thumb_label.setPixmap(scaled_pixmap)
                self.thumb_label.setStyleSheet("")
    
    def set_selected(self, selected: bool):
        """设置选中状态"""
        self.is_selected = selected
        # 更新勾选框显示
        if self.show_checkbox and hasattr(self, 'checkbox_label'):
            self.checkbox_label.setText("☑" if selected else "☐")
        self.update_style()
    
    def update_style(self):
        """更新样式"""
        if self.is_selected:
            self.setStyleSheet("""
                QWidget {
                    background: #dbeafe;
                    border: 2px solid #3b82f6;
                    border-radius: 12px;
                }
            """)
        else:
            self.setStyleSheet("""
                QWidget {
                    background: white;
                    border: 2px solid transparent;
                    border-radius: 12px;
                }
                QWidget:hover {
                    background: #f8fafc;
                    border: 2px solid #e2e8f0;
                }
            """)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.material)
            self.set_selected(True)
        super().mousePressEvent(event)
    
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.double_clicked.emit(self.material)
        super().mouseDoubleClickEvent(event)
    
    def mouseMoveEvent(self, event):
        # 实现拖拽
        if event.buttons() & Qt.LeftButton:
            drag = QDrag(self)
            mime_data = QMimeData()
            mime_data.setUrls([QUrl.fromLocalFile(self.material['file_path'])])
            drag.setMimeData(mime_data)
            drag.exec_(Qt.CopyAction | Qt.MoveAction)


class MaterialListItemWidget(QWidget):
    """素材列表项组件（列表视图）"""
    clicked = Signal(dict)
    double_clicked = Signal(dict)
    
    def __init__(self, material: dict, parent=None, show_checkbox=False):
        super().__init__(parent)
        self.material = material
        self.is_selected = False
        self.show_checkbox = show_checkbox
        self.init_ui()
    
    def init_ui(self):
        self.setFixedHeight(60)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(12)
        
        # 勾选框（批量选择模式）
        if self.show_checkbox:
            self.checkbox_label = QLabel("☐")
            self.checkbox_label.setFixedSize(24, 24)
            self.checkbox_label.setAlignment(Qt.AlignCenter)
            self.checkbox_label.setStyleSheet("""
                QLabel {
                    font-size: 16px;
                    color: #3b82f6;
                }
            """)
            layout.addWidget(self.checkbox_label)
        
        # 缩略图
        thumb_label = QLabel()
        thumb_label.setFixedSize(48, 48)
        thumb_label.setStyleSheet("""
            QLabel {
                background: #f1f5f9;
                border-radius: 6px;
            }
        """)
        thumb_label.setAlignment(Qt.AlignCenter)
        
        thumb_path = self.material.get('thumbnail_path', '')
        if thumb_path and os.path.exists(thumb_path):
            pixmap = QPixmap(thumb_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                thumb_label.setPixmap(scaled_pixmap)
            else:
                thumb_label.setText(self.get_type_icon())
                thumb_label.setStyleSheet("""
                    QLabel {
                        background: #f1f5f9;
                        border-radius: 6px;
                        font-size: 24px;
                    }
                """)
        else:
            thumb_label.setText(self.get_type_icon())
            thumb_label.setStyleSheet("""
                QLabel {
                    background: #f1f5f9;
                    border-radius: 6px;
                    font-size: 24px;
                }
            """)
        
        self.thumb_label = thumb_label
        layout.addWidget(self.thumb_label)
        
        # 信息区域
        info_widget = QWidget()
        info_layout = QVBoxLayout(info_widget)
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(4)
        
        # 文件名
        name_label = QLabel(self.material['file_name'])
        name_label.setStyleSheet("""
            QLabel {
                color: #1e293b;
                font-size: 13px;
                font-weight: 500;
            }
        """)
        fm = QFontMetrics(name_label.font())
        elided_name = fm.elidedText(self.material['file_name'], Qt.ElideRight, 400)
        name_label.setText(elided_name)
        info_layout.addWidget(name_label)
        
        # 底部信息
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(16)
        
        # 文件大小
        size_label = QLabel(format_file_size(self.material['file_size']))
        size_label.setStyleSheet("""
            QLabel {
                color: #64748b;
                font-size: 11px;
            }
        """)
        bottom_layout.addWidget(size_label)
        
        # 文件类型
        type_label = QLabel(self.material['file_type'])
        type_label.setStyleSheet("""
            QLabel {
                color: #64748b;
                font-size: 11px;
            }
        """)
        bottom_layout.addWidget(type_label)
        
        # 收藏标识
        if self.material.get('is_favorite'):
            fav_label = QLabel("⭐")
            fav_label.setStyleSheet("font-size: 12px;")
            bottom_layout.addWidget(fav_label)
        
        # 评分
        if self.material.get('rating', 0) > 0:
            rating_label = QLabel("★" * int(self.material['rating']))
            rating_label.setStyleSheet("""
                QLabel {
                    color: #fbbf24;
                    font-size: 12px;
                }
            """)
            bottom_layout.addWidget(rating_label)
        
        bottom_layout.addStretch()
        info_layout.addLayout(bottom_layout)
        
        layout.addWidget(info_widget, 1)
        
        self.update_style()
    
    def get_type_icon(self) -> str:
        """获取类型图标"""
        file_type = self.material['file_type']
        icons = {
            'image': '🖼️',
            'video': '🎬',
            'audio': '🎵',
            'document': '📄'
        }
        return icons.get(file_type, '📁')
    
    def set_selected(self, selected: bool):
        """设置选中状态"""
        self.is_selected = selected
        # 更新勾选框显示
        if self.show_checkbox and hasattr(self, 'checkbox_label'):
            self.checkbox_label.setText("☑" if selected else "☐")
        self.update_style()
    
    def update_style(self):
        """更新样式"""
        if self.is_selected:
            self.setStyleSheet("""
                QWidget {
                    background: #dbeafe;
                    border: 1px solid #3b82f6;
                    border-radius: 8px;
                }
            """)
        else:
            self.setStyleSheet("""
                QWidget {
                    background: white;
                    border: 1px solid transparent;
                    border-radius: 8px;
                }
                QWidget:hover {
                    background: #f8fafc;
                    border: 1px solid #e2e8f0;
                }
            """)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.material)
            self.set_selected(True)
        super().mousePressEvent(event)
    
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.double_clicked.emit(self.material)
        super().mouseDoubleClickEvent(event)
    
    def update_thumbnail(self, thumb_path: str):
        """更新缩略图"""
        if os.path.exists(thumb_path):
            pixmap = QPixmap(thumb_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(
                    48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                self.thumb_label.setPixmap(scaled_pixmap)
                self.thumb_label.setStyleSheet("""
                    QLabel {
                        background: #f1f5f9;
                        border-radius: 6px;
                    }
                """)


class CenterPanel(QWidget):
    """中间素材展示面板"""
    material_selected = Signal(dict)
    material_double_clicked = Signal(dict)
    selection_changed = Signal(list)  # 批量选择变更信号
    batch_tag_triggered = Signal(list, str)  # 批量标签信号 (material_ids, tag)
    batch_rating_triggered = Signal(list, int)  # 批量评分信号 (material_ids, rating)
    batch_favorite_triggered = Signal(list, bool)  # 批量收藏信号 (material_ids, is_favorite)
    batch_unfavorite_triggered = Signal(list)  # 批量取消收藏信号
    batch_delete_triggered = Signal(list)  # 批量删除信号 (material_ids)
    batch_export_triggered = Signal(list)  # 批量导出信号 (material_ids)
    scroll_bottom_reached = Signal()  # 滚动到底部信号（用于分页加载）
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.materials = []
        self.selected_items = set()  # 存储选中的file_path
        self.material_widgets = {}
        self.view_mode = 'grid'  # 'grid' or 'list'
        self.multi_select_mode = False  # 批量选择模式
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 顶部操作栏
        self.create_action_bar()
        layout.addWidget(self.action_bar)
        
        # 滚动区域
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        
        # 内容容器 - 使用QStackedWidget来切换视图
        self.content_widget = QWidget()
        self.content_widget.setStyleSheet("background: #f8fafc;")
        
        # 主布局
        self.main_layout = QVBoxLayout(self.content_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        
        # 网格视图容器
        self.grid_container = QWidget()
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setContentsMargins(20, 20, 20, 20)
        self.grid_layout.setSpacing(16)
        self.grid_layout.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        
        # 列表视图容器
        self.list_container = QWidget()
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setContentsMargins(20, 20, 20, 20)
        self.list_layout.setSpacing(8)
        self.list_layout.setAlignment(Qt.AlignTop)
        
        # 添加到主布局
        self.main_layout.addWidget(self.grid_container)
        self.main_layout.addWidget(self.list_container)
        
        self.scroll.setWidget(self.content_widget)
        layout.addWidget(self.scroll)
        
        # 连接滚动条事件以实现无限滚动
        self.scroll.verticalScrollBar().valueChanged.connect(self.on_scroll_changed)
        
        # 初始化视图可见性
        self.update_view_visibility()
    
    def create_action_bar(self):
        """创建顶部操作栏"""
        self.action_bar = QWidget()
        self.action_bar.setFixedHeight(48)
        self.action_bar.setStyleSheet("""
            QWidget {
                background: white;
                border-bottom: 1px solid #e2e8f0;
            }
        """)
        
        action_layout = QHBoxLayout(self.action_bar)
        action_layout.setContentsMargins(20, 8, 20, 8)
        action_layout.setSpacing(12)
        
        # 选择模式切换
        self.select_mode_btn = QPushButton("☐ 批量选择")
        self.select_mode_btn.setCheckable(True)
        self.select_mode_btn.setStyleSheet("""
            QPushButton {
                padding: 6px 16px;
                background: #f1f5f9;
                border: none;
                border-radius: 6px;
                font-size: 13px;
                color: #475569;
            }
            QPushButton:checked {
                background: #3b82f6;
                color: white;
            }
            QPushButton:hover {
                background: #e2e8f0;
            }
            QPushButton:checked:hover {
                background: #2563eb;
            }
        """)
        self.select_mode_btn.clicked.connect(self.toggle_select_mode)
        action_layout.addWidget(self.select_mode_btn)
        
        # 全选按钮
        self.select_all_btn = QPushButton("全选")
        self.select_all_btn.clicked.connect(self.select_all)
        self.select_all_btn.hide()
        action_layout.addWidget(self.select_all_btn)
        
        # 取消选择按钮
        self.deselect_all_btn = QPushButton("取消全选")
        self.deselect_all_btn.clicked.connect(self.deselect_all)
        self.deselect_all_btn.hide()
        action_layout.addWidget(self.deselect_all_btn)
        
        # 批量操作按钮
        self.batch_tag_btn = QPushButton("🏷️ 批量标签")
        self.batch_tag_btn.clicked.connect(self.on_batch_tag)
        self.batch_tag_btn.hide()
        action_layout.addWidget(self.batch_tag_btn)
        
        self.batch_rating_btn = QPushButton("⭐ 批量评分")
        self.batch_rating_btn.clicked.connect(self.on_batch_rating)
        self.batch_rating_btn.hide()
        action_layout.addWidget(self.batch_rating_btn)
        
        self.batch_favorite_btn = QPushButton("❤ 批量收藏")
        self.batch_favorite_btn.clicked.connect(self.on_batch_favorite)
        self.batch_favorite_btn.hide()
        action_layout.addWidget(self.batch_favorite_btn)
        
        self.batch_unfavorite_btn = QPushButton("💔 取消收藏")
        self.batch_unfavorite_btn.clicked.connect(self.on_batch_unfavorite)
        self.batch_unfavorite_btn.hide()
        action_layout.addWidget(self.batch_unfavorite_btn)
        
        self.batch_delete_btn = QPushButton("🗑️ 批量删除")
        self.batch_delete_btn.clicked.connect(self.on_batch_delete)
        self.batch_delete_btn.hide()
        action_layout.addWidget(self.batch_delete_btn)
        
        self.batch_export_btn = QPushButton("📋 导出列表")
        self.batch_export_btn.clicked.connect(self.on_batch_export)
        self.batch_export_btn.hide()
        action_layout.addWidget(self.batch_export_btn)
        
        action_layout.addStretch()
        
        # 选择数量显示
        self.selection_count_label = QLabel("已选择: 0 项")
        self.selection_count_label.setStyleSheet("""
            QLabel {
                color: #64748b;
                font-size: 13px;
                padding: 0 12px;
            }
        """)
        self.selection_count_label.hide()
        action_layout.addWidget(self.selection_count_label)
    
    def set_view_mode(self, mode: str):
        """设置视图模式"""
        self.view_mode = mode
        self.update_view_visibility()
        self.set_materials(self.materials)
    
    def update_view_visibility(self):
        """更新视图可见性"""
        if self.view_mode == 'grid':
            self.grid_container.show()
            self.list_container.hide()
        else:
            self.grid_container.hide()
            self.list_container.show()
    
    def clear_layout(self):
        """清空布局"""
        # 清除网格布局
        for i in reversed(range(self.grid_layout.count())):
            item = self.grid_layout.itemAt(i)
            if item and item.widget():
                item.widget().setParent(None)
        
        # 清除列表布局
        for i in reversed(range(self.list_layout.count())):
            item = self.list_layout.itemAt(i)
            if item and item.widget():
                item.widget().setParent(None)
    
    def set_materials(self, materials: list):
        """设置素材列表"""
        self.materials = materials
        self.clear_layout()
        self.material_widgets.clear()
        self.selected_item = None
        
        # 确保视图可见性正确
        self.update_view_visibility()
        
        if self.view_mode == 'grid':
            self._setup_grid_view()
        else:
            self._setup_list_view()
    
    def _setup_grid_view(self):
        """设置网格视图"""
        scroll_width = self.scroll.width() - 40
        cols = max(1, scroll_width // 176)
        
        for i, material in enumerate(self.materials):
            row = i // cols
            col = i % cols
            
            widget = MaterialItemWidget(material, show_checkbox=self.multi_select_mode)
            widget.clicked.connect(self.on_item_clicked)
            widget.double_clicked.connect(self.on_item_double_clicked)
            
            # 批量模式下恢复选中状态
            if self.multi_select_mode and material['file_path'] in self.selected_items:
                widget.set_selected(True)
            
            self.grid_layout.addWidget(widget, row, col)
            self.material_widgets[material['file_path']] = widget
    
    def _setup_list_view(self):
        """设置列表视图"""
        for material in self.materials:
            widget = MaterialListItemWidget(material, show_checkbox=self.multi_select_mode)
            widget.clicked.connect(self.on_item_clicked)
            widget.double_clicked.connect(self.on_item_double_clicked)
            
            # 批量模式下恢复选中状态
            if self.multi_select_mode and material['file_path'] in self.selected_items:
                widget.set_selected(True)
            
            self.list_layout.addWidget(widget)
            self.material_widgets[material['file_path']] = widget
    
    def add_material(self, material: dict):
        """添加单个素材"""
        self.materials.insert(0, material)
        self.set_materials(self.materials)
    
    def append_materials(self, materials: list):
        """追加素材到列表（用于分页加载）"""
        if not materials:
            return
        
        start_idx = len(self.materials)
        self.materials.extend(materials)
        
        if self.view_mode == 'grid':
            self._append_grid_view(materials, start_idx)
        else:
            self._append_list_view(materials)
    
    def _append_grid_view(self, materials: list, start_idx: int):
        """追加到网格视图"""
        scroll_width = self.scroll.width() - 40
        cols = max(1, scroll_width // 176)
        
        for i, material in enumerate(materials):
            global_idx = start_idx + i
            row = global_idx // cols
            col = global_idx % cols
            
            widget = MaterialItemWidget(material, show_checkbox=self.multi_select_mode)
            widget.clicked.connect(self.on_item_clicked)
            widget.double_clicked.connect(self.on_item_double_clicked)
            
            # 批量模式下恢复选中状态
            if self.multi_select_mode and material['file_path'] in self.selected_items:
                widget.set_selected(True)
            
            self.grid_layout.addWidget(widget, row, col)
            self.material_widgets[material['file_path']] = widget
    
    def _append_list_view(self, materials: list):
        """追加到列表视图"""
        for material in materials:
            widget = MaterialListItemWidget(material, show_checkbox=self.multi_select_mode)
            widget.clicked.connect(self.on_item_clicked)
            widget.double_clicked.connect(self.on_item_double_clicked)
            
            # 批量模式下恢复选中状态
            if self.multi_select_mode and material['file_path'] in self.selected_items:
                widget.set_selected(True)
            
            self.list_layout.addWidget(widget)
            self.material_widgets[material['file_path']] = widget
    
    def update_thumbnail(self, file_path: str, thumb_path: str):
        """更新缩略图"""
        if file_path in self.material_widgets:
            widget = self.material_widgets[file_path]
            if hasattr(widget, 'update_thumbnail'):
                widget.update_thumbnail(thumb_path)
    
    def on_item_clicked(self, material: dict):
        """项目点击"""
        file_path = material['file_path']
        
        if self.multi_select_mode:
            # 批量选择模式：切换选中状态
            if file_path in self.selected_items:
                self.selected_items.remove(file_path)
                is_selected = False
            else:
                self.selected_items.add(file_path)
                is_selected = True
            
            # 更新显示
            if file_path in self.material_widgets:
                widget = self.material_widgets[file_path]
                if hasattr(widget, 'set_selected'):
                    widget.set_selected(is_selected)
            
            self.update_selection_count()
        else:
            # 普通模式：单选
            # 取消之前的选中
            for widget in self.material_widgets.values():
                if hasattr(widget, 'set_selected'):
                    widget.set_selected(False)
            
            # 设置新的选中
            if file_path in self.material_widgets:
                widget = self.material_widgets[file_path]
                if hasattr(widget, 'set_selected'):
                    widget.set_selected(True)
            
            self.material_selected.emit(material)
    
    def on_item_double_clicked(self, material: dict):
        """项目双击"""
        self.material_double_clicked.emit(material)
    
    def toggle_select_mode(self, checked):
        """切换批量选择模式"""
        self.multi_select_mode = checked
        self.selected_items.clear()
        
        # 更新UI显示
        if checked:
            self.select_mode_btn.setText("☑ 取消批量")
            self.select_all_btn.show()
            self.deselect_all_btn.show()
            self.batch_tag_btn.show()
            self.batch_rating_btn.show()
            self.batch_favorite_btn.show()
            self.batch_unfavorite_btn.show()
            self.batch_delete_btn.show()
            self.batch_export_btn.show()
            self.selection_count_label.show()
        else:
            self.select_mode_btn.setText("☐ 批量选择")
            self.select_all_btn.hide()
            self.deselect_all_btn.hide()
            self.batch_tag_btn.hide()
            self.batch_rating_btn.hide()
            self.batch_favorite_btn.hide()
            self.batch_unfavorite_btn.hide()
            self.batch_delete_btn.hide()
            self.batch_export_btn.hide()
            self.selection_count_label.hide()
        
        # 更新所有项目的选中状态显示
        for widget in self.material_widgets.values():
            if hasattr(widget, 'set_selected'):
                widget.set_selected(False)
        
        self.update_selection_count()
        self.set_materials(self.materials)
    
    def select_all(self):
        """全选"""
        for material in self.materials:
            self.selected_items.add(material['file_path'])
        self.update_all_items_selection()
        self.update_selection_count()
    
    def deselect_all(self):
        """取消全选"""
        self.selected_items.clear()
        self.update_all_items_selection()
        self.update_selection_count()
    
    def update_all_items_selection(self):
        """更新所有项目的选中状态"""
        for material in self.materials:
            file_path = material['file_path']
            if file_path in self.material_widgets:
                widget = self.material_widgets[file_path]
                if hasattr(widget, 'set_selected'):
                    widget.set_selected(file_path in self.selected_items)
    
    def update_selection_count(self):
        """更新选择数量显示"""
        count = len(self.selected_items)
        self.selection_count_label.setText(f"已选择: {count} 项")
        
        # 发出选择变更信号
        selected_materials = [m for m in self.materials if m['file_path'] in self.selected_items]
        self.selection_changed.emit(selected_materials)
    
    def on_batch_tag(self):
        """批量添加标签"""
        if not self.selected_items:
            QMessageBox.information(self, "提示", "请先选择要操作的素材")
            return
        
        tag, ok = QInputDialog.getText(self, "批量添加标签", "输入标签名称:")
        if ok and tag.strip():
            selected_materials = [m for m in self.materials if m['file_path'] in self.selected_items]
            material_ids = [m['id'] for m in selected_materials if 'id' in m]
            if material_ids:
                self.batch_tag_triggered.emit(material_ids, tag.strip())
                QMessageBox.information(self, "完成", f"已为 {len(material_ids)} 个素材添加标签")
    
    def on_batch_rating(self):
        """批量评分"""
        if not self.selected_items:
            QMessageBox.information(self, "提示", "请先选择要操作的素材")
            return
        
        rating, ok = QInputDialog.getInt(self, "批量评分", "选择评分 (1-5):", 1, 1, 5)
        if ok:
            selected_materials = [m for m in self.materials if m['file_path'] in self.selected_items]
            material_ids = [m['id'] for m in selected_materials if 'id' in m]
            if material_ids:
                self.batch_rating_triggered.emit(material_ids, rating)
                QMessageBox.information(self, "完成", f"已为 {len(material_ids)} 个素材设置评分")
    
    def on_batch_favorite(self):
        """批量收藏"""
        if not self.selected_items:
            QMessageBox.information(self, "提示", "请先选择要操作的素材")
            return
        
        reply = QMessageBox.question(self, "批量收藏", 
                                    f"是否将 {len(self.selected_items)} 个素材添加到收藏？",
                                    QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            selected_materials = [m for m in self.materials if m['file_path'] in self.selected_items]
            material_ids = [m['id'] for m in selected_materials if 'id' in m]
            if material_ids:
                self.batch_favorite_triggered.emit(material_ids, True)
                QMessageBox.information(self, "完成", f"已将 {len(material_ids)} 个素材添加到收藏")
    
    def on_batch_unfavorite(self):
        """批量取消收藏"""
        if not self.selected_items:
            QMessageBox.information(self, "提示", "请先选择要操作的素材")
            return
        
        reply = QMessageBox.question(self, "批量取消收藏", 
                                    f"是否将 {len(self.selected_items)} 个素材从收藏中移除？",
                                    QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            selected_materials = [m for m in self.materials if m['file_path'] in self.selected_items]
            material_ids = [m['id'] for m in selected_materials if 'id' in m]
            if material_ids:
                self.batch_unfavorite_triggered.emit(material_ids)
                QMessageBox.information(self, "完成", f"已将 {len(material_ids)} 个素材从收藏中移除")
    
    def on_batch_delete(self):
        """批量删除（仅从索引中移除）"""
        if not self.selected_items:
            QMessageBox.information(self, "提示", "请先选择要操作的素材")
            return
        
        reply = QMessageBox.warning(self, "批量删除", 
                                    f"确定要从索引中移除 {len(self.selected_items)} 个素材吗？\n（不会删除本地文件）",
                                    QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            selected_materials = [m for m in self.materials if m['file_path'] in self.selected_items]
            material_ids = [m['id'] for m in selected_materials if 'id' in m]
            if material_ids:
                self.batch_delete_triggered.emit(material_ids)
                # 从列表中移除已删除的素材
                self.materials = [m for m in self.materials if m.get('id') not in material_ids]
                self.selected_items.clear()
                self.set_materials(self.materials)
                self.update_selection_count()
                QMessageBox.information(self, "完成", f"已从索引中移除 {len(material_ids)} 个素材")
    
    def on_batch_export(self):
        """批量导出文件列表"""
        if not self.selected_items:
            QMessageBox.information(self, "提示", "请先选择要导出的素材")
            return
        
        selected_materials = [m for m in self.materials if m['file_path'] in self.selected_items]
        if selected_materials:
            self.batch_export_triggered.emit(selected_materials)
            QMessageBox.information(self, "完成", f"已导出 {len(selected_materials)} 个素材的信息")
    
    def resizeEvent(self, event):
        """窗口大小变化时重新布局"""
        super().resizeEvent(event)
        if self.view_mode == 'grid' and self.materials:
            self._setup_grid_view()
    
    def on_scroll_changed(self, value):
        """滚动位置变化时检测是否到达底部"""
        scroll_bar = self.scroll.verticalScrollBar()
        if value >= scroll_bar.maximum() - 50:  # 提前50像素触发
            self.scroll_bottom_reached.emit()
