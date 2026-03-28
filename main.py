"""
GCODE Injection Editor — main entry point.

Run with:
    python main.py

Package with PyInstaller:
    pyinstaller --onefile --windowed --name GCodeEditor main.py
"""

import sys
import os

# Ensure the project root is on the path when running as a script
sys.path.insert(0, os.path.dirname(__file__))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from app.ui.main_window import MainWindow
from app.ui.style import APP_STYLE


def hide_windows_console() -> None:
    if sys.platform != "win32":
        return

    try:
        import ctypes

        whnd = ctypes.windll.kernel32.GetConsoleWindow()
        if whnd != 0:
            ctypes.windll.user32.ShowWindow(whnd, 0)
            ctypes.windll.kernel32.FreeConsole()
    except Exception:
        pass


def main():
    # Hide the inherited Windows console, if present.
    hide_windows_console()

    # Enable HiDPI on Windows
    os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")

    app = QApplication(sys.argv)
    app.setApplicationName("GCODE Injection Editor")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("GCodeEditor")
    app.setStyleSheet(APP_STYLE)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
