from typing import List, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QFrame, QGridLayout, QMenu, QAbstractItemView,
    QSizePolicy, QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, Signal, QSize, QTimer
from PySide6.QtGui import QPixmap, QFont, QColor, QPainter, QCursor

from ...database.models import Asset
from ...services.type_detector import TypeDetector


class AssetThumbnail(QWidget):
    clicked = Signal(int)
    double_clicked = Signal(int)
    context_menu_requested = Signal(int, object)
    
    def __init__(self, asset: Asset, parent=None):
        super().__init__(parent)
        self._asset = asset
        self._is_selected = False
        self._setup_ui()
    
    def _setup_ui(self):
        self.setFixedSize(160, 160)
        self.setCursor(Qt.PointingHandCursor)
        self.setObjectName("assetThumbnail")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        
        self._preview = QLabel()
        self._preview.setFixedSize(152, 114)
        self._preview.setAlignment(Qt.AlignCenter)
        self._preview.setScaledContents(False)
        
        if self._asset.thumbnail_path:
            pixmap = QPixmap(self._asset.thumbnail_path)
            if not pixmap.isNull():
                self._preview.setPixmap(
                    pixmap.scaled(152, 114, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                )
        else:
            self._preview.setText(TypeDetector.get_type_icon(self._asset.file_type))
            self._preview.setStyleSheet("font-size: 48px;")
        
        layout.addWidget(self._preview, alignment=Qt.AlignCenter)
        
        self._name_label = QLabel(self._asset.filename)
        self._name_label.setAlignment(Qt.AlignCenter)
        self._name_label.setWordWrap(True)
        self._name_label.setMaximumHeight(32)
        self._name_label.setStyleSheet("font-size: 11px; color: #CCCCCC;")
        layout.addWidget(self._name_label)
        
        self._info_label = QLabel()
        self._info_label.setAlignment(Qt.AlignCenter)
        self._info_label.setStyleSheet("font-size: 10px; color: #808080;")
        
        info_parts = []
        if self._asset.rating > 0:
            info_parts.append("★" * self._asset.rating)
        if self._asset.is_favorite:
            info_parts.append("❤")
        self._info_label.setText(" ".join(info_parts))
        layout.addWidget(self._info_label)
    
    def set_selected(self, selected: bool):
        self._is_selected = selected
        if selected:
            self.setStyleSheet("""
                #assetThumbnail {
                    background-color: #3D5A80;
                    border: 2px solid #5B9BD5;
                    border-radius: 4px;
                }
            """)
        else:
            self.setStyleSheet("""
                #assetThumbnail {
                    background-color: #2D2D2D;
                    border: 1px solid #3D3D3D;
                    border-radius: 4px;
                }
            """)
    
    def is_selected(self) -> bool:
        return self._is_selected
    
    def get_asset_id(self) -> int:
        return self._asset.id
    
    def get_asset(self) -> Asset:
        return self._asset
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self._asset.id)
    
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.double_clicked.emit(self._asset.id)
    
    def contextMenuEvent(self, event):
        self.context_menu_requested.emit(self._asset.id, event.globalPos())


