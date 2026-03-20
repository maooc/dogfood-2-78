# -*- coding: utf-8 -*-
"""
状态栏
"""

from PySide6.QtWidgets import QStatusBar, QLabel, QProgressBar, QWidget, QHBoxLayout
from PySide6.QtCore import Qt


class StatusBar(QStatusBar):
    """自定义状态栏"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._setup_style()
    
    def _setup_ui(self):
        """设置UI"""
        # 消息标签
        self.message_label = QLabel("就绪")
        self.addWidget(self.message_label, 1)
        
        # 统计信息
        self.stats_label = QLabel("")
        self.addPermanentWidget(self.stats_label)
        
        # 进度条容器
        self.progress_container = QWidget()
        progress_layout = QHBoxLayout(self.progress_container)
        progress_layout.setContentsMargins(0, 0, 0, 0)
        progress_layout.setSpacing(8)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(200)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%v/%m")
        progress_layout.addWidget(self.progress_bar)
        
        self.addPermanentWidget(self.progress_container)
        self.progress_container.hide()
    
    def _setup_style(self):
        """设置样式"""
        self.setStyleSheet("""
            QStatusBar {
                background-color: #111827;
                color: #9CA3AF;
                border-top: 1px solid #374151;
                padding: 4px 16px;
                min-height: 28px;
            }
            
            QLabel {
                color: #9CA3AF;
                font-size: 12px;
            }
            
            QProgressBar {
                background-color: #374151;
                border: none;
                border-radius: 3px;
                height: 16px;
                text-align: center;
            }
            
            QProgressBar::chunk {
                background-color: #6366F1;
                border-radius: 3px;
            }
        """)
    
    def show_message(self, message: str, timeout: int = 0):
        """显示消息"""
        self.message_label.setText(message)
    
    def show_progress(self, show: bool):
        """显示/隐藏进度条"""
        self.progress_container.setVisible(show)
    
    def set_progress_range(self, minimum: int, maximum: int):
        """设置进度范围"""
        self.progress_bar.setRange(minimum, maximum)
    
    def set_progress_value(self, value: int):
        """设置进度值"""
        self.progress_bar.setValue(value)
    
    def update_statistics(self, stats: dict):
        """更新统计信息"""
        total = stats.get('total_assets', 0)
        folders = stats.get('folder_count', 0)
        tags = stats.get('tag_count', 0)
        
        # 格式化大小
        size = stats.get('total_size', 0)
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024.0:
                size_str = f"{size:.1f} {unit}"
                break
            size /= 1024.0
        else:
            size_str = f"{size:.1f} PB"
        
        self.stats_label.setText(f"{total} 素材 | {folders} 文件夹 | {tags} 标签 | {size_str}")
