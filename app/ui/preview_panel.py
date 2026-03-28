"""
Preview Panel — right-side GCODE viewer with syntax highlighting,
injection summary, and diff view.
"""

from __future__ import annotations
import re
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTabWidget, QPlainTextEdit, QTextEdit,
    QLabel, QHBoxLayout, QPushButton, QListWidget, QListWidgetItem,
    QSplitter, QGroupBox, QFrame, QSlider, QSizePolicy
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QTextCursor, QColor, QTextCharFormat, QFont

from app.ui.highlighter import GCodeHighlighter

_LAYER_MARKER = re.compile(r"^;LAYER[_ ]?:?\s*(\d+)", re.IGNORECASE)
_Z_MOVE = re.compile(r"^G[01]\b.*Z([\d.]+)", re.IGNORECASE)


class PreviewPanel(QWidget):
    """
    Right-side panel with three tabs:
      1. Preview — syntax-highlighted GCODE output
      2. Summary — injection points table
      3. Diff — side-by-side comparison (original vs modified)
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("RightPanel")
        # Preview tab: (layer_index, line_no_0based, z_height) from output GCODE
        self._layer_lines: list[tuple[int, int, float]] = []
        self._current_nav_idx: int = 0
        # Diff tab: separate indices for each pane + shared nav position
        self._orig_layer_lines: list[tuple[int, int, float]] = []
        self._diff_nav_idx: int = 0
        # Pending text for lazy diff loading
        self._pending_orig_text: str | None = None
        self._pending_mod_text: str | None = None
        self._diff_content_loaded: bool = False
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(0)

        # Header row
        search_row = QHBoxLayout()
        search_row.setContentsMargins(0, 0, 0, 6)
        self._search_label = QLabel("Preview")
        self._search_label.setObjectName("SectionTitle")
        search_row.addWidget(self._search_label)
        search_row.addStretch()

        self._line_count_label = QLabel("")
        self._line_count_label.setObjectName("StatusLabel")
        search_row.addWidget(self._line_count_label)

        layout.addLayout(search_row)

        # Tab widget
        self._tabs = QTabWidget()
        layout.addWidget(self._tabs)

        # ── Tab 1: GCODE Preview ─────────────────────────────────────────────
        preview_widget = QWidget()
        prev_layout = QVBoxLayout(preview_widget)
        prev_layout.setContentsMargins(4, 4, 4, 4)
        prev_layout.setSpacing(4)

        # Layer navigation bar
        nav_bar = QHBoxLayout()
        nav_bar.setSpacing(6)

        self._btn_prev = QPushButton("◀ Prev")
        self._btn_prev.setFixedWidth(70)
        self._btn_prev.setEnabled(False)
        self._btn_prev.clicked.connect(self._go_prev_layer)
        nav_bar.addWidget(self._btn_prev)

        self._layer_slider = QSlider(Qt.Horizontal)
        self._layer_slider.setMinimum(0)
        self._layer_slider.setMaximum(0)
        self._layer_slider.setEnabled(False)
        self._layer_slider.valueChanged.connect(self._on_slider_changed)
        nav_bar.addWidget(self._layer_slider, stretch=1)

        self._btn_next = QPushButton("Next ▶")
        self._btn_next.setFixedWidth(70)
        self._btn_next.setEnabled(False)
        self._btn_next.clicked.connect(self._go_next_layer)
        nav_bar.addWidget(self._btn_next)

        self._layer_nav_label = QLabel("No layers")
        self._layer_nav_label.setObjectName("StatusLabel")
        self._layer_nav_label.setMinimumWidth(180)
        self._layer_nav_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        nav_bar.addWidget(self._layer_nav_label)

        prev_layout.addLayout(nav_bar, 0)

        self._preview_edit = QPlainTextEdit()
        self._preview_edit.setReadOnly(True)
        self._preview_edit.setLineWrapMode(QPlainTextEdit.NoWrap)
        self._preview_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._preview_hl = GCodeHighlighter(self._preview_edit.document())
        prev_layout.addWidget(self._preview_edit, 1)

        self._tabs.addTab(preview_widget, "📄 GCODE Preview")

        # ── Tab 2: Injection Summary ─────────────────────────────────────────
        summary_widget = QWidget()
        sum_layout = QVBoxLayout(summary_widget)
        sum_layout.setContentsMargins(4, 4, 4, 4)

        self._summary_header = QLabel("No injections computed yet.")
        self._summary_header.setObjectName("StatusLabel")
        sum_layout.addWidget(self._summary_header)

        self._summary_list = QListWidget()
        self._summary_list.itemDoubleClicked.connect(self._on_summary_jump)
        sum_layout.addWidget(self._summary_list)

        self._tabs.addTab(summary_widget, "📋 Injection Summary")

        # ── Tab 3: Diff View ─────────────────────────────────────────────────
        diff_widget = QWidget()
        diff_layout = QVBoxLayout(diff_widget)
        diff_layout.setContentsMargins(4, 4, 4, 4)
        diff_layout.setSpacing(4)

        # Diff layer navigation bar
        diff_nav_bar = QHBoxLayout()
        diff_nav_bar.setSpacing(6)

        self._diff_btn_prev = QPushButton("◀ Prev")
        self._diff_btn_prev.setFixedWidth(70)
        self._diff_btn_prev.setEnabled(False)
        self._diff_btn_prev.clicked.connect(self._go_diff_prev_layer)
        diff_nav_bar.addWidget(self._diff_btn_prev)

        self._diff_slider = QSlider(Qt.Horizontal)
        self._diff_slider.setMinimum(0)
        self._diff_slider.setMaximum(0)
        self._diff_slider.setEnabled(False)
        self._diff_slider.valueChanged.connect(self._on_diff_slider_changed)
        diff_nav_bar.addWidget(self._diff_slider, stretch=1)

        self._diff_btn_next = QPushButton("Next ▶")
        self._diff_btn_next.setFixedWidth(70)
        self._diff_btn_next.setEnabled(False)
        self._diff_btn_next.clicked.connect(self._go_diff_next_layer)
        diff_nav_bar.addWidget(self._diff_btn_next)

        self._diff_nav_label = QLabel("No layers")
        self._diff_nav_label.setObjectName("StatusLabel")
        self._diff_nav_label.setMinimumWidth(180)
        self._diff_nav_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        diff_nav_bar.addWidget(self._diff_nav_label)

        diff_layout.addLayout(diff_nav_bar, 0)

        # Editors wrapped with their own column-header labels
        self._diff_orig = QPlainTextEdit()
        self._diff_orig.setReadOnly(True)
        self._diff_orig.setLineWrapMode(QPlainTextEdit.NoWrap)
        self._diff_orig_hl = GCodeHighlighter(self._diff_orig.document())

        self._diff_mod = QPlainTextEdit()
        self._diff_mod.setReadOnly(True)
        self._diff_mod.setLineWrapMode(QPlainTextEdit.NoWrap)
        self._diff_mod_hl = GCodeHighlighter(self._diff_mod.document())

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._make_labeled_pane("Original", self._diff_orig))
        splitter.addWidget(self._make_labeled_pane("Modified", self._diff_mod))
        splitter.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        diff_layout.addWidget(splitter, 1)

        self._tabs.addTab(diff_widget, "🔍 Diff View")
        self._tabs.currentChanged.connect(self._on_tab_changed)

    # ── Fast text loading helpers ──────────────────────────────────────────────

    def _set_text_fast(self, editor: QPlainTextEdit, highlighter: GCodeHighlighter,
                       text: str, chunk: int = 500):
        """Set plain text without blocking on per-line highlighting.

        The highlighter is disabled during setPlainText so no regex runs per
        line during the load.  Syntax colouring is then applied in small
        chunks via QTimer so the UI remains responsive throughout.
        """
        highlighter.set_enabled(False)
        editor.setPlainText(text)
        highlighter.set_enabled(True)
        self._schedule_rehighlight(editor.document(), highlighter, chunk)

    @staticmethod
    def _schedule_rehighlight(doc, highlighter: GCodeHighlighter, chunk: int = 500):
        """Rehighlight *doc* block-by-block in chunks, yielding to the event loop."""
        block_ref = [doc.begin()]

        def _process():
            for _ in range(chunk):
                blk = block_ref[0]
                if not blk.isValid():
                    return
                highlighter.rehighlightBlock(blk)
                block_ref[0] = blk.next()
            if block_ref[0].isValid():
                QTimer.singleShot(0, _process)

        QTimer.singleShot(0, _process)

    # ── Public API ─────────────────────────────────────────────────────────────

    def set_original_gcode(self, text: str):
        """Store original GCODE for diff pane (loaded lazily) and build its index."""
        self._pending_orig_text = text
        self._diff_content_loaded = False
        self._orig_layer_lines = self._build_layer_index(text)
        self._diff_nav_idx = 0
        self._update_diff_nav_controls()

    def set_output_gcode(self, text: str):
        """Update the main preview (immediately) and queue diff pane for lazy load."""
        self._set_text_fast(self._preview_edit, self._preview_hl, text)
        self._pending_mod_text = text
        self._diff_content_loaded = False
        self._line_count_label.setText(f"{text.count(chr(10)):,} lines")
        self._rebuild_layer_index(text)
        self._diff_nav_idx = 0
        self._update_diff_nav_controls()
        self._tabs.setCurrentIndex(0)

    def _on_tab_changed(self, idx: int):
        """Load diff panes the first time the Diff tab is shown."""
        if idx == 2 and not self._diff_content_loaded:
            self._load_diff_panes()

    def _load_diff_panes(self):
        if self._pending_orig_text is not None:
            self._set_text_fast(self._diff_orig, self._diff_orig_hl,
                                self._pending_orig_text)
        if self._pending_mod_text is not None:
            self._set_text_fast(self._diff_mod, self._diff_mod_hl,
                                self._pending_mod_text)
        self._diff_content_loaded = True

    def set_injection_summary(self, summary: list[dict]):
        """
        summary: list of {layer, z_height, rules: [str]}
        Double-clicking an entry jumps to that layer in the Preview tab.
        """
        self._summary_list.clear()
        if not summary:
            self._summary_header.setText("No injections will occur with current rules.")
            return

        self._summary_header.setText(f"{len(summary)} injection point(s) found:")
        for entry in summary:
            rules_str = ", ".join(entry["rules"])
            item = QListWidgetItem(
                f"Layer {entry['layer']:>5}  |  Z={entry['z_height']:.3f} mm  |  {rules_str}"
            )
            item.setData(Qt.UserRole, entry["layer"])
            self._summary_list.addItem(item)

    def clear(self):
        self._preview_edit.clear()
        self._diff_orig.clear()
        self._diff_mod.clear()
        self._summary_list.clear()
        self._summary_header.setText("No injections computed yet.")
        self._line_count_label.setText("")
        self._layer_lines.clear()
        self._orig_layer_lines.clear()
        self._pending_orig_text = None
        self._pending_mod_text = None
        self._diff_content_loaded = False
        self._current_nav_idx = 0
        self._diff_nav_idx = 0
        self._update_nav_controls()
        self._update_diff_nav_controls()

    def show_tab(self, idx: int):
        self._tabs.setCurrentIndex(idx)

    def jump_to_layer(self, layer_index: int):
        """Switch to Preview tab and scroll to the given layer index."""
        for i, (lidx, _, _) in enumerate(self._layer_lines):
            if lidx == layer_index:
                self._tabs.setCurrentIndex(0)
                self._scroll_to_nav_idx(i)
                return

    # ── Helpers ────────────────────────────────────────────────────────────────

    @staticmethod
    def _make_labeled_pane(title: str, editor: QPlainTextEdit) -> QWidget:
        """Wrap an editor with a compact column-header label aligned to its pane."""
        pane = QWidget()
        vbox = QVBoxLayout(pane)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(2)
        lbl = QLabel(title)
        lbl.setObjectName("StatusLabel")
        lbl.setFixedHeight(18)
        lbl.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        editor.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        vbox.addWidget(lbl, 0)
        vbox.addWidget(editor, 1)
        return pane

    @staticmethod
    def _build_layer_index(text: str) -> list[tuple[int, int, float]]:
        """Return (layer_index, line_no_0based, z_height) list from GCODE text."""
        result: list[tuple[int, int, float]] = []
        current_z = 0.0
        for lineno, line in enumerate(text.splitlines()):
            zm = _Z_MOVE.match(line)
            if zm:
                current_z = float(zm.group(1))
            m = _LAYER_MARKER.match(line)
            if m:
                result.append((int(m.group(1)), lineno, current_z))
        return result

    # ── Preview layer navigation ───────────────────────────────────────────────

    def _rebuild_layer_index(self, text: str):
        """Rebuild preview layer index from output GCODE text."""
        self._layer_lines = self._build_layer_index(text)
        self._current_nav_idx = 0
        self._update_nav_controls()

    def _update_nav_controls(self):
        has = len(self._layer_lines) > 0
        self._btn_prev.setEnabled(has and self._current_nav_idx > 0)
        self._btn_next.setEnabled(has and self._current_nav_idx < len(self._layer_lines) - 1)
        self._layer_slider.setEnabled(has)
        if has:
            self._layer_slider.blockSignals(True)
            self._layer_slider.setMinimum(0)
            self._layer_slider.setMaximum(len(self._layer_lines) - 1)
            self._layer_slider.setValue(self._current_nav_idx)
            self._layer_slider.blockSignals(False)
            layer_idx, _, z = self._layer_lines[self._current_nav_idx]
            total = len(self._layer_lines)
            self._layer_nav_label.setText(
                f"Layer {layer_idx}  /  {total}   Z={z:.3f} mm"
            )
        else:
            self._layer_slider.setMinimum(0)
            self._layer_slider.setMaximum(0)
            self._layer_nav_label.setText("No layers")

    def _scroll_to_nav_idx(self, idx: int):
        self._current_nav_idx = idx
        self._update_nav_controls()
        _, lineno, _ = self._layer_lines[idx]
        # Move cursor to the target line and center it
        doc = self._preview_edit.document()
        block = doc.findBlockByLineNumber(lineno)
        cursor = QTextCursor(block)
        self._preview_edit.setTextCursor(cursor)
        self._preview_edit.centerCursor()

    def _go_prev_layer(self):
        if self._current_nav_idx > 0:
            self._scroll_to_nav_idx(self._current_nav_idx - 1)

    def _go_next_layer(self):
        if self._current_nav_idx < len(self._layer_lines) - 1:
            self._scroll_to_nav_idx(self._current_nav_idx + 1)

    def _on_slider_changed(self, value: int):
        if self._layer_lines and value != self._current_nav_idx:
            self._scroll_to_nav_idx(value)

    # ── Diff layer navigation ──────────────────────────────────────────────────

    def _update_diff_nav_controls(self):
        # Use the output (modified) layer lines as the authoritative count
        lines = self._layer_lines
        has = bool(lines)
        idx = self._diff_nav_idx
        self._diff_btn_prev.setEnabled(has and idx > 0)
        self._diff_btn_next.setEnabled(has and idx < len(lines) - 1)
        self._diff_slider.setEnabled(has)
        if has:
            self._diff_slider.blockSignals(True)
            self._diff_slider.setMinimum(0)
            self._diff_slider.setMaximum(len(lines) - 1)
            self._diff_slider.setValue(idx)
            self._diff_slider.blockSignals(False)
            layer_idx, _, z = lines[idx]
            self._diff_nav_label.setText(
                f"Layer {layer_idx}  /  {len(lines)}   Z={z:.3f} mm"
            )
        else:
            self._diff_slider.setMinimum(0)
            self._diff_slider.setMaximum(0)
            self._diff_nav_label.setText("No layers")

    def _scroll_diff_to(self, idx: int):
        self._diff_nav_idx = idx
        self._update_diff_nav_controls()
        # Scroll modified pane
        if self._layer_lines:
            _, mod_lineno, _ = self._layer_lines[idx]
            block = self._diff_mod.document().findBlockByLineNumber(mod_lineno)
            cursor = QTextCursor(block)
            self._diff_mod.setTextCursor(cursor)
            self._diff_mod.centerCursor()
        # Scroll original pane (different line numbers due to injections)
        if self._orig_layer_lines and idx < len(self._orig_layer_lines):
            _, orig_lineno, _ = self._orig_layer_lines[idx]
            block = self._diff_orig.document().findBlockByLineNumber(orig_lineno)
            cursor = QTextCursor(block)
            self._diff_orig.setTextCursor(cursor)
            self._diff_orig.centerCursor()

    def _go_diff_prev_layer(self):
        if self._diff_nav_idx > 0:
            self._scroll_diff_to(self._diff_nav_idx - 1)

    def _go_diff_next_layer(self):
        if self._diff_nav_idx < len(self._layer_lines) - 1:
            self._scroll_diff_to(self._diff_nav_idx + 1)

    def _on_diff_slider_changed(self, value: int):
        if self._layer_lines and value != self._diff_nav_idx:
            self._scroll_diff_to(value)

    def _on_summary_jump(self, item: QListWidgetItem):
        layer_index = item.data(Qt.UserRole)
        if layer_index is not None:
            self.jump_to_layer(layer_index)
