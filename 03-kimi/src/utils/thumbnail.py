# -*- coding: utf-8 -*-
"""
缩略图生成工具
"""

import io
import hashlib
from pathlib import Path
from typing import Optional, Tuple
from PIL import Image, ImageDraw, ImageFont
import logging

logger = logging.getLogger(__name__)


class ThumbnailGenerator:
    """缩略图生成器"""
    
    # 类型图标颜色
    TYPE_COLORS = {
        'image': '#10B981',    # 绿色
        'video': '#F59E0B',    # 橙色
        'audio': '#8B5CF6',    # 紫色
        'document': '#3B82F6', # 蓝色
        'unknown': '#6B7280',  # 灰色
    }
    
    # 类型图标文字
    TYPE_ICONS = {
        'image': 'IMG',
        'video': 'VID',
        'audio': 'AUD',
        'document': 'DOC',
        'unknown': '???',
    }
    
    def __init__(self, cache_dir: Optional[Path] = None, max_size: int = 400, quality: int = 85):
        """
        初始化缩略图生成器
        
        Args:
            cache_dir: 缩略图缓存目录
            max_size: 最大尺寸
            quality: JPEG质量
        """
        if cache_dir is None:
            cache_dir = Path.home() / ".assetvault" / "thumbnails"
        
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.max_size = max_size
        self.quality = quality
    
    def get_thumbnail_path(self, file_path: str, asset_type: str = 'unknown') -> Optional[str]:
        """
        获取或生成缩略图路径
        
        Returns:
            缩略图文件路径，失败返回None
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            return None
        
        # 生成缓存文件名
        cache_key = self._generate_cache_key(file_path)
        thumbnail_path = self.cache_dir / f"{cache_key}.jpg"
        
        # 如果缓存存在且文件未修改，直接返回
        if thumbnail_path.exists():
            return str(thumbnail_path)
        
        # 生成缩略图
        try:
            if asset_type == 'image':
                return self._generate_image_thumbnail(file_path, thumbnail_path)
            elif asset_type == 'video':
                return self._generate_video_thumbnail(file_path, thumbnail_path)
            elif asset_type == 'audio':
                return self._generate_audio_thumbnail(file_path, thumbnail_path)
            elif asset_type == 'document':
                return self._generate_document_thumbnail(file_path, thumbnail_path)
            else:
                return self._generate_placeholder_thumbnail(file_path, thumbnail_path, asset_type)
        except Exception as e:
            logger.error(f"生成缩略图失败 {file_path}: {e}")
            return None
    
    def _generate_cache_key(self, file_path: Path) -> str:
        """生成缓存键"""
        stat = file_path.stat()
        key = f"{file_path.absolute()}_{stat.st_size}_{stat.st_mtime}"
        return hashlib.md5(key.encode()).hexdigest()
    
    def _generate_image_thumbnail(self, file_path: Path, output_path: Path) -> Optional[str]:
        """生成图片缩略图"""
        try:
            with Image.open(file_path) as img:
                # 转换为RGB模式（处理RGBA、P模式等）
                if img.mode in ('RGBA', 'LA', 'P'):
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'P':
                        img = img.convert('RGBA')
                    background.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
                    img = background
                elif img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # 计算缩放尺寸
                img.thumbnail((self.max_size, self.max_size), Image.Resampling.LANCZOS)
                
                # 保存
                img.save(output_path, 'JPEG', quality=self.quality, optimize=True)
                
                return str(output_path)
        except Exception as e:
            logger.error(f"生成图片缩略图失败 {file_path}: {e}")
            return None
    
    def _generate_video_thumbnail(self, file_path: Path, output_path: Path) -> Optional[str]:
        """生成视频缩略图"""
        try:
            # 尝试使用 ffmpeg 提取视频帧
            import subprocess
            import tempfile
            
            # 创建临时文件
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
                tmp_path = tmp.name
            
            # 使用 ffmpeg 提取第1秒的帧
            cmd = [
                'ffmpeg',
                '-ss', '00:00:01',
                '-i', str(file_path),
                '-vframes', '1',
                '-q:v', '2',
                '-y',
                tmp_path
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                timeout=30
            )
            
            if result.returncode == 0 and Path(tmp_path).exists():
                # 成功提取，生成缩略图
                with Image.open(tmp_path) as img:
                    # 转换为RGB
                    if img.mode != 'RGB':
                        img = img.convert('RGB')
                    
                    # 缩放
                    img.thumbnail((self.max_size, self.max_size), Image.Resampling.LANCZOS)
                    
                    # 添加视频播放图标覆盖层
                    img = self._add_video_overlay(img)
                    
                    # 保存
                    img.save(output_path, 'JPEG', quality=self.quality, optimize=True)
                
                # 清理临时文件
                Path(tmp_path).unlink(missing_ok=True)
                
                return str(output_path)
            else:
                # ffmpeg 失败，使用占位图
                Path(tmp_path).unlink(missing_ok=True)
                return self._generate_placeholder_thumbnail(file_path, output_path, 'video')
                
        except FileNotFoundError:
            # ffmpeg 未安装
            logger.warning("ffmpeg 未安装，使用占位图")
            return self._generate_placeholder_thumbnail(file_path, output_path, 'video')
        except subprocess.TimeoutExpired:
            logger.warning(f"ffmpeg 超时: {file_path}")
            return self._generate_placeholder_thumbnail(file_path, output_path, 'video')
        except Exception as e:
            logger.error(f"生成视频缩略图失败 {file_path}: {e}")
            return self._generate_placeholder_thumbnail(file_path, output_path, 'video')
    
    def _add_video_overlay(self, img: Image.Image) -> Image.Image:
        """添加视频播放图标覆盖层"""
        from PIL import ImageDraw
        
        # 创建播放按钮
        width, height = img.size
        overlay = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        
        # 播放按钮位置和大小
        button_radius = min(width, height) // 8
        center_x, center_y = width // 2, height // 2
        
        # 绘制半透明圆形背景
        draw.ellipse(
            [center_x - button_radius, center_y - button_radius,
             center_x + button_radius, center_y + button_radius],
            fill=(0, 0, 0, 128)
        )
        
        # 绘制播放三角形
        triangle_size = button_radius * 0.6
        triangle_points = [
            (center_x - triangle_size * 0.3, center_y - triangle_size * 0.5),
            (center_x - triangle_size * 0.3, center_y + triangle_size * 0.5),
            (center_x + triangle_size * 0.6, center_y),
        ]
        draw.polygon(triangle_points, fill=(255, 255, 255, 200))
        
        # 合并图层
        img = img.convert('RGBA')
        img = Image.alpha_composite(img, overlay)
        img = img.convert('RGB')
        
        return img
    
    def _generate_audio_thumbnail(self, file_path: Path, output_path: Path) -> Optional[str]:
        """生成音频缩略图（带波形图）"""
        try:
            import subprocess
            import json
            import numpy as np
            
            # 首先尝试获取音频信息
            duration = 0
            sample_rate = 44100
            
            try:
                cmd = [
                    'ffprobe',
                    '-v', 'error',
                    '-show_entries', 'format=duration',
                    '-show_entries', 'stream=sample_rate',
                    '-of', 'json',
                    str(file_path)
                ]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    data = json.loads(result.stdout)
                    duration = float(data.get('format', {}).get('duration', 0))
                    streams = data.get('streams', [])
                    if streams:
                        sample_rate = int(streams[0].get('sample_rate', 44100))
            except:
                pass
            
            # 生成波形图
            width, height = self.max_size, self.max_size
            img = Image.new('RGB', (width, height), color='#1F2937')
            draw = ImageDraw.Draw(img)
            
            # 绘制音频波形
            if duration > 0:
                # 尝试提取音频样本数据
                try:
                    # 提取音频样本（取前10秒或整个音频）
                    sample_duration = min(duration, 10)
                    cmd = [
                        'ffmpeg',
                        '-i', str(file_path),
                        '-t', str(sample_duration),
                        '-ac', '1',  # 单声道
                        '-ar', '1000',  # 降低采样率以简化
                        '-f', 's16le',
                        '-y',
                        '-'
                    ]
                    result = subprocess.run(cmd, capture_output=True, timeout=30)
                    
                    if result.returncode == 0:
                        # 将字节数据转换为numpy数组
                        audio_data = np.frombuffer(result.stdout, dtype=np.int16)
                        
                        # 归一化
                        if len(audio_data) > 0 and audio_data.max() != audio_data.min():
                            audio_data = (audio_data - audio_data.min()) / (audio_data.max() - audio_data.min())
                        else:
                            audio_data = np.zeros(len(audio_data))
                        
                        # 绘制波形
                        bar_count = 60
                        bar_width = width // bar_count
                        samples_per_bar = len(audio_data) // bar_count
                        
                        for i in range(bar_count):
                            start_idx = i * samples_per_bar
                            end_idx = min(start_idx + samples_per_bar, len(audio_data))
                            
                            if start_idx < len(audio_data):
                                # 计算该段的平均振幅
                                segment = audio_data[start_idx:end_idx]
                                amplitude = np.mean(segment) if len(segment) > 0 else 0
                                
                                # 绘制条形
                                bar_height = int(amplitude * height * 0.6)
                                x = i * bar_width + bar_width // 4
                                y_center = height // 2
                                
                                # 使用渐变色
                                color = (139, 92, 246)  # 紫色
                                draw.rectangle(
                                    [x, y_center - bar_height // 2, 
                                     x + bar_width // 2, y_center + bar_height // 2],
                                    fill=color
                                )
                except Exception as e:
                    logger.warning(f"生成音频波形失败: {e}")
            
            # 添加音频图标覆盖层
            self._add_audio_overlay(img, duration)
            
            # 保存
            img.save(output_path, 'JPEG', quality=self.quality)
            return str(output_path)
            
        except Exception as e:
            logger.error(f"生成音频缩略图失败 {file_path}: {e}")
            return self._generate_placeholder_thumbnail(file_path, output_path, 'audio')
    
    def _add_audio_overlay(self, img: Image.Image, duration: float):
        """添加音频信息覆盖层"""
        from PIL import ImageDraw
        
        width, height = img.size
        overlay = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        
        # 绘制底部信息栏
        bar_height = 40
        draw.rectangle(
            [0, height - bar_height, width, height],
            fill=(0, 0, 0, 180)
        )
        
        # 绘制音频图标
        icon_size = 20
        icon_x = 15
        icon_y = height - bar_height + (bar_height - icon_size) // 2
        
        # 简单的音符图标
        draw.ellipse(
            [icon_x, icon_y, icon_x + icon_size, icon_y + icon_size],
            fill=(139, 92, 246, 255)
        )
        
        # 绘制时长
        if duration > 0:
            try:
                font = ImageFont.truetype("arial.ttf", 14)
            except:
                font = ImageFont.load_default()
            
            minutes = int(duration // 60)
            seconds = int(duration % 60)
            time_text = f"{minutes}:{seconds:02d}"
            
            draw.text(
                (icon_x + icon_size + 10, height - bar_height + 12),
                time_text,
                fill=(255, 255, 255, 255),
                font=font
            )
        
        # 合并图层
        img = img.convert('RGBA')
        img = Image.alpha_composite(img, overlay)
        img = img.convert('RGB')
        
        return img
    
    def _generate_document_thumbnail(self, file_path: Path, output_path: Path) -> Optional[str]:
        """生成文档缩略图（带文档类型标识）"""
        try:
            # 获取文件扩展名
            ext = file_path.suffix.lower()
            
            # 文档类型映射
            doc_types = {
                '.pdf': ('PDF', '#EF4444'),
                '.doc': ('DOC', '#3B82F6'),
                '.docx': ('DOCX', '#3B82F6'),
                '.xls': ('XLS', '#10B981'),
                '.xlsx': ('XLSX', '#10B981'),
                '.ppt': ('PPT', '#F59E0B'),
                '.pptx': ('PPTX', '#F59E0B'),
                '.txt': ('TXT', '#6B7280'),
                '.md': ('MD', '#6B7280'),
                '.csv': ('CSV', '#10B981'),
                '.json': ('JSON', '#6B7280'),
                '.xml': ('XML', '#6B7280'),
                '.html': ('HTML', '#F59E0B'),
                '.htm': ('HTM', '#F59E0B'),
            }
            
            doc_type, color = doc_types.get(ext, ('DOC', '#6B7280'))
            
            # 创建缩略图
            width, height = self.max_size, self.max_size
            img = Image.new('RGB', (width, height), color='#1F2937')
            draw = ImageDraw.Draw(img)
            
            # 绘制文档图标背景
            center_x, center_y = width // 2, height // 2 - 20
            icon_width, icon_height = 120, 150
            
            # 绘制文档形状（带折角）
            # 主体
            draw.rectangle(
                [center_x - icon_width // 2, center_y - icon_height // 2,
                 center_x + icon_width // 2, center_y + icon_height // 2],
                fill='#374151',
                outline='#4B5563',
                width=2
            )
            
            # 折角效果
            corner_size = 30
            draw.polygon([
                (center_x + icon_width // 2 - corner_size, center_y - icon_height // 2),
                (center_x + icon_width // 2, center_y - icon_height // 2 + corner_size),
                (center_x + icon_width // 2, center_y - icon_height // 2),
            ], fill='#4B5563')
            
            # 绘制文档类型标签
            r = int(color[1:3], 16)
            g = int(color[3:5], 16)
            b = int(color[5:7], 16)
            
            label_height = 30
            draw.rectangle(
                [center_x - icon_width // 2 + 10, center_y + icon_height // 2 - label_height - 10,
                 center_x + icon_width // 2 - 10, center_y + icon_height // 2 - 10],
                fill=(r, g, b)
            )
            
            # 绘制类型文字
            try:
                font = ImageFont.truetype("arial.ttf", 16)
            except:
                font = ImageFont.load_default()
            
            bbox = draw.textbbox((0, 0), doc_type, font=font)
            text_width = bbox[2] - bbox[0]
            text_x = center_x - text_width // 2
            text_y = center_y + icon_height // 2 - label_height - 5
            
            draw.text((text_x, text_y), doc_type, fill='white', font=font)
            
            # 绘制文件名（底部）
            name = file_path.stem
            if len(name) > 20:
                name = name[:17] + '...'
            
            try:
                name_font = ImageFont.truetype("arial.ttf", 14)
            except:
                name_font = ImageFont.load_default()
            
            name_bbox = draw.textbbox((0, 0), name, font=name_font)
            name_width = name_bbox[2] - name_bbox[0]
            name_x = center_x - name_width // 2
            name_y = center_y + icon_height // 2 + 20
            
            draw.text((name_x, name_y), name, fill='#9CA3AF', font=name_font)
            
            # 保存
            img.save(output_path, 'JPEG', quality=self.quality)
            return str(output_path)
            
        except Exception as e:
            logger.error(f"生成文档缩略图失败 {file_path}: {e}")
            return self._generate_placeholder_thumbnail(file_path, output_path, 'document')
    
    def _generate_placeholder_thumbnail(
        self,
        file_path: Path,
        output_path: Path,
        asset_type: str
    ) -> str:
        """生成占位符缩略图"""
        # 创建渐变背景
        size = (self.max_size, self.max_size)
        img = Image.new('RGB', size, color='#1F2937')
        draw = ImageDraw.Draw(img)
        
        # 获取类型颜色和图标
        color = self.TYPE_COLORS.get(asset_type, self.TYPE_COLORS['unknown'])
        icon_text = self.TYPE_ICONS.get(asset_type, self.TYPE_ICONS['unknown'])
        
        # 绘制圆形背景
        center = (size[0] // 2, size[1] // 2)
        radius = min(size) // 3
        
        # 将hex颜色转为RGB
        r = int(color[1:3], 16)
        g = int(color[3:5], 16)
        b = int(color[5:7], 16)
        
        draw.ellipse(
            [center[0] - radius, center[1] - radius,
             center[0] + radius, center[1] + radius],
            fill=(r, g, b)
        )
        
        # 尝试绘制文字
        try:
            font_size = radius // 2
            try:
                font = ImageFont.truetype("arial.ttf", font_size)
            except:
                font = ImageFont.load_default()
            
            # 获取文字边界框
            bbox = draw.textbbox((0, 0), icon_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            text_x = center[0] - text_width // 2
            text_y = center[1] - text_height // 2 - bbox[1]
            
            draw.text((text_x, text_y), icon_text, fill='white', font=font)
        except Exception as e:
            logger.warning(f"绘制图标文字失败: {e}")
        
        # 绘制文件名（底部）
        try:
            name_font_size = 16
            try:
                name_font = ImageFont.truetype("arial.ttf", name_font_size)
            except:
                name_font = ImageFont.load_default()
            
            # 截断长文件名
            name = file_path.stem
            max_chars = 20
            if len(name) > max_chars:
                name = name[:max_chars-3] + '...'
            
            bbox = draw.textbbox((0, 0), name, font=name_font)
            text_width = bbox[2] - bbox[0]
            text_x = center[0] - text_width // 2
            text_y = size[1] - 40
            
            draw.text((text_x, text_y), name, fill='#9CA3AF', font=name_font)
        except Exception as e:
            logger.warning(f"绘制文件名失败: {e}")
        
        # 保存
        img.save(output_path, 'JPEG', quality=self.quality)
        
        return str(output_path)
    
    def clear_cache(self):
        """清理缩略图缓存"""
        import shutil
        if self.cache_dir.exists():
            shutil.rmtree(self.cache_dir)
            self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def get_cache_size(self) -> int:
        """获取缓存大小（字节）"""
        total_size = 0
        if self.cache_dir.exists():
            for file_path in self.cache_dir.rglob('*'):
                if file_path.is_file():
                    total_size += file_path.stat().st_size
        return total_size
