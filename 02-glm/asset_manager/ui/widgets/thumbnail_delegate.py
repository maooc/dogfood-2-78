from PySide6.QtWidgets import QStyledItemDelegate
from PySide6.QtCore import QSize, Qt, QRect
from PySide6.QtGui import QPainter, QColor, QFont, QPen


class ThumbnailDelegate(QStyledItemDelegate):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.thumbnail_size = QSize(180, 180)
        self._selected_indices = set()
    
    def set_selected(self, indices: set):
        self._selected_indices = indices
    
    def paint(self, painter: QPainter, option, index):
        from PySide6.QtWidgets import QStyle
        from PySide6.QtGui import QPixmap
        
        asset = index.data(Qt.UserRole)
        thumbnail = index.data(Qt.DecorationRole)
        
        rect = option.rect
        margin = 4
        thumb_rect = QRect(
            rect.x() + margin,
            rect.y() + margin,
            rect.width() - 2 * margin,
            rect.height() - 2 * margin - 24
        )
        
        if option.state & QStyle.State_Selected:
            painter.fillRect(rect, QColor(62, 62, 66))
            painter.setPen(QPen(QColor(0, 122, 204), 2))
            painter.drawRect(thumb_rect.adjusted(-1, -1, 1, 1))
        elif option.state & QStyle.State_MouseOver:
            painter.fillRect(rect, QColor(50, 50, 52))
        
        if thumbnail and not thumbnail.isNull():
            scaled = thumbnail.scaled(
                thumb_rect.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            x = thumb_rect.x() + (thumb_rect.width() - scaled.width()) // 2
            y = thumb_rect.y() + (thumb_rect.height() - scaled.height()) // 2
            painter.drawPixmap(x, y, scaled)
        else:
            painter.fillRect(thumb_rect, QColor(45, 45, 48))
            
            type_icons = {
                'image': '🖼',
                'video': '🎬',
                'audio': '🎵',
                'document': '📄',
                'unknown': '❓'
            }
            
            icon = type_icons.get(asset.file_type if asset else 'unknown', '❓')
            font = QFont()
            font.setPointSize(32)
            painter.setFont(font)
            painter.setPen(QColor(128, 128, 128))
            painter.drawText(thumb_rect, Qt.AlignCenter, icon)
        
        if asset:
            text_rect = QRect(
                rect.x() + margin,
                rect.y() + rect.height() - 24,
                rect.width() - 2 * margin,
                20
            )
            
            font = QFont()
            font.setPointSize(9)
            painter.setFont(font)
            painter.setPen(QColor(220, 220, 220))
            
            filename = asset.filename
            if len(filename) > 20:
                filename = filename[:17] + "..."
            
            painter.drawText(text_rect, Qt.AlignCenter, filename)
            
            if asset.is_favorite:
                painter.setPen(QColor(255, 193, 7))
                painter.drawText(rect.x() + 8, rect.y() + 20, "⭐")
            
            if asset.rating > 0:
                painter.setPen(QColor(255, 193, 7))
                stars = "★" * asset.rating
                painter.drawText(rect.x() + rect.width() - 8 - len(stars) * 8, rect.y() + 20, stars)
    
    def sizeHint(self, option, index):
        return QSize(180, 200)
