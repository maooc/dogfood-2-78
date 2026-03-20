import os
import platform
import subprocess
from typing import List, Optional

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QStatusBar, QMenuBar, QMenu, QFileDialog, QMessageBox,
    QProgressBar, QLabel, QApplication, QDialog, QCheckBox,
    QSpinBox, QDialogButtonBox, QFormLayout, QLineEdit
)
from PySide6.QtCore import Qt, QTimer, Signal, QThread
from PySide6.QtGui import QAction, QKeySequence, QCloseEvent, QPixmap

from ..database.db_manager import DatabaseManager
from ..database.models import Asset, Folder
from ..services.thumbnail_generator import ThumbnailCache, ThumbnailGenerator
from ..services.file_scanner import FileScanner
from ..services.metadata_extractor import MetadataExtractor
from ..services.index_manager import IndexManager
from ..services.batch_organizer import BatchOrganizer

from .widgets.category_panel import CategoryPanel
from .widgets.asset_view import AssetView
from .widgets.detail_panel import DetailPanel
from .widgets.search_bar import SearchBar
from .styles.styles import get_dark_stylesheet


class BatchEditDialog(QDialog):
    def __init__(self, asset_count: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("批量编辑")
        self.setMinimumWidth(400)
        self._setup_ui(asset_count)
    
    def _setup_ui(self, asset_count: int):
        layout = QVBoxLayout(self)
        
        info_label = QLabel(f"将对选中的 {asset_count} 个素材进行批量操作")
        layout.addWidget(info_label)
        
        form_layout = QFormLayout()
        
        self._rating_enabled = QCheckBox()
        self._rating_spin = QSpinBox()
        self._rating_spin.setRange(0, 5)
        self._rating_spin.setValue(0)
        self._rating_spin.setEnabled(False)
        self._rating_enabled.stateChanged.connect(lambda s: self._rating_spin.setEnabled(s == Qt.Checked))
        
        rating_widget = QWidget()
        rating_layout = QHBoxLayout(rating_widget)
        rating_layout.setContentsMargins(0, 0, 0, 0)
        rating_layout.addWidget(self._rating_enabled)
        rating_layout.addWidget(self._rating_spin)
        rating_layout.addStretch()
        form_layout.addRow("评分:", rating_widget)
        
        self._favorite_enabled = QCheckBox()
        self._favorite_combo = QLineEdit()
        self._favorite_combo.setPlaceholderText("收藏 / 取消收藏")
        self._favorite_combo.setEnabled(False)
        self._favorite_enabled.stateChanged.connect(
            lambda s: self._favorite_combo.setEnabled(s == Qt.Checked)
        )
        
        favorite_widget = QWidget()
        favorite_layout = QHBoxLayout(favorite_widget)
        favorite_layout.setContentsMargins(0, 0, 0, 0)
        favorite_layout.addWidget(self._favorite_enabled)
        self._set_favorite_btn = QPushButton("收藏")
        self._unset_favorite_btn = QPushButton("取消收藏")
        self._set_favorite_btn.setCheckable(True)
        self._unset_favorite_btn.setCheckable(True)
        self._set_favorite_btn.clicked.connect(lambda: self._set_favorite_state(True))
        self._unset_favorite_btn.clicked.connect(lambda: self._set_favorite_state(False))
        self._set_favorite_btn.setEnabled(False)
        self._unset_favorite_btn.setEnabled(False)
        self._favorite_enabled.stateChanged.connect(
            lambda s: (self._set_favorite_btn.setEnabled(s == Qt.Checked), 
                      self._unset_favorite_btn.setEnabled(s == Qt.Checked))
        )
        favorite_layout.addWidget(self._set_favorite_btn)
        favorite_layout.addWidget(self._unset_favorite_btn)
        favorite_layout.addStretch()
        form_layout.addRow("收藏:", favorite_widget)
        
        self._tags_enabled = QCheckBox()
        self._tags_input = QLineEdit()
        self._tags_input.setPlaceholderText("输入标签，用逗号分隔")
        self._tags_input.setEnabled(False)
        self._tags_enabled.stateChanged.connect(lambda s: self._tags_input.setEnabled(s == Qt.Checked))
        
        tags_widget = QWidget()
        tags_layout = QHBoxLayout(tags_widget)
        tags_layout.setContentsMargins(0, 0, 0, 0)
        tags_layout.addWidget(self._tags_enabled)
        tags_layout.addWidget(self._tags_input)
        form_layout.addRow("添加标签:", tags_widget)
        
        self._remove_tags_enabled = QCheckBox()
        self._remove_tags_input = QLineEdit()
        self._remove_tags_input.setPlaceholderText("输入要移除的标签，用逗号分隔")
        self._remove_tags_input.setEnabled(False)
        self._remove_tags_enabled.stateChanged.connect(lambda s: self._remove_tags_input.setEnabled(s == Qt.Checked))
        
        remove_tags_widget = QWidget()
        remove_tags_layout = QHBoxLayout(remove_tags_widget)
        remove_tags_layout.setContentsMargins(0, 0, 0, 0)
        remove_tags_layout.addWidget(self._remove_tags_enabled)
        remove_tags_layout.addWidget(self._remove_tags_input)
        form_layout.addRow("移除标签:", remove_tags_widget)
        
        layout.addLayout(form_layout)
        
        self._favorite_state = None
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
    
    def _set_favorite_state(self, is_favorite: bool):
        self._favorite_state = is_favorite
        self._set_favorite_btn.setChecked(is_favorite)
        self._unset_favorite_btn.setChecked(not is_favorite)
    
    def get_changes(self) -> dict:
        changes = {}
        
        if self._rating_enabled.isChecked():
            changes['rating'] = self._rating_spin.value()
        
        if self._favorite_enabled.isChecked() and self._favorite_state is not None:
            changes['is_favorite'] = self._favorite_state
        
        if self._tags_enabled.isChecked():
            tags = [t.strip() for t in self._tags_input.text().split(',') if t.strip()]
            if tags:
                changes['add_tags'] = tags
        
        if self._remove_tags_enabled.isChecked():
            tags = [t.strip() for t in self._remove_tags_input.text().split(',') if t.strip()]
            if tags:
                changes['remove_tags'] = tags
        
        return changes


class MainWindow(QMainWindow):
    status_message = Signal(str)
    
    def __init__(self, db_manager: DatabaseManager, thumbnail_cache: ThumbnailCache):
        super().__init__()
        
        self.db_manager = db_manager
        self.thumbnail_cache = thumbnail_cache
        self.thumbnail_generator = ThumbnailGenerator(thumbnail_cache, self)
        self.file_scanner = FileScanner()
        self.index_manager = IndexManager(db_manager, thumbnail_cache)
        self.batch_organizer = BatchOrganizer(db_manager, self)
        
        self.current_category = '全部素材'
        self.current_folder_id = None
        self.current_filter_type = 'all'
        self.selected_assets: List[Asset] = []
        
        self._setup_ui()
        self._setup_menu()
        self._setup_connections()
        self._apply_stylesheet()
        
        self._load_initial_data()
    
    def _setup_ui(self):
        self.setWindowTitle("素材管理器")
        self.setMinimumSize(1280, 800)
        self.resize(1600, 900)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        self.search_bar = SearchBar()
        main_layout.addWidget(self.search_bar)
        
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(1)
        splitter.setChildrenCollapsible(False)
        
        self.category_panel = CategoryPanel()
        self.category_panel.setMinimumWidth(200)
        self.category_panel.setMaximumWidth(300)
        splitter.addWidget(self.category_panel)
        
        self.asset_view = AssetView()
        splitter.addWidget(self.asset_view)
        
        self.detail_panel = DetailPanel()
        self.detail_panel.setMinimumWidth(280)
        self.detail_panel.setMaximumWidth(400)
        splitter.addWidget(self.detail_panel)
        
        splitter.setSizes([220, 900, 320])
        
        main_layout.addWidget(splitter, 1)
        
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(200)
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)
        
        self.status_label = QLabel("就绪")
        self.status_bar.addWidget(self.status_label)
    
    def _setup_menu(self):
        menubar = self.menuBar()
        
        file_menu = menubar.addMenu("文件(&F)")
        
        import_action = QAction("导入文件夹(&I)", self)
        import_action.setShortcut(QKeySequence("Ctrl+I"))
        import_action.triggered.connect(self._import_folder)
        file_menu.addAction(import_action)
        
        refresh_action = QAction("刷新索引(&R)", self)
        refresh_action.setShortcut(QKeySequence("F5"))
        refresh_action.triggered.connect(self._refresh_index)
        file_menu.addAction(refresh_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出(&X)", self)
        exit_action.setShortcut(QKeySequence("Ctrl+Q"))
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        edit_menu = menubar.addMenu("编辑(&E)")
        
        select_all_action = QAction("全选(&A)", self)
        select_all_action.setShortcut(QKeySequence("Ctrl+A"))
        select_all_action.triggered.connect(self.asset_view.select_all)
        edit_menu.addAction(select_all_action)
        
        batch_edit_action = QAction("批量编辑(&B)", self)
        batch_edit_action.setShortcut(QKeySequence("Ctrl+B"))
        batch_edit_action.triggered.connect(self._batch_edit)
        edit_menu.addAction(batch_edit_action)
        
        edit_menu.addSeparator()
        
        delete_action = QAction("删除选中(&D)", self)
        delete_action.setShortcut(QKeySequence("Delete"))
        delete_action.triggered.connect(self._delete_selected)
        edit_menu.addAction(delete_action)
        
        organize_menu = menubar.addMenu("整理(&O)")
        
        move_action = QAction("移动到...", self)
        move_action.setShortcut(QKeySequence("Ctrl+Shift+M"))
        move_action.triggered.connect(self._batch_move)
        organize_menu.addAction(move_action)
        
        copy_action = QAction("复制到...", self)
        copy_action.setShortcut(QKeySequence("Ctrl+Shift+C"))
        copy_action.triggered.connect(self._batch_copy)
        organize_menu.addAction(copy_action)
        
        organize_menu.addSeparator()
        
        trash_action = QAction("移到回收站", self)
        trash_action.triggered.connect(self._batch_trash)
        organize_menu.addAction(trash_action)
        
        remove_action = QAction("从库中移除", self)
        remove_action.triggered.connect(self._batch_remove_from_library)
        organize_menu.addAction(remove_action)
        
        organize_menu.addSeparator()
        
        open_folder_action = QAction("打开所在文件夹", self)
        open_folder_action.triggered.connect(self._batch_open_in_explorer)
        organize_menu.addAction(open_folder_action)
        
        view_menu = menubar.addMenu("视图(&V)")
        
        thumbnail_view_action = QAction("缩略图视图(&T)", self)
        thumbnail_view_action.setShortcut(QKeySequence("Ctrl+1"))
        thumbnail_view_action.triggered.connect(lambda: self.asset_view.set_view_mode('thumbnail'))
        view_menu.addAction(thumbnail_view_action)
        
        list_view_action = QAction("列表视图(&L)", self)
        list_view_action.setShortcut(QKeySequence("Ctrl+2"))
        list_view_action.triggered.connect(lambda: self.asset_view.set_view_mode('list'))
        view_menu.addAction(list_view_action)
        
        help_menu = menubar.addMenu("帮助(&H)")
        
        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
    
    def _setup_connections(self):
        self.category_panel.category_changed.connect(self._on_category_changed)
        self.category_panel.folder_changed.connect(self._on_folder_changed)
        self.category_panel.import_requested.connect(self._import_folder)
        self.category_panel.refresh_folder_requested.connect(self._refresh_folder)
        self.category_panel.remove_folder_requested.connect(self._remove_folder)
        
        self.asset_view.selection_changed.connect(self._on_selection_changed)
        self.asset_view.asset_double_clicked.connect(self._on_asset_double_clicked)
        self.asset_view.open_file_requested.connect(self._open_file)
        self.asset_view.open_folder_requested.connect(self._open_in_explorer_by_id)
        self.asset_view.toggle_favorite_requested.connect(self._toggle_favorite_by_id)
        self.asset_view.batch_move_requested.connect(self._batch_move_assets)
        self.asset_view.batch_copy_requested.connect(self._batch_copy_assets)
        self.asset_view.batch_trash_requested.connect(self._batch_trash)
        self.asset_view.batch_remove_requested.connect(self._batch_remove_from_library)
        
        self.detail_panel.rating_changed.connect(self._on_rating_changed)
        self.detail_panel.favorite_changed.connect(self._on_favorite_changed)
        self.detail_panel.tags_changed.connect(self._on_tags_changed)
        self.detail_panel.description_changed.connect(self._on_description_changed)
        self.detail_panel.batch_rating_changed.connect(self._on_batch_rating_changed)
        self.detail_panel.batch_favorite_changed.connect(self._on_batch_favorite_changed)
        self.detail_panel.batch_tags_added.connect(self._on_batch_tags_added)
        
        self.search_bar.search_changed.connect(self._on_search_changed)
        self.search_bar.filter_changed.connect(self._on_filter_changed)
        self.search_bar.sort_changed.connect(self._on_sort_changed)
        self.search_bar.view_mode_changed.connect(self._on_view_mode_changed)
        
        self.thumbnail_generator.thumbnail_ready.connect(self._on_thumbnail_ready)
        self.thumbnail_generator.batch_progress.connect(self._on_thumbnail_progress)
        self.thumbnail_generator.batch_finished.connect(self._on_thumbnail_finished)
        
        self.batch_organizer.progress.connect(self._on_batch_organize_progress)
        self.batch_organizer.batch_complete.connect(self._on_batch_organize_complete)
        self.batch_organizer.error.connect(self._on_batch_organize_error)
    
    def _apply_stylesheet(self):
        self.setStyleSheet(get_dark_stylesheet())
    
    def _load_initial_data(self):
        self._refresh_categories()
        self._refresh_assets()
    
    def _refresh_categories(self):
        categories = self.db_manager.get_all_categories()
        folders = self.db_manager.get_all_folders()
        self.category_panel.set_data(categories, folders)
    
    def _refresh_assets(self):
        file_type = None
        is_favorite = None
        
        if self.current_category == '图片':
            file_type = 'image'
        elif self.current_category == '视频':
            file_type = 'video'
        elif self.current_category == '音频':
            file_type = 'audio'
        elif self.current_category == '文档':
            file_type = 'document'
        elif self.current_category == '收藏':
            is_favorite = True
        
        if self.current_filter_type != 'all':
            file_type = self.current_filter_type
            self.current_category = '全部素材'
        
        search_query = self.search_bar.get_search_text()
        sort_by = self.search_bar.get_sort()
        
        assets = self.db_manager.get_assets(
            file_type=file_type,
            folder_id=self.current_folder_id,
            is_favorite=is_favorite,
            search_query=search_query if search_query else None,
            sort_by=sort_by
        )
        
        self.asset_view.set_assets(assets)
        self._update_status(f"共 {len(assets)} 个素材")
        
        self._load_thumbnails_for_assets(assets)
    
    def _load_thumbnails_for_assets(self, assets: List[Asset]):
        for asset in assets:
            if asset.thumbnail_path:
                pixmap = self.thumbnail_cache.get(asset.filepath)
                if pixmap:
                    self.asset_view.update_thumbnail(asset.filepath, pixmap)
                    continue
                
                if os.path.exists(asset.thumbnail_path):
                    pixmap = QPixmap(asset.thumbnail_path)
                    if not pixmap.isNull():
                        self.asset_view.update_thumbnail(asset.filepath, pixmap)
                        continue
        
        filepaths_to_generate = []
        for asset in assets:
            if not asset.thumbnail_path:
                filepaths_to_generate.append(asset.filepath)
        
        if filepaths_to_generate:
            self.thumbnail_generator.generate_batch(filepaths_to_generate)
    
    def _import_folder(self):
        folder_path = QFileDialog.getExistingDirectory(
            self, "选择要导入的文件夹", "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        )
        
        if folder_path:
            existing = self.db_manager.get_folder_by_path(folder_path)
            if existing:
                reply = QMessageBox.question(
                    self, "文件夹已存在",
                    "该文件夹已导入，是否重新扫描？",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )
                if reply == QMessageBox.Yes:
                    self._scan_folder(folder_path, existing.id)
                return
            
            self._scan_folder(folder_path)
    
    def _scan_folder(self, folder_path: str, folder_id: int = None):
        folder_name = os.path.basename(folder_path)
        
        if folder_id is None:
            folder_id = self.db_manager.add_folder(folder_path, folder_name)
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)
        self._update_status("正在扫描文件夹...")
        
        self.index_manager.start_indexing(
            folder_path,
            folder_id,
            progress_callback=self._on_index_progress,
            asset_callback=self._on_asset_indexed,
            complete_callback=lambda total: self._on_index_complete(total, folder_id),
            error_callback=self._on_index_error
        )
    
    def _on_index_progress(self, current: int, total: int, filename: str):
        self.progress_bar.setRange(0, total)
        self.progress_bar.setValue(current)
        self._update_status(f"正在索引 ({current}/{total}): {filename}")
    
    def _on_asset_indexed(self, asset: Asset):
        pass
    
    def _on_index_complete(self, total: int, folder_id: int):
        self.progress_bar.setVisible(False)
        self._update_status(f"索引完成，共 {total} 个文件")
        
        self.index_manager.finalize()
        
        self._refresh_categories()
        self._refresh_assets()
    
    def _on_index_error(self, error: str):
        self.progress_bar.setVisible(False)
        self._update_status(f"索引出错: {error}")
        QMessageBox.warning(self, "索引错误", f"索引过程中发生错误:\n{error}")
    
    def _refresh_index(self):
        folders = self.db_manager.get_all_folders()
        
        if not folders:
            QMessageBox.information(self, "提示", "没有已导入的文件夹")
            return
        
        for folder in folders:
            self._scan_folder(folder.path, folder.id)
    
    def _refresh_folder(self, folder_id: int):
        folder = None
        folders = self.db_manager.get_all_folders()
        for f in folders:
            if f.id == folder_id:
                folder = f
                break
        
        if folder:
            self._scan_folder(folder.path, folder.id)
    
    def _remove_folder(self, folder_id: int):
        reply = QMessageBox.question(
            self, "确认移除",
            "确定要从库中移除此文件夹吗？\n素材记录将被删除，但文件不会被删除。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.db_manager.delete_assets_by_folder(folder_id)
            self.db_manager.delete_folder(folder_id)
            
            if self.current_folder_id == folder_id:
                self.current_folder_id = None
            
            self._refresh_categories()
            self._refresh_assets()
            self._update_status("文件夹已从库中移除")
    
    def _on_category_changed(self, category: str):
        self.current_category = category
        self.current_folder_id = None
        self.current_filter_type = 'all'
        self.search_bar.reset_filter()
        self._refresh_assets()
    
    def _on_folder_changed(self, folder_id: int):
        self.current_folder_id = folder_id
        self.current_category = '全部素材'
        self.current_filter_type = 'all'
        self.search_bar.reset_filter()
        self._refresh_assets()
    
    def _on_selection_changed(self, assets: List[Asset]):
        self.selected_assets = assets
        all_tags = self.db_manager.get_all_tags()
        
        if len(assets) == 1:
            self.detail_panel.set_asset(assets[0], all_tags)
        elif len(assets) > 1:
            self.detail_panel.set_multiple_assets(assets, all_tags)
        else:
            self.detail_panel.clear()
        
        self._update_status(f"已选择 {len(assets)} 个素材")
    
    def _on_asset_double_clicked(self, asset: Asset):
        filepath = asset.filepath
        try:
            if platform.system() == 'Windows':
                os.startfile(filepath)
            elif platform.system() == 'Darwin':
                subprocess.run(['open', filepath])
            else:
                subprocess.run(['xdg-open', filepath])
        except Exception as e:
            QMessageBox.warning(self, "打开失败", f"无法打开文件: {e}")
    
    def _show_context_menu(self, pos, selected_assets: List[Asset]):
        menu = QMenu(self)
        
        open_action = menu.addAction("打开")
        open_action.triggered.connect(
            lambda: self._on_asset_double_clicked(selected_assets[0]) if selected_assets else None
        )
        
        open_folder_action = menu.addAction("打开所在文件夹")
        open_folder_action.triggered.connect(
            lambda: self._open_in_explorer(selected_assets[0]) if selected_assets else None
        )
        
        menu.addSeparator()
        
        if len(selected_assets) == 1:
            asset = selected_assets[0]
            
            favorite_action = menu.addAction("取消收藏" if asset.is_favorite else "添加收藏")
            favorite_action.triggered.connect(lambda: self._toggle_favorite(asset))
            
            menu.addSeparator()
            
            copy_path_action = menu.addAction("复制文件路径")
            copy_path_action.triggered.connect(lambda: self._copy_path(asset))
        
        menu.addSeparator()
        
        batch_edit_action = menu.addAction("批量编辑...")
        batch_edit_action.triggered.connect(lambda: self._batch_edit_assets(selected_assets))
        
        menu.addSeparator()
        
        remove_action = menu.addAction("从库中移除")
        remove_action.triggered.connect(lambda: self._remove_from_library(selected_assets))
        
        delete_action = menu.addAction("删除文件")
        delete_action.triggered.connect(lambda: self._delete_files(selected_assets))
        
        menu.exec(pos)
    
    def _open_in_explorer(self, asset: Asset):
        filepath = asset.filepath
        try:
            if platform.system() == 'Windows':
                subprocess.run(['explorer', '/select,', filepath])
            elif platform.system() == 'Darwin':
                subprocess.run(['open', '-R', filepath])
            else:
                subprocess.run(['xdg-open', os.path.dirname(filepath)])
        except Exception as e:
            QMessageBox.warning(self, "打开失败", f"无法打开文件夹: {e}")
    
    def _copy_path(self, asset: Asset):
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(asset.filepath)
        self._update_status("路径已复制到剪贴板")
    
    def _toggle_favorite(self, asset: Asset):
        asset.is_favorite = not asset.is_favorite
        self.db_manager.set_asset_favorite(asset.id, asset.is_favorite)
        self.detail_panel.update_favorite(asset.is_favorite)
        self._refresh_assets()
    
    def _remove_from_library(self, assets: List[Asset]):
        reply = QMessageBox.question(
            self, "确认移除",
            f"确定要从库中移除选中的 {len(assets)} 个素材吗？\n文件不会被删除。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            for asset in assets:
                self.db_manager.delete_asset(asset.id)
            self._refresh_assets()
            self._update_status(f"已从库中移除 {len(assets)} 个素材")
    
    def _delete_files(self, assets: List[Asset]):
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定要删除选中的 {len(assets)} 个文件吗？\n此操作不可撤销。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            deleted_count = 0
            for asset in assets:
                try:
                    if os.path.exists(asset.filepath):
                        os.remove(asset.filepath)
                    self.db_manager.delete_asset(asset.id)
                    deleted_count += 1
                except OSError as e:
                    QMessageBox.warning(self, "删除失败", f"无法删除 {asset.filename}: {e}")
            
            self._refresh_assets()
            self._update_status(f"已删除 {deleted_count} 个文件")
    
    def _delete_selected(self):
        if self.selected_assets:
            self._delete_files(self.selected_assets)
    
    def _batch_edit(self):
        if self.selected_assets:
            self._batch_edit_assets(self.selected_assets)
    
    def _batch_edit_assets(self, assets: List[Asset]):
        if not assets:
            return
        
        dialog = BatchEditDialog(len(assets), self)
        if dialog.exec() == QDialog.Accepted:
            changes = dialog.get_changes()
            if changes:
                self._apply_batch_changes(assets, changes)
    
    def _apply_batch_changes(self, assets: List[Asset], changes: dict):
        for asset in assets:
            if 'rating' in changes:
                self.db_manager.set_asset_rating(asset.id, changes['rating'])
                asset.rating = changes['rating']
            
            if 'is_favorite' in changes:
                self.db_manager.set_asset_favorite(asset.id, changes['is_favorite'])
                asset.is_favorite = changes['is_favorite']
            
            if 'add_tags' in changes:
                for tag_name in changes['add_tags']:
                    tag = self.db_manager.get_tag_by_name(tag_name)
                    if not tag:
                        tag_id = self.db_manager.add_tag(tag_name)
                    else:
                        tag_id = tag.id
                    self.db_manager.add_tag_to_asset(asset.id, tag_id)
            
            if 'remove_tags' in changes:
                for tag_name in changes['remove_tags']:
                    tag = self.db_manager.get_tag_by_name(tag_name)
                    if tag:
                        self.db_manager.remove_tag_from_asset(asset.id, tag.id)
        
        self._refresh_assets()
        self._update_status(f"已批量更新 {len(assets)} 个素材")
    
    def _on_rating_changed(self, asset_id: int, rating: int):
        self.db_manager.set_asset_rating(asset_id, rating)
        for asset in self.selected_assets:
            if asset.id == asset_id:
                asset.rating = rating
                break
    
    def _on_favorite_changed(self, asset_id: int, is_favorite: bool):
        self.db_manager.set_asset_favorite(asset_id, is_favorite)
        for asset in self.selected_assets:
            if asset.id == asset_id:
                asset.is_favorite = is_favorite
                break
    
    def _on_tags_changed(self, asset_id: int, tags: list):
        current_tags = {t.name for t in self.db_manager.get_tags_for_asset(asset_id)}
        new_tags = set(tags)
        
        for tag_name in new_tags - current_tags:
            tag = self.db_manager.get_tag_by_name(tag_name)
            if not tag:
                tag_id = self.db_manager.add_tag(tag_name)
            else:
                tag_id = tag.id
            self.db_manager.add_tag_to_asset(asset_id, tag_id)
        
        for tag_name in current_tags - new_tags:
            tag = self.db_manager.get_tag_by_name(tag_name)
            if tag:
                self.db_manager.remove_tag_from_asset(asset_id, tag.id)
    
    def _on_description_changed(self, asset_id: int, description: str):
        asset = self.db_manager.get_asset_by_id(asset_id)
        if asset:
            asset.description = description
            self.db_manager.update_asset(asset)
    
    def _on_batch_rating_changed(self, rating: int):
        for asset in self.selected_assets:
            self.db_manager.set_asset_rating(asset.id, rating)
            asset.rating = rating
        self._update_status(f"已设置 {len(self.selected_assets)} 个素材评分为 {rating}")
    
    def _on_batch_favorite_changed(self, is_favorite: bool):
        for asset in self.selected_assets:
            self.db_manager.set_asset_favorite(asset.id, is_favorite)
            asset.is_favorite = is_favorite
        action = "收藏" if is_favorite else "取消收藏"
        self._update_status(f"已{action} {len(self.selected_assets)} 个素材")
    
    def _on_batch_tags_added(self, tags: list):
        for asset in self.selected_assets:
            for tag_name in tags:
                tag = self.db_manager.get_tag_by_name(tag_name)
                if not tag:
                    tag_id = self.db_manager.add_tag(tag_name)
                else:
                    tag_id = tag.id
                self.db_manager.add_tag_to_asset(asset.id, tag_id)
        self._update_status(f"已为 {len(self.selected_assets)} 个素材添加标签")
    
    def _on_search_changed(self, query: str):
        self._refresh_assets()
    
    def _on_filter_changed(self, filter_type: str):
        self.current_filter_type = filter_type
        self._refresh_assets()
    
    def _on_sort_changed(self, sort_by: str, sort_order: str):
        self._refresh_assets()
    
    def _on_view_mode_changed(self, mode: str):
        self.asset_view.set_view_mode(mode)
    
    def _on_thumbnail_ready(self, filepath: str, pixmap: QPixmap):
        self.asset_view.update_thumbnail(filepath, pixmap)
        
        assets = self.asset_view._model._assets
        for asset in assets:
            if asset.filepath == filepath:
                cache_path = self.thumbnail_cache.get_cache_path(filepath)
                asset.thumbnail_path = str(cache_path)
                self.db_manager.update_asset(asset)
                break
    
    def _on_thumbnail_progress(self, current: int, total: int):
        if not self.progress_bar.isVisible():
            self.progress_bar.setVisible(True)
            self.progress_bar.setRange(0, total)
        self.progress_bar.setValue(current)
        self._update_status(f"正在生成缩略图... {current}/{total}")
    
    def _on_thumbnail_finished(self):
        self.progress_bar.setVisible(False)
        self._update_status("缩略图生成完成")
    
    def _update_status(self, message: str):
        self.status_label.setText(message)
    
    def _show_about(self):
        QMessageBox.about(
            self, "关于素材管理器",
            "素材管理器 v1.0.0\n\n"
            "一个为内容团队设计的本地素材管理工具\n\n"
            "功能特性:\n"
            "• 支持图片、视频、音频、文档管理\n"
            "• 自动生成缩略图\n"
            "• 标签、评分、收藏功能\n"
            "• 批量整理与搜索\n"
            "• 大批量文件后台处理"
        )
    
    def _batch_move(self):
        if not self.selected_assets:
            QMessageBox.information(self, "提示", "请先选择要移动的素材")
            return
        
        target_path = QFileDialog.getExistingDirectory(
            self, "选择目标文件夹", "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        )
        
        if target_path:
            reply = QMessageBox.question(
                self, "确认移动",
                f"确定要将选中的 {len(self.selected_assets)} 个素材移动到:\n{target_path}",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                self.progress_bar.setVisible(True)
                self.progress_bar.setRange(0, 0)
                self._update_status("正在移动文件...")
                self.batch_organizer.move_files(self.selected_assets, target_path)
    
    def _batch_copy(self):
        if not self.selected_assets:
            QMessageBox.information(self, "提示", "请先选择要复制的素材")
            return
        
        target_path = QFileDialog.getExistingDirectory(
            self, "选择目标文件夹", "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        )
        
        if target_path:
            reply = QMessageBox.question(
                self, "确认复制",
                f"确定要将选中的 {len(self.selected_assets)} 个素材复制到:\n{target_path}",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                self.progress_bar.setVisible(True)
                self.progress_bar.setRange(0, 0)
                self._update_status("正在复制文件...")
                self.batch_organizer.copy_files(self.selected_assets, target_path)
    
    def _batch_trash(self):
        if not self.selected_assets:
            QMessageBox.information(self, "提示", "请先选择要移到回收站的素材")
            return
        
        reply = QMessageBox.question(
            self, "确认移到回收站",
            f"确定要将选中的 {len(self.selected_assets)} 个素材移到回收站吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.progress_bar.setVisible(True)
            self.progress_bar.setRange(0, 0)
            self._update_status("正在移到回收站...")
            self.batch_organizer.trash_files(self.selected_assets)
    
    def _batch_remove_from_library(self):
        if not self.selected_assets:
            QMessageBox.information(self, "提示", "请先选择要从库中移除的素材")
            return
        
        reply = QMessageBox.question(
            self, "确认移除",
            f"确定要从库中移除选中的 {len(self.selected_assets)} 个素材吗？\n文件不会被删除。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            for asset in self.selected_assets:
                self.db_manager.delete_asset(asset.id)
            self._refresh_assets()
            self._update_status(f"已从库中移除 {len(self.selected_assets)} 个素材")
    
    def _batch_open_in_explorer(self):
        if not self.selected_assets:
            QMessageBox.information(self, "提示", "请先选择素材")
            return
        
        for asset in self.selected_assets[:5]:
            self._open_in_explorer(asset)
    
    def _on_batch_organize_progress(self, current: int, total: int, filename: str):
        if not self.progress_bar.isVisible():
            self.progress_bar.setVisible(True)
            self.progress_bar.setRange(0, total)
        self.progress_bar.setValue(current)
        self._update_status(f"正在处理... {current}/{total}: {filename}")
    
    def _on_batch_organize_complete(self, success_count: int, fail_count: int):
        self.progress_bar.setVisible(False)
        self._refresh_assets()
        
        if fail_count == 0:
            self._update_status(f"操作完成，成功处理 {success_count} 个素材")
        else:
            self._update_status(f"操作完成，成功 {success_count} 个，失败 {fail_count} 个")
    
    def _on_batch_organize_error(self, filename: str, error: str):
        print(f"批量操作错误: {filename} - {error}")
    
    def _open_file(self, asset_id: int):
        asset = self.db_manager.get_asset_by_id(asset_id)
        if asset:
            import os
            import subprocess
            import platform
            
            path = asset.filepath
            if os.path.exists(path):
                if platform.system() == 'Windows':
                    os.startfile(path)
                elif platform.system() == 'Darwin':
                    subprocess.run(['open', path])
                else:
                    subprocess.run(['xdg-open', path])
    
    def _open_in_explorer_by_id(self, asset_id: int):
        asset = self.db_manager.get_asset_by_id(asset_id)
        if asset:
            self._open_in_explorer(asset)
    
    def _toggle_favorite_by_id(self, asset_id: int, is_favorite: bool):
        self.db_manager.update_asset_favorite(asset_id, is_favorite)
        self._refresh_assets()
    
    def _batch_move_assets(self, assets: list):
        self.selected_assets = assets
        self._batch_move()
    
    def _batch_copy_assets(self, assets: list):
        self.selected_assets = assets
        self._batch_copy()
    
    def closeEvent(self, event: QCloseEvent):
        self.index_manager.cancel_indexing()
        self.thumbnail_generator.cancel_batch()
        self.batch_organizer.cancel()
        event.accept()
