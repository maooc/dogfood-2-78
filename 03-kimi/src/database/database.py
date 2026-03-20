# -*- coding: utf-8 -*-
"""
SQLite 数据库管理
"""

import sqlite3
import json
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
from contextlib import contextmanager
from datetime import datetime
import threading

from src.models.asset import Asset, AssetType
from src.models.folder import Folder
from src.models.tag import Tag


class Database:
    """SQLite数据库管理类"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, db_path: Optional[str] = None):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, db_path: Optional[str] = None):
        if self._initialized:
            return
            
        if db_path is None:
            # 默认存储在用户数据目录
            data_dir = Path.home() / ".assetvault"
            data_dir.mkdir(exist_ok=True)
            db_path = data_dir / "assetvault.db"
        
        self.db_path = str(db_path)
        self._local = threading.local()
        self._initialized = True
        
        # 初始化数据库
        self._init_database()
    
    def _get_connection(self) -> sqlite3.Connection:
        """获取线程本地连接"""
        if not hasattr(self._local, 'connection') or self._local.connection is None:
            self._local.connection = sqlite3.connect(self.db_path)
            self._local.connection.row_factory = sqlite3.Row
            # 启用外键约束
            self._local.connection.execute("PRAGMA foreign_keys = ON")
        return self._local.connection
    
    @contextmanager
    def transaction(self):
        """事务上下文管理器"""
        conn = self._get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    
    def _init_database(self):
        """初始化数据库表结构"""
        with self.transaction() as conn:
            cursor = conn.cursor()
            
            # 文件夹表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS folders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    path TEXT UNIQUE NOT NULL,
                    description TEXT,
                    asset_count INTEGER DEFAULT 0,
                    total_size INTEGER DEFAULT 0,
                    auto_scan BOOLEAN DEFAULT 1,
                    scan_interval INTEGER DEFAULT 300,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_scanned_at TIMESTAMP,
                    config TEXT
                )
            """)
            
            # 素材表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS assets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    path TEXT UNIQUE NOT NULL,
                    relative_path TEXT,
                    size INTEGER DEFAULT 0,
                    extension TEXT,
                    asset_type TEXT,
                    mime_type TEXT,
                    checksum TEXT,
                    width INTEGER,
                    height INTEGER,
                    duration REAL,
                    rating INTEGER DEFAULT 0,
                    is_favorite BOOLEAN DEFAULT 0,
                    description TEXT,
                    folder_id INTEGER,
                    thumbnail_path TEXT,
                    created_at TIMESTAMP,
                    modified_at TIMESTAMP,
                    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_accessed_at TIMESTAMP,
                    metadata TEXT,
                    FOREIGN KEY (folder_id) REFERENCES folders(id) ON DELETE SET NULL
                )
            """)
            
            # 标签表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    color TEXT DEFAULT '#6366F1',
                    description TEXT,
                    usage_count INTEGER DEFAULT 0,
                    is_system BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    metadata TEXT
                )
            """)
            
            # 素材-标签关联表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS asset_tags (
                    asset_id INTEGER,
                    tag_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (asset_id, tag_id),
                    FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE,
                    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
                )
            """)
            
            # 创建索引
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_assets_folder ON assets(folder_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_assets_type ON assets(asset_type)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_assets_favorite ON assets(is_favorite)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_assets_rating ON assets(rating)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_assets_name ON assets(name)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_assets_modified ON assets(modified_at)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_asset_tags_tag ON asset_tags(tag_id)")
            
            # 插入默认标签
            default_tags = [
                ('收藏', '#EF4444', '快速访问的素材'),
                ('待整理', '#F59E0B', '需要进一步整理的素材'),
                ('已使用', '#22C55E', '已经在项目中使用的素材'),
            ]
            for name, color, desc in default_tags:
                cursor.execute("""
                    INSERT OR IGNORE INTO tags (name, color, description, is_system)
                    VALUES (?, ?, ?, 1)
                """, (name, color, desc))
    
    # ==================== Folder 操作 ====================
    
    def create_folder(self, folder: Folder) -> int:
        """创建文件夹记录，返回ID"""
        with self.transaction() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO folders (name, path, description, auto_scan, scan_interval, config)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                folder.name, folder.path, folder.description,
                folder.auto_scan, folder.scan_interval,
                json.dumps(folder.config) if folder.config else None
            ))
            return cursor.lastrowid
    
    def get_folder(self, folder_id: int) -> Optional[Folder]:
        """根据ID获取文件夹"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM folders WHERE id = ?", (folder_id,))
        row = cursor.fetchone()
        return self._row_to_folder(row) if row else None
    
    def get_folder_by_path(self, path: str) -> Optional[Folder]:
        """根据路径获取文件夹"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM folders WHERE path = ?", (path,))
        row = cursor.fetchone()
        return self._row_to_folder(row) if row else None
    
    def get_all_folders(self) -> List[Folder]:
        """获取所有文件夹"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM folders WHERE is_active = 1 ORDER BY created_at DESC")
        return [self._row_to_folder(row) for row in cursor.fetchall()]
    
    def update_folder(self, folder: Folder) -> bool:
        """更新文件夹信息"""
        with self.transaction() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE folders SET
                    name = ?, description = ?, asset_count = ?, total_size = ?,
                    auto_scan = ?, scan_interval = ?, updated_at = ?, last_scanned_at = ?,
                    config = ?
                WHERE id = ?
            """, (
                folder.name, folder.description, folder.asset_count, folder.total_size,
                folder.auto_scan, folder.scan_interval, datetime.now(), folder.last_scanned_at,
                json.dumps(folder.config) if folder.config else None,
                folder.id
            ))
            return cursor.rowcount > 0
    
    def delete_folder(self, folder_id: int) -> bool:
        """删除文件夹（软删除）"""
        with self.transaction() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE folders SET is_active = 0, updated_at = ? WHERE id = ?
            """, (datetime.now(), folder_id))
            return cursor.rowcount > 0
    
    def _row_to_folder(self, row: sqlite3.Row) -> Folder:
        """将数据库行转换为Folder对象"""
        data = dict(row)
        if data.get('config'):
            try:
                data['config'] = json.loads(data['config'])
            except json.JSONDecodeError:
                data['config'] = {}
        return Folder.from_dict(data)
    
    # ==================== Asset 操作 ====================
    
    def create_asset(self, asset: Asset) -> int:
        """创建素材记录，返回ID"""
        with self.transaction() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO assets (
                    name, path, relative_path, size, extension, asset_type, mime_type,
                    checksum, width, height, duration, rating, is_favorite, description,
                    folder_id, thumbnail_path, created_at, modified_at, imported_at, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                asset.name, asset.path, asset.relative_path, asset.size, asset.extension,
                asset.asset_type.value, asset.mime_type, asset.checksum, asset.width,
                asset.height, asset.duration, asset.rating, asset.is_favorite,
                asset.description, asset.folder_id, asset.thumbnail_path,
                asset.created_at, asset.modified_at, asset.imported_at,
                json.dumps(asset.metadata) if asset.metadata else None
            ))
            return cursor.lastrowid
    
    def get_asset(self, asset_id: int) -> Optional[Asset]:
        """根据ID获取素材"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM assets WHERE id = ?", (asset_id,))
        row = cursor.fetchone()
        if not row:
            return None
        asset = self._row_to_asset(row)
        asset.tags = self.get_asset_tags(asset_id)
        return asset
    
    def get_asset_by_path(self, path: str) -> Optional[Asset]:
        """根据路径获取素材"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM assets WHERE path = ?", (path,))
        row = cursor.fetchone()
        if not row:
            return None
        asset = self._row_to_asset(row)
        asset.tags = self.get_asset_tags(asset.id)
        return asset
    
    def get_assets(
        self,
        folder_id: Optional[int] = None,
        asset_type: Optional[AssetType] = None,
        filter_types: Optional[List[str]] = None,
        tag_ids: Optional[List[int]] = None,
        favorite_only: bool = False,
        min_rating: int = 0,
        search_query: Optional[str] = None,
        order_by: str = "imported_at",
        order_desc: bool = True,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> Tuple[List[Asset], int]:
        """
        获取素材列表，支持筛选和排序
        返回: (素材列表, 总数)
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 构建查询条件
        conditions = []
        params = []
        
        if folder_id is not None:
            conditions.append("a.folder_id = ?")
            params.append(folder_id)
        
        # 单一类型筛选（侧边栏）
        if asset_type is not None:
            conditions.append("a.asset_type = ?")
            params.append(asset_type.value)
        
        # 多类型筛选（顶部筛选栏）
        if filter_types:
            type_placeholders = ','.join('?' * len(filter_types))
            conditions.append(f"a.asset_type IN ({type_placeholders})")
            params.extend(filter_types)
        
        if favorite_only:
            conditions.append("a.is_favorite = 1")
        
        if min_rating > 0:
            conditions.append("a.rating >= ?")
            params.append(min_rating)
        
        if search_query:
            conditions.append("(a.name LIKE ? OR a.description LIKE ?)")
            search_pattern = f"%{search_query}%"
            params.extend([search_pattern, search_pattern])
        
        # 标签筛选（需要JOIN）
        join_clause = ""
        if tag_ids:
            tag_placeholders = ','.join('?' * len(tag_ids))
            join_clause = f"""
                JOIN (
                    SELECT asset_id FROM asset_tags 
                    WHERE tag_id IN ({tag_placeholders})
                    GROUP BY asset_id 
                    HAVING COUNT(DISTINCT tag_id) = ?
                ) at ON a.id = at.asset_id
            """
            params.extend(tag_ids)
            params.append(len(tag_ids))
        
        where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
        
        # 获取总数
        count_sql = f"SELECT COUNT(DISTINCT a.id) FROM assets a {join_clause} {where_clause}"
        cursor.execute(count_sql, params)
        total = cursor.fetchone()[0]
        
        # 获取数据
        order_direction = "DESC" if order_desc else "ASC"
        valid_order_fields = ['name', 'size', 'created_at', 'modified_at', 'imported_at', 'rating']
        if order_by not in valid_order_fields:
            order_by = "imported_at"
        
        sql = f"""
            SELECT DISTINCT a.* FROM assets a
            {join_clause}
            {where_clause}
            ORDER BY a.{order_by} {order_direction}
        """
        
        if limit is not None:
            sql += f" LIMIT ? OFFSET ?"
            params.extend([limit, offset])
        
        cursor.execute(sql, params)
        assets = [self._row_to_asset(row) for row in cursor.fetchall()]
        
        # 加载标签
        for asset in assets:
            asset.tags = self.get_asset_tags(asset.id)
        
        return assets, total
    
    def update_asset(self, asset: Asset) -> bool:
        """更新素材信息"""
        with self.transaction() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE assets SET
                    name = ?, relative_path = ?, size = ?, extension = ?,
                    asset_type = ?, mime_type = ?, checksum = ?, width = ?, height = ?,
                    duration = ?, rating = ?, is_favorite = ?, description = ?,
                    folder_id = ?, thumbnail_path = ?, modified_at = ?, metadata = ?
                WHERE id = ?
            """, (
                asset.name, asset.relative_path, asset.size, asset.extension,
                asset.asset_type.value, asset.mime_type, asset.checksum, asset.width,
                asset.height, asset.duration, asset.rating, asset.is_favorite,
                asset.description, asset.folder_id, asset.thumbnail_path,
                asset.modified_at,
                json.dumps(asset.metadata) if asset.metadata else None,
                asset.id
            ))
            
            # 更新标签关联
            self._update_asset_tags(conn, asset.id, asset.tags)
            
            return cursor.rowcount > 0
    
    def delete_asset(self, asset_id: int) -> bool:
        """删除素材"""
        with self.transaction() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM assets WHERE id = ?", (asset_id,))
            return cursor.rowcount > 0
    
    def _row_to_asset(self, row: sqlite3.Row) -> Asset:
        """将数据库行转换为Asset对象"""
        data = dict(row)
        if data.get('metadata'):
            try:
                data['metadata'] = json.loads(data['metadata'])
            except json.JSONDecodeError:
                data['metadata'] = {}
        return Asset.from_dict(data)
    
    # ==================== Tag 操作 ====================
    
    def create_tag(self, tag: Tag) -> int:
        """创建标签，返回ID"""
        with self.transaction() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO tags (name, color, description, metadata)
                VALUES (?, ?, ?, ?)
            """, (
                tag.name, tag.color, tag.description,
                json.dumps(tag.metadata) if tag.metadata else None
            ))
            return cursor.lastrowid
    
    def get_tag(self, tag_id: int) -> Optional[Tag]:
        """根据ID获取标签"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tags WHERE id = ?", (tag_id,))
        row = cursor.fetchone()
        return self._row_to_tag(row) if row else None
    
    def get_tag_by_name(self, name: str) -> Optional[Tag]:
        """根据名称获取标签"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tags WHERE name = ?", (name,))
        row = cursor.fetchone()
        return self._row_to_tag(row) if row else None
    
    def get_all_tags(self) -> List[Tag]:
        """获取所有标签"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tags ORDER BY usage_count DESC, name")
        return [self._row_to_tag(row) for row in cursor.fetchall()]
    
    def update_tag(self, tag: Tag) -> bool:
        """更新标签"""
        with self.transaction() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE tags SET
                    name = ?, color = ?, description = ?, usage_count = ?, updated_at = ?
                WHERE id = ?
            """, (tag.name, tag.color, tag.description, tag.usage_count, datetime.now(), tag.id))
            return cursor.rowcount > 0
    
    def delete_tag(self, tag_id: int) -> bool:
        """删除标签"""
        with self.transaction() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM tags WHERE id = ? AND is_system = 0", (tag_id,))
            return cursor.rowcount > 0
    
    def get_asset_tags(self, asset_id: int) -> List[str]:
        """获取素材的标签名称列表"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT t.name FROM tags t
            JOIN asset_tags at ON t.id = at.tag_id
            WHERE at.asset_id = ?
            ORDER BY t.name
        """, (asset_id,))
        return [row[0] for row in cursor.fetchall()]
    
    def _update_asset_tags(self, conn: sqlite3.Connection, asset_id: int, tag_names: List[str]):
        """更新素材的标签关联"""
        cursor = conn.cursor()
        
        # 删除现有标签关联
        cursor.execute("DELETE FROM asset_tags WHERE asset_id = ?", (asset_id,))
        
        # 添加新标签关联
        for tag_name in tag_names:
            # 获取或创建标签
            cursor.execute("SELECT id FROM tags WHERE name = ?", (tag_name,))
            row = cursor.fetchone()
            
            if row:
                tag_id = row[0]
            else:
                # 自动创建新标签
                color = Tag.get_color_for_name(tag_name)
                cursor.execute(
                    "INSERT INTO tags (name, color) VALUES (?, ?)",
                    (tag_name, color)
                )
                tag_id = cursor.lastrowid
            
            # 创建关联
            cursor.execute(
                "INSERT INTO asset_tags (asset_id, tag_id) VALUES (?, ?)",
                (asset_id, tag_id)
            )
        
        # 更新标签使用计数
        cursor.execute("""
            UPDATE tags SET usage_count = (
                SELECT COUNT(*) FROM asset_tags WHERE tag_id = tags.id
            )
        """)
    
    def _row_to_tag(self, row: sqlite3.Row) -> Tag:
        """将数据库行转换为Tag对象"""
        data = dict(row)
        if data.get('metadata'):
            try:
                data['metadata'] = json.loads(data['metadata'])
            except json.JSONDecodeError:
                data['metadata'] = {}
        return Tag.from_dict(data)
    
    # ==================== 统计操作 ====================
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取数据库统计信息"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        stats = {}
        
        # 素材总数
        cursor.execute("SELECT COUNT(*) FROM assets")
        stats['total_assets'] = cursor.fetchone()[0]
        
        # 各类型数量
        cursor.execute("SELECT asset_type, COUNT(*) FROM assets GROUP BY asset_type")
        stats['type_counts'] = {row[0]: row[1] for row in cursor.fetchall()}
        
        # 总大小
        cursor.execute("SELECT SUM(size) FROM assets")
        stats['total_size'] = cursor.fetchone()[0] or 0
        
        # 文件夹数
        cursor.execute("SELECT COUNT(*) FROM folders WHERE is_active = 1")
        stats['folder_count'] = cursor.fetchone()[0]
        
        # 标签数
        cursor.execute("SELECT COUNT(*) FROM tags")
        stats['tag_count'] = cursor.fetchone()[0]
        
        # 收藏数
        cursor.execute("SELECT COUNT(*) FROM assets WHERE is_favorite = 1")
        stats['favorite_count'] = cursor.fetchone()[0]
        
        return stats
    
    def close(self):
        """关闭数据库连接"""
        if hasattr(self._local, 'connection') and self._local.connection:
            self._local.connection.close()
            self._local.connection = None


# 全局数据库实例
def get_db() -> Database:
    """获取数据库实例"""
    return Database()
