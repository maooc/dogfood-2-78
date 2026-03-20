import os
from pathlib import Path
from typing import Optional, Tuple

from .. import config


class TypeDetector:
    IMAGE = 'image'
    VIDEO = 'video'
    AUDIO = 'audio'
    DOCUMENT = 'document'
    UNKNOWN = 'unknown'
    
    @staticmethod
    def detect(filepath: str) -> str:
        ext = Path(filepath).suffix.lower()
        return config.FILE_TYPE_MAPPING.get(ext, TypeDetector.UNKNOWN)
    
    @staticmethod
    def is_image(filepath: str) -> bool:
        ext = Path(filepath).suffix.lower()
        return ext in config.SUPPORTED_IMAGE_FORMATS
    
    @staticmethod
    def is_video(filepath: str) -> bool:
        ext = Path(filepath).suffix.lower()
        return ext in config.SUPPORTED_VIDEO_FORMATS
    
    @staticmethod
    def is_audio(filepath: str) -> bool:
        ext = Path(filepath).suffix.lower()
        return ext in config.SUPPORTED_AUDIO_FORMATS
    
    @staticmethod
    def is_document(filepath: str) -> bool:
        ext = Path(filepath).suffix.lower()
        return ext in config.SUPPORTED_DOCUMENT_FORMATS
    
    @staticmethod
    def is_supported(filepath: str) -> bool:
        ext = Path(filepath).suffix.lower()
        return ext in config.ALL_SUPPORTED_FORMATS
    
    @staticmethod
    def get_type_icon(file_type: str) -> str:
        icons = {
            'image': '🖼',
            'video': '🎬',
            'audio': '🎵',
            'document': '📄',
            'unknown': '❓'
        }
        return icons.get(file_type, icons['unknown'])
    
    @staticmethod
    def get_type_color(file_type: str) -> str:
        colors = {
            'image': '#70AD47',
            'video': '#ED7D31',
            'audio': '#FFC000',
            'document': '#7030A0',
            'unknown': '#808080'
        }
        return colors.get(file_type, colors['unknown'])
