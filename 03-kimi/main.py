#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AssetVault - 素材管理桌面软件
一个为内容团队设计的本地素材库工作台
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QDir
from PySide6.QtGui import QFont, QFontDatabase

from src.ui.main_window import MainWindow
from src.utils.config import Config
from src.utils.logger import setup_logger

def setup_application():
    """配置应用程序"""
    app = QApplication(sys.argv)
    app.setApplicationName("AssetVault")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("AssetVault")
    
    # 设置应用级字体
    font = QFont("Inter", 10)
    font.setStyleHint(QFont.StyleHint.SansSerif)
    app.setFont(font)
    
    # 启用高分屏支持
    app.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    
    # 设置样式
    app.setStyle("Fusion")
    
    return app

def main():
    """主入口函数"""
    # 初始化配置
    config = Config()
    
    # 设置日志
    logger = setup_logger()
    logger.info("AssetVault 启动中...")
    
    # 创建应用
    app = setup_application()
    
    # 创建并显示主窗口
    window = MainWindow()
    window.show()
    
    logger.info("AssetVault 已启动")
    
    # 运行应用
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
