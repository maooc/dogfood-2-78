import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Tuple
from contextlib import contextmanager

from .models import Asset, Category, Tag, AssetTag, Collection, Folder, AssetType


class DatabaseManager:
    DB_VERSION = 1
    
    def __init__(self, db_path: Path):
        self.db_path = str(db_path)
        self._connection = None
    
    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def _check_db_version(self, conn):
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='db_version'")
        if cursor.fetchone():
            cursor.execute("SELECT version FROM db_version")
            row = cursor.fetchone()
            if row and row[0] == self.DB_VERSION:
                return True
        return False
    
    def _reset_database(self, conn):
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        for table in tables:
            if table[0] not in ('sqlite_sequence',):
                cursor.execute(f"DROP TABLE IF EXISTS {table[0]}")
    
    def init_database(self):
        with self.get_connection() as conn:
            if not self._check_db_version(conn):
                self._reset_database(conn)
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS folders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    path TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    is_watched INTEGER DEFAULT 1,
                    last_scan_at TEXT,
                    file_count INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    parent_id INTEGER,
                    color TEXT DEFAULT '#5B9BD5',
                    icon TEXT DEFAULT '',
                    sort_order INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (parent_id) REFERENCES categories(id) ON DELETE SET NULL
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    color TEXT DEFAULT '#808080',
                    usage_count INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS assets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename TEXT NOT NULL,
                    filepath TEXT UNIQUE NOT NULL,
                    file_size INTEGER DEFAULT 0,
                    file_type TEXT DEFAULT 'unknown',
                    mime_type TEXT DEFAULT '',
                    width INTEGER,
                    height INTEGER,
                    duration REAL,
                    fps REAL,
                    bitrate INTEGER,
                    thumbnail_path TEXT,
                    category_id INTEGER,
                    folder_id INTEGER,
                    rating INTEGER DEFAULT 0,
                    is_favorite INTEGER DEFAULT 0,
                    description TEXT DEFAULT '',
                    metadata TEXT DEFAULT '{}',
                    hash_md5 TEXT DEFAULT '',
                    hash_perceptual TEXT DEFAULT '',
                    created_at TEXT,
                    modified_at TEXT,
                    imported_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    last_accessed_at TEXT,
                    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
                    FOREIGN KEY (folder_id) REFERENCES folders(id) ON DELETE SET NULL
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS asset_tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    asset_id INTEGER NOT NULL,
                    tag_id INTEGER NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE,
                    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE,
                    UNIQUE(asset_id, tag_id)
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS collections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    cover_asset_id INTEGER,
                    is_smart INTEGER DEFAULT 0,
                    smart_filter TEXT DEFAULT '',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (cover_asset_id) REFERENCES assets(id) ON DELETE SET NULL
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS collection_assets (
                    collection_id INTEGER NOT NULL,
                    asset_id INTEGER NOT NULL,
                    sort_order INTEGER DEFAULT 0,
                    added_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (collection_id, asset_id),
                    FOREIGN KEY (collection_id) REFERENCES collections(id) ON DELETE CASCADE,
                    FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE
                )
            ''')
            
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_assets_filepath ON assets(filepath)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_assets_file_type ON assets(file_type)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_assets_category_id ON assets(category_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_assets_folder_id ON assets(folder_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_assets_rating ON assets(rating)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_assets_is_favorite ON assets(is_favorite)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_assets_filename ON assets(filename)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_asset_tags_asset_id ON asset_tags(asset_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_asset_tags_tag_id ON asset_tags(tag_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_folders_path ON folders(path)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_categories_parent_id ON categories(parent_id)')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS db_version (
                    version INTEGER PRIMARY KEY
                )
            ''')
            cursor.execute('INSERT OR REPLACE INTO db_version (version) VALUES (?)', (self.DB_VERSION,))
            
            self._init_default_categories(cursor)
            
            conn.commit()
    
    def _init_default_categories(self, cursor):
        default_categories = [
            ('全部素材', None, '#5B9BD5', 'folder', 0),
            ('图片', None, '#70AD47', 'image', 1),
            ('视频', None, '#ED7D31', 'video', 2),
            ('音频', None, '#FFC000', 'audio', 3),
            ('文档', None, '#7030A0', 'document', 4),
            ('收藏', None, '#FF6B6B', 'star', 5),
        ]
        
        for name, parent_id, color, icon, sort_order in default_categories:
            cursor.execute(
                'SELECT id FROM categories WHERE name = ?', (name,)
            )
            if not cursor.fetchone():
                cursor.execute(
                    'INSERT INTO categories (name, parent_id, color, icon, sort_order) VALUES (?, ?, ?, ?, ?)',
                    (name, parent_id, color, icon, sort_order)
                )
    
    def add_folder(self, path: str, name: str) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT OR REPLACE INTO folders (path, name) VALUES (?, ?)',
                (path, name)
            )
            conn.commit()
            return cursor.lastrowid
    
    def get_folder_by_path(self, path: str) -> Optional[Folder]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM folders WHERE path = ?', (path,))
            row = cursor.fetchone()
            if row:
                return self._row_to_folder(row)
            return None
    
    def get_all_folders(self) -> List[Folder]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM folders ORDER BY name')
            return [self._row_to_folder(row) for row in cursor.fetchall()]
    
    def update_folder_scan(self, folder_id: int, file_count: int):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE folders SET last_scan_at = ?, file_count = ? WHERE id = ?',
                (datetime.now().isoformat(), file_count, folder_id)
            )
            conn.commit()
    
    def delete_folder(self, folder_id: int):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM folders WHERE id = ?', (folder_id,))
            conn.commit()
    
    def add_asset(self, asset: Asset) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO assets (
                    filename, filepath, file_size, file_type, mime_type,
                    width, height, duration, fps, bitrate, thumbnail_path,
                    category_id, folder_id, rating, is_favorite, description,
                    metadata, hash_md5, hash_perceptual, created_at, modified_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                asset.filename, asset.filepath, asset.file_size, asset.file_type,
                asset.mime_type, asset.width, asset.height, asset.duration,
                asset.fps, asset.bitrate, asset.thumbnail_path, asset.category_id,
                asset.folder_id, asset.rating, int(asset.is_favorite), asset.description,
                asset.metadata, asset.hash_md5, asset.hash_perceptual,
                asset.created_at.isoformat() if asset.created_at else None,
                asset.modified_at.isoformat() if asset.modified_at else None
            ))
            conn.commit()
            return cursor.lastrowid
    
    def get_asset_by_path(self, filepath: str) -> Optional[Asset]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM assets WHERE filepath = ?', (filepath,))
            row = cursor.fetchone()
            if row:
                return self._row_to_asset(row)
            return None
    
    def get_asset_by_id(self, asset_id: int) -> Optional[Asset]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM assets WHERE id = ?', (asset_id,))
            row = cursor.fetchone()
            if row:
                asset = self._row_to_asset(row)
                asset.tags = self.get_tags_for_asset(asset_id)
                return asset
            return None
    
    def get_assets(self, 
                   file_type: Optional[str] = None,
                   category_id: Optional[int] = None,
                   folder_id: Optional[int] = None,
                   is_favorite: Optional[bool] = None,
                   tags: Optional[List[str]] = None,
                   search_query: Optional[str] = None,
                   rating_min: Optional[int] = None,
                   sort_by: str = 'imported_at',
                   sort_order: str = 'DESC',
                   limit: Optional[int] = None,
                   offset: int = 0) -> List[Asset]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            query = 'SELECT DISTINCT a.* FROM assets a'
            params = []
            conditions = []
            
            if tags:
                query += ' JOIN asset_tags at ON a.id = at.asset_id JOIN tags t ON at.tag_id = t.id'
                placeholders = ','.join('?' * len(tags))
                conditions.append(f't.name IN ({placeholders})')
                params.extend(tags)
            
            if file_type and file_type != 'all':
                conditions.append('a.file_type = ?')
                params.append(file_type)
            
            if category_id is not None:
                conditions.append('a.category_id = ?')
                params.append(category_id)
            
            if folder_id is not None:
                conditions.append('a.folder_id = ?')
                params.append(folder_id)
            
            if is_favorite is not None:
                conditions.append('a.is_favorite = ?')
                params.append(int(is_favorite))
            
            if search_query:
                conditions.append('(a.filename LIKE ? OR a.description LIKE ?)')
                params.extend([f'%{search_query}%', f'%{search_query}%'])
            
            if rating_min is not None:
                conditions.append('a.rating >= ?')
                params.append(rating_min)
            
            if conditions:
                query += ' WHERE ' + ' AND '.join(conditions)
            
            valid_sort_columns = {'filename', 'file_size', 'file_type', 'rating', 
                                 'imported_at', 'modified_at', 'created_at'}
            if sort_by not in valid_sort_columns:
                sort_by = 'imported_at'
            
            sort_order = 'DESC' if sort_order.upper() == 'DESC' else 'ASC'
            query += f' ORDER BY a.{sort_by} {sort_order}'
            
            if limit:
                query += ' LIMIT ? OFFSET ?'
                params.extend([limit, offset])
            
            cursor.execute(query, params)
            assets = [self._row_to_asset(row) for row in cursor.fetchall()]
            
            for asset in assets:
                asset.tags = self.get_tags_for_asset(asset.id)
            
            return assets
    
    def count_assets(self,
                     file_type: Optional[str] = None,
                     category_id: Optional[int] = None,
                     folder_id: Optional[int] = None,
                     is_favorite: Optional[bool] = None,
                     search_query: Optional[str] = None,
                     rating_min: Optional[int] = None) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            query = 'SELECT COUNT(*) FROM assets'
            params = []
            conditions = []
            
            if file_type and file_type != 'all':
                conditions.append('file_type = ?')
                params.append(file_type)
            
            if category_id is not None:
                conditions.append('category_id = ?')
                params.append(category_id)
            
            if folder_id is not None:
                conditions.append('folder_id = ?')
                params.append(folder_id)
            
            if is_favorite is not None:
                conditions.append('is_favorite = ?')
                params.append(int(is_favorite))
            
            if search_query:
                conditions.append('(filename LIKE ? OR description LIKE ?)')
                params.extend([f'%{search_query}%', f'%{search_query}%'])
            
            if rating_min is not None:
                conditions.append('rating >= ?')
                params.append(rating_min)
            
            if conditions:
                query += ' WHERE ' + ' AND '.join(conditions)
            
            cursor.execute(query, params)
            return cursor.fetchone()[0]
    
    def update_asset(self, asset: Asset):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE assets SET
                    filename = ?, filepath = ?, file_size = ?, file_type = ?,
                    mime_type = ?, width = ?, height = ?, duration = ?, fps = ?,
                    bitrate = ?, thumbnail_path = ?, category_id = ?, folder_id = ?,
                    rating = ?, is_favorite = ?, description = ?, metadata = ?,
                    hash_md5 = ?, hash_perceptual = ?, modified_at = ?, last_accessed_at = ?
                WHERE id = ?
            ''', (
                asset.filename, asset.filepath, asset.file_size, asset.file_type,
                asset.mime_type, asset.width, asset.height, asset.duration,
                asset.fps, asset.bitrate, asset.thumbnail_path, asset.category_id,
                asset.folder_id, asset.rating, int(asset.is_favorite), asset.description,
                asset.metadata, asset.hash_md5, asset.hash_perceptual,
                asset.modified_at.isoformat() if asset.modified_at else None,
                asset.last_accessed_at.isoformat() if asset.last_accessed_at else None,
                asset.id
            ))
            conn.commit()
    
    def update_asset_favorite(self, asset_id: int, is_favorite: bool):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE assets SET is_favorite = ? WHERE id = ?',
                (int(is_favorite), asset_id)
            )
            conn.commit()
    
    def update_asset_rating(self, asset_id: int, rating: int):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE assets SET rating = ? WHERE id = ?',
                (rating, asset_id)
            )
            conn.commit()
    
    def delete_asset(self, asset_id: int):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM assets WHERE id = ?', (asset_id,))
            conn.commit()
    
    def delete_assets_by_folder(self, folder_id: int):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM assets WHERE folder_id = ?', (folder_id,))
            conn.commit()
    
    def add_tag(self, name: str, color: str = '#808080') -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    'INSERT INTO tags (name, color) VALUES (?, ?)',
                    (name, color)
                )
                conn.commit()
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                cursor.execute('SELECT id FROM tags WHERE name = ?', (name,))
                return cursor.fetchone()[0]
    
    def get_tag_by_name(self, name: str) -> Optional[Tag]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM tags WHERE name = ?', (name,))
            row = cursor.fetchone()
            if row:
                return self._row_to_tag(row)
            return None
    
    def get_all_tags(self) -> List[Tag]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM tags ORDER BY usage_count DESC, name')
            return [self._row_to_tag(row) for row in cursor.fetchall()]
    
    def get_tags_for_asset(self, asset_id: int) -> List[Tag]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT t.* FROM tags t
                JOIN asset_tags at ON t.id = at.tag_id
                WHERE at.asset_id = ?
                ORDER BY t.name
            ''', (asset_id,))
            return [self._row_to_tag(row) for row in cursor.fetchall()]
    
    def add_tag_to_asset(self, asset_id: int, tag_id: int):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    'INSERT INTO asset_tags (asset_id, tag_id) VALUES (?, ?)',
                    (asset_id, tag_id)
                )
                cursor.execute(
                    'UPDATE tags SET usage_count = usage_count + 1 WHERE id = ?',
                    (tag_id,)
                )
                conn.commit()
            except sqlite3.IntegrityError:
                pass
    
    def remove_tag_from_asset(self, asset_id: int, tag_id: int):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'DELETE FROM asset_tags WHERE asset_id = ? AND tag_id = ?',
                (asset_id, tag_id)
            )
            cursor.execute(
                'UPDATE tags SET usage_count = MAX(0, usage_count - 1) WHERE id = ?',
                (tag_id,)
            )
            conn.commit()
    
    def set_asset_rating(self, asset_id: int, rating: int):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE assets SET rating = ? WHERE id = ?',
                (max(0, min(5, rating)), asset_id)
            )
            conn.commit()
    
    def set_asset_favorite(self, asset_id: int, is_favorite: bool):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE assets SET is_favorite = ? WHERE id = ?',
                (int(is_favorite), asset_id)
            )
            conn.commit()
    
    def get_all_categories(self) -> List[Category]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM categories ORDER BY sort_order, name')
            return [self._row_to_category(row) for row in cursor.fetchall()]
    
    def add_category(self, name: str, parent_id: Optional[int] = None, 
                     color: str = '#5B9BD5') -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO categories (name, parent_id, color) VALUES (?, ?, ?)',
                (name, parent_id, color)
            )
            conn.commit()
            return cursor.lastrowid
    
    def get_category_by_name(self, name: str) -> Optional[Category]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM categories WHERE name = ?', (name,))
            row = cursor.fetchone()
            if row:
                return self._row_to_category(row)
            return None
    
    def get_asset_count_by_category(self, category_name: str) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if category_name == '全部素材':
                cursor.execute('SELECT COUNT(*) FROM assets')
            elif category_name == '收藏':
                cursor.execute('SELECT COUNT(*) FROM assets WHERE is_favorite = 1')
            else:
                type_mapping = {
                    '图片': 'image',
                    '视频': 'video',
                    '音频': 'audio',
                    '文档': 'document'
                }
                file_type = type_mapping.get(category_name)
                if file_type:
                    cursor.execute('SELECT COUNT(*) FROM assets WHERE file_type = ?', (file_type,))
                else:
                    return 0
            return cursor.fetchone()[0]
    
    def _row_to_asset(self, row: sqlite3.Row) -> Asset:
        return Asset(
            id=row['id'],
            filename=row['filename'],
            filepath=row['filepath'],
            file_size=row['file_size'],
            file_type=row['file_type'],
            mime_type=row['mime_type'],
            width=row['width'],
            height=row['height'],
            duration=row['duration'],
            fps=row['fps'],
            bitrate=row['bitrate'],
            thumbnail_path=row['thumbnail_path'],
            category_id=row['category_id'],
            folder_id=row['folder_id'],
            rating=row['rating'],
            is_favorite=bool(row['is_favorite']),
            description=row['description'],
            metadata=row['metadata'],
            hash_md5=row['hash_md5'],
            hash_perceptual=row['hash_perceptual'],
            created_at=self._parse_datetime(row['created_at']),
            modified_at=self._parse_datetime(row['modified_at']),
            imported_at=self._parse_datetime(row['imported_at']),
            last_accessed_at=self._parse_datetime(row['last_accessed_at'])
        )
    
    def _row_to_category(self, row: sqlite3.Row) -> Category:
        return Category(
            id=row['id'],
            name=row['name'],
            parent_id=row['parent_id'],
            color=row['color'],
            icon=row['icon'],
            sort_order=row['sort_order'],
            created_at=self._parse_datetime(row['created_at']),
            updated_at=self._parse_datetime(row['updated_at'])
        )
    
    def _row_to_tag(self, row: sqlite3.Row) -> Tag:
        return Tag(
            id=row['id'],
            name=row['name'],
            color=row['color'],
            usage_count=row['usage_count'],
            created_at=self._parse_datetime(row['created_at'])
        )
    
    def _row_to_folder(self, row: sqlite3.Row) -> Folder:
        return Folder(
            id=row['id'],
            path=row['path'],
            name=row['name'],
            is_watched=bool(row['is_watched']),
            last_scan_at=self._parse_datetime(row['last_scan_at']),
            file_count=row['file_count'],
            created_at=self._parse_datetime(row['created_at'])
        )
    
    def _parse_datetime(self, value: Optional[str]) -> Optional[datetime]:
        if value:
            try:
                return datetime.fromisoformat(value)
            except ValueError:
                pass
        return None
