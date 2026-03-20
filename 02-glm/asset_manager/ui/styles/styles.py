def get_dark_stylesheet():
    return """
    /* 全局样式 */
    QWidget {
        background-color: #1E1E1E;
        color: #DCDCDC;
        font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
        font-size: 13px;
    }
    
    QMainWindow {
        background-color: #1E1E1E;
    }
    
    QMenuBar {
        background-color: #2D2D30;
        border-bottom: 1px solid #3F3F46;
        padding: 2px 4px;
    }
    
    QMenuBar::item {
        background-color: transparent;
        padding: 6px 12px;
        border-radius: 4px;
    }
    
    QMenuBar::item:selected {
        background-color: #3E3E42;
    }
    
    QMenuBar::item:pressed {
        background-color: #0078D4;
    }
    
    QMenu {
        background-color: #2D2D30;
        border: 1px solid #3F3F46;
        border-radius: 4px;
        padding: 4px;
    }
    
    QMenu::item {
        padding: 6px 32px 6px 24px;
        border-radius: 4px;
    }
    
    QMenu::item:selected {
        background-color: #0078D4;
    }
    
    QMenu::separator {
        height: 1px;
        background-color: #3F3F46;
        margin: 4px 8px;
    }
    
    /* 状态栏 */
    QStatusBar {
        background-color: #007ACC;
        color: #FFFFFF;
        border: none;
        padding: 4px 8px;
    }
    
    QStatusBar QLabel {
        color: #FFFFFF;
    }
    
    /* 进度条 */
    QProgressBar {
        background-color: #3E3E42;
        border: none;
        border-radius: 4px;
        height: 8px;
        text-align: center;
    }
    
    QProgressBar::chunk {
        background-color: #007ACC;
        border-radius: 4px;
    }
    
    /* 搜索栏 */
    #searchBar {
        background-color: #2D2D30;
        border-bottom: 1px solid #3F3F46;
    }
    
    #searchInput {
        background-color: #3C3C3C;
        border: 1px solid #3F3F46;
        border-radius: 4px;
        padding: 8px 12px;
        color: #DCDCDC;
        selection-background-color: #0078D4;
    }
    
    #searchInput:focus {
        border-color: #007ACC;
    }
    
    #searchInput::placeholder {
        color: #808080;
    }
    
    #filterLabel, #sortLabel, #viewLabel {
        color: #808080;
        font-size: 12px;
    }
    
    /* 下拉框 */
    QComboBox {
        background-color: #3C3C3C;
        border: 1px solid #3F3F46;
        border-radius: 4px;
        padding: 6px 12px;
        color: #DCDCDC;
        min-width: 80px;
    }
    
    QComboBox:hover {
        border-color: #007ACC;
    }
    
    QComboBox::drop-down {
        border: none;
        width: 20px;
    }
    
    QComboBox::down-arrow {
        image: none;
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 6px solid #808080;
        margin-right: 8px;
    }
    
    QComboBox QAbstractItemView {
        background-color: #2D2D30;
        border: 1px solid #3F3F46;
        border-radius: 4px;
        selection-background-color: #0078D4;
        outline: none;
    }
    
    /* 按钮 */
    QPushButton {
        background-color: #3C3C3C;
        border: 1px solid #3F3F46;
        border-radius: 4px;
        padding: 6px 12px;
        color: #DCDCDC;
    }
    
    QPushButton:hover {
        background-color: #4E4E52;
        border-color: #007ACC;
    }
    
    QPushButton:pressed {
        background-color: #0078D4;
    }
    
    QPushButton:disabled {
        background-color: #2D2D30;
        color: #656565;
    }
    
    #iconButton {
        background-color: transparent;
        border: none;
        font-size: 16px;
        font-weight: bold;
        padding: 4px;
    }
    
    #iconButton:hover {
        background-color: #3E3E42;
        border-radius: 4px;
    }
    
    #orderButton, #viewButton {
        background-color: transparent;
        border: 1px solid #3F3F46;
        font-size: 14px;
        padding: 4px;
    }
    
    #orderButton:checked, #viewButton:checked {
        background-color: #007ACC;
        border-color: #007ACC;
    }
    
    #favoriteButton {
        background-color: transparent;
        border: 1px solid #3F3F46;
        padding: 8px 16px;
        font-size: 13px;
    }
    
    #favoriteButton:checked {
        background-color: #5C2D2D;
        border-color: #FF6B6B;
        color: #FF6B6B;
    }
    
    #starButton {
        background-color: transparent;
        border: none;
        font-size: 18px;
        padding: 2px;
    }
    
    #tagButton {
        background-color: #3E3E42;
        border: none;
        border-radius: 12px;
        padding: 4px 12px;
        font-size: 12px;
        color: #DCDCDC;
    }
    
    #tagButton:hover {
        background-color: #4E4E52;
    }
    
    /* 面板 */
    #panelHeader {
        background-color: #2D2D30;
        border-bottom: 1px solid #3F3F46;
    }
    
    #panelTitle {
        font-size: 14px;
        font-weight: bold;
        color: #FFFFFF;
    }
    
    /* 分类树 */
    #categoryTree {
        background-color: #252526;
        border: none;
        outline: none;
    }
    
    #categoryTree::item {
        padding: 8px 4px;
        border-radius: 4px;
    }
    
    #categoryTree::item:hover {
        background-color: #2A2D2E;
    }
    
    #categoryTree::item:selected {
        background-color: #094771;
    }
    
    #categoryTree::branch {
        background-color: transparent;
    }
    
    /* 素材网格视图 */
    #assetGridView {
        background-color: #1E1E1E;
        border: none;
        outline: none;
    }
    
    #assetGridView::item {
        background-color: transparent;
        border-radius: 4px;
        margin: 4px;
    }
    
    #assetGridView::item:hover {
        background-color: #2D2D30;
    }
    
    #assetGridView::item:selected {
        background-color: #094771;
    }
    
    /* 预览标签 */
    #previewLabel {
        background-color: #2D2D30;
        border: 1px solid #3F3F46;
        border-radius: 8px;
        font-size: 48px;
        color: #808080;
    }
    
    #detailFilename {
        font-size: 16px;
        font-weight: bold;
        color: #FFFFFF;
    }
    
    #sectionTitle {
        font-size: 12px;
        font-weight: bold;
        color: #808080;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    #infoKey {
        color: #808080;
        font-size: 12px;
    }
    
    #infoValue {
        color: #DCDCDC;
        font-size: 12px;
    }
    
    /* 文本编辑 */
    #descriptionEdit {
        background-color: #3C3C3C;
        border: 1px solid #3F3F46;
        border-radius: 4px;
        padding: 8px;
        color: #DCDCDC;
    }
    
    #descriptionEdit:focus {
        border-color: #007ACC;
    }
    
    /* 滚动条 */
    QScrollBar:vertical {
        background-color: #1E1E1E;
        width: 12px;
        border: none;
    }
    
    QScrollBar::handle:vertical {
        background-color: #3E3E42;
        border-radius: 6px;
        min-height: 30px;
        margin: 2px;
    }
    
    QScrollBar::handle:vertical:hover {
        background-color: #4E4E52;
    }
    
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0px;
    }
    
    QScrollBar:horizontal {
        background-color: #1E1E1E;
        height: 12px;
        border: none;
    }
    
    QScrollBar::handle:horizontal {
        background-color: #3E3E42;
        border-radius: 6px;
        min-width: 30px;
        margin: 2px;
    }
    
    QScrollBar::handle:horizontal:hover {
        background-color: #4E4E52;
    }
    
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
        width: 0px;
    }
    
    QScrollArea {
        border: none;
        background-color: transparent;
    }
    
    /* 分割器 */
    QSplitter::handle {
        background-color: #3F3F46;
    }
    
    QSplitter::handle:horizontal {
        width: 1px;
    }
    
    QSplitter::handle:vertical {
        height: 1px;
    }
    
    /* 工具提示 */
    QToolTip {
        background-color: #2D2D30;
        border: 1px solid #3F3F46;
        border-radius: 4px;
        padding: 6px 10px;
        color: #DCDCDC;
    }
    
    /* 消息框 */
    QMessageBox {
        background-color: #2D2D30;
    }
    
    QMessageBox QLabel {
        color: #DCDCDC;
    }
    
    /* 输入对话框 */
    QInputDialog {
        background-color: #2D2D30;
    }
    
    QLineEdit {
        background-color: #3C3C3C;
        border: 1px solid #3F3F46;
        border-radius: 4px;
        padding: 6px 10px;
        color: #DCDCDC;
        selection-background-color: #0078D4;
    }
    
    QLineEdit:focus {
        border-color: #007ACC;
    }
    
    /* SpinBox */
    QSpinBox {
        background-color: #3C3C3C;
        border: 1px solid #3F3F46;
        border-radius: 4px;
        padding: 4px 8px;
        color: #DCDCDC;
    }
    
    QSpinBox:focus {
        border-color: #007ACC;
    }
    
    QSpinBox::up-button, QSpinBox::down-button {
        background-color: #3E3E42;
        border: none;
        width: 16px;
    }
    
    QSpinBox::up-button:hover, QSpinBox::down-button:hover {
        background-color: #4E4E52;
    }
    """
