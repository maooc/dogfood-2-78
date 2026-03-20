from typing import List, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QFrame, QSpinBox, QTextEdit, QGridLayout,
    QSizePolicy, QMenu, QInputDialog, QGroupBox
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QPixmap, QFont, QColor, QPainter, QCursor

from ...database.models import Asset
from ...services.type_detector import TypeDetector
from ...services.metadata_extractor import MetadataExtractor


class StarRating(QWidget):
    rating_changed = Signal(int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._rating = 0
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        
        self._stars = []
        for i in range(5):
            star = QPushButton("☆")
            star.setFixedSize(24, 24)
            star.setObjectName("starButton")
            star.setFlat(True)
            star.clicked.connect(lambda checked, idx=i: self._on_star_clicked(idx))
            self._stars.append(star)
            layout.addWidget(star)
        
        layout.addStretch()
    
    def set_rating(self, rating: int):
        self._rating = max(0, min(5, rating))
        self._update_stars()
    
    def get_rating(self) -> int:
        return self._rating
    
    def _on_star_clicked(self, index: int):
        new_rating = index + 1
        if new_rating == self._rating:
            new_rating = 0
        
        self._rating = new_rating
        self._update_stars()
        self.rating_changed.emit(self._rating)
    
    def _update_stars(self):
        for i, star in enumerate(self._stars):
            star.setText("★" if i < self._rating else "☆")
            if i < self._rating:
                star.setStyleSheet("color: #FFC107;")
            else:
                star.setStyleSheet("color: #808080;")


class TagWidget(QWidget):
    tags_changed = Signal(list)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._tags = []
        self._all_tags = []
        self._asset_id = None
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        header_layout = QHBoxLayout()
        
        title = QLabel("标签")
        title.setObjectName("sectionTitle")
        header_layout.addWidget(title)
        
        add_btn = QPushButton("+")
        add_btn.setObjectName("iconButton")
        add_btn.setFixedSize(20, 20)
        add_btn.clicked.connect(self._add_tag)
        header_layout.addWidget(add_btn)
        
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        self._tags_container = QWidget()
        self._tags_layout = QHBoxLayout(self._tags_container)
        self._tags_layout.setContentsMargins(0, 0, 0, 0)
        self._tags_layout.setSpacing(4)
        self._tags_layout.addStretch()
        
        layout.addWidget(self._tags_container)
    
    def set_tags(self, tags: list, all_tags: list = None, asset_id: int = None):
        self._tags = [t.name if hasattr(t, 'name') else t for t in tags]
        self._all_tags = all_tags or []
        self._asset_id = asset_id
        self._refresh_tags()
    
    def _refresh_tags(self):
        while self._tags_layout.count() > 1:
            item = self._tags_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        for tag in self._tags:
            tag_btn = QPushButton(tag)
            tag_btn.setObjectName("tagButton")
            tag_btn.setContextMenuPolicy(Qt.CustomContextMenu)
            tag_btn.customContextMenuRequested.connect(
                lambda pos, t=tag: self._remove_tag(t)
            )
            self._tags_layout.insertWidget(self._tags_layout.count() - 1, tag_btn)
    
    def _add_tag(self):
        menu = QMenu(self)
        
        existing_tags = set(self._tags)
        
        for tag in self._all_tags:
            tag_name = tag.name if hasattr(tag, 'name') else tag
            if tag_name not in existing_tags:
                action = menu.addAction(tag_name)
                action.triggered.connect(lambda checked, t=tag_name: self._on_tag_added(t))
        
        menu.addSeparator()
        custom_action = menu.addAction("新建标签...")
        custom_action.triggered.connect(self._create_custom_tag)
        
        menu.exec(QCursor.pos())
    
    def _create_custom_tag(self):
        text, ok = QInputDialog.getText(self, "新建标签", "输入标签名称:")
        if ok and text:
            self._on_tag_added(text)
    
    def _on_tag_added(self, tag_name: str):
        if tag_name not in self._tags:
            self._tags.append(tag_name)
            self._refresh_tags()
            self.tags_changed.emit(self._tags)
    
    def _remove_tag(self, tag_name: str):
        if tag_name in self._tags:
            self._tags.remove(tag_name)
            self._refresh_tags()
            self.tags_changed.emit(self._tags)


class BatchOperationPanel(QWidget):
    batch_rating_changed = Signal(int)
    batch_favorite_changed = Signal(bool)
    batch_tags_added = Signal(list)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        
        title = QLabel("批量操作")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)
        
        rating_group = QGroupBox("评分")
        rating_group.setObjectName("batchGroup")
        rating_layout = QHBoxLayout(rating_group)
        
        self._batch_rating = StarRating()
        self._batch_rating.rating_changed.connect(self._on_batch_rating_changed)
        rating_layout.addWidget(self._batch_rating)
        rating_layout.addStretch()
        
        layout.addWidget(rating_group)
        
        favorite_group = QGroupBox("收藏")
        favorite_group.setObjectName("batchGroup")
        favorite_layout = QHBoxLayout(favorite_group)
        
        self._batch_favorite_btn = QPushButton("添加收藏")
        self._batch_favorite_btn.setObjectName("batchFavoriteButton")
        self._batch_favorite_btn.clicked.connect(lambda: self._on_batch_favorite_changed(True))
        favorite_layout.addWidget(self._batch_favorite_btn)
        
        self._batch_unfavorite_btn = QPushButton("取消收藏")
        self._batch_unfavorite_btn.setObjectName("batchUnfavoriteButton")
        self._batch_unfavorite_btn.clicked.connect(lambda: self._on_batch_favorite_changed(False))
        favorite_layout.addWidget(self._batch_unfavorite_btn)
        
        favorite_layout.addStretch()
        
        layout.addWidget(favorite_group)
        
        tags_group = QGroupBox("标签")
        tags_group.setObjectName("batchGroup")
        tags_layout = QVBoxLayout(tags_group)
        
        tags_input_layout = QHBoxLayout()
        self._batch_tags_input = QInputDialog()
        self._batch_tags_edit = QTextEdit()
        self._batch_tags_edit.setObjectName("batchTagsEdit")
        self._batch_tags_edit.setPlaceholderText("输入标签，用逗号分隔")
        self._batch_tags_edit.setMaximumHeight(60)
        tags_input_layout.addWidget(self._batch_tags_edit)
        tags_layout.addLayout(tags_input_layout)
        
        add_tags_btn = QPushButton("添加标签")
        add_tags_btn.clicked.connect(self._on_batch_add_tags)
        tags_layout.addWidget(add_tags_btn)
        
        layout.addWidget(tags_group)
    
    def _on_batch_rating_changed(self, rating: int):
        self.batch_rating_changed.emit(rating)
    
    def _on_batch_favorite_changed(self, is_favorite: bool):
        self.batch_favorite_changed.emit(is_favorite)
    
    def _on_batch_add_tags(self):
        text = self._batch_tags_edit.toPlainText().strip()
        if text:
            tags = [t.strip() for t in text.split(',') if t.strip()]
            if tags:
                self.batch_tags_added.emit(tags)
                self._batch_tags_edit.clear()


