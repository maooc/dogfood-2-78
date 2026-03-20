import os
from datetime import datetime
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
                               QTextEdit, QScrollArea, QFrame, QLineEdit, QCompleter)
from PySide6.QtCore import Signal, Qt, QUrl
from PySide6.QtGui import QPixmap, QDesktopServices, QFont

from ..utils.file_utils import format_file_size

class StarRating(QWidget):
    """星级评分组件"""
    rating_changed = Signal(int)
    
    def __init__(self, max_stars=5, parent=None):
        super().__init__(parent)
        self.max_stars = max_stars
        self.rating = 0
        self.buttons = []
        self.init_ui()
    
    def init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        
        for i in range(self.max_stars):
            btn = QPushButton("☆")
            btn.setFixedSize(24, 24)
            btn.setCheckable(True)
            btn.setStyleSheet("""
                QPushButton {
                    border: none;
                    font-size: 18px;
                    color: #fbbf24;
                    background: transparent;
                }
                QPushButton:hover {
                    color: #f59e0b;
                }
            """)
            btn.clicked.connect(lambda checked, idx=i: self.set_rating(idx + 1))
            self.buttons.append(btn)
            layout.addWidget(btn)
        
        layout.addStretch()
    
    def set_rating(self, rating):
        """设置评分"""
        self.rating = rating
        for i, btn in enumerate(self.buttons):
            if i < rating:
                btn.setText("★")
            else:
                btn.setText("☆")
        self.rating_changed.emit(rating)
    
    def get_rating(self):
        """获取当前评分"""
        return self.rating

