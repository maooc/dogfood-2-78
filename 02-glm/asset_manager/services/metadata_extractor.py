import os
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any
import json

from ..database.models import Asset
from .. import config


class MetadataExtractor:
    @staticmethod
    def extract(asset: Asset) -> Dict[str, Any]:
        metadata = {}
        
        ext = Path(asset.filepath).suffix.lower()
        
        if ext in config.SUPPORTED_IMAGE_FORMATS:
            metadata = MetadataExtractor._extract_image_metadata(asset)
        elif ext in config.SUPPORTED_VIDEO_FORMATS:
            metadata = MetadataExtractor._extract_video_metadata(asset)
        elif ext in config.SUPPORTED_AUDIO_FORMATS:
            metadata = MetadataExtractor._extract_audio_metadata(asset)
        elif ext in config.SUPPORTED_DOCUMENT_FORMATS:
            metadata = MetadataExtractor._extract_document_metadata(asset)
        
        asset.metadata = metadata
        
        return metadata
    
    @staticmethod
    def _extract_image_metadata(asset: Asset) -> Dict[str, Any]:
        metadata = {}
        
        try:
            from PIL import Image
            from PIL.ExifTags import TAGS, GPSTAGS
            
            with Image.open(asset.filepath) as img:
                metadata['width'] = img.width
                metadata['height'] = img.height
                metadata['format'] = img.format
                metadata['mode'] = img.mode
                
                if hasattr(img, 'info') and img.info:
                    if 'dpi' in img.info:
                        metadata['dpi'] = img.info['dpi']
                
                try:
                    exif = img._getexif()
                    if exif:
                        exif_data = {}
                        for tag_id, value in exif.items():
                            tag = TAGS.get(tag_id, tag_id)
                            if tag == 'GPSInfo':
                                gps_data = {}
                                for gps_id in value:
                                    gps_tag = GPSTAGS.get(gps_id, gps_id)
                                    gps_data[gps_tag] = value[gps_id]
                                exif_data['GPSInfo'] = gps_data
                            else:
                                exif_data[tag] = str(value) if not isinstance(value, (str, int, float)) else value
                        
                        if 'DateTime' in exif_data:
                            try:
                                dt = datetime.strptime(exif_data['DateTime'], '%Y:%m:%d %H:%M:%S')
                                metadata['date_taken'] = dt.isoformat()
                            except Exception:
                                pass
                        
                        if 'Make' in exif_data:
                            metadata['camera_make'] = exif_data['Make']
                        if 'Model' in exif_data:
                            metadata['camera_model'] = exif_data['Model']
                        
                        if 'FocalLength' in exif_data:
                            metadata['focal_length'] = exif_data['FocalLength']
                        if 'FNumber' in exif_data:
                            metadata['aperture'] = exif_data['FNumber']
                        if 'ExposureTime' in exif_data:
                            metadata['exposure'] = exif_data['ExposureTime']
                        if 'ISOSpeedRatings' in exif_data:
                            metadata['iso'] = exif_data['ISOSpeedRatings']
                except Exception:
                    pass
                
        except Exception as e:
            pass
        
        try:
            file_stat = os.stat(asset.filepath)
            metadata['file_size'] = file_stat.st_size
            metadata['file_modified'] = datetime.fromtimestamp(file_stat.st_mtime).isoformat()
            metadata['file_created'] = datetime.fromtimestamp(file_stat.st_ctime).isoformat()
        except Exception:
            pass
        
        return metadata
    
    @staticmethod
    def _extract_video_metadata(asset: Asset) -> Dict[str, Any]:
        metadata = {}
        
        try:
            import subprocess
            result = subprocess.run(
                ['ffprobe', '-v', 'quiet', '-print_format', 'json',
                 '-show_format', '-show_streams', asset.filepath],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                data = json.loads(result.stdout)
                
                if 'format' in data:
                    fmt = data['format']
                    metadata['duration'] = float(fmt.get('duration', 0))
                    metadata['bit_rate'] = int(fmt.get('bit_rate', 0))
                    metadata['format_name'] = fmt.get('format_name', '')
                    
                    if 'tags' in fmt:
                        tags = fmt['tags']
                        if 'title' in tags:
                            metadata['title'] = tags['title']
                        if 'creation_time' in tags:
                            metadata['creation_time'] = tags['creation_time']
                
                if 'streams' in data:
                    for stream in data['streams']:
                        if stream.get('codec_type') == 'video':
                            metadata['width'] = stream.get('width', 0)
                            metadata['height'] = stream.get('height', 0)
                            metadata['video_codec'] = stream.get('codec_name', '')
                            fps_str = stream.get('r_frame_rate', '0/1')
                            try:
                                if '/' in fps_str:
                                    num, den = fps_str.split('/')
                                    metadata['fps'] = float(num) / float(den) if float(den) > 0 else 0
                                else:
                                    metadata['fps'] = float(fps_str)
                            except Exception:
                                metadata['fps'] = 0
                            metadata['aspect_ratio'] = stream.get('display_aspect_ratio', '')
                            break
                        
        except Exception:
            pass
        
        try:
            file_stat = os.stat(asset.filepath)
            metadata['file_size'] = file_stat.st_size
            metadata['file_modified'] = datetime.fromtimestamp(file_stat.st_mtime).isoformat()
            metadata['file_created'] = datetime.fromtimestamp(file_stat.st_ctime).isoformat()
        except Exception:
            pass
        
        return metadata
    
    @staticmethod
    def _extract_audio_metadata(asset: Asset) -> Dict[str, Any]:
        metadata = {}
        
        try:
            ext = Path(asset.filepath).suffix.lower()
            
            if ext in ['.mp3', '.m4a']:
                metadata.update(MetadataExtractor._extract_mp3_metadata(asset.filepath))
            elif ext == '.flac':
                metadata.update(MetadataExtractor._extract_flac_metadata(asset.filepath))
            elif ext == '.wav':
                metadata.update(MetadataExtractor._extract_wav_metadata(asset.filepath))
            elif ext == '.ogg':
                metadata.update(MetadataExtractor._extract_ogg_metadata(asset.filepath))
                
        except Exception:
            pass
        
        try:
            import subprocess
            result = subprocess.run(
                ['ffprobe', '-v', 'quiet', '-print_format', 'json',
                 '-show_format', '-show_streams', asset.filepath],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                data = json.loads(result.stdout)
                
                if 'format' in data:
                    fmt = data['format']
                    if 'duration' not in metadata:
                        metadata['duration'] = float(fmt.get('duration', 0))
                    if 'bit_rate' not in metadata:
                        metadata['bit_rate'] = int(fmt.get('bit_rate', 0))
                    metadata['format_name'] = fmt.get('format_name', '')
                
                if 'streams' in data:
                    for stream in data['streams']:
                        if stream.get('codec_type') == 'audio':
                            metadata['audio_codec'] = stream.get('codec_name', '')
                            metadata['sample_rate'] = stream.get('sample_rate', 0)
                            metadata['channels'] = stream.get('channels', 0)
                            break
                        
        except Exception:
            pass
        
        try:
            file_stat = os.stat(asset.filepath)
            metadata['file_size'] = file_stat.st_size
            metadata['file_modified'] = datetime.fromtimestamp(file_stat.st_mtime).isoformat()
            metadata['file_created'] = datetime.fromtimestamp(file_stat.st_ctime).isoformat()
        except Exception:
            pass
        
        return metadata
    
    @staticmethod
    def _extract_mp3_metadata(filepath: str) -> Dict[str, Any]:
        metadata = {}
        
        try:
            from mutagen.mp3 import MP3
            from mutagen.id3 import ID3, TIT2, TPE1, TALB, TCON, TYER, TDRC, TRCK
            
            audio = MP3(filepath, ID3=ID3)
            
            if audio.tags:
                for tag in audio.tags.values():
                    if isinstance(tag, TIT2):
                        metadata['title'] = str(tag)
                    elif isinstance(tag, TPE1):
                        metadata['artist'] = str(tag)
                    elif isinstance(tag, TALB):
                        metadata['album'] = str(tag)
                    elif isinstance(tag, TCON):
                        metadata['genre'] = str(tag)
                    elif isinstance(tag, (TYER, TDRC)):
                        metadata['year'] = str(tag)
                    elif isinstance(tag, TRCK):
                        metadata['track'] = str(tag)
            
            metadata['duration'] = audio.info.length
            metadata['bit_rate'] = audio.info.bitrate
            
        except Exception:
            pass
        
        return metadata
    
    @staticmethod
    def _extract_flac_metadata(filepath: str) -> Dict[str, Any]:
        metadata = {}
        
        try:
            from mutagen.flac import FLAC
            
            audio = FLAC(filepath)
            
            if 'title' in audio:
                metadata['title'] = audio['title'][0]
            if 'artist' in audio:
                metadata['artist'] = audio['artist'][0]
            if 'album' in audio:
                metadata['album'] = audio['album'][0]
            if 'genre' in audio:
                metadata['genre'] = audio['genre'][0]
            if 'date' in audio:
                metadata['year'] = audio['date'][0]
            if 'tracknumber' in audio:
                metadata['track'] = audio['tracknumber'][0]
            
            metadata['duration'] = audio.info.length
            metadata['sample_rate'] = audio.info.sample_rate
            metadata['channels'] = audio.info.channels
            metadata['bit_depth'] = audio.info.bits_per_sample
            
        except Exception:
            pass
        
        return metadata
    
    @staticmethod
    def _extract_wav_metadata(filepath: str) -> Dict[str, Any]:
        metadata = {}
        
        try:
            from mutagen.wave import WAVE
            
            audio = WAVE(filepath)
            
            metadata['duration'] = audio.info.length
            metadata['sample_rate'] = audio.info.sample_rate
            metadata['channels'] = audio.info.channels
            metadata['bit_depth'] = audio.info.bits_per_sample
            
        except Exception:
            pass
        
        return metadata
    
    @staticmethod
    def _extract_ogg_metadata(filepath: str) -> Dict[str, Any]:
        metadata = {}
        
        try:
            from mutagen.oggvorbis import OggVorbis
            
            audio = OggVorbis(filepath)
            
            if 'title' in audio:
                metadata['title'] = audio['title'][0]
            if 'artist' in audio:
                metadata['artist'] = audio['artist'][0]
            if 'album' in audio:
                metadata['album'] = audio['album'][0]
            if 'genre' in audio:
                metadata['genre'] = audio['genre'][0]
            if 'date' in audio:
                metadata['year'] = audio['date'][0]
            
            metadata['duration'] = audio.info.length
            metadata['sample_rate'] = audio.info.sample_rate
            metadata['channels'] = audio.info.channels
            
        except Exception:
            pass
        
        return metadata
    
    @staticmethod
    def _extract_document_metadata(asset: Asset) -> Dict[str, Any]:
        metadata = {}
        
        ext = Path(asset.filepath).suffix.lower()
        
        if ext == '.pdf':
            metadata.update(MetadataExtractor._extract_pdf_metadata(asset.filepath))
        elif ext in ['.doc', '.docx']:
            metadata.update(MetadataExtractor._extract_office_metadata(asset.filepath))
        elif ext in ['.txt', '.md']:
            metadata.update(MetadataExtractor._extract_text_metadata(asset.filepath))
        
        try:
            file_stat = os.stat(asset.filepath)
            metadata['file_size'] = file_stat.st_size
            metadata['file_modified'] = datetime.fromtimestamp(file_stat.st_mtime).isoformat()
            metadata['file_created'] = datetime.fromtimestamp(file_stat.st_ctime).isoformat()
        except Exception:
            pass
        
        return metadata
    
    @staticmethod
    def _extract_pdf_metadata(filepath: str) -> Dict[str, Any]:
        metadata = {}
        
        try:
            import fitz
            doc = fitz.open(filepath)
            
            metadata['page_count'] = len(doc)
            
            pdf_metadata = doc.metadata
            if pdf_metadata:
                if 'title' in pdf_metadata and pdf_metadata['title']:
                    metadata['title'] = pdf_metadata['title']
                if 'author' in pdf_metadata and pdf_metadata['author']:
                    metadata['author'] = pdf_metadata['author']
                if 'subject' in pdf_metadata and pdf_metadata['subject']:
                    metadata['subject'] = pdf_metadata['subject']
                if 'keywords' in pdf_metadata and pdf_metadata['keywords']:
                    metadata['keywords'] = pdf_metadata['keywords']
                if 'creator' in pdf_metadata and pdf_metadata['creator']:
                    metadata['creator'] = pdf_metadata['creator']
                if 'producer' in pdf_metadata and pdf_metadata['producer']:
                    metadata['producer'] = pdf_metadata['producer']
                if 'creationDate' in pdf_metadata and pdf_metadata['creationDate']:
                    metadata['creation_date'] = pdf_metadata['creationDate']
                if 'modDate' in pdf_metadata and pdf_metadata['modDate']:
                    metadata['modification_date'] = pdf_metadata['modDate']
            
            doc.close()
            
        except Exception:
            pass
        
        return metadata
    
    @staticmethod
    def _extract_office_metadata(filepath: str) -> Dict[str, Any]:
        metadata = {}
        
        try:
            from docx import Document
            doc = Document(filepath)
            
            core_props = doc.core_properties
            if core_props.title:
                metadata['title'] = core_props.title
            if core_props.author:
                metadata['author'] = core_props.author
            if core_props.subject:
                metadata['subject'] = core_props.subject
            if core_props.keywords:
                metadata['keywords'] = core_props.keywords
            if core_props.created:
                metadata['creation_date'] = core_props.created.isoformat()
            if core_props.modified:
                metadata['modification_date'] = core_props.modified.isoformat()
            if core_props.last_modified_by:
                metadata['last_modified_by'] = core_props.last_modified_by
            
            metadata['paragraph_count'] = len(doc.paragraphs)
            metadata['word_count'] = sum(len(p.text.split()) for p in doc.paragraphs)
            
        except Exception:
            pass
        
        return metadata
    
    @staticmethod
    def _extract_text_metadata(filepath: str) -> Dict[str, Any]:
        metadata = {}
        
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            metadata['character_count'] = len(content)
            metadata['line_count'] = content.count('\n') + 1
            metadata['word_count'] = len(content.split())
            
            ext = Path(filepath).suffix.lower()
            if ext == '.md':
                metadata['document_type'] = 'Markdown'
            else:
                metadata['document_type'] = 'Plain Text'
            
        except Exception:
            pass
        
        return metadata
    
    @staticmethod
    def format_duration(seconds: float) -> str:
        if not seconds:
            return "00:00"
        
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes:02d}:{secs:02d}"
    
    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"
    
    @staticmethod
    def get_display_metadata(asset: Asset) -> Dict[str, str]:
        display = {}
        metadata = asset.metadata or {}
        
        if 'width' in metadata and 'height' in metadata:
            display['尺寸'] = f"{metadata['width']} × {metadata['height']}"
        
        if 'duration' in metadata:
            display['时长'] = MetadataExtractor.format_duration(metadata['duration'])
        
        if 'file_size' in metadata:
            display['大小'] = MetadataExtractor.format_file_size(metadata['file_size'])
        
        if 'artist' in metadata:
            display['艺术家'] = metadata['artist']
        
        if 'album' in metadata:
            display['专辑'] = metadata['album']
        
        if 'title' in metadata:
            display['标题'] = metadata['title']
        
        if 'author' in metadata:
            display['作者'] = metadata['author']
        
        if 'page_count' in metadata:
            display['页数'] = str(metadata['page_count'])
        
        if 'video_codec' in metadata:
            display['视频编码'] = metadata['video_codec']
        
        if 'audio_codec' in metadata:
            display['音频编码'] = metadata['audio_codec']
        
        if 'fps' in metadata:
            display['帧率'] = f"{metadata['fps']:.2f} fps"
        
        if 'bit_rate' in metadata:
            display['比特率'] = f"{metadata['bit_rate'] / 1000:.0f} kbps"
        
        if 'camera_make' in metadata:
            display['相机品牌'] = metadata['camera_make']
        
        if 'camera_model' in metadata:
            display['相机型号'] = metadata['camera_model']
        
        if 'file_modified' in metadata:
            display['修改时间'] = metadata['file_modified'][:19].replace('T', ' ')
        
        return display
