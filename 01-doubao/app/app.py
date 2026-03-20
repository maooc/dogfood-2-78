from PySide6.QtWidgets import (QMainWindow, QSplitter, QVBoxLayout, QHBoxLayout, 
                               QWidget, QStatusBar, QProgressBar, QLabel)
from PySide6.QtCore import Qt, Signal, QSize, QUrl
from PySide6.QtGui import QIcon, QAction, QDesktopServices
from .ui.left_panel import LeftPanel
from .ui.center_panel import CenterPanel
from .ui.right_panel import RightPanel
from .ui.top_toolbar import TopToolbar
from .database.db_manager import DatabaseManager
from .workers.file_scanner import FileScanner, ThumbnailGenerator

class MaterialLibraryApp(QMainWindow):
    """素材库主应用窗口"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = DatabaseManager()
        self.scanner = None
        self.thumbnail_generator = None
        
        # 状态管理
        self.current_filters = {}
        self.current_search = ''
        self.current_sort = 'created_at'
        self.current_sort_order = 'DESC'
        self.current_tag_id = None
        self.current_folder_id = None
        
        # 分页相关（大量文件时的性能优化）
        self.current_offset = 0
        self.page_size = 100  # 每页加载数量
        self.has_more_materials = True
        self.is_loading_more = False
        
        self.init_ui()
        self.load_initial_data()
    
    def init_ui(self):
        self.setWindowTitle("素材库工作台")
        self.setMinimumSize(1200, 800)
        
        # 设置窗口图标
        self.setWindowIcon(QIcon.fromTheme("folder-images"))
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 顶部工具栏
        self.top_toolbar = TopToolbar()
        self.top_toolbar.search_triggered.connect(self.on_search)
        self.top_toolbar.filter_triggered.connect(self.on_filter)
        self.top_toolbar.sort_triggered.connect(self.on_sort)
        self.top_toolbar.import_folder_triggered.connect(self.on_import_folder)
        self.top_toolbar.view_changed.connect(self.on_view_changed)
        main_layout.addWidget(self.top_toolbar)
        
        # 内容区域分割器
        content_splitter = QSplitter(Qt.Horizontal)
        content_splitter.setHandleWidth(1)
        content_splitter.setChildrenCollapsible(False)
        
        # 左侧面板
        self.left_panel = LeftPanel()
        self.left_panel.category_selected.connect(self.on_category_selected)
        self.left_panel.folder_selected.connect(self.on_folder_selected)
        self.left_panel.tag_selected.connect(self.on_tag_selected)
        content_splitter.addWidget(self.left_panel)
        
        # 中间面板
        self.center_panel = CenterPanel()
        self.center_panel.material_selected.connect(self.on_material_selected)
        self.center_panel.material_double_clicked.connect(self.on_material_double_clicked)
        self.center_panel.selection_changed.connect(self.on_selection_changed)
        self.center_panel.batch_tag_triggered.connect(self.on_batch_tag_triggered)
        self.center_panel.batch_rating_triggered.connect(self.on_batch_rating_triggered)
        self.center_panel.batch_favorite_triggered.connect(self.on_batch_favorite_triggered)
        self.center_panel.batch_unfavorite_triggered.connect(self.on_batch_unfavorite_triggered)
        self.center_panel.batch_delete_triggered.connect(self.on_batch_delete_triggered)
        self.center_panel.batch_export_triggered.connect(self.on_batch_export_triggered)
        self.center_panel.scroll_bottom_reached.connect(self.on_scroll_bottom_reached)
        content_splitter.addWidget(self.center_panel)
        
        # 右侧面板
        self.right_panel = RightPanel()
        self.right_panel.rating_changed.connect(self.on_rating_changed)
        self.right_panel.favorite_changed.connect(self.on_favorite_changed)
        self.right_panel.tags_updated.connect(self.on_tags_updated)
        self.right_panel.notes_updated.connect(self.on_notes_updated)
        content_splitter.addWidget(self.right_panel)
        
        # 设置分割器比例
        content_splitter.setStretchFactor(0, 1)
        content_splitter.setStretchFactor(1, 3)
        content_splitter.setStretchFactor(2, 1)
        
        main_layout.addWidget(content_splitter)
        
        # 状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(200)
        self.progress_bar.hide()
        self.status_bar.addPermanentWidget(self.progress_bar)
        
        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_bar.addWidget(self.status_label)
    
    def load_initial_data(self):
        """加载初始数据"""
        # 加载文件夹
        folders = self.db.get_all_folders()
        self.left_panel.set_folders(folders)
        
        # 加载标签
        tags = self.db.get_tags()
        self.left_panel.set_tags(tags)
        
        # 加载素材
        self.refresh_materials()
    
    def refresh_materials(self, append: bool = False):
        """刷新素材列表
        Args:
            append: 是否追加到现有列表（用于分页加载更多）
        """
        if self.is_loading_more:
            return
        
        self.is_loading_more = True
        
        try:
            # 如果有标签筛选
            if self.current_tag_id is not None:
                materials = self.db.get_materials_by_tag(
                    self.current_tag_id, 
                    offset=self.current_offset,
                    limit=self.page_size
                )
                count = self.db.get_materials_count_by_tag(self.current_tag_id)
            else:
                materials = self.db.get_materials(
                    filters=self.current_filters,
                    search_query=self.current_search,
                    sort_by=self.current_sort,
                    sort_order=self.current_sort_order,
                    offset=self.current_offset,
                    limit=self.page_size
                )
                count = self.db.get_materials_count(filters=self.current_filters, search_query=self.current_search)
            
            # 更新是否还有更多
            self.has_more_materials = len(materials) == self.page_size
            
            if append:
                self.center_panel.append_materials(materials)
            else:
                self.center_panel.set_materials(materials)
            
            # 更新状态显示
            if self.current_offset == 0:
                self.update_status(f"共 {count} 个素材")
            else:
                loaded_count = self.current_offset + len(materials)
                self.update_status(f"已加载 {loaded_count}/{count} 个素材")
        finally:
            self.is_loading_more = False
    
    def on_search(self, query: str):
        """搜索触发"""
        self.current_search = query
        self.current_tag_id = None  # 清除标签筛选
        self.reset_pagination()
        self.refresh_materials()
    
    def reset_pagination(self):
        """重置分页状态"""
        self.current_offset = 0
        self.has_more_materials = True
    
    def on_scroll_bottom_reached(self):
        """滚动到底部时加载更多"""
        if not self.has_more_materials or self.is_loading_more:
            return
        
        self.current_offset += self.page_size
        self.refresh_materials(append=True)
    
    def on_filter(self, filter_type: str):
        """筛选触发"""
        self.current_filters = {}
        self.current_tag_id = None  # 清除标签筛选
        
        if filter_type == 'favorite':
            self.current_filters['is_favorite'] = 1
        elif filter_type != 'all':
            self.current_filters['file_type'] = filter_type
        
        self.reset_pagination()
        self.refresh_materials()
    
    def on_sort(self, sort_type: str):
        """排序触发"""
        sort_mapping = {
            'date': 'created_at',
            'name': 'file_name',
            'size': 'file_size',
            'type': 'file_type',
            'rating': 'rating'
        }
        self.current_sort = sort_mapping.get(sort_type, 'created_at')
        self.reset_pagination()
        self.refresh_materials()
    
    def on_import_folder(self, folder_path: str):
        """导入文件夹"""
        if not folder_path:
            return
        
        # 停止之前的扫描
        if self.scanner and self.scanner.isRunning():
            self.scanner.stop()
            self.scanner.wait()
        
        # 启动新的扫描
        self.scanner = FileScanner(folder_path)
        self.scanner.file_found.connect(self.on_file_found)
        self.scanner.progress_updated.connect(self.on_scan_progress)
        self.scanner.scan_finished.connect(self.on_scan_finished)
        self.scanner.error_occurred.connect(self.on_scan_error)
        self.scanner.start()
        
        self.progress_bar.show()
        self.update_status(f"正在扫描: {folder_path}")
    
    def on_file_found(self, file_info: dict):
        """发现新文件"""
        self.center_panel.add_material(file_info)
        # 为新发现的文件启动缩略图生成
        thumb_path = file_info.get('thumbnail_path')
        if thumb_path and not os.path.exists(thumb_path):
            # 添加到待处理队列
            if not hasattr(self, 'pending_thumbnails'):
                self.pending_thumbnails = []
            self.pending_thumbnails.append(file_info)
    
    def on_scan_progress(self, current: int, total: int):
        """扫描进度更新"""
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)
        self.status_label.setText(f"扫描中... {current}/{total}")
    
    def on_scan_finished(self, count: int):
        """扫描完成"""
        self.progress_bar.hide()
        self.update_status(f"扫描完成，新增 {count} 个素材")
        
        # 收集所有需要生成缩略图的素材
        need_thumbnails = []
        
        # 首先添加扫描过程中新发现的文件
        if hasattr(self, 'pending_thumbnails') and self.pending_thumbnails:
            need_thumbnails.extend(self.pending_thumbnails)
            self.pending_thumbnails = []
        
        # 从数据库获取更多需要生成缩略图的素材
        materials = self.db.get_materials(limit=1000)
        for m in materials:
            thumb_path = m.get('thumbnail_path')
            if thumb_path and not os.path.exists(thumb_path):
                # 避免重复
                if m['file_path'] not in [x['file_path'] for x in need_thumbnails]:
                    need_thumbnails.append(m)
        
        if need_thumbnails:
            self.start_thumbnail_generation(need_thumbnails)
        
        # 刷新素材列表和文件夹列表
        self.refresh_materials()
        folders = self.db.get_all_folders()
        self.left_panel.set_folders(folders)
    
    def on_scan_error(self, error_msg: str):
        """扫描错误"""
        self.progress_bar.hide()
        self.update_status(f"扫描错误: {error_msg}")
    
    def start_thumbnail_generation(self, materials: list):
        """启动缩略图生成"""
        if self.thumbnail_generator and self.thumbnail_generator.isRunning():
            self.thumbnail_generator.stop()
            self.thumbnail_generator.wait()
        
        self.thumbnail_generator = ThumbnailGenerator(materials)
        self.thumbnail_generator.thumbnail_generated.connect(self.on_thumbnail_generated)
        self.thumbnail_generator.progress_updated.connect(self.on_thumbnail_progress)
        self.thumbnail_generator.generation_finished.connect(self.on_thumbnail_finished)
        self.thumbnail_generator.start()
        
        self.progress_bar.show()
        self.update_status("正在生成缩略图...")
    
    def on_thumbnail_generated(self, file_path: str, thumb_path: str):
        """缩略图生成完成"""
        self.center_panel.update_thumbnail(file_path, thumb_path)
    
    def on_thumbnail_progress(self, current: int, total: int):
        """缩略图生成进度"""
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)
    
    def on_thumbnail_finished(self):
        """缩略图生成完成"""
        self.progress_bar.hide()
        self.update_status("缩略图生成完成")
    
    def on_category_selected(self, category: str):
        """分类选择"""
        self.on_filter(category)
    
    def on_folder_selected(self, folder_id: int):
        """文件夹选择"""
        self.current_filters = {'folder_id': folder_id}
        self.current_tag_id = None
        self.reset_pagination()
        self.refresh_materials()
    
    def on_tag_selected(self, tag_id: int):
        """标签选择"""
        self.current_tag_id = tag_id
        self.current_filters = {}
        self.current_search = ''
        self.reset_pagination()
        self.refresh_materials()
    
    def on_material_selected(self, material: dict):
        """素材选择"""
        self.right_panel.set_material(material)
    
    def on_material_double_clicked(self, material: dict):
        """素材双击"""
        if material and material.get('file_path'):
            QDesktopServices.openUrl(QUrl.fromLocalFile(material['file_path']))
    
    def on_rating_changed(self, material_id: int, rating: int):
        """评分变更"""
        self.db.update_material(material_id, {'rating': rating})
    
    def on_favorite_changed(self, material_id: int, is_favorite: bool):
        """收藏变更"""
        self.db.update_material(material_id, {'is_favorite': is_favorite})
    
    def on_tags_updated(self, material_id: int, tags: list):
        """标签更新"""
        if material_id:
            # 先获取现有标签
            existing_tags = self.db.get_material_tags(material_id)
            existing_tag_names = [t['name'] for t in existing_tags]
            
            # 添加新标签
            for tag in tags:
                if tag and tag not in existing_tag_names:
                    tag_id = self.db.get_or_create_tag(tag)
                    self.db.tag_material(material_id, tag_id)
            
            # 移除不再使用的标签
            for existing_tag in existing_tags:
                if existing_tag['name'] not in tags:
                    self.db.remove_material_tag(material_id, existing_tag['id'])
            
            # 更新素材的tags字段
            self.db.update_material(material_id, {'tags': ','.join(tags)})
            
            # 更新左侧标签列表
            all_tags = self.db.get_tags()
            self.left_panel.set_tags(all_tags)
    
    def on_view_changed(self, view_mode: str):
        """视图切换"""
        self.center_panel.set_view_mode(view_mode)
    
    def on_notes_updated(self, material_id: int, notes: str):
        """备注更新"""
        self.db.update_material(material_id, {'notes': notes})
    
    def on_selection_changed(self, selected_materials: list):
        """选择变更"""
        # 可以在这里更新状态栏显示选中数量
        if selected_materials:
            self.update_status(f"已选择 {len(selected_materials)} 个素材")
        else:
            count = self.db.get_materials_count(filters=self.current_filters, search_query=self.current_search)
            self.update_status(f"共 {count} 个素材")
    
    def on_batch_tag_triggered(self, material_ids: list, tag: str):
        """批量标签触发"""
        self.batch_add_tags(material_ids, [tag])
        # 刷新素材列表以更新显示
        self.refresh_materials()
    
    def on_batch_rating_triggered(self, material_ids: list, rating: int):
        """批量评分触发"""
        self.batch_set_rating(material_ids, rating)
        # 刷新素材列表以更新显示
        self.refresh_materials()
    
    def on_batch_favorite_triggered(self, material_ids: list, is_favorite: bool):
        """批量收藏触发"""
        self.batch_set_favorite(material_ids, is_favorite)
        # 刷新素材列表以更新显示
        self.refresh_materials()
    
    def on_batch_unfavorite_triggered(self, material_ids: list):
        """批量取消收藏触发"""
        self.batch_set_favorite(material_ids, False)
        # 刷新素材列表以更新显示
        self.refresh_materials()
    
    def on_batch_delete_triggered(self, material_ids: list):
        """批量删除触发"""
        self.batch_delete_materials(material_ids)
        # 刷新素材列表和统计
        self.refresh_materials()
        self.update_material_count()
    
    def on_batch_export_triggered(self, materials: list):
        """批量导出触发"""
        self.export_material_list(materials)
    
    def batch_add_tags(self, material_ids: list, tags: list):
        """批量添加标签"""
        for material_id in material_ids:
            # 获取现有标签
            existing_tags = self.db.get_material_tags(material_id)
            existing_tag_names = [t['name'] for t in existing_tags]
            
            for tag in tags:
                if tag and tag not in existing_tag_names:
                    tag_id = self.db.get_or_create_tag(tag)
                    self.db.tag_material(material_id, tag_id)
            
            # 更新tags字段
            all_tags = list(set(existing_tag_names + tags))
            self.db.update_material(material_id, {'tags': ','.join(all_tags)})
        
        # 更新左侧标签列表
        all_tags = self.db.get_tags()
        self.left_panel.set_tags(all_tags)
    
    def batch_set_rating(self, material_ids: list, rating: int):
        """批量设置评分"""
        for material_id in material_ids:
            self.db.update_material(material_id, {'rating': rating})
    
    def batch_set_favorite(self, material_ids: list, is_favorite: bool):
        """批量设置收藏"""
        for material_id in material_ids:
            self.db.update_material(material_id, {'is_favorite': is_favorite})
    
    def batch_delete_materials(self, material_ids: list):
        """批量删除素材（从索引中移除）"""
        for material_id in material_ids:
            self.db.delete_material(material_id)
    
    def export_material_list(self, materials: list):
        """导出素材列表到CSV文件"""
        import csv
        from PySide6.QtWidgets import QFileDialog
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "导出素材列表", "", "CSV文件 (*.csv);;所有文件 (*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'w', newline='', encoding='utf-8-sig') as csvfile:
                    fieldnames = ['文件名', '类型', '大小', '路径', '创建时间', '评分', '标签']
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                    
                    writer.writeheader()
                    for material in materials:
                        from ..utils.file_utils import format_file_size
                        writer.writerow({
                            '文件名': material.get('file_name', ''),
                            '类型': material.get('file_type', ''),
                            '大小': format_file_size(material.get('file_size', 0)),
                            '路径': material.get('file_path', ''),
                            '创建时间': material.get('created_at', ''),
                            '评分': material.get('rating', 0),
                            '标签': material.get('tags', '')
                        })
                
                self.update_status(f"已导出 {len(materials)} 个素材列表到: {file_path}")
            except Exception as e:
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.critical(self, "导出失败", f"导出列表时出错: {str(e)}")
    
    def update_material_count(self):
        """更新素材数量显示"""
        count = self.db.get_materials_count(filters=self.current_filters, search_query=self.current_search)
        self.update_status(f"共 {count} 个素材")
    
    def update_status(self, message: str):
        """更新状态栏"""
        self.status_label.setText(message)
    
    def closeEvent(self, event):
        """关闭事件"""
        # 停止后台线程
        if self.scanner and self.scanner.isRunning():
            self.scanner.stop()
            self.scanner.wait()
        
        if self.thumbnail_generator and self.thumbnail_generator.isRunning():
            self.thumbnail_generator.stop()
            self.thumbnail_generator.wait()
        
        event.accept()
