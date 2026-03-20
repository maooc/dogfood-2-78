from PySide6.QtWidgets import (QWidget, QVBoxLayout, QTreeWidget, QTreeWidgetItem,
                               QPushButton, QScrollArea, QFrame, QHBoxLayout, QLabel)
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QIcon, QFont

class LeftPanel(QWidget):
    """左侧导航面板"""
    category_selected = Signal(str)
    folder_selected = Signal(int)
    tag_selected = Signal(int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.NoFrame)
        
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(12, 16, 12, 16)
        scroll_layout.setSpacing(20)
        
        # 分类浏览
        scroll_layout.addWidget(self.create_category_section())
        
        # 文件夹
        scroll_layout.addWidget(self.create_folder_section())
        
        # 标签
        scroll_layout.addWidget(self.create_tag_section())
        
        scroll_layout.addStretch()
        
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)
        
        # 样式
        self.setStyleSheet("""
            QWidget {
                background: #f8fafc;
                border-right: 1px solid #e2e8f0;
            }
            QScrollArea {
                border: none;
            }
        """)
    
    def create_category_section(self):
        """创��分类浏览区域"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # 标题
        title = QLabel("分类浏览")
        title.setFont(QFont("", 12, QFont.Bold))
        title.setStyleSheet("color: #1e293b; padding: 4px 0;")
        layout.addWidget(title)
        
        # 分类按钮
        categories = [
            ('all', '📁 全部素材', '#3b82f6'),
            ('image', '🖼️ 图片', '#10b981'),
            ('video', '🎬 视频', '#f59e0b'),
            ('audio', '🎵 音频', '#8b5cf6'),
            ('document', '📄 文档', '#ec4899'),
            ('favorite', '⭐ 收藏', '#ef4444'),
        ]
        
        for cat_id, label, color in categories:
            btn = QPushButton(label)
            btn.setFixedHeight(36)
            btn.setStyleSheet(f"""
                QPushButton {{
                    text-align: left;
                    padding: 0 12px;
                    border: none;
                    border-radius: 6px;
                    font-size: 13px;
                    color: #475569;
                    background: transparent;
                }}
                QPushButton:hover {{
                    background: #e2e8f0;
                    color: #1e293b;
                }}
                QPushButton:pressed {{
                    background: {color}20;
                    color: {color};
                }}
            """)
            btn.clicked.connect(lambda checked, c=cat_id: self.category_selected.emit(c))
            layout.addWidget(btn)
        
        return widget
    
    def create_folder_section(self):
        """创建文件夹区域"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # 标题行
        title_layout = QHBoxLayout()
        title_layout.setContentsMargins(0, 0, 0, 0)
        
        title = QLabel("文件夹")
        title.setFont(QFont("", 12, QFont.Bold))
        title.setStyleSheet("color: #1e293b; padding: 4px 0;")
        title_layout.addWidget(title)
        
        title_layout.addStretch()
        
        add_btn = QPushButton("+")
        add_btn.setFixedSize(24, 24)
        add_btn.setStyleSheet("""
            QPushButton {
                border: none;
                border-radius: 4px;
                color: #64748b;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #e2e8f0;
                color: #1e293b;
            }
        """)
        title_layout.addWidget(add_btn)
        
        layout.addLayout(title_layout)
        
        # 文件夹树
        self.folder_tree = QTreeWidget()
        self.folder_tree.setHeaderHidden(True)
        self.folder_tree.setRootIsDecorated(False)
        self.folder_tree.setFrameShape(QFrame.NoFrame)
        self.folder_tree.setStyleSheet("""
            QTreeWidget {
                background: transparent;
                border: none;
                font-size: 13px;
            }
            QTreeWidget::item {
                height: 32px;
                padding-left: 4px;
            }
            QTreeWidget::item:hover {
                background: #e2e8f0;
            }
            QTreeWidget::item:selected {
                background: #3b82f6;
                color: white;
                border-radius: 4px;
            }
        """)
        self.folder_tree.itemClicked.connect(self.on_folder_clicked)
        
        layout.addWidget(self.folder_tree)
        
        return widget
    
    def create_tag_section(self):
        """创建标签区域"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # 标题行
        title_layout = QHBoxLayout()
        title_layout.setContentsMargins(0, 0, 0, 0)
        
        title = QLabel("标签")
        title.setFont(QFont("", 12, QFont.Bold))
        title.setStyleSheet("color: #1e293b; padding: 4px 0;")
        title_layout.addWidget(title)
        
        title_layout.addStretch()
        
        add_btn = QPushButton("+")
        add_btn.setFixedSize(24, 24)
        add_btn.setStyleSheet("""
            QPushButton {
                border: none;
                border-radius: 4px;
                color: #64748b;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #e2e8f0;
                color: #1e293b;
            }
        """)
        title_layout.addWidget(add_btn)
        
        layout.addLayout(title_layout)
        
        # 标签容器
        self.tag_container = QWidget()
        self.tag_layout = QVBoxLayout(self.tag_container)
        self.tag_layout.setContentsMargins(0, 4, 0, 0)
        self.tag_layout.setSpacing(6)
        
        layout.addWidget(self.tag_container)
        
        return widget
    
    def set_folders(self, folders: list):
        """设置文件夹列表"""
        self.folder_tree.clear()
        
        for folder in folders:
            item = QTreeWidgetItem(self.folder_tree)
            item.setText(0, f"📂 {folder['name']}")
            item.setData(0, Qt.UserRole, folder['id'])
            self.folder_tree.addTopLevelItem(item)
    
    def set_tags(self, tags: list):
        """设置标签列表"""
        # 清除旧标签
        for i in reversed(range(self.tag_layout.count())):
            self.tag_layout.itemAt(i).widget().setParent(None)
        
        # 添加新标签
        for tag in tags:
            btn = QPushButton(f"● {tag['name']}")
            btn.setFixedHeight(28)
            btn.setStyleSheet(f"""
                QPushButton {{
                    text-align: left;
                    padding: 0 10px;
                    border: none;
                    border-radius: 4px;
                    font-size: 12px;
                    color: {tag['color']};
                    background: {tag['color']}15;
                }}
                QPushButton:hover {{
                    background: {tag['color']}30;
                }}
            """)
            btn.clicked.connect(lambda checked, t=tag['id']: self.tag_selected.emit(t))
            self.tag_layout.addWidget(btn)
    
    def on_folder_clicked(self, item, column):
        """文件夹点击事件"""
        folder_id = item.data(0, Qt.UserRole)
        self.folder_selected.emit(folder_id)