class DetailPanel(QWidget):
    rating_changed = Signal(int, int)
    favorite_changed = Signal(int, bool)
    tags_changed = Signal(int, list)
    description_changed = Signal(int, str)
    
    batch_rating_changed = Signal(int)
    batch_favorite_changed = Signal(bool)
    batch_tags_added = Signal(list)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_asset = None
        self._current_assets: List[Asset] = []
        self._is_batch_mode = False
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(16, 16, 16, 16)
        scroll_layout.setSpacing(16)
        
        self._preview_label = QLabel()
        self._preview_label.setObjectName("previewLabel")
        self._preview_label.setMinimumSize(240, 180)
        self._preview_label.setMaximumSize(240, 180)
        self._preview_label.setAlignment(Qt.AlignCenter)
        self._preview_label.setScaledContents(False)
        scroll_layout.addWidget(self._preview_label, alignment=Qt.AlignCenter)
        
        self._filename_label = QLabel()
        self._filename_label.setObjectName("detailFilename")
        self._filename_label.setWordWrap(True)
        self._filename_label.setAlignment(Qt.AlignCenter)
        scroll_layout.addWidget(self._filename_label)
        
        self._single_panel = QWidget()
        single_layout = QVBoxLayout(self._single_panel)
        single_layout.setContentsMargins(0, 0, 0, 0)
        single_layout.setSpacing(12)
        
        self._favorite_btn = QPushButton("☆ 添加收藏")
        self._favorite_btn.setObjectName("favoriteButton")
        self._favorite_btn.setCheckable(True)
        self._favorite_btn.clicked.connect(self._on_favorite_clicked)
        single_layout.addWidget(self._favorite_btn)
        
        rating_section = QWidget()
        rating_layout = QVBoxLayout(rating_section)
        rating_layout.setContentsMargins(0, 0, 0, 0)
        
        rating_title = QLabel("评分")
        rating_title.setObjectName("sectionTitle")
        rating_layout.addWidget(rating_title)
        
        self._star_rating = StarRating()
        self._star_rating.rating_changed.connect(self._on_rating_changed)
        rating_layout.addWidget(self._star_rating)
        
        single_layout.addWidget(rating_section)
        
        self._tag_widget = TagWidget()
        self._tag_widget.tags_changed.connect(self._on_tags_changed)
        single_layout.addWidget(self._tag_widget)
        
        desc_section = QWidget()
        desc_layout = QVBoxLayout(desc_section)
        desc_layout.setContentsMargins(0, 0, 0, 0)
        
        desc_title = QLabel("描述")
        desc_title.setObjectName("sectionTitle")
        desc_layout.addWidget(desc_title)
        
        self._description_edit = QTextEdit()
        self._description_edit.setObjectName("descriptionEdit")
        self._description_edit.setMaximumHeight(100)
        self._description_edit.textChanged.connect(self._on_description_changed)
        desc_layout.addWidget(self._description_edit)
        
        single_layout.addWidget(desc_section)
        
        scroll_layout.addWidget(self._single_panel)
        
        self._batch_panel = BatchOperationPanel()
        self._batch_panel.batch_rating_changed.connect(self.batch_rating_changed.emit)
        self._batch_panel.batch_favorite_changed.connect(self.batch_favorite_changed.emit)
        self._batch_panel.batch_tags_added.connect(self.batch_tags_added.emit)
        scroll_layout.addWidget(self._batch_panel)
        
        info_section = QWidget()
        info_layout = QVBoxLayout(info_section)
        info_layout.setContentsMargins(0, 0, 0, 0)
        
        info_title = QLabel("文件信息")
        info_title.setObjectName("sectionTitle")
        info_layout.addWidget(info_title)
        
        self._info_grid = QGridLayout()
        self._info_grid.setSpacing(8)
        info_layout.addLayout(self._info_grid)
        
        scroll_layout.addWidget(info_section)
        
        scroll_layout.addStretch()
        
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)
        
        self._batch_panel.hide()
    
    def set_asset(self, asset: Asset, all_tags: list = None):
        self._current_asset = asset
        self._current_assets = [asset]
        self._is_batch_mode = False
        
        self._single_panel.show()
        self._batch_panel.hide()
        
        self._filename_label.setText(asset.filename)
        
        if asset.thumbnail_path:
            pixmap = QPixmap(asset.thumbnail_path)
            if not pixmap.isNull():
                self._preview_label.setPixmap(
                    pixmap.scaled(240, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                )
        else:
            self._preview_label.setText(TypeDetector.get_type_icon(asset.file_type))
        
        self._favorite_btn.setChecked(asset.is_favorite)
        self._favorite_btn.setText("★ 已收藏" if asset.is_favorite else "☆ 添加收藏")
        
        self._star_rating.set_rating(asset.rating)
        
        self._tag_widget.set_tags(asset.tags, all_tags or [], asset.id)
        
        self._description_edit.blockSignals(True)
        self._description_edit.setText(asset.description)
        self._description_edit.blockSignals(False)
        
        self._update_info_grid(asset)
    
    def set_multiple_assets(self, assets: List[Asset], all_tags: list = None):
        self._current_asset = None
        self._current_assets = assets
        self._is_batch_mode = True
        
        self._single_panel.hide()
        self._batch_panel.show()
        
        count = len(assets)
        self._filename_label.setText(f"已选择 {count} 个素材")
        
        type_counts = {}
        for asset in assets:
            t = asset.file_type
            type_counts[t] = type_counts.get(t, 0) + 1
        
        type_info = " | ".join([f"{TypeDetector.get_type_icon(k)} {v}" for k, v in type_counts.items()])
        self._preview_label.setText(type_info)
        self._preview_label.setStyleSheet("font-size: 14px; color: #808080;")
        
        self._clear_info_grid()
        
        total_size = sum(a.file_size for a in assets)
        favorite_count = sum(1 for a in assets if a.is_favorite)
        avg_rating = sum(a.rating for a in assets) / count if count > 0 else 0
        
        self._add_info_row("选中数量", f"{count} 个")
        self._add_info_row("总大小", self._format_size(total_size))
        self._add_info_row("收藏数", f"{favorite_count} 个")
        self._add_info_row("平均评分", f"{avg_rating:.1f}")
    
    def _format_size(self, size: int) -> str:
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} PB"
    
    def _add_info_row(self, key: str, value: str):
        row = self._info_grid.rowCount()
        label_key = QLabel(f"{key}:")
        label_key.setObjectName("infoKey")
        label_value = QLabel(value)
        label_value.setObjectName("infoValue")
        label_value.setWordWrap(True)
        
        self._info_grid.addWidget(label_key, row, 0)
        self._info_grid.addWidget(label_value, row, 1)
    
    def clear(self):
        self._current_asset = None
        self._current_assets = []
        self._is_batch_mode = False
        
        self._single_panel.show()
        self._batch_panel.hide()
        
        self._filename_label.setText("选择素材查看详情")
        self._preview_label.clear()
        self._preview_label.setText("📷")
        self._preview_label.setStyleSheet("")
        
        self._favorite_btn.setChecked(False)
        self._favorite_btn.setText("☆ 添加收藏")
        
        self._star_rating.set_rating(0)
        self._tag_widget.set_tags([])
        self._description_edit.clear()
        
        self._clear_info_grid()
    
    def update_favorite(self, is_favorite: bool):
        self._favorite_btn.setChecked(is_favorite)
        self._favorite_btn.setText("★ 已收藏" if is_favorite else "☆ 添加收藏")
    
    def _update_info_grid(self, asset: Asset):
        self._clear_info_grid()
        
        metadata = MetadataExtractor.get_display_metadata(asset)
        
        row = 0
        for key, value in metadata.items():
            label_key = QLabel(f"{key}:")
            label_key.setObjectName("infoKey")
            label_value = QLabel(str(value))
            label_value.setObjectName("infoValue")
            label_value.setWordWrap(True)
            
            self._info_grid.addWidget(label_key, row, 0)
            self._info_grid.addWidget(label_value, row, 1)
            row += 1
    
    def _clear_info_grid(self):
        while self._info_grid.count():
            item = self._info_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
    
    def _on_favorite_clicked(self, checked: bool):
        if self._current_asset:
            self.favorite_changed.emit(self._current_asset.id, checked)
            self._favorite_btn.setText("★ 已收藏" if checked else "☆ 添加收藏")
    
    def _on_rating_changed(self, rating: int):
        if self._current_asset:
            self.rating_changed.emit(self._current_asset.id, rating)
    
    def _on_tags_changed(self, tags: list):
        if self._current_asset:
            self.tags_changed.emit(self._current_asset.id, tags)
    
    def _on_description_changed(self):
        if self._current_asset:
            self.description_changed.emit(self._current_asset.id, self._description_edit.toPlainText())
