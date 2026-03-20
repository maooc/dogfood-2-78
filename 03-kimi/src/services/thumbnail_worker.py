# -*- coding: utf-8 -*-
"""
缩略图生成工作线程
"""

import logging
from typing import List, Optional, Callable
from pathlib import Path
from queue import Queue, Empty
from threading import Thread, Event

from PySide6.QtCore import QObject, Signal, QRunnable, QThreadPool

from src.models.asset import Asset
from src.utils.thumbnail import ThumbnailGenerator
from src.database import get_db

logger = logging.getLogger(__name__)


class ThumbnailTask(QRunnable):
    """缩略图生成任务"""
    
    def __init__(
        self,
        asset: Asset,
        generator: ThumbnailGenerator,
        callback: Optional[Callable[[Asset, Optional[str]], None]] = None
    ):
        super().__init__()
        self.asset = asset
        self.generator = generator
        self.callback = callback
        self.setAutoDelete(True)
    
    def run(self):
        """执行任务"""
        try:
            thumbnail_path = self.generator.get_thumbnail_path(
                self.asset.path,
                self.asset.asset_type.value
            )
            
            if thumbnail_path:
                self.asset.thumbnail_path = thumbnail_path
                # 更新数据库
                db = get_db()
                db.update_asset(self.asset)
            
            if self.callback:
                self.callback(self.asset, thumbnail_path)
        
        except Exception as e:
            logger.error(f"生成缩略图失败 {self.asset.path}: {e}")
            if self.callback:
                self.callback(self.asset, None)


class ThumbnailWorker(QObject):
    """缩略图生成工作器"""
    
    # 信号
    started = Signal(int)  # 总数
    progress = Signal(int)  # 完成数
    completed = Signal()
    thumbnail_ready = Signal(int, str)  # asset_id, thumbnail_path
    error = Signal(str, str)  # asset_path, error_message
    
    def __init__(self, max_workers: int = 4):
        super().__init__()
        self.max_workers = max_workers
        self.generator = ThumbnailGenerator()
        self._thread_pool = QThreadPool()
        self._thread_pool.setMaxThreadCount(max_workers)
        self._queue: Queue = Queue()
        self._stop_event = Event()
        self._is_running = False
        self._total = 0
        self._completed = 0
    
    def add_asset(self, asset: Asset):
        """添加单个素材到队列"""
        self._queue.put(asset)
    
    def add_assets(self, assets: List[Asset]):
        """批量添加素材到队列"""
        for asset in assets:
            self._queue.put(asset)
    
    def start(self):
        """开始处理队列"""
        if self._is_running:
            return
        
        self._is_running = True
        self._stop_event.clear()
        self._total = self._queue.qsize()
        self._completed = 0
        
        self.started.emit(self._total)
        
        # 启动处理线程
        Thread(target=self._process_queue, daemon=True).start()
    
    def _process_queue(self):
        """处理队列中的任务"""
        while not self._stop_event.is_set():
            try:
                asset = self._queue.get(timeout=0.5)
            except Empty:
                if self._queue.empty():
                    break
                continue
            
            # 提交任务到线程池
            task = ThumbnailTask(
                asset,
                self.generator,
                self._on_task_completed
            )
            self._thread_pool.start(task)
        
        # 等待所有任务完成
        self._thread_pool.waitForDone()
        self._is_running = False
        self.completed.emit()
    
    def _on_task_completed(self, asset: Asset, thumbnail_path: Optional[str]):
        """任务完成回调"""
        self._completed += 1
        self.progress.emit(self._completed)
        
        if thumbnail_path:
            self.thumbnail_ready.emit(asset.id, thumbnail_path)
        
        if self._completed >= self._total:
            self._is_running = False
            self.completed.emit()
    
    def stop(self):
        """停止处理"""
        self._stop_event.set()
        self._thread_pool.clear()
    
    @property
    def is_running(self) -> bool:
        return self._is_running
    
    @property
    def queue_size(self) -> int:
        return self._queue.qsize()
    
    @property
    def progress_percent(self) -> float:
        if self._total == 0:
            return 100.0
        return (self._completed / self._total) * 100


class BackgroundThumbnailService(QObject):
    """后台缩略图服务 - 管理所有缩略图生成"""
    
    thumbnail_ready = Signal(int, str)  # asset_id, thumbnail_path
    batch_progress = Signal(int, int)  # completed, total
    batch_completed = Signal()
    
    def __init__(self, max_workers: int = 4):
        super().__init__()
        self.max_workers = max_workers
        self.generator = ThumbnailGenerator()
        self._thread_pool = QThreadPool()
        self._thread_pool.setMaxThreadCount(max_workers)
        self._pending_tasks = 0
        self._completed_tasks = 0
    
    def generate_thumbnail(
        self,
        asset: Asset,
        priority: bool = False
    ):
        """
        生成单个缩略图
        
        Args:
            asset: 素材对象
            priority: 是否优先处理
        """
        def callback(a: Asset, path: Optional[str]):
            self._completed_tasks += 1
            if path:
                self.thumbnail_ready.emit(a.id, path)
            self._check_batch_complete()
        
        task = ThumbnailTask(asset, self.generator, callback)
        
        if priority:
            # 高优先级任务直接运行
            self._thread_pool.start(task, priority=1)
        else:
            self._thread_pool.start(task)
        
        self._pending_tasks += 1
    
    def generate_batch(self, assets: List[Asset]):
        """批量生成缩略图"""
        self._pending_tasks = len(assets)
        self._completed_tasks = 0
        
        for asset in assets:
            self.generate_thumbnail(asset)
    
    def _check_batch_complete(self):
        """检查批量任务是否完成"""
        self.batch_progress.emit(self._completed_tasks, self._pending_tasks)
        
        if self._completed_tasks >= self._pending_tasks:
            self.batch_completed.emit()
            self._pending_tasks = 0
            self._completed_tasks = 0
    
    def clear_cache(self):
        """清理缩略图缓存"""
        self.generator.clear_cache()
    
    def get_cache_size(self) -> int:
        """获取缓存大小"""
        return self.generator.get_cache_size()
