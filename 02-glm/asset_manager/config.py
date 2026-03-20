import os
from pathlib import Path

APP_NAME = "AssetManager"
APP_VERSION = "1.0.0"

DATA_DIR = Path.home() / ".asset_manager"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = DATA_DIR / "assets.db"
THUMBNAIL_CACHE_DIR = DATA_DIR / "thumbnails"
THUMBNAIL_CACHE_DIR.mkdir(parents=True, exist_ok=True)

THUMBNAIL_SIZE = (256, 256)
THUMBNAIL_QUALITY = 85

SUPPORTED_IMAGE_FORMATS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.tif', '.svg'}
SUPPORTED_VIDEO_FORMATS = {'.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.webm', '.m4v'}
SUPPORTED_AUDIO_FORMATS = {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma', '.m4a'}
SUPPORTED_DOCUMENT_FORMATS = {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt', '.md'}

ALL_SUPPORTED_FORMATS = SUPPORTED_IMAGE_FORMATS | SUPPORTED_VIDEO_FORMATS | SUPPORTED_AUDIO_FORMATS | SUPPORTED_DOCUMENT_FORMATS

FILE_TYPE_MAPPING = {}
for ext in SUPPORTED_IMAGE_FORMATS:
    FILE_TYPE_MAPPING[ext] = 'image'
for ext in SUPPORTED_VIDEO_FORMATS:
    FILE_TYPE_MAPPING[ext] = 'video'
for ext in SUPPORTED_AUDIO_FORMATS:
    FILE_TYPE_MAPPING[ext] = 'audio'
for ext in SUPPORTED_DOCUMENT_FORMATS:
    FILE_TYPE_MAPPING[ext] = 'document'

DEFAULT_RATING = 0
MAX_RATING = 5

BATCH_SIZE = 100
SCAN_DELAY_MS = 500
THUMBNAIL_THREAD_COUNT = 4
