from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTreeWidget, QTreeWidgetItem,
    QLabel, QPushButton, QFrame, QMenu
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon, QColor

from ...database.models import Category, Folder


class CategoryPanel(QWidget):
    category_changed = Signal(str)
    folder_changed = Signal(int)
    import_requested = Signal()
    refresh_folder_requested = Signal(int)
    remove_folder_requested = Signal(int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._categories = []
        self._folders = []
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        header = QWidget()
        header.setObjectName("panelHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 8, 12, 8)
        
        title = QLabel("分类")
        title.setObjectName("panelTitle")
        header_layout.addWidget(title)
        
        header_layout.addStretch()
        
        import_btn = QPushButton("+")
        import_btn.setObjectName("iconButton")
        import_btn.setFixedSize(24, 24)
        import_btn.setToolTip("导入文件夹")
        import_btn.clicked.connect(self.import_requested.emit)
        header_layout.addWidget(import_btn)
        
        layout.addWidget(header)
        
        self.tree = QTreeWidget()
        self.tree.setObjectName("categoryTree")
        self.tree.setHeaderHidden(True)
        self.tree.setFrameShape(QFrame.NoFrame)
        self.tree.setIndentation(16)
        self.tree.setAnimated(True)
        self.tree.itemClicked.connect(self._on_item_clicked)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._show_context_menu)
        
        layout.addWidget(self.tree)
    
    def set_data(self, categories: list, folders: list):
        self._categories = categories
        self._folders = folders
        self._refresh_tree()
    
    def _refresh_tree(self):
        self.tree.clear()
        
        categories_item = QTreeWidgetItem(self.tree, ["分类"])
        categories_item.setData(0, Qt.UserRole, "header")
        categories_item.setExpanded(True)
        
        type_icons = {
            '全部素材': ('📁', '#5B9BD5'),
            '图片': ('🖼', '#70AD47'),
            '视频': ('🎬', '#ED7D31'),
            '音频': ('🎵', '#FFC000'),
            '文档': ('📄', '#7030A0'),
            '收藏': ('⭐', '#FF6B6B'),
        }
        
        for category in self._categories:
            if category.parent_id is None:
                item = QTreeWidgetItem(categories_item, [category.name])
                item.setData(0, Qt.UserRole, ('category', category.name))
                
                icon, color = type_icons.get(category.name, ('📁', category.color))
                item.setText(0, f"{icon}  {category.name}")
                item.setForeground(0, QColor(color))
        
        folders_item = QTreeWidgetItem(self.tree, ["文件夹"])
        folders_item.setData(0, Qt.UserRole, "header")
        folders_item.setExpanded(True)
        
        for folder in self._folders:
            item = QTreeWidgetItem(folders_item, [folder.name])
            item.setData(0, Qt.UserRole, ('folder', folder.id))
            item.setText(0, f"📂  {folder.name}")
            item.setToolTip(0, f"{folder.path}\n文件数: {folder.file_count}")
        
        self.tree.expandAll()
    
    def _on_item_clicked(self, item: QTreeWidgetItem, column: int):
        data = item.data(0, Qt.UserRole)
        
        if data == "header":
            return
        
        if isinstance(data, tuple):
            type_, value = data
            if type_ == 'category':
                self.category_changed.emit(value)
            elif type_ == 'folder':
                self.folder_changed.emit(value)
    
    def _show_context_menu(self, pos):
        item = self.tree.itemAt(pos)
        if not item:
            return
        
        data = item.data(0, Qt.UserRole)
        if data == "header":
            return
        
        if isinstance(data, tuple):
            type_, value = data
            
            menu = QMenu(self)
            
            if type_ == 'folder':
                refresh_action = menu.addAction("重新扫描")
                refresh_action.triggered.connect(lambda: self.refresh_folder_requested.emit(value))
                
                menu.addSeparator()
                
                remove_action = menu.addAction("从库中移除")
                remove_action.triggered.connect(lambda: self.remove_folder_requested.emit(value))
                
                menu.exec(self.tree.mapToGlobal(pos))
    
    def get_selected_category(self) -> str:
        item = self.tree.currentItem()
        if item:
            data = item.data(0, Qt.UserRole)
            if isinstance(data, tuple) and data[0] == 'category':
                return data[1]
        return "全部素材"
