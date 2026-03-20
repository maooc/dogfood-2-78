# -*- coding: utf-8 -*-
"""
左侧边栏 - 分类导航
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTreeWidget, QTreeWidgetItem, QScrollArea, QFrame,
    QSizePolicy, QMenu
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QIcon, QColor

from src.models.folder import Folder
from src.models.tag import Tag
from src.models.asset import AssetType
from src.services.scanner import ScanResult


class SidebarSection(QFrame):
    """侧边栏分区"""
    
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        
        # 标题
        self.title_label = QLabel(title)
        self.title_label.setObjectName("sectionTitle")
        layout.addWidget(self.title_label)
        
        # 内容区域
        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(4)
        layout.addWidget(self.content)
        
        layout.addStretch()


class NavButton(QPushButton):
    """导航按钮"""
    
    def __init__(self, text: str, icon_text: str = "", parent=None):
        super().__init__(text, parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.icon_text = icon_text
        self.update_style()
    
    def update_style(self):
        """更新样式"""
        self.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                border-radius: 6px;
                padding: 8px 12px;
                color: #D1D5DB;
                font-size: 13px;
                text-align: left;
            }
            
            QPushButton:hover {
                background-color: #374151;
                color: #F9FAFB;
            }
            
            QPushButton:checked {
                background-color: #6366F1;
                color: #FFFFFF;
            }
        """)


