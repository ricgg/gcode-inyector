"""
File I/O service — handles reading/writing GCODE and config files.
No UI logic here.
"""

from __future__ import annotations
import os
import shutil
from pathlib import Path
from datetime import datetime


class FileService:

    @staticmethod
    def read_gcode(path: str) -> str:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()

    @staticmethod
    def write_gcode(path: str, content: str) -> None:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)

    @staticmethod
    def save_as(original_path: str, content: str) -> str:
        """Save as a new file with timestamp suffix. Returns new path."""
        p = Path(original_path)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        new_name = f"{p.stem}_injected_{ts}{p.suffix}"
        new_path = str(p.parent / new_name)
        FileService.write_gcode(new_path, content)
        return new_path

    @staticmethod
    def backup(path: str) -> str:
        """Create a .bak copy. Returns backup path."""
        backup_path = path + ".bak"
        shutil.copy2(path, backup_path)
        return backup_path

    @staticmethod
    def ensure_dir(path: str) -> None:
        os.makedirs(path, exist_ok=True)
