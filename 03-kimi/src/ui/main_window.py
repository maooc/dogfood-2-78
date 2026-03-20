# -*- coding: utf-8 -*-
"""
主窗口
"""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QStatusBar, QLabel, QProgressBar,
    QMessageBox, QFileDialog, QMenuBar, QMenu
)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QAction, QKeySequence, QShortcut

import logging

from src.utils.config import Config
from src.database import get_db
from src.models.folder import Folder
from src.services.scanner import ScanWorker
from src.services.thumbnail_worker import BackgroundThumbnailService

from .widgets.sidebar import Sidebar
from .widgets.asset_grid import AssetGrid
from .widgets.detail_panel import DetailPanel
from .widgets.toolbar import Toolbar
from .widgets.status_bar import StatusBar
from .dialogs.batch_dialog import (
    BatchTagDialog, BatchRatingDialog, BatchFavoriteDialog,
    BatchDeleteDialog, BatchOrganizeDialog
)

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """主窗口类"""
    
    def __init__(self):
        super().__init__()
        
        self.config = Config()
        self.db = get_db()
        self.thumbnail_service = BackgroundThumbnailService()
        
        self._current_folder: Folder = None
        self._current_filter = {}
        self._scan_worker: ScanWorker = None
        
        self._setup_ui()
        self._setup_menu()
        self._setup_shortcuts()
        self._connect_signals()
        self._load_initial_data()
    
    def _setup_ui(self):
        """设置UI"""
        self.setWindowTitle("AssetVault - 素材库")
        self.setMinimumSize(1200, 800)
        self.resize(1600, 1000)
        
        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 顶部工具栏
        self.toolbar = Toolbar()
        main_layout.addWidget(self.toolbar)
        
        # 三栏布局
        content_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # 左侧边栏
        self.sidebar = Sidebar()
        self.sidebar.setMinimumWidth(180)
        self.sidebar.setMaximumWidth(350)
        self.sidebar.setFixedWidth(self.config.sidebar_width)
        content_splitter.addWidget(self.sidebar)
        
        # 中间素材网格
        self.asset_grid = AssetGrid()
        content_splitter.addWidget(self.asset_grid)
        
        # 右侧详情面板
        self.detail_panel = DetailPanel()
        self.detail_panel.setMinimumWidth(200)
        self.detail_panel.setMaximumWidth(500)
        self.detail_panel.setFixedWidth(self.config.detail_panel_width)
        content_splitter.addWidget(self.detail_panel)
        
        # 设置分割比例
        content_splitter.setSizes([240, 1000, 320])
        content_splitter.setStretchFactor(0, 0)
        content_splitter.setStretchFactor(1, 1)
        content_splitter.setStretchFactor(2, 0)
        
        main_layout.addWidget(content_splitter, 1)
        
        # 状态栏
        self.status_bar = StatusBar()
        self.setStatusBar(self.status_bar)
    
    def _setup_menu(self):
        """设置菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件")
        
        import_action = QAction("导入文件夹...", self)
        import_action.setShortcut("Ctrl+O")
        import_action.triggered.connect(self._on_import_folder)
        file_menu.addAction(import_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 编辑菜单
        edit_menu = menubar.addMenu("编辑")
        
        select_all_action = QAction("全选", self)
        select_all_action.setShortcut("Ctrl+A")
        select_all_action.triggered.connect(self.asset_grid.select_all)
        edit_menu.addAction(select_all_action)
        
        edit_menu.addSeparator()
        
        # 批量操作
        batch_menu = edit_menu.addMenu("批量操作")
        
        batch_tag_action = QAction("批量标签...", self)
        batch_tag_action.triggered.connect(self._on_batch_tag)
        batch_menu.addAction(batch_tag_action)
        
        batch_rating_action = QAction("批量评分...", self)
        batch_rating_action.triggered.connect(self._on_batch_rating)
        batch_menu.addAction(batch_rating_action)
        
        batch_favorite_action = QAction("批量收藏...", self)
        batch_favorite_action.triggered.connect(self._on_batch_favorite)
        batch_menu.addAction(batch_favorite_action)
        
        batch_menu.addSeparator()
        
        batch_organize_action = QAction("批量整理...", self)
        batch_organize_action.triggered.connect(self._on_batch_organize)
        batch_menu.addAction(batch_organize_action)
        
        batch_delete_action = QAction("批量删除...", self)
        batch_delete_action.triggered.connect(self._on_batch_delete)
        batch_menu.addAction(batch_delete_action)
        
        # 视图菜单
        view_menu = menubar.addMenu("视图")
        
        refresh_action = QAction("刷新", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self._refresh_current_view)
        view_menu.addAction(refresh_action)
        
        # 工具菜单
        tools_menu = menubar.addMenu("工具")
        
        clear_cache_action = QAction("清理缩略图缓存", self)
        clear_cache_action.triggered.connect(self._clear_thumbnail_cache)
        tools_menu.addAction(clear_cache_action)
    
    def _setup_shortcuts(self):
        """设置快捷键"""
        # 搜索
        search_shortcut = QShortcut(QKeySequence("Ctrl+F"), self)
        search_shortcut.activated.connect(self.toolbar.focus_search)
        
        # 删除
        delete_shortcut = QShortcut(QKeySequence("Delete"), self)
        delete_shortcut.activated.connect(self._on_delete_selected)
        
        # 收藏
        favorite_shortcut = QShortcut(QKeySequence("Ctrl+D"), self)
        favorite_shortcut.activated.connect(self._on_toggle_favorite)
    
    def _connect_signals(self):
        """连接信号"""
        # 侧边栏
        self.sidebar.folder_selected.connect(self._on_folder_selected)
        self.sidebar.filter_changed.connect(self._on_filter_changed)
        self.sidebar.import_requested.connect(self._on_import_folder)
        self.sidebar.rescan_requested.connect(self._start_scan)
        
        # 工具栏
        self.toolbar.search_changed.connect(self._on_search_changed)
        self.toolbar.sort_changed.connect(self._on_sort_changed)
        self.toolbar.view_mode_changed.connect(self.asset_grid.set_view_mode)
        self.toolbar.import_clicked.connect(self._on_import_folder)
        self.toolbar.filter_changed.connect(self._on_toolbar_filter_changed)
        
        # 素材网格
        self.asset_grid.asset_selected.connect(self._on_asset_selected)
        self.asset_grid.assets_selected.connect(self._on_assets_selected)
        self.asset_grid.asset_double_clicked.connect(self._on_asset_open)
        self.asset_grid.rating_changed.connect(self._on_rating_changed)
        self.asset_grid.favorite_toggled.connect(self._on_favorite_toggled)
        
        # 详情面板
        self.detail_panel.tags_changed.connect(self._on_tags_changed)
        self.detail_panel.rating_changed.connect(self._on_rating_changed)
        self.detail_panel.description_changed.connect(self._on_description_changed)
        
        # 缩略图服务
        self.thumbnail_service.thumbnail_ready.connect(self._on_thumbnail_ready)
    
    def _load_initial_data(self):
        """加载初始数据"""
        # 加载文件夹列表
        folders = self.db.get_all_folders()
        self.sidebar.set_folders(folders)
        
        # 加载标签
        tags = self.db.get_all_tags()
        self.sidebar.set_tags(tags)
        
        # 更新统计
        self._update_statistics()
    
    def _update_statistics(self):
        """更新统计信息"""
        stats = self.db.get_statistics()
        self.status_bar.update_statistics(stats)
    
    # ==================== 事件处理 ====================
    
    def _on_import_folder(self):
        """导入文件夹"""
        folder_path = QFileDialog.getExistingDirectory(
            self,
            "选择要导入的文件夹",
            "",
            QFileDialog.Option.ShowDirsOnly
        )
        
        if not folder_path:
            return
        
        try:
            # 检查是否已存在
            existing = self.db.get_folder_by_path(folder_path)
            if existing:
                QMessageBox.information(
                    self,
                    "提示",
                    "该文件夹已经导入过了。"
                )
                return
            
            # 创建文件夹记录
            folder = Folder.from_path(folder_path)
            folder.id = self.db.create_folder(folder)
            
            # 添加到侧边栏
            self.sidebar.add_folder(folder)
            
            # 开始扫描
            self._start_scan(folder)
            
        except Exception as e:
            logger.error(f"导入文件夹失败: {e}")
            QMessageBox.critical(self, "错误", f"导入文件夹失败: {e}")
    
    def _start_scan(self, folder: Folder):
        """开始扫描文件夹"""
        if self._scan_worker and self._scan_worker.isRunning():
            self._scan_worker.stop()
            self._scan_worker.wait()
        
        self._scan_worker = ScanWorker(folder)
        self._scan_worker.scan_started.connect(self._on_scan_started)
        self._scan_worker.scan_progress.connect(self._on_scan_progress)
        self._scan_worker.scan_completed.connect(self._on_scan_completed)
        self._scan_worker.asset_found.connect(self._on_asset_found_during_scan)
        
        self.status_bar.show_progress(True)
        self._scan_worker.start()
    
    def _on_scan_started(self, total: int):
        """扫描开始"""
        self.status_bar.set_progress_range(0, total)
        self.status_bar.show_message(f"正在扫描 {total} 个文件...")
    
    def _on_scan_progress(self, processed: int, current_file: str):
        """扫描进度"""
        self.status_bar.set_progress_value(processed)
        total = self._scan_worker.scanner._total if self._scan_worker and self._scan_worker.scanner else 0
        
        # 显示当前处理的文件名（截短）
        filename = Path(current_file).name if current_file else ""
        if len(filename) > 40:
            filename = filename[:37] + "..."
        
        self.status_bar.show_message(f"扫描中... {processed}/{total} - {filename}")
        
        # 每处理10个文件刷新一次视图，提高用户体验
        if processed % 10 == 0:
            self._refresh_current_view()
    
    def _on_scan_completed(self, result):
        """扫描完成"""
        self.status_bar.show_progress(False)
        
        # 处理删除的素材（从数据库中移除）
        removed_count = 0
        if result.removed:
            for asset_id in result.removed:
                self.db.delete_asset(asset_id)
                removed_count += 1
        
        self.status_bar.show_message(
            f"扫描完成: 新增 {len(result.added)} 个, 更新 {len(result.updated)} 个, "
            f"移除 {removed_count} 个"
        )
        
        # 更新文件夹统计
        self.sidebar.update_folder_stats(result)
        
        # 刷新当前视图
        self._refresh_current_view()
        
        # 开始后台缩略图生成
        if result.added:
            self._start_background_thumbnail_generation(result.added)
    
    def _start_background_thumbnail_generation(self, assets: list):
        """启动后台缩略图生成"""
        if not assets:
            return
        
        # 显示缩略图生成进度
        self._thumbnail_queue = assets.copy()
        self._thumbnail_total = len(assets)
        self._thumbnail_completed = 0
        
        self.status_bar.show_progress(True)
        self.status_bar.set_progress_range(0, self._thumbnail_total)
        
        # 使用定时器分批处理，避免阻塞UI
        self._thumbnail_timer = QTimer(self)
        self._thumbnail_timer.timeout.connect(self._process_thumbnail_batch)
        self._thumbnail_timer.start(50)  # 每50ms处理一批
        
        self.status_bar.show_message(f"正在生成缩略图... 0/{self._thumbnail_total}")
    
    def _process_thumbnail_batch(self):
        """处理一批缩略图"""
        batch_size = 3  # 每批处理3个
        processed = 0
        
        while self._thumbnail_queue and processed < batch_size:
            asset = self._thumbnail_queue.pop(0)
            
            # 生成缩略图
            try:
                thumbnail_path = self.thumbnail_service.generate(asset)
                if thumbnail_path:
                    self.asset_grid.update_thumbnail(asset.id, thumbnail_path)
            except Exception as e:
                logger.debug(f"缩略图生成失败: {e}")
            
            processed += 1
            self._thumbnail_completed += 1
        
        # 更新进度
        self.status_bar.set_progress_value(self._thumbnail_completed)
        self.status_bar.show_message(
            f"正在生成缩略图... {self._thumbnail_completed}/{self._thumbnail_total}"
        )
        
        # 检查是否完成
        if not self._thumbnail_queue:
            self._thumbnail_timer.stop()
            self.status_bar.show_progress(False)
            self.status_bar.show_message(f"缩略图生成完成 ({self._thumbnail_total} 个)")
    
    def _on_asset_found_during_scan(self, asset):
        """扫描过程中发现素材"""
        # 实时添加到网格（可选）
        pass
    
    def _on_folder_selected(self, folder: Folder):
        """选择文件夹"""
        self._current_folder = folder
        self._refresh_current_view()
    
    def _on_filter_changed(self, filter_dict: dict):
        """筛选条件改变"""
        self._current_filter = filter_dict
        self._refresh_current_view()
    
    def _on_search_changed(self, text: str):
        """搜索文本改变"""
        self._current_filter['search'] = text
        self._refresh_current_view()
    
    def _on_sort_changed(self, sort_field: str, descending: bool):
        """排序改变"""
        self._current_filter['sort_by'] = sort_field
        self._current_filter['sort_desc'] = descending
        self._refresh_current_view()
    
    def _on_toolbar_filter_changed(self, filter_dict: dict):
        """工具栏筛选改变"""
        # 将筛选栏的条件合并到当前筛选条件
        if 'types' in filter_dict and filter_dict['types']:
            self._current_filter['filter_types'] = filter_dict['types']
        else:
            self._current_filter.pop('filter_types', None)
        
        if 'tags' in filter_dict and filter_dict['tags']:
            self._current_filter['filter_tags'] = filter_dict['tags']
        else:
            self._current_filter.pop('filter_tags', None)
        
        if 'rating' in filter_dict and filter_dict['rating'] > 0:
            self._current_filter['filter_rating'] = filter_dict['rating']
        else:
            self._current_filter.pop('filter_rating', None)
        
        if 'date_range' in filter_dict and filter_dict['date_range']:
            self._current_filter['filter_date_range'] = filter_dict['date_range']
        else:
            self._current_filter.pop('filter_date_range', None)
        
        if 'favorites_only' in filter_dict:
            self._current_filter['filter_favorites_only'] = filter_dict['favorites_only']
        else:
            self._current_filter.pop('filter_favorites_only', None)
        
        self._refresh_current_view()
    
    def _refresh_current_view(self):
        """刷新当前视图"""
        # 构建查询参数
        kwargs = {}
        
        if self._current_folder:
            kwargs['folder_id'] = self._current_folder.id
        
        # 侧边栏类型筛选
        if 'type' in self._current_filter:
            from src.models.asset import AssetType
            kwargs['asset_type'] = AssetType(self._current_filter['type'])
        
        # 侧边栏收藏筛选
        if 'favorite' in self._current_filter:
            kwargs['favorite_only'] = self._current_filter['favorite']
        
        # 顶部筛选栏 - 类型筛选（多选）
        if 'filter_types' in self._current_filter:
            kwargs['filter_types'] = self._current_filter['filter_types']
        
        # 顶部筛选栏 - 标签筛选
        if 'filter_tags' in self._current_filter:
            kwargs['tag_ids'] = self._current_filter['filter_tags']
        elif 'tag_ids' in self._current_filter:
            kwargs['tag_ids'] = self._current_filter['tag_ids']
        
        # 顶部筛选栏 - 评分筛选
        if 'filter_rating' in self._current_filter:
            kwargs['min_rating'] = self._current_filter['filter_rating']
        elif 'min_rating' in self._current_filter:
            kwargs['min_rating'] = self._current_filter['min_rating']
        
        # 顶部筛选栏 - 仅收藏
        if 'filter_favorites_only' in self._current_filter:
            kwargs['favorite_only'] = self._current_filter['filter_favorites_only']
        
        # 搜索
        if 'search' in self._current_filter and self._current_filter['search']:
            kwargs['search_query'] = self._current_filter['search']
        
        # 排序
        kwargs['order_by'] = self._current_filter.get('sort_by', 'imported_at')
        kwargs['order_desc'] = self._current_filter.get('sort_desc', True)
        
        # 查询数据
        assets, total = self.db.get_assets(**kwargs)
        
        # 日期范围筛选（在内存中过滤）
        if 'filter_date_range' in self._current_filter:
            from datetime import datetime, timedelta
            date_range = self._current_filter['filter_date_range']
            now = datetime.now()
            
            if date_range == 'today':
                cutoff = now - timedelta(days=1)
            elif date_range == 'week':
                cutoff = now - timedelta(days=7)
            elif date_range == 'month':
                cutoff = now - timedelta(days=30)
            elif date_range == 'year':
                cutoff = now - timedelta(days=365)
            else:
                cutoff = None
            
            if cutoff:
                assets = [a for a in assets if a.imported_at and a.imported_at >= cutoff]
                total = len(assets)
        
        # 未分类筛选（在内存中过滤）
        if self._current_filter.get('untagged'):
            assets = [a for a in assets if not a.tags]
            total = len(assets)
        
        # 更新网格
        self.asset_grid.set_assets(assets)
        
        # 更新状态栏
        self.status_bar.show_message(f"共 {total} 个素材")
    
    def _on_asset_selected(self, asset):
        """选择单个素材"""
        self.detail_panel.set_asset(asset)
    
    def _on_assets_selected(self, assets):
        """选择多个素材"""
        self.detail_panel.set_assets(assets)
    
    def _on_asset_open(self, asset):
        """双击打开素材"""
        import os
        import platform
        
        if platform.system() == 'Windows':
            os.startfile(asset.path)
        elif platform.system() == 'Darwin':
            import subprocess
            subprocess.call(['open', asset.path])
        else:
            import subprocess
            subprocess.call(['xdg-open', asset.path])
    
    def _on_rating_changed(self, asset_id: int, rating: int):
        """评分改变"""
        asset = self.db.get_asset(asset_id)
        if asset:
            asset.rating = rating
            self.db.update_asset(asset)
            self.asset_grid.update_asset(asset)
    
    def _on_favorite_toggled(self, asset_id: int, is_favorite: bool):
        """收藏状态切换"""
        asset = self.db.get_asset(asset_id)
        if asset:
            asset.is_favorite = is_favorite
            self.db.update_asset(asset)
            self.asset_grid.update_asset(asset)
            self.detail_panel.set_asset(asset)
    
    def _on_tags_changed(self, asset_id: int, tags: list):
        """标签改变"""
        asset = self.db.get_asset(asset_id)
        if asset:
            asset.tags = tags
            self.db.update_asset(asset)
            self.asset_grid.update_asset(asset)
    
    def _on_description_changed(self, asset_id: int, description: str):
        """描述改变"""
        asset = self.db.get_asset(asset_id)
        if asset:
            asset.description = description
            self.db.update_asset(asset)
    
    def _on_delete_selected(self):
        """删除选中的素材"""
        selected = self.asset_grid.get_selected_assets()
        if not selected:
            return
        
        self._on_batch_delete()
    
    # ==================== 批量操作 ====================
    
    def _on_batch_tag(self):
        """批量标签"""
        selected = self.asset_grid.get_selected_assets()
        if not selected:
            QMessageBox.information(self, "提示", "请先选择要操作的素材")
            return
        
        dialog = BatchTagDialog(selected, self)
        dialog.tags_applied.connect(self._apply_batch_tags)
        dialog.exec()
    
    def _apply_batch_tags(self, asset_ids: list, tags: list):
        """应用批量标签"""
        for asset_id in asset_ids:
            asset = self.db.get_asset(asset_id)
            if asset:
                # 添加新标签
                current_tags = set(asset.tags)
                current_tags.update(tags)
                asset.tags = list(current_tags)
                self.db.update_asset(asset)
                self.asset_grid.update_asset(asset)
        
        self.status_bar.show_message(f"已为 {len(asset_ids)} 个素材添加标签")
        self._refresh_current_view()
    
    def _on_batch_rating(self):
        """批量评分"""
        selected = self.asset_grid.get_selected_assets()
        if not selected:
            QMessageBox.information(self, "提示", "请先选择要操作的素材")
            return
        
        dialog = BatchRatingDialog(selected, self)
        dialog.rating_applied.connect(self._apply_batch_rating)
        dialog.exec()
    
    def _apply_batch_rating(self, asset_ids: list, rating: int):
        """应用批量评分"""
        for asset_id in asset_ids:
            asset = self.db.get_asset(asset_id)
            if asset:
                asset.rating = rating
                self.db.update_asset(asset)
                self.asset_grid.update_asset(asset)
        
        self.status_bar.show_message(f"已为 {len(asset_ids)} 个素材设置评分")
        self._refresh_current_view()
    
    def _on_batch_favorite(self):
        """批量收藏"""
        selected = self.asset_grid.get_selected_assets()
        if not selected:
            QMessageBox.information(self, "提示", "请先选择要操作的素材")
            return
        
        dialog = BatchFavoriteDialog(selected, self)
        dialog.favorite_applied.connect(self._apply_batch_favorite)
        dialog.exec()
    
    def _apply_batch_favorite(self, asset_ids: list, is_favorite: bool):
        """应用批量收藏"""
        for asset_id in asset_ids:
            asset = self.db.get_asset(asset_id)
            if asset:
                asset.is_favorite = is_favorite
                self.db.update_asset(asset)
                self.asset_grid.update_asset(asset)
        
        action = "设为收藏" if is_favorite else "取消收藏"
        self.status_bar.show_message(f"已将 {len(asset_ids)} 个素材{action}")
        self._refresh_current_view()
    
    def _on_batch_delete(self):
        """批量删除"""
        selected = self.asset_grid.get_selected_assets()
        if not selected:
            QMessageBox.information(self, "提示", "请先选择要删除的素材")
            return
        
        dialog = BatchDeleteDialog(selected, self)
        dialog.delete_confirmed.connect(self._apply_batch_delete)
        dialog.exec()
    
    def _apply_batch_delete(self, asset_ids: list, delete_file: bool):
        """应用批量删除"""
        import os
        
        deleted_count = 0
        for asset_id in asset_ids:
            asset = self.db.get_asset(asset_id)
            if asset:
                # 如果需要删除文件
                if delete_file and os.path.exists(asset.path):
                    try:
                        os.remove(asset.path)
                    except Exception as e:
                        logger.error(f"删除文件失败 {asset.path}: {e}")
                
                # 从数据库删除
                self.db.delete_asset(asset_id)
                deleted_count += 1
        
        self.status_bar.show_message(f"已删除 {deleted_count} 个素材")
        self._refresh_current_view()
    
    def _on_batch_organize(self):
        """批量整理"""
        selected = self.asset_grid.get_selected_assets()
        if not selected:
            QMessageBox.information(self, "提示", "请先选择要整理的素材")
            return
        
        dialog = BatchOrganizeDialog(selected, self)
        dialog.organize_applied.connect(self._apply_batch_organize)
        dialog.exec()
    
    def _apply_batch_organize(self, config: dict):
        """应用批量整理"""
        asset_ids = config.get('asset_ids', [])
        updated_count = 0
        moved_count = 0
        
        # 处理移动/复制操作
        if 'move_to' in config:
            move_to = Path(config['move_to'])
            is_copy = config.get('copy', False)
            rename_pattern = config.get('rename_pattern')
            rename_prefix = config.get('rename_prefix', '')
            
            if not move_to.exists():
                try:
                    move_to.mkdir(parents=True, exist_ok=True)
                except Exception as e:
                    QMessageBox.critical(self, "错误", f"无法创建目标文件夹: {e}")
                    return
            
            for idx, asset_id in enumerate(asset_ids):
                asset = self.db.get_asset(asset_id)
                if not asset:
                    continue
                
                try:
                    src_path = Path(asset.path)
                    if not src_path.exists():
                        continue
                    
                    # 生成新文件名
                    if rename_pattern:
                        if rename_pattern == 'original_index':
                            new_name = f"{src_path.stem}_{idx+1:03d}{src_path.suffix}"
                        elif rename_pattern == 'date_original':
                            from datetime import datetime
                            date_str = datetime.now().strftime('%Y%m%d')
                            new_name = f"{date_str}_{src_path.name}"
                        elif rename_pattern == 'custom_prefix':
                            new_name = f"{rename_prefix}{idx+1:03d}{src_path.suffix}"
                        else:
                            new_name = src_path.name
                    else:
                        new_name = src_path.name
                    
                    dst_path = move_to / new_name
                    
                    # 处理文件名冲突
                    counter = 1
                    while dst_path.exists():
                        stem = dst_path.stem
                        if '_(' in stem:
                            stem = stem.rsplit('_(', 1)[0]
                        dst_path = move_to / f"{stem}_({counter}){dst_path.suffix}"
                        counter += 1
                    
                    # 执行移动或复制
                    import shutil
                    if is_copy:
                        shutil.copy2(src_path, dst_path)
                    else:
                        shutil.move(str(src_path), str(dst_path))
                    
                    # 更新数据库中的路径
                    asset.path = str(dst_path)
                    asset.name = dst_path.name
                    asset.relative_path = str(dst_path.relative_to(move_to))
                    self.db.update_asset(asset)
                    moved_count += 1
                    
                except Exception as e:
                    logger.error(f"移动/复制文件失败 {asset.path}: {e}")
        
        # 处理其他属性更新
        for asset_id in asset_ids:
            asset = self.db.get_asset(asset_id)
            if not asset:
                continue
            
            updated = False
            
            # 添加标签
            if 'add_tags' in config:
                current_tags = set(asset.tags)
                current_tags.update(config['add_tags'])
                asset.tags = list(current_tags)
                updated = True
            
            # 移除标签
            if 'remove_tags' in config:
                asset.tags = [t for t in asset.tags if t not in config['remove_tags']]
                updated = True
            
            # 设置评分
            if 'rating' in config:
                asset.rating = config['rating']
                updated = True
            
            # 设置收藏
            if 'is_favorite' in config:
                asset.is_favorite = config['is_favorite']
                updated = True
            
            # 设置描述
            if 'description' in config:
                asset.description = config['description']
                updated = True
            
            if updated:
                self.db.update_asset(asset)
                self.asset_grid.update_asset(asset)
                updated_count += 1
        
        # 显示结果
        messages = []
        if moved_count > 0:
            action = "复制" if config.get('copy', False) else "移动"
            messages.append(f"已{action} {moved_count} 个文件")
        if updated_count > 0:
            messages.append(f"已更新 {updated_count} 个素材属性")
        
        self.status_bar.show_message("，".join(messages) if messages else "操作完成")
        self._refresh_current_view()
    
    def _on_toggle_favorite(self):
        """切换收藏状态"""
        selected = self.asset_grid.get_selected_assets()
        if len(selected) == 1:
            self._on_favorite_toggled(selected[0].id, not selected[0].is_favorite)
    
    def _on_thumbnail_ready(self, asset_id: int, thumbnail_path: str):
        """缩略图生成完成"""
        self.asset_grid.update_thumbnail(asset_id, thumbnail_path)
    
    def _clear_thumbnail_cache(self):
        """清理缩略图缓存"""
        reply = QMessageBox.question(
            self,
            "确认清理",
            "确定要清理所有缩略图缓存吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.thumbnail_service.clear_cache()
            QMessageBox.information(self, "完成", "缩略图缓存已清理")
    
    def closeEvent(self, event):
        """关闭事件"""
        # 停止扫描
        if self._scan_worker and self._scan_worker.isRunning():
            self._scan_worker.stop()
            self._scan_worker.wait()
        
        # 保存配置
        self.config.save()
        
        event.accept()