class Sidebar(QWidget):
    """左侧边栏"""
    
    # 信号
    folder_selected = Signal(object)  # Folder
    filter_changed = Signal(dict)  # filter_dict
    import_requested = Signal()
    rescan_requested = Signal(object)  # Folder - 重新扫描请求
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._folders: list[Folder] = []
        self._tags: list[Tag] = []
        self._current_nav = "all"
        
        self._setup_ui()
        self._setup_style()
    
    def _setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        
        # 内容容器
        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)
        
        # ===== 库分区 =====
        lib_section = SidebarSection("库")
        
        self.btn_all = NavButton("全部素材", "📁")
        self.btn_all.setChecked(True)
        self.btn_all.clicked.connect(lambda: self._on_nav_clicked("all"))
        lib_section.content_layout.addWidget(self.btn_all)
        
        self.btn_recent = NavButton("最近添加", "🕐")
        self.btn_recent.clicked.connect(lambda: self._on_nav_clicked("recent"))
        lib_section.content_layout.addWidget(self.btn_recent)
        
        self.btn_favorites = NavButton("收藏夹", "⭐")
        self.btn_favorites.clicked.connect(lambda: self._on_nav_clicked("favorites"))
        lib_section.content_layout.addWidget(self.btn_favorites)
        
        self.btn_untagged = NavButton("未分类", "🏷️")
        self.btn_untagged.clicked.connect(lambda: self._on_nav_clicked("untagged"))
        lib_section.content_layout.addWidget(self.btn_untagged)
        
        container_layout.addWidget(lib_section)
        
        # ===== 类型分区 =====
        type_section = SidebarSection("类型")
        
        self.btn_images = NavButton("图片", "🖼️")
        self.btn_images.clicked.connect(lambda: self._on_type_clicked("image"))
        type_section.content_layout.addWidget(self.btn_images)
        
        self.btn_videos = NavButton("视频", "🎬")
        self.btn_videos.clicked.connect(lambda: self._on_type_clicked("video"))
        type_section.content_layout.addWidget(self.btn_videos)
        
        self.btn_audio = NavButton("音频", "🎵")
        self.btn_audio.clicked.connect(lambda: self._on_type_clicked("audio"))
        type_section.content_layout.addWidget(self.btn_audio)
        
        self.btn_documents = NavButton("文档", "📄")
        self.btn_documents.clicked.connect(lambda: self._on_type_clicked("document"))
        type_section.content_layout.addWidget(self.btn_documents)
        
        container_layout.addWidget(type_section)
        
        # ===== 文件夹分区 =====
        folder_section = SidebarSection("文件夹")
        
        # 文件夹列表
        self.folder_tree = QTreeWidget()
        self.folder_tree.setHeaderHidden(True)
        self.folder_tree.setRootIsDecorated(False)
        self.folder_tree.itemClicked.connect(self._on_folder_clicked)
        self.folder_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.folder_tree.customContextMenuRequested.connect(self._on_folder_context_menu)
        folder_section.content_layout.addWidget(self.folder_tree)
        
        # 导入按钮
        self.import_btn = QPushButton("+ 导入文件夹")
        self.import_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.import_btn.clicked.connect(self.import_requested.emit)
        folder_section.content_layout.addWidget(self.import_btn)
        
        container_layout.addWidget(folder_section)
        
        # ===== 标签分区 =====
        tag_section = SidebarSection("标签")
        
        self.tags_container = QWidget()
        self.tags_layout = QVBoxLayout(self.tags_container)
        self.tags_layout.setContentsMargins(0, 0, 0, 0)
        self.tags_layout.setSpacing(4)
        tag_section.content_layout.addWidget(self.tags_container)
        
        container_layout.addWidget(tag_section)
        
        container_layout.addStretch()
        
        scroll.setWidget(container)
        layout.addWidget(scroll)
        
        # 导航按钮组
        self.nav_group = []
        for btn in [self.btn_all, self.btn_recent, self.btn_favorites, self.btn_untagged,
                    self.btn_images, self.btn_videos, self.btn_audio, self.btn_documents]:
            self.nav_group.append(btn)
    
    def _setup_style(self):
        """设置样式"""
        self.setStyleSheet("""
            QWidget {
                background-color: #111827;
            }
            
            #sectionTitle {
                color: #6B7280;
                font-size: 11px;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }
            
            QTreeWidget {
                background-color: transparent;
                border: none;
                outline: none;
            }
            
            QTreeWidget::item {
                background-color: transparent;
                border-radius: 6px;
                padding: 6px 8px;
                color: #D1D5DB;
                font-size: 13px;
            }
            
            QTreeWidget::item:hover {
                background-color: #374151;
                color: #F9FAFB;
            }
            
            QTreeWidget::item:selected {
                background-color: #6366F1;
                color: #FFFFFF;
            }
            
            QPushButton {
                background-color: #374151;
                border: 1px solid #4B5563;
                border-radius: 6px;
                padding: 6px 12px;
                color: #F9FAFB;
                font-size: 13px;
            }
            
            QPushButton:hover {
                background-color: #4B5563;
            }
            
            QScrollArea {
                border: none;
            }
            
            QScrollBar:vertical {
                background-color: transparent;
                width: 8px;
                border-radius: 4px;
            }
            
            QScrollBar::handle:vertical {
                background-color: #4B5563;
                border-radius: 4px;
                min-height: 30px;
            }
            
            QScrollBar::handle:vertical:hover {
                background-color: #6B7280;
            }
            
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
    
    def _on_nav_clicked(self, nav_type: str):
        """导航按钮点击"""
        self._current_nav = nav_type
        self._uncheck_all_nav()
        
        filter_dict = {}
        
        if nav_type == "all":
            self.btn_all.setChecked(True)
        elif nav_type == "recent":
            self.btn_recent.setChecked(True)
            filter_dict['sort_by'] = 'imported_at'
            filter_dict['sort_desc'] = True
        elif nav_type == "favorites":
            self.btn_favorites.setChecked(True)
            filter_dict['favorite'] = True
        elif nav_type == "untagged":
            self.btn_untagged.setChecked(True)
            filter_dict['untagged'] = True
        
        self.folder_tree.clearSelection()
        self.filter_changed.emit(filter_dict)
    
    def _on_type_clicked(self, asset_type: str):
        """类型按钮点击"""
        self._uncheck_all_nav()
        
        if asset_type == "image":
            self.btn_images.setChecked(True)
        elif asset_type == "video":
            self.btn_videos.setChecked(True)
        elif asset_type == "audio":
            self.btn_audio.setChecked(True)
        elif asset_type == "document":
            self.btn_documents.setChecked(True)
        
        self.folder_tree.clearSelection()
        self.filter_changed.emit({'type': asset_type})
    
    def _on_folder_clicked(self, item: QTreeWidgetItem):
        """文件夹点击"""
        self._uncheck_all_nav()
        folder_id = item.data(0, Qt.ItemDataRole.UserRole)
        
        for folder in self._folders:
            if folder.id == folder_id:
                self.folder_selected.emit(folder)
                break
    
    def _on_folder_context_menu(self, position):
        """文件夹右键菜单"""
        item = self.folder_tree.itemAt(position)
        if not item:
            return
        
        folder_id = item.data(0, Qt.ItemDataRole.UserRole)
        folder = next((f for f in self._folders if f.id == folder_id), None)
        if not folder:
            return
        
        menu = QMenu(self)
        
        rescan_action = menu.addAction("重新扫描")
        rescan_action.triggered.connect(lambda: self._rescan_folder(folder))
        
        menu.addSeparator()
        
        remove_action = menu.addAction("从库中移除")
        remove_action.triggered.connect(lambda: self._remove_folder(folder))
        
        menu.exec(self.folder_tree.mapToGlobal(position))
    
    def _uncheck_all_nav(self):
        """取消所有导航按钮的选中状态"""
        for btn in self.nav_group:
            btn.setChecked(False)
    
    def _rescan_folder(self, folder: Folder):
        """重新扫描文件夹"""
        self.rescan_requested.emit(folder)
    
    def _remove_folder(self, folder: Folder):
        """从库中移除文件夹"""
        from PySide6.QtWidgets import QMessageBox
        
        reply = QMessageBox.question(
            self,
            "确认移除",
            f"确定要从库中移除文件夹 \"{folder.name}\" 吗？\n"
            "(文件本身不会被删除)",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            from src.database import get_db
            db = get_db()
            db.delete_folder(folder.id)
            self._folders.remove(folder)
            self.refresh_folders()
    
    # ===== 公共方法 =====
    
    def set_folders(self, folders: list[Folder]):
        """设置文件夹列表"""
        self._folders = folders
        self.refresh_folders()
    
    def add_folder(self, folder: Folder):
        """添加文件夹"""
        self._folders.append(folder)
        self.refresh_folders()
    
    def refresh_folders(self):
        """刷新文件夹列表"""
        self.folder_tree.clear()
        
        for folder in self._folders:
            item = QTreeWidgetItem()
            item.setText(0, f"{folder.name} ({folder.asset_count})")
            item.setData(0, Qt.ItemDataRole.UserRole, folder.id)
            item.setToolTip(0, folder.path)
            self.folder_tree.addTopLevelItem(item)
    
    def set_tags(self, tags: list[Tag]):
        """设置标签列表"""
        self._tags = tags
        self.refresh_tags()
    
    def refresh_tags(self):
        """刷新标签列表"""
        # 清除旧标签
        while self.tags_layout.count():
            item = self.tags_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # 添加标签按钮
        for tag in self._tags:
            btn = NavButton(f"{tag.name} ({tag.usage_count})")
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: transparent;
                    border: none;
                    border-radius: 6px;
                    padding: 6px 12px;
                    color: {tag.color};
                    font-size: 13px;
                    text-align: left;
                }}
                
                QPushButton:hover {{
                    background-color: #374151;
                }}
                
                QPushButton:checked {{
                    background-color: {tag.color}33;
                }}
            """)
            btn.clicked.connect(lambda checked, t=tag: self._on_tag_clicked(t))
            self.tags_layout.addWidget(btn)
    
    def _on_tag_clicked(self, tag: Tag):
        """标签点击"""
        self._uncheck_all_nav()
        self.folder_tree.clearSelection()
        self.filter_changed.emit({'tag_ids': [tag.id]})
    
    def update_folder_stats(self, result: ScanResult):
        """更新文件夹统计"""
        self.refresh_folders()
