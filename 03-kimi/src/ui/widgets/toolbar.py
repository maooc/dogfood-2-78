# -*- coding: utf-8 -*-
"""
顶部工具栏
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton,
    QComboBox, QLabel, QButtonGroup, QFrame
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon

from .filter_bar import FilterBar


class Toolbar(QWidget):
    """顶部工具栏"""

    # 信号
    search_changed = Signal(str)
    sort_changed = Signal(str, bool)  # field, descending
    view_mode_changed = Signal(str)  # grid, list
    import_clicked = Signal()
    filter_changed = Signal(dict)  # filter_dict

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._setup_style()

    def _setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ===== 主工具栏 =====
        main_bar = QWidget()
        main_layout = QHBoxLayout(main_bar)
        main_layout.setContentsMargins(16, 12, 16, 12)
        main_layout.setSpacing(12)

        # 搜索框
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索素材... (Ctrl+F)")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setMinimumWidth(250)
        self.search_input.textChanged.connect(self.search_changed.emit)
        main_layout.addWidget(self.search_input)

        main_layout.addStretch()

        # 排序
        sort_label = QLabel("排序:")
        main_layout.addWidget(sort_label)

        self.sort_combo = QComboBox()
        self.sort_combo.addItem("导入时间", "imported_at")
        self.sort_combo.addItem("文件名", "name")
        self.sort_combo.addItem("修改时间", "modified_at")
        self.sort_combo.addItem("文件大小", "size")
        self.sort_combo.addItem("评分", "rating")
        self.sort_combo.currentIndexChanged.connect(self._on_sort_changed)
        main_layout.addWidget(self.sort_combo)

        self.sort_order_btn = QPushButton("▼")
        self.sort_order_btn.setFixedWidth(32)
        self.sort_order_btn.setCheckable(True)
        self.sort_order_btn.setChecked(True)
        self.sort_order_btn.clicked.connect(self._on_sort_changed)
        main_layout.addWidget(self.sort_order_btn)

        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.Shape.VLine)
        line.setStyleSheet("color: #374151;")
        main_layout.addWidget(line)

        # 视图模式
        self.view_grid_btn = QPushButton("网格")
        self.view_grid_btn.setCheckable(True)
        self.view_grid_btn.setChecked(True)
        self.view_grid_btn.clicked.connect(lambda: self.view_mode_changed.emit("grid"))
        main_layout.addWidget(self.view_grid_btn)

        self.view_list_btn = QPushButton("列表")
        self.view_list_btn.setCheckable(True)
        self.view_list_btn.clicked.connect(lambda: self.view_mode_changed.emit("list"))
        main_layout.addWidget(self.view_list_btn)

        # 视图模式互斥
        self.view_group = QButtonGroup(self)
        self.view_group.addButton(self.view_grid_btn)
        self.view_group.addButton(self.view_list_btn)
        self.view_group.setExclusive(True)

        # 分隔线
        line2 = QFrame()
        line2.setFrameShape(QFrame.Shape.VLine)
        line2.setStyleSheet("color: #374151;")
        main_layout.addWidget(line2)

        # 导入按钮
        self.import_btn = QPushButton("+ 导入文件夹")
        self.import_btn.setObjectName("importBtn")
        self.import_btn.clicked.connect(self.import_clicked.emit)
        main_layout.addWidget(self.import_btn)

        layout.addWidget(main_bar)

        # ===== 筛选栏 =====
        self.filter_bar = FilterBar()
        self.filter_bar.filter_changed.connect(self.filter_changed.emit)
        layout.addWidget(self.filter_bar)

    def _setup_style(self):
        """设置样式"""
        self.setStyleSheet("""
            QWidget {
                background-color: #1F2937;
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

            QLineEdit::placeholder {
                color: #9CA3AF;
            }

            QComboBox {
                background-color: #374151;
                border: 1px solid #4B5563;
                border-radius: 6px;
                padding: 6px 12px;
                color: #F9FAFB;
                min-width: 100px;
            }

            QComboBox::drop-down {
                border: none;
                width: 24px;
            }

            QComboBox QAbstractItemView {
                background-color: #374151;
                color: #F9FAFB;
                border: 1px solid #4B5563;
                selection-background-color: #6366F1;
            }

            QPushButton {
                background-color: #374151;
                border: 1px solid #4B5563;
                border-radius: 6px;
                padding: 6px 16px;
                color: #F9FAFB;
                font-size: 13px;
            }

            QPushButton:hover {
                background-color: #4B5563;
            }

            QPushButton:checked {
                background-color: #6366F1;
                border-color: #6366F1;
            }

            QPushButton#importBtn {
                background-color: #6366F1;
                border-color: #6366F1;
                font-weight: 500;
            }

            QPushButton#importBtn:hover {
                background-color: #4F46E5;
            }

            QLabel {
                color: #9CA3AF;
                font-size: 13px;
            }
        """)

    def _on_sort_changed(self):
        """排序改变"""
        field = self.sort_combo.currentData()
        descending = self.sort_order_btn.isChecked()
        self.sort_order_btn.setText("▼" if descending else "▲")
        self.sort_changed.emit(field, descending)

    def focus_search(self):
        """聚焦搜索框"""
        self.search_input.setFocus()
        self.search_input.selectAll()

    def update_tag_filters(self, tags: list):
        """更新标签筛选"""
        self.filter_bar.update_tag_menu(tags)

    def get_filters(self) -> dict:
        """获取筛选条件"""
        return self.filter_bar.get_filters()
