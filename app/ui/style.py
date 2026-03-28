"""
Application-wide QSS stylesheet.
Light, modern, minimal — inspired by engineering tools.
"""

APP_STYLE = """
* {
    font-family: 'Segoe UI', 'SF Pro Display', sans-serif;
    font-size: 13px;
}

QMainWindow {
    background-color: #F5F5F5;
}

/* ── Panels ─────────────────────────────────────────────────── */

QWidget#LeftPanel {
    background-color: #FAFAFA;
    border-right: 1px solid #E0E0E0;
}

QWidget#RightPanel {
    background-color: #FFFFFF;
}

/* ── Sidebar sections ────────────────────────────────────────── */

QGroupBox {
    font-weight: 600;
    font-size: 12px;
    color: #444;
    border: 1px solid #E0E0E0;
    border-radius: 6px;
    margin-top: 10px;
    padding-top: 8px;
    background: #FFFFFF;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    top: -1px;
    padding: 0 6px;
    color: #555;
    background: #FFFFFF;
}

/* ── Buttons ─────────────────────────────────────────────────── */

QPushButton {
    background-color: #FFFFFF;
    color: #333;
    border: 1px solid #D0D0D0;
    border-radius: 5px;
    padding: 5px 14px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #F0F7FF;
    border-color: #4A90D9;
    color: #1A5FA8;
}

QPushButton:pressed {
    background-color: #D8EAFF;
}

QPushButton#PrimaryButton {
    background-color: #1A6FE0;
    color: #FFFFFF;
    border: none;
    font-weight: 600;
}

QPushButton#PrimaryButton:hover {
    background-color: #1560C8;
}

QPushButton#PrimaryButton:pressed {
    background-color: #1050B0;
}

QPushButton#DangerButton {
    background-color: #FFFFFF;
    color: #C0392B;
    border: 1px solid #E8BBBB;
}

QPushButton#DangerButton:hover {
    background-color: #FFF0EF;
    border-color: #C0392B;
}

QPushButton#SmallButton {
    padding: 3px 10px;
    font-size: 12px;
}

/* ── List widgets ────────────────────────────────────────────── */

QListWidget {
    background-color: #FFFFFF;
    border: 1px solid #E0E0E0;
    border-radius: 5px;
    outline: none;
}

QListWidget::item {
    padding: 6px 10px;
    border-bottom: 1px solid #F0F0F0;
}

QListWidget::item:selected {
    background-color: #EBF3FF;
    color: #1A5FA8;
}

QListWidget::item:hover:!selected {
    background-color: #F5F8FF;
}

/* ── Input fields ────────────────────────────────────────────── */

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #FFFFFF;
    border: 1px solid #D8D8D8;
    border-radius: 4px;
    padding: 4px 8px;
    color: #333;
}

QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
    border-color: #4A90D9;
}

QComboBox::drop-down {
    border: none;
    padding-right: 4px;
}

QTextEdit, QPlainTextEdit {
    background-color: #FAFAFA;
    border: 1px solid #E0E0E0;
    border-radius: 4px;
    color: #1A1A2E;
    font-family: 'Cascadia Code', 'Consolas', 'Courier New', monospace;
    font-size: 12px;
    selection-background-color: #BBDDFF;
}

/* ── Labels ──────────────────────────────────────────────────── */

QLabel#SectionTitle {
    font-weight: 700;
    font-size: 13px;
    color: #1A1A1A;
}

QLabel#StatusLabel {
    color: #666;
    font-size: 12px;
    padding: 2px 6px;
}

QLabel#SuccessLabel {
    color: #27AE60;
    font-size: 12px;
    font-weight: 600;
}

QLabel#ErrorLabel {
    color: #C0392B;
    font-size: 12px;
    font-weight: 600;
}

/* ── Tabs ────────────────────────────────────────────────────── */

QTabWidget::pane {
    border: 1px solid #E0E0E0;
    border-radius: 6px;
    background: #FFFFFF;
}

QTabBar::tab {
    background: #F0F0F0;
    border: 1px solid #E0E0E0;
    padding: 6px 18px;
    margin-right: 2px;
    border-radius: 4px 4px 0 0;
    color: #666;
    font-weight: 500;
}

QTabBar::tab:selected {
    background: #FFFFFF;
    color: #1A6FE0;
    border-bottom-color: #FFFFFF;
    font-weight: 600;
}

/* ── Splitter ────────────────────────────────────────────────── */

QSplitter::handle {
    background: #E0E0E0;
    width: 1px;
}

/* ── Scrollbars ──────────────────────────────────────────────── */

QScrollBar:vertical {
    width: 8px;
    background: transparent;
}
QScrollBar::handle:vertical {
    background: #CCCCCC;
    border-radius: 4px;
    min-height: 20px;
}
QScrollBar::handle:vertical:hover {
    background: #AAAAAA;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QScrollBar:horizontal {
    height: 8px;
    background: transparent;
}
QScrollBar::handle:horizontal {
    background: #CCCCCC;
    border-radius: 4px;
    min-width: 20px;
}
QScrollBar::handle:horizontal:hover {
    background: #AAAAAA;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}

/* ── Status bar ──────────────────────────────────────────────── */

QStatusBar {
    background: #FAFAFA;
    border-top: 1px solid #E0E0E0;
    color: #666;
    font-size: 12px;
}

/* ── Checkboxes ──────────────────────────────────────────────── */

QCheckBox {
    spacing: 6px;
    color: #333;
}

QCheckBox::indicator {
    width: 15px;
    height: 15px;
    border: 1px solid #C0C0C0;
    border-radius: 3px;
    background: #FFFFFF;
}

QCheckBox::indicator:checked {
    background-color: #1A6FE0;
    border-color: #1A6FE0;
}

/* ── Dialogs ─────────────────────────────────────────────────── */

QDialog {
    background-color: #FAFAFA;
}

/* ── Tooltips ────────────────────────────────────────────────── */

QToolTip {
    background-color: #333;
    color: #FFFFFF;
    border: none;
    padding: 4px 8px;
    border-radius: 4px;
    font-size: 12px;
}
"""