class RightPanel(QWidget):
    """右侧详情面板"""
    rating_changed = Signal(int, int)
    favorite_changed = Signal(int, bool)
    tags_updated = Signal(int, list)
    notes_updated = Signal(int, str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.material = None
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(20, 20, 20, 20)
        content_layout.setSpacing(20)
        
        # 预览区域
        content_layout.addWidget(self.create_preview_section())
        
        # 基本信息
        content_layout.addWidget(self.create_info_section())
        
        # 评分和收藏
        content_layout.addWidget(self.create_rating_section())
        
        # 标签
        content_layout.addWidget(self.create_tags_section())
        
        # 备注
        content_layout.addWidget(self.create_notes_section())
        
        # 操作按钮
        content_layout.addWidget(self.create_actions_section())
        
        content_layout.addStretch()
        
        scroll.setWidget(content)
        layout.addWidget(scroll)
        
        # 样式
        self.setStyleSheet("""
            QWidget {
                background: white;
                border-left: 1px solid #e2e8f0;
            }
            QScrollArea {
                border: none;
            }
        """)
        
        # 默认隐藏（无选择时）
        self.hide()
    
    def create_preview_section(self):
        """创建预览区域"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        
        # 标题
        title = QLabel("预览")
        title.setFont(QFont("", 12, QFont.Bold))
        title.setStyleSheet("color: #1e293b;")
        layout.addWidget(title)
        
        # 预览图片容器
        self.preview_container = QFrame()
        self.preview_container.setFixedHeight(200)
        self.preview_container.setStyleSheet("""
            QFrame {
                background: #f1f5f9;
                border-radius: 8px;
            }
        """)
        
        preview_layout = QVBoxLayout(self.preview_container)
        preview_layout.setContentsMargins(0, 0, 0, 0)
        
        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setStyleSheet("font-size: 64px; color: #94a3b8;")
        preview_layout.addWidget(self.preview_label)
        
        layout.addWidget(self.preview_container)
        
        return widget
    
    def create_info_section(self):
        """创建基本信息区域"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        
        # 标题
        title = QLabel("基本信息")
        title.setFont(QFont("", 12, QFont.Bold))
        title.setStyleSheet("color: #1e293b;")
        layout.addWidget(title)
        
        # 信息表单
        info_widget = QWidget()
        info_layout = QVBoxLayout(info_widget)
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(8)
        
        self.info_labels = {}
        info_items = [
            ('name', '文件名'),
            ('type', '类型'),
            ('extension', '扩展名'),
            ('size', '大小'),
            ('path', '路径'),
            ('created', '创建时间'),
            ('dimension', '尺寸'),
            ('duration', '时长'),
            ('bitrate', '比特率'),
            ('samplerate', '采样率'),
            ('channels', '声道'),
            ('pages', '页数'),
            ('author', '作者'),
            ('title', '标题'),
            ('album', '专辑'),
            ('genre', '流派'),
        ]
        
        for key, label in info_items:
            item_layout = QHBoxLayout()
            item_layout.setContentsMargins(0, 0, 0, 0)
            item_layout.setSpacing(8)
            
            label_widget = QLabel(f"{label}:")
            label_widget.setFixedWidth(60)
            label_widget.setStyleSheet("color: #64748b; font-size: 12px;")
            item_layout.addWidget(label_widget)
            
            value_widget = QLabel()
            value_widget.setStyleSheet("color: #334155; font-size: 12px;")
            value_widget.setWordWrap(True)
            item_layout.addWidget(value_widget, 1)
            
            info_layout.addLayout(item_layout)
            self.info_labels[key] = value_widget
        
        layout.addWidget(info_widget)
        
        return widget
    
    def create_rating_section(self):
        """创建评分收藏区域"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        
        # 标题
        title = QLabel("评分与收藏")
        title.setFont(QFont("", 12, QFont.Bold))
        title.setStyleSheet("color: #1e293b;")
        layout.addWidget(title)
        
        # 评分
        rating_layout = QHBoxLayout()
        rating_layout.setContentsMargins(0, 0, 0, 0)
        rating_layout.setSpacing(8)
        
        rating_label = QLabel("评分:")
        rating_label.setStyleSheet("color: #64748b; font-size: 12px;")
        rating_layout.addWidget(rating_label)
        
        self.star_rating = StarRating()
        self.star_rating.rating_changed.connect(self.on_rating_changed)
        rating_layout.addWidget(self.star_rating)
        
        layout.addLayout(rating_layout)
        
        # 收藏按钮
        self.favorite_btn = QPushButton("☆ 添加到收藏")
        self.favorite_btn.setCheckable(True)
        self.favorite_btn.setStyleSheet("""
            QPushButton {
                padding: 8px 16px;
                background: #fef3c7;
                color: #d97706;
                border: none;
                border-radius: 6px;
                font-size: 13px;
                text-align: left;
            }
            QPushButton:checked {
                background: #fbbf24;
                color: white;
            }
            QPushButton:hover {
                background: #fcd34d;
            }
        """)
        self.favorite_btn.clicked.connect(self.on_favorite_toggled)
        layout.addWidget(self.favorite_btn)
        
        return widget
    
    def create_tags_section(self):
        """创建标签区域"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        
        # 标题
        title = QLabel("标签")
        title.setFont(QFont("", 12, QFont.Bold))
        title.setStyleSheet("color: #1e293b;")
        layout.addWidget(title)
        
        # 标签输入
        self.tag_input = QLineEdit()
        self.tag_input.setPlaceholderText("输入标签并按回车添加...")
        self.tag_input.returnPressed.connect(self.on_add_tag)
        self.tag_input.setStyleSheet("""
            QLineEdit {
                padding: 8px 12px;
                border: 1px solid #d1d5db;
                border-radius: 6px;
                font-size: 13px;
            }
            QLineEdit:focus {
                border-color: #3b82f6;
                outline: none;
            }
        """)
        layout.addWidget(self.tag_input)
        
        # 标签容器
        self.tags_container = QWidget()
        self.tags_layout = QHBoxLayout(self.tags_container)
        self.tags_layout.setContentsMargins(0, 8, 0, 0)
        self.tags_layout.setSpacing(6)
        self.tags_layout.setAlignment(Qt.AlignLeft)
        layout.addWidget(self.tags_container)
        
        return widget
    
    def create_notes_section(self):
        """创建备注区域"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        
        # 标题
        title = QLabel("备注")
        title.setFont(QFont("", 12, QFont.Bold))
        title.setStyleSheet("color: #1e293b;")
        layout.addWidget(title)
        
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("添加备注...")
        self.notes_edit.setFixedHeight(100)
        self.notes_edit.setStyleSheet("""
            QTextEdit {
                padding: 8px 12px;
                border: 1px solid #d1d5db;
                border-radius: 6px;
                font-size: 13px;
                line-height: 1.5;
            }
            QTextEdit:focus {
                border-color: #3b82f6;
                outline: none;
            }
        """)
        self.notes_edit.textChanged.connect(self.on_notes_changed)
        layout.addWidget(self.notes_edit)
        
        return widget
    
    def create_actions_section(self):
        """创建操作按钮区域"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # 打开文件
        self.open_btn = QPushButton("📂 打开文件")
        self.open_btn.clicked.connect(self.on_open_file)
        self.open_btn.setStyleSheet("""
            QPushButton {
                padding: 10px 16px;
                background: #3b82f6;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 13px;
                font-weight: 500;
            }
            QPushButton:hover {
                background: #2563eb;
            }
        """)
        layout.addWidget(self.open_btn)
        
        # 打开文件夹
        self.open_folder_btn = QPushButton("📁 打开所在文件夹")
        self.open_folder_btn.clicked.connect(self.on_open_folder)
        self.open_folder_btn.setStyleSheet("""
            QPushButton {
                padding: 10px 16px;
                background: #f1f5f9;
                color: #334155;
                border: none;
                border-radius: 6px;
                font-size: 13px;
            }
            QPushButton:hover {
                background: #e2e8f0;
            }
        """)
        layout.addWidget(self.open_folder_btn)
        
        return widget
    
    def set_material(self, material: dict):
        """设置当前显示的素材"""
        self.material = material
        self.show()
        
        # 更新预览
        self.update_preview()
        
        # 更新基本信息
        self.update_info()
        
        # 更新评分
        self.star_rating.set_rating(material.get('rating', 0))
        
        # 更新收藏状态
        self.favorite_btn.setChecked(material.get('is_favorite', False))
        if material.get('is_favorite'):
            self.favorite_btn.setText("★ 已收藏")
        else:
            self.favorite_btn.setText("☆ 添加到收藏")
        
        # 更新标签
        self.update_tags()
        
        # 更新备注
        self.notes_edit.setPlainText(material.get('notes', ''))
    
    def update_preview(self):
        """更新预览"""
        if not self.material:
            return
        
        file_type = self.material.get('file_type', '')
        icons = {
            'image': '🖼️',
            'video': '🎬',
            'audio': '🎵',
            'document': '📄'
        }
        
        # 尝试加载缩略图
        thumb_path = self.material.get('thumbnail_path', '')
        if thumb_path and os.path.exists(thumb_path):
            pixmap = QPixmap(thumb_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(
                    self.preview_container.width() - 20,
                    self.preview_container.height() - 20,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
                self.preview_label.setPixmap(scaled_pixmap)
                return
        
        # 使用默认图标
        self.preview_label.setText(icons.get(file_type, '📁'))
    
    def update_info(self):
        """更新基本信息"""
        if not self.material:
            return
        
        self.info_labels['name'].setText(self.material.get('file_name', '-'))
        self.info_labels['type'].setText(self.get_type_name(self.material.get('file_type', '-')))
        self.info_labels['extension'].setText(self.material.get('file_extension', '-').strip('.'))
        self.info_labels['size'].setText(format_file_size(self.material.get('file_size', 0)))
        self.info_labels['path'].setText(self.material.get('file_path', '-'))
        
        created_at = self.material.get('created_at', '')
        if created_at:
            dt = datetime.fromisoformat(created_at)
            self.info_labels['created'].setText(dt.strftime('%Y-%m-%d %H:%M'))
        else:
            self.info_labels['created'].setText('-')
        
        width = self.material.get('width')
        height = self.material.get('height')
        if width and height:
            self.info_labels['dimension'].setText(f"{width} x {height}")
        else:
            self.info_labels['dimension'].setText('-')
        
        # 时长
        duration = self.material.get('duration')
        if duration:
            self.info_labels['duration'].setText(self.format_duration(duration))
        else:
            self.info_labels['duration'].setText('-')
        
        # 比特率
        bitrate = self.material.get('bitrate')
        if bitrate:
            self.info_labels['bitrate'].setText(f"{int(bitrate/1000)} kbps")
        else:
            self.info_labels['bitrate'].setText('-')
        
        # 采样率
        samplerate = self.material.get('sample_rate')
        if samplerate:
            self.info_labels['samplerate'].setText(f"{samplerate} Hz")
        else:
            self.info_labels['samplerate'].setText('-')
        
        # 声道
        channels = self.material.get('channels')
        if channels:
            self.info_labels['channels'].setText(str(channels))
        else:
            self.info_labels['channels'].setText('-')
        
        # 页数
        pages = self.material.get('page_count')
        if pages:
            self.info_labels['pages'].setText(str(pages))
        else:
            self.info_labels['pages'].setText('-')
        
        # 作者/艺术家
        author = self.material.get('author') or self.material.get('artist', '')
        self.info_labels['author'].setText(author if author else '-')
        
        # 标题
        title = self.material.get('title')
        self.info_labels['title'].setText(title if title else '-')
        
        # 专辑
        album = self.material.get('album')
        self.info_labels['album'].setText(album if album else '-')
        
        # 流派
        genre = self.material.get('genre')
        self.info_labels['genre'].setText(genre if genre else '-')
    
    def get_type_name(self, file_type: str) -> str:
        """获取类型名称"""
        type_names = {
            'image': '图片',
            'video': '视频',
            'audio': '音频',
            'document': '文档',
            'other': '其他'
        }
        return type_names.get(file_type, file_type)
    
    def format_duration(self, seconds: float) -> str:
        """格式化时长显示"""
        if seconds < 60:
            return f"{int(seconds)} 秒"
        elif seconds < 3600:
            minutes = int(seconds // 60)
            secs = int(seconds % 60)
            return f"{minutes}:{secs:02d}"
        else:
            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            secs = int(seconds % 60)
            return f"{hours}:{minutes:02d}:{secs:02d}"
    
    def update_tags(self):
        """更新标签显示"""
        # 清除旧标签
        for i in reversed(range(self.tags_layout.count())):
            item = self.tags_layout.itemAt(i)
            if item and item.widget():
                item.widget().setParent(None)
        
        # 添加新标签
        tags = self.material.get('tags', '').split(',') if self.material.get('tags') else []
        for tag in tags:
            if not tag.strip():
                continue
            
            tag_widget = QPushButton(f"× {tag}")
            tag_widget.setFixedHeight(24)
            tag_widget.setStyleSheet("""
                QPushButton {
                    padding: 0 8px;
                    background: #dbeafe;
                    color: #1d4ed8;
                    border: none;
                    border-radius: 4px;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background: #bfdbfe;
                }
            """)
            tag_widget.clicked.connect(lambda checked, t=tag: self.on_remove_tag(t))
            self.tags_layout.addWidget(tag_widget)
    
    def on_rating_changed(self, rating):
        """评分变更"""
        if self.material:
            self.rating_changed.emit(self.material.get('id'), rating)
    
    def on_favorite_toggled(self, checked):
        """收藏状态变更"""
        if checked:
            self.favorite_btn.setText("★ 已收藏")
        else:
            self.favorite_btn.setText("☆ 添加到收藏")
        
        if self.material:
            self.favorite_changed.emit(self.material.get('id'), checked)
    
    def on_add_tag(self):
        """添加标签"""
        tag = self.tag_input.text().strip()
        if not tag or not self.material:
            return
        
        # 添加到素材
        current_tags = self.material.get('tags', '').split(',') if self.material.get('tags') else []
        if tag not in current_tags:
            current_tags.append(tag)
            self.material['tags'] = ','.join(current_tags)
            self.update_tags()
            self.tags_updated.emit(self.material.get('id'), current_tags)
        
        self.tag_input.clear()
    
    def on_remove_tag(self, tag):
        """移除标签"""
        if not self.material:
            return
        
        current_tags = self.material.get('tags', '').split(',') if self.material.get('tags') else []
        if tag in current_tags:
            current_tags.remove(tag)
            self.material['tags'] = ','.join(current_tags)
            self.update_tags()
            self.tags_updated.emit(self.material.get('id'), current_tags)
    
    def on_open_file(self):
        """打开文件"""
        if self.material and self.material.get('file_path'):
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.material['file_path']))
    
    def on_open_folder(self):
        """打开所在文件夹"""
        if self.material and self.material.get('file_path'):
            folder_path = os.path.dirname(self.material['file_path'])
            QDesktopServices.openUrl(QUrl.fromLocalFile(folder_path))
    
    def on_notes_changed(self):
        """备注内容变更"""
        if self.material:
            notes = self.notes_edit.toPlainText()
            self.material['notes'] = notes
            self.notes_updated.emit(self.material.get('id'), notes)
