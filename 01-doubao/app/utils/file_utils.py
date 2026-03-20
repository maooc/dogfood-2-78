import os
import hashlib
from pathlib import Path
from PIL import Image
from typing import Tuple, Optional

# 支持的文件类型分类
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp', '.svg', '.heic', '.raw', '.ico', '.jfif'}
VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm', '.m4v', '.mpeg', '.mpg', '.rm', '.rmvb', '.ts'}
AUDIO_EXTENSIONS = {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma', '.m4a', '.alac', '.ape', '.amr'}
DOCUMENT_EXTENSIONS = {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt', '.md', '.rtf', '.odt', '.ods', '.odp', '.epub', '.mobi'}

def get_file_type(file_path: str) -> str:
    """获取文件类型分类"""
    path = Path(file_path)
    suffix = path.suffix.lower()
    
    if suffix in IMAGE_EXTENSIONS:
        return 'image'
    elif suffix in VIDEO_EXTENSIONS:
        return 'video'
    elif suffix in AUDIO_EXTENSIONS:
        return 'audio'
    elif suffix in DOCUMENT_EXTENSIONS:
        return 'document'
    else:
        return 'other'

def get_file_extension(file_path: str) -> str:
    """获取文件扩展名"""
    return Path(file_path).suffix.lower()

def get_file_type_detail(file_path: str) -> dict:
    """获取详细的文件类型信息"""
    path = Path(file_path)
    suffix = path.suffix.lower()
    file_type = get_file_type(file_path)
    
    type_info = {
        'type': file_type,
        'extension': suffix,
        'mime_type': get_mime_type(file_path),
        'category': get_type_category(file_type)
    }
    
    return type_info

def get_type_category(file_type: str) -> str:
    """获取类型分类名称"""
    categories = {
        'image': '图片',
        'video': '视频',
        'audio': '音频',
        'document': '文档',
        'other': '其他'
    }
    return categories.get(file_type, '未知')

def get_mime_type(file_path: str) -> str:
    """获取文件MIME类型"""
    import mimetypes
    mime_type, _ = mimetypes.guess_type(file_path)
    return mime_type or 'application/octet-stream'

def extract_metadata(file_path: str) -> dict:
    """提取文件元数据"""
    file_type = get_file_type(file_path)
    metadata = {
        'basic': extract_basic_metadata(file_path),
        'type_specific': {}
    }
    
    if file_type == 'image':
        metadata['type_specific'] = extract_image_metadata(file_path)
    elif file_type == 'video':
        metadata['type_specific'] = extract_video_metadata(file_path)
    elif file_type == 'audio':
        metadata['type_specific'] = extract_audio_metadata(file_path)
    elif file_type == 'document':
        metadata['type_specific'] = extract_document_metadata(file_path)
    
    return metadata

def extract_basic_metadata(file_path: str) -> dict:
    """提取基本元数据"""
    path = Path(file_path)
    stat = path.stat()
    
    return {
        'name': path.name,
        'size': stat.st_size,
        'created': stat.st_ctime,
        'modified': stat.st_mtime,
        'accessed': stat.st_atime,
        'extension': path.suffix.lower()
    }

def extract_image_metadata(file_path: str) -> dict:
    """提取图片元数据"""
    try:
        with Image.open(file_path) as img:
            metadata = {
                'width': img.width,
                'height': img.height,
                'format': img.format,
                'mode': img.mode,
                'dpi': img.info.get('dpi'),
                'exif': {}
            }
            
            # 尝试提取EXIF信息
            try:
                exif = img._getexif()
                if exif:
                    metadata['exif'] = {
                        'camera_make': exif.get(271),  # Make
                        'camera_model': exif.get(272),  # Model
                        'datetime': exif.get(306),  # DateTime
                        'exposure_time': exif.get(33434),  # ExposureTime
                        'f_number': exif.get(33437),  # FNumber
                        'iso': exif.get(34855),  # ISOSpeedRatings
                        'focal_length': exif.get(37386),  # FocalLength
                    }
            except:
                pass
            
            return metadata
    except Exception as e:
        print(f"Error extracting image metadata: {e}")
        return {}

def extract_video_metadata(file_path: str) -> dict:
    """提取视频元数据"""
    try:
        # 尝试使用ffprobe获取视频信息
        import subprocess
        import json
        
        cmd = [
            'ffprobe', '-v', 'quiet', '-print_format', 'json',
            '-show_format', '-show_streams', file_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            data = json.loads(result.stdout)
            format_info = data.get('format', {})
            video_stream = next((s for s in data.get('streams', []) if s.get('codec_type') == 'video'), {})
            audio_stream = next((s for s in data.get('streams', []) if s.get('codec_type') == 'audio'), {})
            
            return {
                'duration': float(format_info.get('duration', 0)),
                'bitrate': int(format_info.get('bit_rate', 0)),
                'format': format_info.get('format_name'),
                'video_codec': video_stream.get('codec_name'),
                'audio_codec': audio_stream.get('codec_name'),
                'width': int(video_stream.get('width', 0)),
                'height': int(video_stream.get('height', 0)),
                'fps': eval(video_stream.get('avg_frame_rate', '0/1')),
                'channels': audio_stream.get('channels', 0)
            }
        return {}
    except Exception as e:
        print(f"Error extracting video metadata: {e}")
        return {}

def extract_audio_metadata(file_path: str) -> dict:
    """提取音频元数据"""
    try:
        # 尝试使用mutagen库
        from mutagen import File as MutagenFile
        audio = MutagenFile(file_path)
        
        if audio:
            metadata = {
                'duration': audio.info.length if hasattr(audio.info, 'length') else 0,
                'bitrate': audio.info.bitrate if hasattr(audio.info, 'bitrate') else 0,
                'sample_rate': audio.info.sample_rate if hasattr(audio.info, 'sample_rate') else 0,
                'channels': audio.info.channels if hasattr(audio.info, 'channels') else 0,
                'title': '',
                'artist': '',
                'album': '',
                'genre': ''
            }
            
            # 尝试提取标签信息
            if hasattr(audio, 'tags'):
                tags = audio.tags
                if tags:
                    metadata.update({
                        'title': str(tags.get('title', [''])[0]) if tags.get('title') else '',
                        'artist': str(tags.get('artist', [''])[0]) if tags.get('artist') else '',
                        'album': str(tags.get('album', [''])[0]) if tags.get('album') else '',
                        'genre': str(tags.get('genre', [''])[0]) if tags.get('genre') else '',
                        'year': str(tags.get('date', [''])[0]) if tags.get('date') else ''
                    })
            
            return metadata
        return {}
    except ImportError:
        print("mutagen library not available, audio metadata disabled")
        return {}
    except Exception as e:
        print(f"Error extracting audio metadata: {e}")
        return {}

def extract_document_metadata(file_path: str) -> dict:
    """提取文档元数据"""
    try:
        if file_path.lower().endswith('.pdf'):
            try:
                import fitz  # PyMuPDF
                doc = fitz.open(file_path)
                metadata = doc.metadata
                return {
                    'page_count': doc.page_count,
                    'title': metadata.get('title', ''),
                    'author': metadata.get('author', ''),
                    'subject': metadata.get('subject', ''),
                    'keywords': metadata.get('keywords', ''),
                    'creator': metadata.get('creator', ''),
                    'producer': metadata.get('producer', ''),
                    'creation_date': str(metadata.get('creationDate', '')),
                    'modification_date': str(metadata.get('modDate', ''))
                }
            except ImportError:
                print("PyMuPDF not available, PDF metadata disabled")
                return {}
        return {}
    except Exception as e:
        print(f"Error extracting document metadata: {e}")
        return {}

def get_file_hash(file_path: str) -> str:
    """计算文件哈希值用于去重"""
    hasher = hashlib.md5()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            hasher.update(chunk)
    return hasher.hexdigest()

def get_image_dimensions(file_path: str) -> Tuple[Optional[int], Optional[int]]:
    """获取图片尺寸"""
    try:
        with Image.open(file_path) as img:
            return img.size
    except:
        return None, None

def generate_thumbnail(file_path: str, output_path: str, size: Tuple[int, int] = (256, 256)) -> bool:
    """生成缩略图"""
    file_type = get_file_type(file_path)
    
    try:
        if file_type == 'image':
            return generate_image_thumbnail(file_path, output_path, size)
        elif file_type == 'video':
            return generate_video_thumbnail(file_path, output_path, size)
        elif file_type == 'document':
            return generate_document_thumbnail(file_path, output_path, size)
        else:
            return False
    except Exception as e:
        print(f"Error generating thumbnail for {file_path}: {e}")
        return False

def generate_image_thumbnail(file_path: str, output_path: str, size: Tuple[int, int]) -> bool:
    """生成图片缩略图"""
    try:
        with Image.open(file_path) as img:
            img.thumbnail(size, Image.Resampling.LANCZOS)
            
            if img.mode in ('RGBA', 'LA'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                background.paste(img, mask=img.split()[-1])
                img = background
            
            img.save(output_path, 'JPEG', quality=85, optimize=True)
        return True
    except Exception as e:
        print(f"Image thumbnail error: {e}")
        return False

def generate_video_thumbnail(file_path: str, output_path: str, size: Tuple[int, int]) -> bool:
    """生成视频缩略图（需要ffmpeg）"""
    try:
        import subprocess
        # 尝试不同的时间点获取缩略图
        for time_point in ['00:00:01.000', '00:00:00.500', '00:00:02.000']:
            cmd = [
                'ffmpeg', '-i', file_path,
                '-ss', time_point,
                '-vframes', '1',
                '-vf', f'scale={size[0]}:{size[1]}:force_original_aspect_ratio=decrease,pad={size[0]}:{size[1]}:-1:-1:color=white',
                '-y', output_path
            ]
            result = subprocess.run(cmd, capture_output=True, timeout=30)
            if result.returncode == 0 and os.path.exists(output_path):
                return True
        return False
    except Exception as e:
        print(f"Video thumbnail error: {e}")
        return False

def generate_document_thumbnail(file_path: str, output_path: str, size: Tuple[int, int]) -> bool:
    """生成文档缩略图"""
    try:
        if file_path.lower().endswith('.pdf'):
            # 尝试使用PyMuPDF生成PDF缩略图
            try:
                import fitz  # PyMuPDF
                doc = fitz.open(file_path)
                if doc.page_count > 0:
                    page = doc[0]
                    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    img.thumbnail(size, Image.Resampling.LANCZOS)
                    img.save(output_path, 'JPEG', quality=85, optimize=True)
                    return True
            except ImportError:
                print("PyMuPDF not available, PDF thumbnails disabled")
                return False
            except Exception as e:
                print(f"PDF thumbnail error: {e}")
                return False
        # 其他文档类型暂时返回False
        return False
    except Exception as e:
        print(f"Document thumbnail error: {e}")
        return False

def ensure_dir(path: str):
    """确保目录存在"""
    Path(path).mkdir(parents=True, exist_ok=True)

def get_thumbnail_path(base_dir: str, file_path: str) -> str:
    """获取缩略图存储路径"""
    file_hash = get_file_hash(file_path)
    thumb_dir = Path(base_dir) / 'thumbnails' / file_hash[:2] / file_hash[2:4]
    ensure_dir(str(thumb_dir))
    return str(thumb_dir / f'{file_hash}.jpg')

def format_file_size(size_bytes: int) -> str:
    """格式化文件大小显示"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"
