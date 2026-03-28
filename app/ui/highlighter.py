"""
GCODE syntax highlighter using QSyntaxHighlighter.
Highlights: G/M commands, coordinates, comments, injection blocks.
"""

from __future__ import annotations
import re
from PySide6.QtGui import QSyntaxHighlighter, QTextCharFormat, QColor, QFont
from PySide6.QtCore import Qt


class GCodeHighlighter(QSyntaxHighlighter):
    """Syntax highlighter for GCODE text."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rules: list[tuple[re.Pattern, QTextCharFormat]] = []
        self._injection_start_fmt = QTextCharFormat()
        self._injection_line_fmt = QTextCharFormat()
        self._enabled = True
        self._build_rules()

    def set_enabled(self, enabled: bool):
        self._enabled = enabled

    def _fmt(self, color: str, bold: bool = False, italic: bool = False) -> QTextCharFormat:
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))
        if bold:
            fmt.setFontWeight(QFont.Bold)
        if italic:
            fmt.setFontItalic(True)
        return fmt

    def _build_rules(self):
        rules = [
            # G/M commands
            (r"\bG\d+(\.\d+)?\b", self._fmt("#1565C0", bold=True)),
            (r"\bM\d+\b", self._fmt("#6A1B9A", bold=True)),
            (r"\bT\d+\b", self._fmt("#00796B", bold=True)),
            # Coordinates
            (r"\b[XYZEF]-?[\d.]+", self._fmt("#2E7D32")),
            # Injected state
            (r"G92 E[\d.]+", self._fmt("#E65100", bold=True)),
            # Normal comments
            (r";(?!.*---)[^\n]*", self._fmt("#888888", italic=True)),
        ]
        for pattern, fmt in rules:
            self._rules.append((re.compile(pattern), fmt))

        # Injection block formatting
        self._injection_start_fmt = self._fmt("#B45309", bold=True)
        self._injection_start_fmt.setBackground(QColor("#FFFBEB"))

        self._injection_line_fmt = QTextCharFormat()
        self._injection_line_fmt.setBackground(QColor("#FFFBEB"))
        self._injection_line_fmt.setForeground(QColor("#92400E"))

        self._rule_header_fmt = self._fmt("#047857", bold=True)
        self._rule_header_fmt.setBackground(QColor("#ECFDF5"))

    def highlightBlock(self, text: str):
        if not self._enabled:
            return
        # Injection start/end header lines
        if "; --- START MULTI INJECTION" in text or "; --- END MULTI INJECTION" in text:
            self.setFormat(0, len(text), self._injection_start_fmt)
            return

        # Rule name lines
        if text.strip().startswith("; >> Rule:"):
            self.setFormat(0, len(text), self._rule_header_fmt)
            return

        # Lines inside injection blocks
        if text.strip().startswith("; Saved state:") or \
           "Z-hop for injection" in text or \
           "restore" in text.lower() and ";" in text:
            self.setFormat(0, len(text), self._injection_line_fmt)
            return

        # Normal syntax rules
        for pattern, fmt in self._rules:
            for match in pattern.finditer(text):
                self.setFormat(match.start(), match.end() - match.start(), fmt)
