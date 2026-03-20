# -*- coding: utf-8 -*-
"""
批量操作对话框
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QSpinBox, QCheckBox, QGroupBox, QScrollArea,
    QWidget, QFrame, QMessageBox, QComboBox, QListWidget,
    QListWidgetItem, QTabWidget
)
from PySide6.QtCore import Qt, Signal
from typing import List

from src.models.asset import Asset


class BatchTagDialog(QDialog):
    """批量标签对话框"""
    
    tags_applied = Signal(list, list)  # asset_ids, tags
    
    def __init__(self, assets: List[Asset], parent=None):
        super().__init__(parent)
        self.assets = assets
        self.setWindowTitle(f"批量标签 - {len(assets)} 个素材")
        self.setMinimumSize(400, 300)
        self._setup_ui()
        self._setup_style()
    
    def _setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        
        # 说明
        info_label = QLabel(f"为选中的 {len(self.assets)} 个素材批量添加/移除标签")
        info_label.setStyleSheet("color: #9CA3AF;")
        layout.addWidget(info_label)
        
        # 操作类型
        op_layout = QHBoxLayout()
        self.add_radio = QCheckBox("添加标签")
        self.add_radio.setChecked(True)
        self.remove_radio = QCheckBox("移除标签")
        op_layout.addWidget(self.add_radio)
        op_layout.addWidget(self.remove_radio)
        op_layout.addStretch()
        layout.addLayout(op_layout)
        
        # 标签输入
        layout.addWidget(QLabel("标签 (用空格或逗号分隔):"))
        self.tag_input = QLineEdit()
        self.tag_input.setPlaceholderText("输入标签，例如: 风景 旅行 2024")
        layout.addWidget(self.tag_input)
        
        # 现有标签
        if self.assets:
            all_tags = set()
            for asset in self.assets:
                all_tags.update(asset.tags)
            if all_tags:
                layout.addWidget(QLabel("常用标签 (点击添加):"))
                tags_layout = QHBoxLayout()
                tags_layout.setSpacing(8)
                for tag in sorted(all_tags)[:10]:
                    tag_btn = QPushButton(f"#{tag}")
                    tag_btn.setFlat(True)
                    tag_btn.setStyleSheet("color: #6366F1;")
                    tag_btn.clicked.connect(lambda checked, t=tag: self._add_tag(t))
                    tags_layout.addWidget(tag_btn)
                tags_layout.addStretch()
                layout.addLayout(tags_layout)
        
        layout.addStretch()
        
        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        
        apply_btn = QPushButton("应用")
        apply_btn.setObjectName("primaryBtn")
        apply_btn.clicked.connect(self._on_apply)
        btn_layout.addWidget(apply_btn)
        
        layout.addLayout(btn_layout)
    
    def _setup_style(self):
        """设置样式"""
        self.setStyleSheet("""
            QDialog {
                background-color: #1F2937;
            }
            QLabel {
                color: #F9FAFB;
                font-size: 13px;
            }
            QLineEdit {
                background-color: #374151;
                border: 1px solid #4B5563;
                border-radius: 6px;
                padding: 8px 12px;
                color: #F9FAFB;
                font-size: 13px;
            }
            QLineEdit:focus {
                border-color: #6366F1;
            }
            QCheckBox {
                color: #F9FAFB;
                font-size: 13px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid #4B5563;
                background-color: #374151;
            }
            QCheckBox::indicator:checked {
                background-color: #6366F1;
                border-color: #6366F1;
            }
            QPushButton {
                background-color: #374151;
                border: 1px solid #4B5563;
                border-radius: 6px;
                padding: 8px 20px;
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
        """)
    
    def _add_tag(self, tag: str):
        """添加标签到输入框"""
        current = self.tag_input.text().strip()
        if current:
            self.tag_input.setText(f"{current} {tag}")
        else:
            self.tag_input.setText(tag)
    
    def _on_apply(self):
        """应用标签"""
        tag_text = self.tag_input.text().strip()
        if not tag_text:
            QMessageBox.warning(self, "提示", "请输入标签")
            return
        
        # 解析标签
        tags = [t.strip() for t in tag_text.replace(",", " ").split() if t.strip()]
        if not tags:
            QMessageBox.warning(self, "提示", "请输入有效的标签")
            return
        
        asset_ids = [a.id for a in self.assets]
        self.tags_applied.emit(asset_ids, tags)
        self.accept()


class BatchRatingDialog(QDialog):
    """批量评分对话框"""
    
    rating_applied = Signal(list, int)  # asset_ids, rating
    
    def __init__(self, assets: List[Asset], parent=None):
        super().__init__(parent)
        self.assets = assets
        self.setWindowTitle(f"批量评分 - {len(assets)} 个素材")
        self.setMinimumSize(350, 200)
        self._setup_ui()
        self._setup_style()
    
    def _setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        
        # 说明
        info_label = QLabel(f"为选中的 {len(self.assets)} 个素材设置评分")
        info_label.setStyleSheet("color: #9CA3AF;")
        layout.addWidget(info_label)
        
        # 评分选择
        rating_layout = QHBoxLayout()
        rating_layout.addWidget(QLabel("评分:"))
        
        self.rating_combo = QComboBox()
        self.rating_combo.addItem("无评分", 0)
        self.rating_combo.addItem("★ (1星)", 1)
        self.rating_combo.addItem("★★ (2星)", 2)
        self.rating_combo.addItem("★★★ (3星)", 3)
        self.rating_combo.addItem("★★★★ (4星)", 4)
        self.rating_combo.addItem("★★★★★ (5星)", 5)
        rating_layout.addWidget(self.rating_combo)
        rating_layout.addStretch()
        
        layout.addLayout(rating_layout)
        
        layout.addStretch()
        
        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        
        apply_btn = QPushButton("应用")
        apply_btn.setObjectName("primaryBtn")
        apply_btn.clicked.connect(self._on_apply)
        btn_layout.addWidget(apply_btn)
        
        layout.addLayout(btn_layout)
    
    def _setup_style(self):
        """设置样式"""
        self.setStyleSheet("""
            QDialog {
                background-color: #1F2937;
            }
            QLabel {
                color: #F9FAFB;
                font-size: 13px;
            }
            QComboBox {
                background-color: #374151;
                border: 1px solid #4B5563;
                border-radius: 6px;
                padding: 8px 12px;
                color: #F9FAFB;
                min-width: 150px;
            }
            QComboBox::drop-down {
                border: none;
                width: 24px;
            }
            QPushButton {
                background-color: #374151;
                border: 1px solid #4B5563;
                border-radius: 6px;
                padding: 8px 20px;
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
        """)
    
    def _on_apply(self):
        """应用评分"""
        rating = self.rating_combo.currentData()
        asset_ids = [a.id for a in self.assets]
        self.rating_applied.emit(asset_ids, rating)
        self.accept()


class BatchFavoriteDialog(QDialog):
    """批量收藏对话框"""
    
    favorite_applied = Signal(list, bool)  # asset_ids, is_favorite
    
    def __init__(self, assets: List[Asset], parent=None):
        super().__init__(parent)
        self.assets = assets
        self.setWindowTitle(f"批量收藏 - {len(assets)} 个素材")
        self.setMinimumSize(350, 200)
        self._setup_ui()
        self._setup_style()
    
    def _setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        
        # 说明
        info_label = QLabel(f"为选中的 {len(self.assets)} 个素材设置收藏状态")
        info_label.setStyleSheet("color: #9CA3AF;")
        layout.addWidget(info_label)
        
        # 收藏选择
        self.favorite_check = QCheckBox("设为收藏")
        self.favorite_check.setChecked(True)
        layout.addWidget(self.favorite_check)
        
        layout.addStretch()
        
        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        
        apply_btn = QPushButton("应用")
        apply_btn.setObjectName("primaryBtn")
        apply_btn.clicked.connect(self._on_apply)
        btn_layout.addWidget(apply_btn)
        
        layout.addLayout(btn_layout)
    
    def _setup_style(self):
        """设置样式"""
        self.setStyleSheet("""
            QDialog {
                background-color: #1F2937;
            }
            QLabel {
                color: #F9FAFB;
                font-size: 13px;
            }
            QCheckBox {
                color: #F9FAFB;
                font-size: 13px;
            }
            QCheckBox::indicator {
                width: 20px;
                height: 20px;
                border-radius: 4px;
                border: 2px solid #4B5563;
                background-color: #374151;
            }
            QCheckBox::indicator:checked {
                background-color: #6366F1;
                border-color: #6366F1;
            }
            QPushButton {
                background-color: #374151;
                border: 1px solid #4B5563;
                border-radius: 6px;
                padding: 8px 20px;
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
        """)
    
    def _on_apply(self):
        """应用收藏"""
        is_favorite = self.favorite_check.isChecked()
        asset_ids = [a.id for a in self.assets]
        self.favorite_applied.emit(asset_ids, is_favorite)
        self.accept()


class BatchDeleteDialog(QDialog):
    """批量删除对话框"""
    
    delete_confirmed = Signal(list, bool)  # asset_ids, delete_file
    
    def __init__(self, assets: List[Asset], parent=None):
        super().__init__(parent)
        self.assets = assets
        self.setWindowTitle(f"批量删除 - {len(assets)} 个素材")
        self.setMinimumSize(400, 250)
        self._setup_ui()
        self._setup_style()
    
    def _setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        
        # 警告图标和说明
        warning_layout = QHBoxLayout()
        warning_icon = QLabel("⚠️")
        warning_icon.setStyleSheet("font-size: 32px;")
        warning_layout.addWidget(warning_icon)
        
        warning_text = QLabel(f"确定要删除选中的 {len(self.assets)} 个素材吗？")
        warning_text.setStyleSheet("color: #F87171; font-size: 14px; font-weight: 500;")
        warning_layout.addWidget(warning_text)
        warning_layout.addStretch()
        
        layout.addLayout(warning_layout)
        
        # 详细信息
        info_label = QLabel("此操作将从素材库中移除这些素材。\n您可以选择是否同时删除原始文件。")
        info_label.setStyleSheet("color: #9CA3AF;")
        layout.addWidget(info_label)
        
        # 删除选项
        self.delete_file_check = QCheckBox("同时删除原始文件 (不可恢复)")
        self.delete_file_check.setStyleSheet("color: #F87171;")
        layout.addWidget(self.delete_file_check)
        
        # 文件列表预览
        if len(self.assets) <= 5:
            file_list = QLabel("\n".join([f"• {a.name}" for a in self.assets[:5]]))
            file_list.setStyleSheet("color: #6B7280; font-size: 12px;")
            layout.addWidget(file_list)
        else:
            file_list = QLabel(f"• {self.assets[0].name}\n• {self.assets[1].name}\n... 还有 {len(self.assets)-2} 个文件")
            file_list.setStyleSheet("color: #6B7280; font-size: 12px;")
            layout.addWidget(file_list)
        
        layout.addStretch()
        
        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        
        delete_btn = QPushButton("删除")
        delete_btn.setObjectName("dangerBtn")
        delete_btn.clicked.connect(self._on_delete)
        btn_layout.addWidget(delete_btn)
        
        layout.addLayout(btn_layout)
    
    def _setup_style(self):
        """设置样式"""
        self.setStyleSheet("""
            QDialog {
                background-color: #1F2937;
            }
            QLabel {
                color: #F9FAFB;
                font-size: 13px;
            }
            QCheckBox {
                color: #F9FAFB;
                font-size: 13px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid #4B5563;
                background-color: #374151;
            }
            QCheckBox::indicator:checked {
                background-color: #EF4444;
                border-color: #EF4444;
            }
            QPushButton {
                background-color: #374151;
                border: 1px solid #4B5563;
                border-radius: 6px;
                padding: 8px 20px;
                color: #F9FAFB;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #4B5563;
            }
            QPushButton#dangerBtn {
                background-color: #EF4444;
                border-color: #EF4444;
            }
            QPushButton#dangerBtn:hover {
                background-color: #DC2626;
            }
        """)
    
    def _on_delete(self):
        """确认删除"""
        delete_file = self.delete_file_check.isChecked()
        asset_ids = [a.id for a in self.assets]
        self.delete_confirmed.emit(asset_ids, delete_file)
        self.accept()


class BatchOrganizeDialog(QDialog):
    """批量整理对话框 - 综合批量操作"""
    
    organize_applied = Signal(dict)  # 操作配置
    
    def __init__(self, assets: List[Asset], parent=None):
        super().__init__(parent)
        self.assets = assets
        self.setWindowTitle(f"批量整理 - {len(assets)} 个素材")
        self.setMinimumSize(500, 400)
        self._setup_ui()
        self._setup_style()
    
    def _setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        
        # 说明
        info_label = QLabel(f"对选中的 {len(self.assets)} 个素材进行批量整理")
        info_label.setStyleSheet("color: #9CA3AF;")
        layout.addWidget(info_label)
        
        # 标签页
        tabs = QTabWidget()
        
        # === 标签页 ===
        tag_tab = QWidget()
        tag_layout = QVBoxLayout(tag_tab)
        
        self.tag_add_check = QCheckBox("添加标签")
        tag_layout.addWidget(self.tag_add_check)
        
        self.tag_add_input = QLineEdit()
        self.tag_add_input.setPlaceholderText("要添加的标签，用空格分隔")
        tag_layout.addWidget(self.tag_add_input)
        
        self.tag_remove_check = QCheckBox("移除标签")
        tag_layout.addWidget(self.tag_remove_check)
        
        self.tag_remove_input = QLineEdit()
        self.tag_remove_input.setPlaceholderText("要移除的标签，用空格分隔")
        tag_layout.addWidget(self.tag_remove_input)
        
        tag_layout.addStretch()
        tabs.addTab(tag_tab, "标签")
        
        # === 评分页 ===
        rating_tab = QWidget()
        rating_layout = QVBoxLayout(rating_tab)
        
        self.rating_check = QCheckBox("设置评分")
        rating_layout.addWidget(self.rating_check)
        
        self.rating_combo = QComboBox()
        self.rating_combo.addItem("无评分", 0)
        self.rating_combo.addItem("★ (1星)", 1)
        self.rating_combo.addItem("★★ (2星)", 2)
        self.rating_combo.addItem("★★★ (3星)", 3)
        self.rating_combo.addItem("★★★★ (4星)", 4)
        self.rating_combo.addItem("★★★★★ (5星)", 5)
        rating_layout.addWidget(self.rating_combo)
        
        rating_layout.addStretch()
        tabs.addTab(rating_tab, "评分")
        
        # === 收藏页 ===
        favorite_tab = QWidget()
        favorite_layout = QVBoxLayout(favorite_tab)
        
        self.favorite_check = QCheckBox("设置收藏状态")
        favorite_layout.addWidget(self.favorite_check)
        
        self.favorite_combo = QComboBox()
        self.favorite_combo.addItem("取消收藏", False)
        self.favorite_combo.addItem("设为收藏", True)
        favorite_layout.addWidget(self.favorite_combo)
        
        favorite_layout.addStretch()
        tabs.addTab(favorite_tab, "收藏")
        
        # === 移动/复制页 ===
        move_tab = QWidget()
        move_layout = QVBoxLayout(move_tab)
        
        self.move_check = QCheckBox("移动文件到指定文件夹")
        move_layout.addWidget(self.move_check)
        
        move_path_layout = QHBoxLayout()
        self.move_path_input = QLineEdit()
        self.move_path_input.setPlaceholderText("目标文件夹路径")
        move_path_layout.addWidget(self.move_path_input)
        
        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self._on_browse_move)
        move_path_layout.addWidget(browse_btn)
        move_layout.addLayout(move_path_layout)
        
        self.copy_check = QCheckBox("复制文件（保留原文件）")
        move_layout.addWidget(self.copy_check)
        
        # 重命名选项
        self.rename_check = QCheckBox("重命名文件")
        move_layout.addWidget(self.rename_check)
        
        rename_layout = QHBoxLayout()
        rename_layout.addWidget(QLabel("命名规则:"))
        self.rename_pattern = QComboBox()
        self.rename_pattern.addItem("原名_序号", "original_index")
        self.rename_pattern.addItem("日期_原名", "date_original")
        self.rename_pattern.addItem("自定义前缀", "custom_prefix")
        rename_layout.addWidget(self.rename_pattern)
        move_layout.addLayout(rename_layout)
        
        self.rename_prefix = QLineEdit()
        self.rename_prefix.setPlaceholderText("自定义前缀（如：project_）")
        move_layout.addWidget(self.rename_prefix)
        
        move_layout.addStretch()
        tabs.addTab(move_tab, "移动/复制")
        
        # === 描述页 ===
        desc_tab = QWidget()
        desc_layout = QVBoxLayout(desc_tab)
        
        self.desc_check = QCheckBox("设置描述")
        desc_layout.addWidget(self.desc_check)
        
        self.desc_input = QTextEdit()
        self.desc_input.setPlaceholderText("输入素材描述...")
        self.desc_input.setMaximumHeight(100)
        desc_layout.addWidget(self.desc_input)
        
        desc_layout.addStretch()
        tabs.addTab(desc_tab, "描述")
        
        layout.addWidget(tabs)
        
        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        
        apply_btn = QPushButton("应用")
        apply_btn.setObjectName("primaryBtn")
        apply_btn.clicked.connect(self._on_apply)
        btn_layout.addWidget(apply_btn)
        
        layout.addLayout(btn_layout)
    
    def _setup_style(self):
        """设置样式"""
        self.setStyleSheet("""
            QDialog {
                background-color: #1F2937;
            }
            QLabel {
                color: #F9FAFB;
                font-size: 13px;
            }
            QTabWidget::pane {
                background-color: #111827;
                border: 1px solid #374151;
                border-radius: 8px;
            }
            QTabBar::tab {
                background-color: #374151;
                color: #9CA3AF;
                padding: 8px 20px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
            }
            QTabBar::tab:selected {
                background-color: #111827;
                color: #F9FAFB;
            }
            QLineEdit {
                background-color: #374151;
                border: 1px solid #4B5563;
                border-radius: 6px;
                padding: 8px 12px;
                color: #F9FAFB;
                font-size: 13px;
            }
            QComboBox {
                background-color: #374151;
                border: 1px solid #4B5563;
                border-radius: 6px;
                padding: 8px 12px;
                color: #F9FAFB;
                min-width: 150px;
            }
            QCheckBox {
                color: #F9FAFB;
                font-size: 13px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid #4B5563;
                background-color: #374151;
            }
            QCheckBox::indicator:checked {
                background-color: #6366F1;
                border-color: #6366F1;
            }
            QPushButton {
                background-color: #374151;
                border: 1px solid #4B5563;
                border-radius: 6px;
                padding: 8px 20px;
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
        """)
    
    def _on_apply(self):
        """应用整理"""
        config = {
            'asset_ids': [a.id for a in self.assets],
        }
        
        # 标签
        if self.tag_add_check.isChecked():
            tags = [t.strip() for t in self.tag_add_input.text().replace(",", " ").split() if t.strip()]
            if tags:
                config['add_tags'] = tags
        
        if self.tag_remove_check.isChecked():
            tags = [t.strip() for t in self.tag_remove_input.text().replace(",", " ").split() if t.strip()]
            if tags:
                config['remove_tags'] = tags
        
        # 评分
        if self.rating_check.isChecked():
            config['rating'] = self.rating_combo.currentData()
        
        # 收藏
        if self.favorite_check.isChecked():
            config['is_favorite'] = self.favorite_combo.currentData()
        
        # 描述
        if self.desc_check.isChecked():
            desc = self.desc_input.toPlainText().strip()
            if desc:
                config['description'] = desc
        
        # 移动/复制
        if self.move_check.isChecked():
            move_path = self.move_path_input.text().strip()
            if move_path:
                config['move_to'] = move_path
                config['copy'] = self.copy_check.isChecked()
                
                if self.rename_check.isChecked():
                    config['rename_pattern'] = self.rename_pattern.currentData()
                    config['rename_prefix'] = self.rename_prefix.text().strip()
        
        if len(config) <= 1:  # 只有 asset_ids
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "提示", "请至少选择一项操作")
            return
        
        self.organize_applied.emit(config)
        self.accept()
    
    def _on_browse_move(self):
        """浏览目标文件夹"""
        from PySide6.QtWidgets import QFileDialog
        folder = QFileDialog.getExistingDirectory(self, "选择目标文件夹")
        if folder:
            self.move_path_input.setText(folder)
