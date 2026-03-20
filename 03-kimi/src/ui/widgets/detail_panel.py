# -*- coding: utf-8 -*-
"""
右侧详情面板
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QTextEdit, QPushButton, QScrollArea, QFrame, QSizePolicy,
    QGridLayout, QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap, QFont

from src.models.asset import Asset
from src.database import get_db
from typing import List, Optional


class TagInputWidget(QFrame):
    """标签输入组件"""
    
    tags_changed = Signal(list)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._tags: List[str] = []
        self._setup_ui()
    
    def _setup_ui(self):
        """设置UI"""
        self.setFrameShape(QFrame.Shape.NoFrame)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # 标签显示区域
        self.tags_container = QWidget()
        self.tags_layout = QHBoxLayout(self.tags_container)
        self.tags_layout.setContentsMargins(0, 0, 0, 0)
        self.tags_layout.setSpacing(6)
        self.tags_layout.addStretch()
        layout.addWidget(self.tags_container)
        
        # 输入框
        self.input = QLineEdit()
        self.input.setPlaceholderText("添加标签，按回车确认")
        self.input.returnPressed.connect(self._add_tag)
        layout.addWidget(self.input)
    
    def set_tags(self, tags: List[str]):
        """设置标签"""
        self._tags = list(tags)
        self._refresh_tags()
    
    def _refresh_tags(self):
        """刷新标签显示"""
        # 清除旧标签
        while self.tags_layout.count() > 1:  # 保留stretch
            item = self.tags_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # 添加标签
        for tag in self._tags:
            tag_btn = QPushButton(f"{tag} ×")
            tag_btn.setStyleSheet("""
                QPushButton {
                    background-color: #374151;
                    border: 1px solid #4B5563;
                    border-radius: 12px;
                    padding: 4px 10px;
                    color: #D1D5DB;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #EF4444;
                    border-color: #EF4444;
                    color: #FFFFFF;
                }
            """)
            tag_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            tag_btn.clicked.connect(lambda checked, t=tag: self._remove_tag(t))
            self.tags_layout.insertWidget(self.tags_layout.count() - 1, tag_btn)
    
    def _add_tag(self):
        """添加标签"""
        tag = self.input.text().strip()
        if tag and tag not in self._tags:
            self._tags.append(tag)
            self._refresh_tags()
            self.tags_changed.emit(self._tags)
        self.input.clear()
    
    def _remove_tag(self, tag: str):
        """移除标签"""
        if tag in self._tags:
            self._tags.remove(tag)
            self._refresh_tags()
            self.tags_changed.emit(self._tags)


class RatingWidget(QWidget):
    """评分组件"""
    
    rating_changed = Signal(int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._rating = 0
        self._setup_ui()
    
    def _setup_ui(self):
        """设置UI"""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        
        self.star_buttons = []
        for i in range(5):
            btn = QPushButton("☆")
            btn.setFixedSize(28, 28)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    border: none;
                    color: #4B5563;
                    font-size: 20px;
                }
                QPushButton:hover {
                    color: #FBBF24;
                }
            """)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked, r=i+1: self._set_rating(r))
            layout.addWidget(btn)
            self.star_buttons.append(btn)
        
        layout.addStretch()
    
    def set_rating(self, rating: int):
        """设置评分"""
        self._rating = rating
        self._update_stars()
    
    def _set_rating(self, rating: int):
        """设置评分（内部）"""
        if rating == self._rating:
            rating = 0
        self._rating = rating
        self._update_stars()
        self.rating_changed.emit(rating)
    
    def _update_stars(self):
        """更新星星显示"""
        for i, btn in enumerate(self.star_buttons):
            if i < self._rating:
                btn.setText("★")
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: transparent;
                        border: none;
                        color: #FBBF24;
                        font-size: 20px;
                    }
                    QPushButton:hover {
                        color: #F59E0B;
                    }
                """)
            else:
                btn.setText("☆")
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: transparent;
                        border: none;
                        color: #4B5563;
                        font-size: 20px;
                    }
                    QPushButton:hover {
                        color: #FBBF24;
                    }
                """)


