#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试脚本 - 验证应用基本功能
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_imports():
    """测试所有导入"""
    print("测试导入...")
    
    try:
        from src.models.asset import Asset, AssetType
        from src.models.folder import Folder
        from src.models.tag import Tag
        print("✓ 模型导入成功")
    except Exception as e:
        print(f"✗ 模型导入失败: {e}")
        return False
    
    try:
        from src.database import get_db
        print("✓ 数据库导入成功")
    except Exception as e:
        print(f"✗ 数据库导入失败: {e}")
        return False
    
    try:
        from src.services.scanner import AssetScanner, ScanWorker
        from src.services.thumbnail_worker import ThumbnailWorker
        print("✓ 服务导入成功")
    except Exception as e:
        print(f"✗ 服务导入失败: {e}")
        return False
    
    try:
        from src.ui.main_window import MainWindow
        print("✓ UI导入成功")
    except Exception as e:
        print(f"✗ UI导入失败: {e}")
        return False
    
    return True

def test_database():
    """测试数据库"""
    print("\n测试数据库...")
    
    try:
        from src.database import get_db
        from src.models.folder import Folder
        
        db = get_db()
        
        # 测试统计
        stats = db.get_statistics()
        print(f"✓ 数据库统计: {stats}")
        
        # 测试标签
        tags = db.get_all_tags()
        print(f"✓ 标签数量: {len(tags)}")
        
        return True
    except Exception as e:
        print(f"✗ 数据库测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_models():
    """测试数据模型"""
    print("\n测试数据模型...")
    
    try:
        from src.models.asset import Asset, AssetType
        from src.models.folder import Folder
        from src.models.tag import Tag
        
        # 测试 AssetType
        assert AssetType.from_extension("jpg") == AssetType.IMAGE
        assert AssetType.from_extension("mp4") == AssetType.VIDEO
        print("✓ AssetType 工作正常")
        
        # 测试 Asset
        asset = Asset(
            name="test.jpg",
            path="/test/test.jpg",
            size=1024,
            extension="jpg",
            asset_type=AssetType.IMAGE
        )
        assert asset.display_size == "1.0 KB"
        print("✓ Asset 工作正常")
        
        # 测试 Folder
        folder = Folder(name="Test", path="/test")
        assert folder.name == "Test"
        print("✓ Folder 工作正常")
        
        # 测试 Tag
        tag = Tag(name="Test", color="#FF0000")
        assert tag.name == "Test"
        print("✓ Tag 工作正常")
        
        return True
    except Exception as e:
        print(f"✗ 模型测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主测试函数"""
    print("=" * 50)
    print("AssetVault 功能测试")
    print("=" * 50)
    
    results = []
    
    results.append(("导入测试", test_imports()))
    results.append(("模型测试", test_models()))
    results.append(("数据库测试", test_database()))
    
    print("\n" + "=" * 50)
    print("测试结果汇总")
    print("=" * 50)
    
    for name, passed in results:
        status = "✓ 通过" if passed else "✗ 失败"
        print(f"{name}: {status}")
    
    all_passed = all(r[1] for r in results)
    
    if all_passed:
        print("\n✓ 所有测试通过！应用可以正常运行。")
        return 0
    else:
        print("\n✗ 部分测试失败，请检查错误信息。")
        return 1

if __name__ == "__main__":
    sys.exit(main())
