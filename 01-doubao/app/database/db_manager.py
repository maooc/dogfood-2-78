import sqlite3
import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path

class DatabaseManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance
    
    def _init(self):
        self.db_path = Path.home() / ".material_library.db"
        self.conn = None
        self._connect()
        self._create_tables()
    
    def _connect(self):
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
    
    def _create_tables(self):
        cursor = self.conn.cursor()
        
        # 素材表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS materials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT UNIQUE NOT NULL,
                file_name TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                created_at TIMESTAMP NOT NULL,
                updated_at TIMESTAMP NOT NULL,
                thumbnail_path TEXT,
                width INTEGER,
                height INTEGER,
                duration INTEGER,
                rating INTEGER DEFAULT 0,
                is_favorite BOOLEAN DEFAULT 0,
                tags TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                folder_id INTEGER,
                last_accessed TIMESTAMP,
                file_extension TEXT,
                mime_type TEXT,
                bitrate INTEGER,
                sample_rate INTEGER,
                channels INTEGER,
                page_count INTEGER,
                author TEXT,
                title TEXT,
                album TEXT,
                genre TEXT,
                FOREIGN KEY (folder_id) REFERENCES folders (id)
            )
        ''')
        
        # 文件夹表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS folders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                parent_id INTEGER,
                is_monitored BOOLEAN DEFAULT 1,
                last_scanned TIMESTAMP,
                FOREIGN KEY (parent_id) REFERENCES folders (id)
            )
        ''')
        
        # 标签表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                color TEXT DEFAULT '#6B7280',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 素材-标签关联表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS material_tags (
                material_id INTEGER,
                tag_id INTEGER,
                PRIMARY KEY (material_id, tag_id),
                FOREIGN KEY (material_id) REFERENCES materials (id),
                FOREIGN KEY (tag_id) REFERENCES tags (id)
            )
        ''')
        
        # 收藏夹表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS collections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                color TEXT DEFAULT '#3B82F6',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 素材-收藏夹关联表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS collection_materials (
                collection_id INTEGER,
                material_id INTEGER,
                PRIMARY KEY (collection_id, material_id),
                FOREIGN KEY (collection_id) REFERENCES collections (id),
                FOREIGN KEY (material_id) REFERENCES materials (id)
            )
        ''')
        
        # 设置表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建索引优化查询性能（处理大量文件时的查询速度优化）
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_materials_file_path ON materials (file_path)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_materials_file_type ON materials (file_type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_materials_created_at ON materials (created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_materials_is_favorite ON materials (is_favorite)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_materials_folder_id ON materials (folder_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_materials_rating ON materials (rating)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_material_tags_tag_id ON material_tags (tag_id)')
        
        self.conn.commit()
    
    def execute(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        return cursor
    
    def commit(self):
        self.conn.commit()
    
    def close(self):
        if self.conn:
            self.conn.close()
    
    # 素材相关方法
    def add_material(self, material_data: Dict[str, Any]) -> int:
        cursor = self.execute('''
            INSERT OR REPLACE INTO materials 
            (file_path, file_name, file_type, file_size, created_at, updated_at, 
             thumbnail_path, width, height, duration, rating, is_favorite, tags, notes, folder_id, last_accessed,
             file_extension, mime_type, bitrate, sample_rate, channels, page_count, author, title, album, genre)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            material_data.get('file_path'),
            material_data.get('file_name'),
            material_data.get('file_type'),
            material_data.get('file_size'),
            material_data.get('created_at'),
            material_data.get('updated_at'),
            material_data.get('thumbnail_path'),
            material_data.get('width'),
            material_data.get('height'),
            material_data.get('duration'),
            material_data.get('rating', 0),
            material_data.get('is_favorite', False),
            material_data.get('tags', ''),
            material_data.get('notes', ''),
            material_data.get('folder_id'),
            material_data.get('last_accessed'),
            material_data.get('file_extension'),
            material_data.get('mime_type'),
            material_data.get('bitrate'),
            material_data.get('sample_rate'),
            material_data.get('channels'),
            material_data.get('page_count'),
            material_data.get('author'),
            material_data.get('title'),
            material_data.get('album'),
            material_data.get('genre')
        ))
        return cursor.lastrowid
    
    def add_materials_batch(self, materials: List[Dict[str, Any]]) -> bool:
        """批量添加素材（用于大量文件导入时的性能优化）"""
        if not materials:
            return True
        
        cursor = self.conn.cursor()
        try:
            for material_data in materials:
                cursor.execute('''
                    INSERT OR IGNORE INTO materials 
                    (file_path, file_name, file_type, file_size, created_at, updated_at, 
                     thumbnail_path, width, height, duration, rating, is_favorite, tags, notes, folder_id, last_accessed,
                     file_extension, mime_type, bitrate, sample_rate, channels, page_count, author, title, album, genre)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    material_data.get('file_path'),
                    material_data.get('file_name'),
                    material_data.get('file_type'),
                    material_data.get('file_size'),
                    material_data.get('created_at'),
                    material_data.get('updated_at'),
                    material_data.get('thumbnail_path'),
                    material_data.get('width'),
                    material_data.get('height'),
                    material_data.get('duration'),
                    material_data.get('rating', 0),
                    material_data.get('is_favorite', False),
                    material_data.get('tags', ''),
                    material_data.get('notes', ''),
                    material_data.get('folder_id'),
                    material_data.get('last_accessed'),
                    material_data.get('file_extension'),
                    material_data.get('mime_type'),
                    material_data.get('bitrate'),
                    material_data.get('sample_rate'),
                    material_data.get('channels'),
                    material_data.get('page_count'),
                    material_data.get('author'),
                    material_data.get('title'),
                    material_data.get('album'),
                    material_data.get('genre')
                ))
            self.commit()
            return True
        except Exception as e:
            print(f"批量插入失败: {e}")
            self.conn.rollback()
            return False
    
    def get_material_by_path(self, file_path: str) -> Optional[Dict[str, Any]]:
        cursor = self.execute('SELECT * FROM materials WHERE file_path = ?', (file_path,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def update_material(self, material_id: int, updates: Dict[str, Any]):
        set_clause = ', '.join([f'{k} = ?' for k in updates.keys()])
        params = list(updates.values()) + [material_id]
        self.execute(f'UPDATE materials SET {set_clause} WHERE id = ?', params)
        self.commit()
    
    def delete_material(self, material_id: int):
        self.execute('DELETE FROM materials WHERE id = ?', (material_id,))
        self.commit()
    
    def get_materials(self, offset: int = 0, limit: int = 50, filters: Dict = None, 
                      search_query: str = None, sort_by: str = 'created_at', 
                      sort_order: str = 'DESC') -> List[Dict[str, Any]]:
        query = 'SELECT * FROM materials'
        params = []
        where_clauses = []
        
        if filters:
            for key, value in filters.items():
                if isinstance(value, list):
                    placeholders = ', '.join(['?'] * len(value))
                    where_clauses.append(f'{key} IN ({placeholders})')
                    params.extend(value)
                else:
                    where_clauses.append(f'{key} = ?')
                    params.append(value)
        
        # 搜索功能
        if search_query and search_query.strip():
            search_terms = search_query.strip().split()
            search_conditions = []
            for term in search_terms:
                search_conditions.append('file_name LIKE ?')
                params.append(f'%{term}%')
            where_clauses.append('(' + ' AND '.join(search_conditions) + ')')
        
        if where_clauses:
            query += ' WHERE ' + ' AND '.join(where_clauses)
        
        # 排序功能
        valid_sort_columns = ['created_at', 'file_name', 'file_size', 'file_type', 'rating', 'updated_at']
        if sort_by in valid_sort_columns:
            sort_dir = 'DESC' if sort_order.upper() == 'DESC' else 'ASC'
            query += f' ORDER BY {sort_by} {sort_dir}'
        else:
            query += ' ORDER BY created_at DESC'
        
        query += ' LIMIT ? OFFSET ?'
        params.extend([limit, offset])
        
        cursor = self.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def get_materials_by_tag(self, tag_id: int, offset: int = 0, limit: int = 50) -> List[Dict[str, Any]]:
        """通过标签ID获取素材"""
        cursor = self.execute('''
            SELECT m.* FROM materials m
            JOIN material_tags mt ON m.id = mt.material_id
            WHERE mt.tag_id = ?
            ORDER BY m.created_at DESC LIMIT ? OFFSET ?
        ''', (tag_id, limit, offset))
        return [dict(row) for row in cursor.fetchall()]
    
    def get_materials_count_by_tag(self, tag_id: int) -> int:
        """获取指定标签的素材数量"""
        cursor = self.execute('''
            SELECT COUNT(*) as count FROM material_tags
            WHERE tag_id = ?
        ''', (tag_id,))
        result = cursor.fetchone()
        return result['count'] if result else 0
    
    def get_materials_count(self, filters: Dict = None, search_query: str = None) -> int:
        """获取素材总数"""
        query = 'SELECT COUNT(*) as count FROM materials'
        params = []
        where_clauses = []
        
        if filters:
            for key, value in filters.items():
                if isinstance(value, list):
                    placeholders = ', '.join(['?'] * len(value))
                    where_clauses.append(f'{key} IN ({placeholders})')
                    params.extend(value)
                else:
                    where_clauses.append(f'{key} = ?')
                    params.append(value)
        
        if search_query and search_query.strip():
            search_terms = search_query.strip().split()
            search_conditions = []
            for term in search_terms:
                search_conditions.append('file_name LIKE ?')
                params.append(f'%{term}%')
            where_clauses.append('(' + ' AND '.join(search_conditions) + ')')
        
        if where_clauses:
            query += ' WHERE ' + ' AND '.join(where_clauses)
        
        cursor = self.execute(query, params)
        result = cursor.fetchone()
        return result['count'] if result else 0
    
    def remove_material_tag(self, material_id: int, tag_id: int):
        """移除素材的标签"""
        self.execute('DELETE FROM material_tags WHERE material_id = ? AND tag_id = ?', 
                    (material_id, tag_id))
        self.commit()
    
    def get_or_create_tag(self, name: str, color: str = '#6B7280') -> int:
        """获取或创建标签"""
        cursor = self.execute('SELECT id FROM tags WHERE name = ?', (name,))
        result = cursor.fetchone()
        if result:
            return result['id']
        return self.add_tag(name, color)
    
    # 文件夹相关方法
    def add_folder(self, path: str, name: str, parent_id: int = None) -> int:
        cursor = self.execute('''
            INSERT OR IGNORE INTO folders (path, name, parent_id)
            VALUES (?, ?, ?)
        ''', (path, name, parent_id))
        self.commit()
        return cursor.lastrowid
    
    def get_folders(self, parent_id: int = None) -> List[Dict[str, Any]]:
        if parent_id is None:
            cursor = self.execute('SELECT * FROM folders WHERE parent_id IS NULL')
        else:
            cursor = self.execute('SELECT * FROM folders WHERE parent_id = ?', (parent_id,))
        return [dict(row) for row in cursor.fetchall()]
    
    def get_all_folders(self) -> List[Dict[str, Any]]:
        cursor = self.execute('SELECT * FROM folders ORDER BY name')
        return [dict(row) for row in cursor.fetchall()]
    
    # 标签相关方法
    def add_tag(self, name: str, color: str = '#6B7280') -> int:
        cursor = self.execute('INSERT OR IGNORE INTO tags (name, color) VALUES (?, ?)', (name, color))
        self.commit()
        return cursor.lastrowid
    
    def get_tags(self) -> List[Dict[str, Any]]:
        cursor = self.execute('SELECT * FROM tags ORDER BY name')
        return [dict(row) for row in cursor.fetchall()]
    
    def tag_material(self, material_id: int, tag_id: int):
        self.execute('INSERT OR IGNORE INTO material_tags (material_id, tag_id) VALUES (?, ?)', (material_id, tag_id))
        self.commit()
    
    def get_material_tags(self, material_id: int) -> List[Dict[str, Any]]:
        cursor = self.execute('''
            SELECT t.* FROM tags t
            JOIN material_tags mt ON t.id = mt.tag_id
            WHERE mt.material_id = ?
        ''', (material_id,))
        return [dict(row) for row in cursor.fetchall()]
    
    # 设置相关方法
    def get_setting(self, key: str, default: Any = None) -> Any:
        cursor = self.execute('SELECT value FROM settings WHERE key = ?', (key,))
        row = cursor.fetchone()
        return row['value'] if row else default
    
    def set_setting(self, key: str, value: Any):
        self.execute('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)', (key, str(value)))
        self.commit()