class DetailPanel(QScrollArea):
    """右侧详情面板"""
    
    tags_changed = Signal(int, list)  # asset_id, tags
    rating_changed = Signal(int, int)  # asset_id, rating
    description_changed = Signal(int, str)  # asset_id, description
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._asset: Optional[Asset] = None
        self._assets: List[Asset] = []
        
        self._setup_ui()
        self._setup_style()
        self._show_empty_state()
    
    def _setup_ui(self):
        """设置UI"""
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFrameShape(QFrame.Shape.NoFrame)
        
        # 内容容器
        self.content = QWidget()
        self.setWidget(self.content)
        
        self.layout = QVBoxLayout(self.content)
        self.layout.setContentsMargins(16, 16, 16, 16)
        self.layout.setSpacing(16)
    
    def _setup_style(self):
        """设置样式"""
        self.setStyleSheet("""
            QScrollArea {
                background-color: #111827;
                border-left: 1px solid #374151;
            }
            
            QWidget {
                background-color: #111827;
            }
            
            QLabel {
                color: #D1D5DB;
                font-size: 13px;
            }
            
            QLabel#sectionTitle {
                color: #6B7280;
                font-size: 11px;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }
            
            QLabel#valueLabel {
                color: #F9FAFB;
                font-size: 13px;
            }
            
            QLineEdit, QTextEdit {
                background-color: #1F2937;
                border: 1px solid #374151;
                border-radius: 6px;
                padding: 8px;
                color: #F9FAFB;
                font-size: 13px;
            }
            
            QLineEdit:focus, QTextEdit:focus {
                border-color: #6366F1;
            }
            
            QPushButton {
                background-color: #374151;
                border: 1px solid #4B5563;
                border-radius: 6px;
                padding: 8px 16px;
                color: #F9FAFB;
                font-size: 13px;
            }
            
            QPushButton:hover {
                background-color: #4B5563;
            }
            
            QPushButton#primaryBtn {
                background-color: #6366F1;
                border-color: #6366F1;
            }
            
            QPushButton#primaryBtn:hover {
                background-color: #4F46E5;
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
        """)
    
    def _clear_content(self):
        """清除内容"""
        while self.layout.count():
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
    
    def _show_empty_state(self):
        """显示空状态"""
        self._clear_content()
        
        empty_label = QLabel("选择一个素材\n查看详细信息")
        empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_label.setStyleSheet("""
            QLabel {
                color: #6B7280;
                font-size: 14px;
                padding: 50px 20px;
            }
        """)
        self.layout.addWidget(empty_label)
        self.layout.addStretch()
    
    def _show_multi_select_state(self, count: int):
        """显示多选状态"""
        self._clear_content()
        
        label = QLabel(f"已选择 {count} 个素材")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("""
            QLabel {
                color: #F9FAFB;
                font-size: 16px;
                font-weight: 500;
                padding: 30px 20px;
            }
        """)
        self.layout.addWidget(label)
        
        # 批量操作按钮
        batch_label = QLabel("批量操作")
        batch_label.setObjectName("sectionTitle")
        self.layout.addWidget(batch_label)
        
        add_tag_btn = QPushButton("添加标签")
        add_tag_btn.clicked.connect(self._batch_add_tags)
        self.layout.addWidget(add_tag_btn)
        
        set_rating_btn = QPushButton("设置评分")
        set_rating_btn.clicked.connect(self._batch_set_rating)
        self.layout.addWidget(set_rating_btn)
        
        favorite_btn = QPushButton("添加到收藏")
        favorite_btn.clicked.connect(self._batch_add_favorite)
        self.layout.addWidget(favorite_btn)
        
        self.layout.addStretch()
    
    def set_asset(self, asset: Asset):
        """显示单个素材详情"""
        self._asset = asset
        self._assets = [asset]
        self._build_detail_view()
    
    def set_assets(self, assets: List[Asset]):
        """显示多个素材"""
        self._assets = assets
        
        if len(assets) == 0:
            self._show_empty_state()
        elif len(assets) == 1:
            self._asset = assets[0]
            self._build_detail_view()
        else:
            self._show_multi_select_state(len(assets))
    
    def _build_detail_view(self):
        """构建详情视图"""
        self._clear_content()
        asset = self._asset
        
        if not asset:
            self._show_empty_state()
            return
        
        # ===== 预览区 =====
        preview_label = QLabel("预览")
        preview_label.setObjectName("sectionTitle")
        self.layout.addWidget(preview_label)
        
        self.preview = QLabel()
        self.preview.setFixedSize(280, 200)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setStyleSheet("""
            QLabel {
                background-color: #1F2937;
                border-radius: 8px;
            }
        """)
        self._load_preview()
        self.layout.addWidget(self.preview)
        
        # ===== 基本信息 =====
        info_label = QLabel("基本信息")
        info_label.setObjectName("sectionTitle")
        self.layout.addWidget(info_label)
        
        info_grid = QGridLayout()
        info_grid.setSpacing(8)
        
        # 文件名
        info_grid.addWidget(QLabel("文件名:"), 0, 0)
        name_value = QLabel(asset.name)
        name_value.setObjectName("valueLabel")
        name_value.setWordWrap(True)
        info_grid.addWidget(name_value, 0, 1)
        
        # 类型
        info_grid.addWidget(QLabel("类型:"), 1, 0)
        type_names = {
            'image': '图片',
            'video': '视频',
            'audio': '音频',
            'document': '文档',
            'unknown': '未知'
        }
        type_value = QLabel(type_names.get(asset.asset_type.value, '未知'))
        type_value.setObjectName("valueLabel")
        info_grid.addWidget(type_value, 1, 1)
        
        # 大小
        info_grid.addWidget(QLabel("大小:"), 2, 0)
        size_value = QLabel(asset.display_size)
        size_value.setObjectName("valueLabel")
        info_grid.addWidget(size_value, 2, 1)
        
        # 分辨率（图片/视频）
        if asset.width and asset.height:
            info_grid.addWidget(QLabel("分辨率:"), 3, 0)
            res_value = QLabel(asset.display_resolution)
            res_value.setObjectName("valueLabel")
            info_grid.addWidget(res_value, 3, 1)
        
        # 时长（音视频）
        if asset.duration:
            info_grid.addWidget(QLabel("时长:"), 4, 0)
            duration_value = QLabel(asset.display_duration)
            duration_value.setObjectName("valueLabel")
            info_grid.addWidget(duration_value, 4, 1)
        
        # 元数据信息（音频）
        if asset.asset_type.value == 'audio' and asset.metadata:
            row = 5
            if 'artist' in asset.metadata and asset.metadata['artist']:
                info_grid.addWidget(QLabel("艺术家:"), row, 0)
                artist_value = QLabel(str(asset.metadata['artist']))
                artist_value.setObjectName("valueLabel")
                info_grid.addWidget(artist_value, row, 1)
                row += 1
            
            if 'album' in asset.metadata and asset.metadata['album']:
                info_grid.addWidget(QLabel("专辑:"), row, 0)
                album_value = QLabel(str(asset.metadata['album']))
                album_value.setObjectName("valueLabel")
                info_grid.addWidget(album_value, row, 1)
                row += 1
            
            if 'title' in asset.metadata and asset.metadata['title']:
                info_grid.addWidget(QLabel("标题:"), row, 0)
                title_value = QLabel(str(asset.metadata['title']))
                title_value.setObjectName("valueLabel")
                info_grid.addWidget(title_value, row, 1)
                row += 1
            
            if 'sample_rate' in asset.metadata:
                info_grid.addWidget(QLabel("采样率:"), row, 0)
                sr_value = QLabel(f"{asset.metadata['sample_rate']} Hz")
                sr_value.setObjectName("valueLabel")
                info_grid.addWidget(sr_value, row, 1)
                row += 1
            
            if 'channels' in asset.metadata:
                info_grid.addWidget(QLabel("声道:"), row, 0)
                ch_value = QLabel(str(asset.metadata['channels']))
                ch_value.setObjectName("valueLabel")
                info_grid.addWidget(ch_value, row, 1)
                row += 1
            
            if 'bit_rate' in asset.metadata:
                info_grid.addWidget(QLabel("比特率:"), row, 0)
                br_value = QLabel(f"{asset.metadata['bit_rate'] // 1000} kbps")
                br_value.setObjectName("valueLabel")
                info_grid.addWidget(br_value, row, 1)
                row += 1
        
        # 元数据信息（文档）
        if asset.asset_type.value == 'document' and asset.metadata:
            row = 5
            if 'pages' in asset.metadata:
                info_grid.addWidget(QLabel("页数:"), row, 0)
                pages_value = QLabel(str(asset.metadata['pages']))
                pages_value.setObjectName("valueLabel")
                info_grid.addWidget(pages_value, row, 1)
                row += 1
            
            if 'author' in asset.metadata and asset.metadata['author']:
                info_grid.addWidget(QLabel("作者:"), row, 0)
                author_value = QLabel(str(asset.metadata['author']))
                author_value.setObjectName("valueLabel")
                info_grid.addWidget(author_value, row, 1)
                row += 1
            
            if 'title' in asset.metadata and asset.metadata['title']:
                info_grid.addWidget(QLabel("标题:"), row, 0)
                doc_title_value = QLabel(str(asset.metadata['title']))
                doc_title_value.setObjectName("valueLabel")
                info_grid.addWidget(doc_title_value, row, 1)
                row += 1
            
            if 'line_count' in asset.metadata:
                info_grid.addWidget(QLabel("行数:"), row, 0)
                lines_value = QLabel(str(asset.metadata['line_count']))
                lines_value.setObjectName("valueLabel")
                info_grid.addWidget(lines_value, row, 1)
                row += 1
            
            if 'preview' in asset.metadata:
                info_grid.addWidget(QLabel("预览:"), row, 0)
                preview_text = QLabel(str(asset.metadata['preview'])[:100] + "...")
                preview_text.setObjectName("valueLabel")
                preview_text.setWordWrap(True)
                info_grid.addWidget(preview_text, row, 1)
                row += 1
        
        info_grid.setColumnStretch(1, 1)
        self.layout.addLayout(info_grid)
        
        # ===== 评分 =====
        rating_label = QLabel("评分")
        rating_label.setObjectName("sectionTitle")
        self.layout.addWidget(rating_label)
        
        self.rating_widget = RatingWidget()
        self.rating_widget.set_rating(asset.rating)
        self.rating_widget.rating_changed.connect(self._on_rating_changed)
        self.layout.addWidget(self.rating_widget)
        
        # ===== 标签 =====
        tags_label = QLabel("标签")
        tags_label.setObjectName("sectionTitle")
        self.layout.addWidget(tags_label)
        
        self.tag_input = TagInputWidget()
        self.tag_input.set_tags(asset.tags)
        self.tag_input.tags_changed.connect(self._on_tags_changed)
        self.layout.addWidget(self.tag_input)
        
        # ===== 描述 =====
        desc_label = QLabel("描述")
        desc_label.setObjectName("sectionTitle")
        self.layout.addWidget(desc_label)
        
        self.desc_input = QTextEdit()
        self.desc_input.setPlaceholderText("添加描述...")
        self.desc_input.setText(asset.description)
        self.desc_input.setMaximumHeight(100)
        self.desc_input.textChanged.connect(self._on_description_changed)
        self.layout.addWidget(self.desc_input)
        
        # ===== 操作按钮 =====
        actions_label = QLabel("操作")
        actions_label.setObjectName("sectionTitle")
        self.layout.addWidget(actions_label)
        
        btn_layout = QHBoxLayout()
        
        open_btn = QPushButton("打开文件")
        open_btn.setObjectName("primaryBtn")
        open_btn.clicked.connect(self._open_file)
        btn_layout.addWidget(open_btn)
        
        locate_btn = QPushButton("定位文件")
        locate_btn.clicked.connect(self._locate_file)
        btn_layout.addWidget(locate_btn)
        
        self.layout.addLayout(btn_layout)
        
        self.layout.addStretch()
    
    def _load_preview(self):
        """加载预览图"""
        if not self._asset:
            return
        
        if self._asset.thumbnail_path:
            pixmap = QPixmap(self._asset.thumbnail_path)
            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    280, 200,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
                self.preview.setPixmap(scaled)
                return
        
        # 显示类型图标
        type_icons = {
            'image': '🖼️',
            'video': '🎬',
            'audio': '🎵',
            'document': '📄',
            'unknown': '📎'
        }
        icon = type_icons.get(self._asset.asset_type.value, '📎')
        self.preview.setText(f"<span style='font-size: 64px;'>{icon}</span>")
    
    def _on_rating_changed(self, rating: int):
        """评分改变"""
        if self._asset:
            self.rating_changed.emit(self._asset.id, rating)
    
    def _on_tags_changed(self, tags: list):
        """标签改变"""
        if self._asset:
            self._asset.tags = tags
            self.tags_changed.emit(self._asset.id, tags)
    
    def _on_description_changed(self):
        """描述改变"""
        if self._asset:
            description = self.desc_input.toPlainText()
            self._asset.description = description
            self.description_changed.emit(self._asset.id, description)
    
    def _open_file(self):
        """打开文件"""
        if not self._asset:
            return
        
        import os
        import platform
        
        if platform.system() == 'Windows':
            os.startfile(self._asset.path)
        elif platform.system() == 'Darwin':
            import subprocess
            subprocess.call(['open', self._asset.path])
        else:
            import subprocess
            subprocess.call(['xdg-open', self._asset.path])
    
    def _locate_file(self):
        """定位文件"""
        if not self._asset:
            return
        
        import os
        import platform
        import subprocess
        
        path = os.path.normpath(self._asset.path)
        folder = os.path.dirname(path)
        
        if platform.system() == 'Windows':
            subprocess.run(['explorer', '/select,', path])
        elif platform.system() == 'Darwin':
            subprocess.run(['open', '-R', path])
        else:
            subprocess.run(['xdg-open', folder])
    
    def _batch_add_tags(self):
        """批量添加标签"""
        # TODO: 实现批量添加标签对话框
        pass
    
    def _batch_set_rating(self):
        """批量设置评分"""
        # TODO: 实现批量设置评分对话框
        pass
    
    def _batch_add_favorite(self):
        """批量添加到收藏"""
        if not self._assets:
            return
        
        db = get_db()
        for asset in self._assets:
            asset.is_favorite = True
            db.update_asset(asset)
        
        QMessageBox.information(self, "完成", f"已将 {len(self._assets)} 个素材添加到收藏")
