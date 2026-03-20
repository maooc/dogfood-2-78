from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QFrame, QMenu, QToolButton
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon


class SearchBar(QWidget):
    search_changed = Signal(str)
    filter_changed = Signal(str)
    sort_changed = Signal(str)
    view_mode_changed = Signal(str)
    reset_filters = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)
        
        row1 = QHBoxLayout()
        row1.setSpacing(12)
        
        self._search_input = QLineEdit()
        self._search_input.setObjectName("searchInput")
        self._search_input.setPlaceholderText("🔍 搜索素材名称、标签...")
        self._search_input.setMinimumWidth(300)
        self._search_input.textChanged.connect(self._on_search_changed)
        row1.addWidget(self._search_input)
        
        row1.addStretch()
        
        self._view_btn = QPushButton("⊞")
        self._view_btn.setObjectName("viewButton")
        self._view_btn.setToolTip("切换视图模式")
        self._view_btn.setFixedSize(32, 32)
        self._view_btn.clicked.connect(self._show_view_menu)
        row1.addWidget(self._view_btn)
        
        layout.addLayout(row1)
        
        row2 = QHBoxLayout()
        row2.setSpacing(12)
        
        type_label = QLabel("类型:")
        type_label.setObjectName("filterLabel")
        row2.addWidget(type_label)
        
        self._type_filter = QComboBox()
        self._type_filter.setObjectName("filterCombo")
        self._type_filter.addItem("全部类型", "all")
        self._type_filter.addItem("🖼 图片", "image")
        self._type_filter.addItem("🎬 视频", "video")
        self._type_filter.addItem("🎵 音频", "audio")
        self._type_filter.addItem("📄 文档", "document")
        self._type_filter.setMinimumWidth(120)
        self._type_filter.currentIndexChanged.connect(self._on_filter_changed)
        row2.addWidget(self._type_filter)
        
        row2.addSpacing(16)
        
        rating_label = QLabel("评分:")
        rating_label.setObjectName("filterLabel")
        row2.addWidget(rating_label)
        
        self._rating_filter = QComboBox()
        self._rating_filter.setObjectName("filterCombo")
        self._rating_filter.addItem("全部评分", 0)
        self._rating_filter.addItem("★ 1星及以上", 1)
        self._rating_filter.addItem("★★ 2星及以上", 2)
        self._rating_filter.addItem("★★★ 3星及以上", 3)
        self._rating_filter.addItem("★★★★ 4星及以上", 4)
        self._rating_filter.addItem("★★★★★ 5星", 5)
        self._rating_filter.setMinimumWidth(120)
        self._rating_filter.currentIndexChanged.connect(self._on_filter_changed)
        row2.addWidget(self._rating_filter)
        
        row2.addSpacing(16)
        
        favorite_label = QLabel("收藏:")
        favorite_label.setObjectName("filterLabel")
        row2.addWidget(favorite_label)
        
        self._favorite_filter = QComboBox()
        self._favorite_filter.setObjectName("filterCombo")
        self._favorite_filter.addItem("全部", "all")
        self._favorite_filter.addItem("已收藏", "favorite")
        self._favorite_filter.addItem("未收藏", "unfavorite")
        self._favorite_filter.setMinimumWidth(100)
        self._favorite_filter.currentIndexChanged.connect(self._on_filter_changed)
        row2.addWidget(self._favorite_filter)
        
        row2.addStretch()
        
        self._reset_btn = QPushButton("重置筛选")
        self._reset_btn.setObjectName("resetButton")
        self._reset_btn.clicked.connect(self._on_reset)
        row2.addWidget(self._reset_btn)
        
        row2.addSpacing(16)
        
        sort_label = QLabel("排序:")
        sort_label.setObjectName("filterLabel")
        row2.addWidget(sort_label)
        
        self._sort_combo = QComboBox()
        self._sort_combo.setObjectName("sortCombo")
        self._sort_combo.addItem("导入时间", "created_at DESC")
        self._sort_combo.addItem("文件名", "filename ASC")
        self._sort_combo.addItem("文件大小", "file_size DESC")
        self._sort_combo.addItem("修改时间", "modified_at DESC")
        self._sort_combo.addItem("评分", "rating DESC")
        self._sort_combo.setMinimumWidth(120)
        self._sort_combo.currentIndexChanged.connect(self._on_sort_changed)
        row2.addWidget(self._sort_combo)
        
        layout.addLayout(row2)
    
    def _on_search_changed(self, text: str):
        self.search_changed.emit(text)
    
    def _on_filter_changed(self):
        self.filter_changed.emit(self._get_filter_string())
    
    def _on_sort_changed(self):
        sort_data = self._sort_combo.currentData()
        self.sort_changed.emit(sort_data)
    
    def _on_reset(self):
        self._search_input.clear()
        self._type_filter.setCurrentIndex(0)
        self._rating_filter.setCurrentIndex(0)
        self._favorite_filter.setCurrentIndex(0)
        self._sort_combo.setCurrentIndex(0)
        self.reset_filters.emit()
    
    def _get_filter_string(self) -> str:
        filters = []
        
        type_data = self._type_filter.currentData()
        if type_data and type_data != "all":
            filters.append(f"type:{type_data}")
        
        rating_data = self._rating_filter.currentData()
        if rating_data and rating_data > 0:
            filters.append(f"rating:{rating_data}")
        
        favorite_data = self._favorite_filter.currentData()
        if favorite_data and favorite_data != "all":
            filters.append(f"favorite:{favorite_data}")
        
        return ";".join(filters)
    
    def _show_view_menu(self):
        menu = QMenu(self)
        
        grid_action = menu.addAction("缩略图网格")
        grid_action.triggered.connect(lambda: self.view_mode_changed.emit("grid"))
        
        list_action = menu.addAction("详细列表")
        list_action.triggered.connect(lambda: self.view_mode_changed.emit("list"))
        
        menu.exec(self._view_btn.mapToGlobal(self._view_btn.rect().bottomLeft()))
    
    def get_search_text(self) -> str:
        return self._search_input.text()
    
    def get_type_filter(self) -> str:
        return self._type_filter.currentData()
    
    def get_rating_filter(self) -> int:
        return self._rating_filter.currentData()
    
    def get_favorite_filter(self) -> str:
        return self._favorite_filter.currentData()
    
    def get_sort(self) -> str:
        return self._sort_combo.currentData()
    
    def set_type_filter(self, type_name: str):
        index = self._type_filter.findData(type_name)
        if index >= 0:
            self._type_filter.setCurrentIndex(index)
