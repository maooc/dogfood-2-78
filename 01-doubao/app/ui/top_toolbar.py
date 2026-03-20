from PySide6.QtWidgets import (QWidget, QHBoxLayout, QLineEdit, QPushButton, 
                               QComboBox, QFileDialog, QToolButton, QMenu)
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QIcon, QAction

class TopToolbar(QWidget):
    """顶部工具栏"""
    search_triggered = Signal(str)
    filter_triggered = Signal(str)
    sort_triggered = Signal(str)
    import_folder_triggered = Signal(str)
    view_changed = Signal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
    
    def init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(12)
        
        # 标题
        title_label = QPushButton("📁 素材库工作台")
        title_label.setStyleSheet("""
            QPushButton {
                font-size: 18px;
                font-weight: 600;
                color: #1f2937;
                border: none;
                padding: 0;
                text-align: left;
            }
        """)
        layout.addWidget(title_label)
        
        layout.addStretch()
        
        # 搜索框
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索素材...")
        self.search_input.setFixedWidth(280)
        self.search_input.textChanged.connect(self.on_search)
        self.search_input.returnPressed.connect(self.on_search_enter)
        layout.addWidget(self.search_input)
        
        # 筛选按钮
        self.filter_btn = QToolButton()
        self.filter_btn.setText("筛选")
        self.filter_btn.setIcon(QIcon.fromTheme("filter"))
        self.filter_btn.setPopupMode(QToolButton.InstantPopup)
        self.filter_btn.setStyleSheet("""
            QToolButton {
                padding: 8px 16px;
                background: #f3f4f6;
                border: none;
                border-radius: 6px;
                font-size: 13px;
            }
            QToolButton:hover {
                background: #e5e7eb;
            }
        """)
        self.create_filter_menu()
        layout.addWidget(self.filter_btn)
        
        # 排序按钮
        self.sort_btn = QToolButton()
        self.sort_btn.setText("排序")
        self.sort_btn.setIcon(QIcon.fromTheme("view-sort"))
        self.sort_btn.setPopupMode(QToolButton.InstantPopup)
        self.sort_btn.setStyleSheet("""
            QToolButton {
                padding: 8px 16px;
                background: #f3f4f6;
                border: none;
                border-radius: 6px;
                font-size: 13px;
            }
            QToolButton:hover {
                background: #e5e7eb;
            }
        """)
        self.create_sort_menu()
        layout.addWidget(self.sort_btn)
        
        # 视图切换按钮
        view_layout = QHBoxLayout()
        view_layout.setSpacing(4)
        
        self.grid_view_btn = QPushButton("▦")
        self.grid_view_btn.setCheckable(True)
        self.grid_view_btn.setChecked(True)
        self.grid_view_btn.setFixedSize(36, 36)
        self.grid_view_btn.setStyleSheet("""
            QPushButton {
                background: #3b82f6;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 16px;
            }
            QPushButton:checked {
                background: #2563eb;
            }
        """)
        view_layout.addWidget(self.grid_view_btn)
        
        self.list_view_btn = QPushButton("☰")
        self.list_view_btn.setCheckable(True)
        self.list_view_btn.setFixedSize(36, 36)
        self.list_view_btn.setStyleSheet("""
            QPushButton {
                background: #f3f4f6;
                color: #374151;
                border: none;
                border-radius: 6px;
                font-size: 16px;
            }
            QPushButton:checked {
                background: #2563eb;
                color: white;
            }
        """)
        view_layout.addWidget(self.list_view_btn)
        
        layout.addLayout(view_layout)
        
        # 连接视图切换按钮
        self.grid_view_btn.clicked.connect(lambda: self.on_view_changed('grid'))
        self.list_view_btn.clicked.connect(lambda: self.on_view_changed('list'))
        
        # 导入按钮
        self.import_btn = QPushButton("+ 导入文件夹")
        self.import_btn.setStyleSheet("""
            QPushButton {
                padding: 8px 20px;
                background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%);
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 13px;
                font-weight: 500;
            }
            QPushButton:hover {
                background: linear-gradient(135deg, #2563eb 0%, #1e40af 100%);
            }
        """)
        self.import_btn.clicked.connect(self.on_import_folder)
        layout.addWidget(self.import_btn)
        
        # 设置整体样式
        self.setStyleSheet("""
            QWidget {
                background: white;
                border-bottom: 1px solid #e5e7eb;
            }
            QLineEdit {
                padding: 8px 12px;
                border: 1px solid #d1d5db;
                border-radius: 6px;
                font-size: 13px;
                background: #f9fafb;
            }
            QLineEdit:focus {
                border-color: #3b82f6;
                background: white;
                outline: none;
            }
        """)
    
    def create_filter_menu(self):
        """创建筛选菜单"""
        menu = QMenu(self)
        
        all_action = QAction("全部类型", self)
        all_action.triggered.connect(lambda: self.filter_triggered.emit('all'))
        menu.addAction(all_action)
        
        menu.addSeparator()
        
        image_action = QAction("🖼️ 图片", self)
        image_action.triggered.connect(lambda: self.filter_triggered.emit('image'))
        menu.addAction(image_action)
        
        video_action = QAction("🎬 视频", self)
        video_action.triggered.connect(lambda: self.filter_triggered.emit('video'))
        menu.addAction(video_action)
        
        audio_action = QAction("🎵 音频", self)
        audio_action.triggered.connect(lambda: self.filter_triggered.emit('audio'))
        menu.addAction(audio_action)
        
        doc_action = QAction("📄 文档", self)
        doc_action.triggered.connect(lambda: self.filter_triggered.emit('document'))
        menu.addAction(doc_action)
        
        menu.addSeparator()
        
        favorite_action = QAction("⭐ 收藏", self)
        favorite_action.triggered.connect(lambda: self.filter_triggered.emit('favorite'))
        menu.addAction(favorite_action)
        
        self.filter_btn.setMenu(menu)
    
    def create_sort_menu(self):
        """创建排序菜单"""
        menu = QMenu(self)
        
        date_action = QAction("按添加时间", self)
        date_action.triggered.connect(lambda: self.sort_triggered.emit('date'))
        menu.addAction(date_action)
        
        name_action = QAction("按文件名", self)
        name_action.triggered.connect(lambda: self.sort_triggered.emit('name'))
        menu.addAction(name_action)
        
        size_action = QAction("按文件大小", self)
        size_action.triggered.connect(lambda: self.sort_triggered.emit('size'))
        menu.addAction(size_action)
        
        type_action = QAction("按类型", self)
        type_action.triggered.connect(lambda: self.sort_triggered.emit('type'))
        menu.addAction(type_action)
        
        rating_action = QAction("按评分", self)
        rating_action.triggered.connect(lambda: self.sort_triggered.emit('rating'))
        menu.addAction(rating_action)
        
        self.sort_btn.setMenu(menu)
    
    def on_search(self):
        """搜索输入变化"""
        query = self.search_input.text().strip()
        if len(query) >= 2 or len(query) == 0:
            self.search_triggered.emit(query)
    
    def on_search_enter(self):
        """按回车搜索"""
        query = self.search_input.text().strip()
        self.search_triggered.emit(query)
    
    def on_import_folder(self):
        """导入文件夹"""
        folder_path = QFileDialog.getExistingDirectory(
            self, "选择素材文件夹", "", QFileDialog.ShowDirsOnly
        )
        if folder_path:
            self.import_folder_triggered.emit(folder_path)
    
    def on_view_changed(self, view_mode: str):
        """视图切换"""
        if view_mode == 'grid':
            self.grid_view_btn.setChecked(True)
            self.list_view_btn.setChecked(False)
            self.grid_view_btn.setStyleSheet("""
                QPushButton {
                    background: #3b82f6;
                    color: white;
                    border: none;
                    border-radius: 6px;
                    font-size: 16px;
                }
                QPushButton:checked {
                    background: #2563eb;
                }
            """)
            self.list_view_btn.setStyleSheet("""
                QPushButton {
                    background: #f3f4f6;
                    color: #374151;
                    border: none;
                    border-radius: 6px;
                    font-size: 16px;
                }
                QPushButton:checked {
                    background: #2563eb;
                    color: white;
                }
            """)
        else:
            self.grid_view_btn.setChecked(False)
            self.list_view_btn.setChecked(True)
            self.grid_view_btn.setStyleSheet("""
                QPushButton {
                    background: #f3f4f6;
                    color: #374151;
                    border: none;
                    border-radius: 6px;
                    font-size: 16px;
                }
                QPushButton:checked {
                    background: #2563eb;
                    color: white;
                }
            """)
            self.list_view_btn.setStyleSheet("""
                QPushButton {
                    background: #3b82f6;
                    color: white;
                    border: none;
                    border-radius: 6px;
                    font-size: 16px;
                }
                QPushButton:checked {
                    background: #2563eb;
                }
            """)
        
        self.view_changed.emit(view_mode)
