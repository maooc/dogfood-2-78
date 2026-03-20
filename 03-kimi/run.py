#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AssetVault 启动脚本
"""

import sys
import os

# 确保使用正确的Python路径
if __name__ == "__main__":
    # 运行主程序
    os.execl(sys.executable, sys.executable, "main.py", *sys.argv[1:])