class AssetView(QWidget):
    selection_changed = Signal(list)
    asset_double_clicked = Signal(int)
    open_file_requested = Signal(int)
    open_folder_requested = Signal(int)
    toggle_favorite_requested = Signal(int, bool)
    batch_move_requested = Signal(list)
    batch_copy_requested = Signal(list)
    batch_trash_requested = Signal(list)
    batch_remove_requested = Signal(list)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._assets: List[Asset] = []
        self._thumbnails: dict = {}
        self._selected_ids: set = set()
        self._current_view_mode = "grid"
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        self._status_bar = QWidget()
        self._status_bar.setObjectName("statusBar")
        status_layout = QHBoxLayout(self._status_bar)
        status_layout.setContentsMargins(12, 8, 12, 8)
        
        self._status_label = QLabel("共 0 个素材")
        self._status_label.setObjectName("statusLabel")
        status_layout.addWidget(self._status_label)
        
        status_layout.addStretch()
        
        self._selection_label = QLabel("")
        self._selection_label.setObjectName("selectionLabel")
        status_layout.addWidget(self._selection_label)
        
        layout.addWidget(self._status_bar)
        
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        self._grid_container = QWidget()
        self._grid_layout = QGridLayout(self._grid_container)
        self._grid_layout.setContentsMargins(12, 12, 12, 12)
        self._grid_layout.setSpacing(12)
        self._grid_layout.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        
        self._scroll.setWidget(self._grid_container)
        layout.addWidget(self._scroll)
        
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
    
    def set_assets(self, assets: List[Asset]):
        self._assets = assets
        self._selected_ids.clear()
        self._refresh_grid()
        self._update_status()
    
    def set_view_mode(self, mode: str):
        self._current_view_mode = mode
        self._refresh_grid()
    
    def _refresh_grid(self):
        while self._grid_layout.count():
            item = self._grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        self._thumbnails.clear()
        
        if not self._assets:
            empty_label = QLabel("暂无素材\n\n点击左侧「+」导入文件夹")
            empty_label.setAlignment(Qt.AlignCenter)
            empty_label.setStyleSheet("color: #808080; font-size: 14px;")
            self._grid_layout.addWidget(empty_label, 0, 0)
            return
        
        columns = 5
        for i, asset in enumerate(self._assets):
            row = i // columns
            col = i % columns
            
            thumbnail = AssetThumbnail(asset)
            thumbnail.clicked.connect(self._on_thumbnail_clicked)
            thumbnail.double_clicked.connect(self._on_thumbnail_double_clicked)
            thumbnail.context_menu_requested.connect(self._on_thumbnail_context_menu)
            
            self._thumbnails[asset.id] = thumbnail
            self._grid_layout.addWidget(thumbnail, row, col)
        
        for col in range(columns):
            self._grid_layout.setColumnStretch(col, 1)
    
    def _on_thumbnail_clicked(self, asset_id: int):
        modifiers = QCursor.keyboardModifiers()
        
        if modifiers & Qt.ControlModifier:
            if asset_id in self._selected_ids:
                self._selected_ids.remove(asset_id)
            else:
                self._selected_ids.add(asset_id)
        elif modifiers & Qt.ShiftModifier:
            pass
        else:
            self._selected_ids.clear()
            self._selected_ids.add(asset_id)
        
        self._update_selection()
        self._emit_selection()
    
    def _on_thumbnail_double_clicked(self, asset_id: int):
        self.asset_double_clicked.emit(asset_id)
    
    def _on_thumbnail_context_menu(self, asset_id: int, global_pos):
        if asset_id not in self._selected_ids:
            self._selected_ids.clear()
            self._selected_ids.add(asset_id)
            self._update_selection()
            self._emit_selection()
        
        self._show_context_menu(global_pos)
    
    def _show_context_menu(self, pos):
        if not self._selected_ids:
            return
        
        menu = QMenu(self)
        selected_assets = self.get_selected_assets()
        
        if len(selected_assets) == 1:
            asset = selected_assets[0]
            
            open_action = menu.addAction("打开文件")
            open_action.triggered.connect(lambda: self.open_file_requested.emit(asset.id))
            
            folder_action = menu.addAction("打开所在文件夹")
            folder_action.triggered.connect(lambda: self.open_folder_requested.emit(asset.id))
            
            menu.addSeparator()
            
            if asset.is_favorite:
                fav_action = menu.addAction("取消收藏")
                fav_action.triggered.connect(lambda: self.toggle_favorite_requested.emit(asset.id, False))
            else:
                fav_action = menu.addAction("添加收藏")
                fav_action.triggered.connect(lambda: self.toggle_favorite_requested.emit(asset.id, True))
            
            menu.addSeparator()
        else:
            open_all_action = menu.addAction(f"打开选中的 {len(selected_assets)} 个文件")
            open_all_action.triggered.connect(self._open_selected_files)
            
            menu.addSeparator()
        
        menu.addSeparator()
        
        move_action = menu.addAction("移动到...")
        move_action.triggered.connect(lambda: self.batch_move_requested.emit(selected_assets))
        
        copy_action = menu.addAction("复制到...")
        copy_action.triggered.connect(lambda: self.batch_copy_requested.emit(selected_assets))
        
        menu.addSeparator()
        
        trash_action = menu.addAction("移到回收站")
        trash_action.triggered.connect(lambda: self.batch_trash_requested.emit(selected_assets))
        
        remove_action = menu.addAction("从库中移除")
        remove_action.triggered.connect(lambda: self.batch_remove_requested.emit(selected_assets))
        
        menu.exec(QCursor.pos())
    
    def _open_selected_files(self):
        for asset in self.get_selected_assets()[:10]:
            self.open_file_requested.emit(asset.id)
    
    def _update_selection(self):
        for asset_id, thumbnail in self._thumbnails.items():
            thumbnail.set_selected(asset_id in self._selected_ids)
    
    def _emit_selection(self):
        selected_assets = [a for a in self._assets if a.id in self._selected_ids]
        self.selection_changed.emit(selected_assets)
        self._update_status()
    
    def _update_status(self):
        total = len(self._assets)
        self._status_label.setText(f"共 {total} 个素材")
        
        selected = len(self._selected_ids)
        if selected > 0:
            self._selection_label.setText(f"已选择 {selected} 个")
        else:
            self._selection_label.clear()
    
    def select_all(self):
        self._selected_ids = {a.id for a in self._assets}
        self._update_selection()
        self._emit_selection()
    
    def clear_selection(self):
        self._selected_ids.clear()
        self._update_selection()
        self._emit_selection()
    
    def get_selected_assets(self) -> List[Asset]:
        return [a for a in self._assets if a.id in self._selected_ids]
    
    def get_selected_ids(self) -> List[int]:
        return list(self._selected_ids)
    
    def update_asset(self, asset: Asset):
        for i, a in enumerate(self._assets):
            if a.id == asset.id:
                self._assets[i] = asset
                break
        
        if asset.id in self._thumbnails:
            self._thumbnails[asset.id].deleteLater()
            
            columns = 5
            row = 0
            col = 0
            for i, a in enumerate(self._assets):
                if a.id == asset.id:
                    row = i // columns
                    col = i % columns
                    break
            
            thumbnail = AssetThumbnail(asset)
            thumbnail.clicked.connect(self._on_thumbnail_clicked)
            thumbnail.double_clicked.connect(self._on_thumbnail_double_clicked)
            thumbnail.context_menu_requested.connect(self._on_thumbnail_context_menu)
            thumbnail.set_selected(asset.id in self._selected_ids)
            
            self._thumbnails[asset.id] = thumbnail
            self._grid_layout.addWidget(thumbnail, row, col)
