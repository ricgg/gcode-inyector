"""
Rules Panel — left-sidebar widget for managing injection rules.
Emits signals upward; contains no business logic.
"""

from __future__ import annotations
import copy
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
    QPushButton, QLabel, QGroupBox, QAbstractItemView, QSizePolicy,
    QComboBox, QFrame
)
from PySide6.QtCore import Qt, Signal, QUrl
from PySide6.QtGui import QIcon, QColor, QDesktopServices

from pathlib import Path

from app.models.models import InjectionRule, Profile
from app.ui.rule_editor import RuleEditorDialog

_DOC_PATH = Path(__file__).resolve().parents[2] / "doc" / "index.html"


class RuleListItem(QListWidgetItem):
    """Custom list item that holds an InjectionRule."""

    def __init__(self, rule: InjectionRule):
        super().__init__()
        self.rule = rule
        self._refresh()

    def _refresh(self):
        status = "✓" if self.rule.enabled else "✗"
        self.setText(f"{status}  {self.rule.name}  [every {self.rule.interval}L | pri {self.rule.priority}]")
        if not self.rule.enabled:
            self.setForeground(QColor("#AAAAAA"))
        else:
            self.setForeground(QColor("#1A1A1A"))

    def update_rule(self, rule: InjectionRule):
        self.rule = rule
        self._refresh()


class RulesPanel(QWidget):
    """
    Left-panel widget.
    Signals:
      rules_changed(list[InjectionRule]) — emitted whenever the rule set changes
      profile_load_requested(Profile) — user wants to load a profile
    """

    rules_changed = Signal(list)
    profile_load_requested = Signal(object)
    settings_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("LeftPanel")
        self._profiles: list[Profile] = []
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        # ── File section ──────────────────────────────────────────────────────
        file_box = QGroupBox("File")
        file_layout = QVBoxLayout(file_box)
        file_layout.setSpacing(6)

        self._file_label = QLabel("No file loaded")
        self._file_label.setObjectName("StatusLabel")
        self._file_label.setWordWrap(True)
        file_layout.addWidget(self._file_label)

        self._load_btn = QPushButton("📂  Open GCODE File…")
        self._load_btn.setObjectName("PrimaryButton")
        file_layout.addWidget(self._load_btn)

        self._layer_info = QLabel("")
        self._layer_info.setObjectName("StatusLabel")
        file_layout.addWidget(self._layer_info)

        root.addWidget(file_box)

        # ── Rules section ─────────────────────────────────────────────────────
        rules_box = QGroupBox("Injection Rules")
        rules_layout = QVBoxLayout(rules_box)
        rules_layout.setSpacing(6)

        self._rules_list = QListWidget()
        self._rules_list.setSelectionMode(QAbstractItemView.SingleSelection)
        self._rules_list.setMinimumHeight(160)
        self._rules_list.itemDoubleClicked.connect(self._on_edit_rule)
        rules_layout.addWidget(self._rules_list)

        btn_row = QHBoxLayout()
        self._add_rule_btn = QPushButton("＋ Add")
        self._add_rule_btn.setObjectName("SmallButton")
        self._edit_rule_btn = QPushButton("✎ Edit")
        self._edit_rule_btn.setObjectName("SmallButton")
        self._del_rule_btn = QPushButton("✕ Delete")
        self._del_rule_btn.setObjectName("SmallButton")
        self._del_rule_btn.setObjectName("DangerButton")
        self._dup_rule_btn = QPushButton("⎘ Duplicate")
        self._dup_rule_btn.setObjectName("SmallButton")

        for b in [self._add_rule_btn, self._edit_rule_btn, self._del_rule_btn, self._dup_rule_btn]:
            btn_row.addWidget(b)
        rules_layout.addLayout(btn_row)

        toggle_row = QHBoxLayout()
        self._toggle_btn = QPushButton("Toggle Enable")
        self._toggle_btn.setObjectName("SmallButton")
        self._move_up_btn = QPushButton("▲")
        self._move_up_btn.setObjectName("SmallButton")
        self._move_up_btn.setMaximumWidth(36)
        self._move_dn_btn = QPushButton("▼")
        self._move_dn_btn.setObjectName("SmallButton")
        self._move_dn_btn.setMaximumWidth(36)
        toggle_row.addWidget(self._toggle_btn)
        toggle_row.addStretch()
        toggle_row.addWidget(self._move_up_btn)
        toggle_row.addWidget(self._move_dn_btn)
        rules_layout.addLayout(toggle_row)

        root.addWidget(rules_box)

        # ── Profiles section ──────────────────────────────────────────────────
        prof_box = QGroupBox("Profiles")
        prof_layout = QVBoxLayout(prof_box)
        prof_layout.setSpacing(6)

        self._profile_combo = QComboBox()
        self._profile_combo.setPlaceholderText("Select a profile…")
        prof_layout.addWidget(self._profile_combo)

        prof_btns = QHBoxLayout()
        self._load_profile_btn = QPushButton("Load")
        self._load_profile_btn.setObjectName("SmallButton")
        self._save_profile_btn = QPushButton("Save As…")
        self._save_profile_btn.setObjectName("SmallButton")
        self._del_profile_btn = QPushButton("Delete")
        self._del_profile_btn.setObjectName("SmallButton")
        self._del_profile_btn.setObjectName("DangerButton")

        for b in [self._load_profile_btn, self._save_profile_btn, self._del_profile_btn]:
            prof_btns.addWidget(b)
        prof_layout.addLayout(prof_btns)

        root.addWidget(prof_box)

        # ── Actions section ───────────────────────────────────────────────────
        actions_box = QGroupBox("Actions")
        act_layout = QVBoxLayout(actions_box)
        act_layout.setSpacing(6)

        self._process_btn = QPushButton("⚙  Process GCODE")
        self._process_btn.setObjectName("PrimaryButton")
        self._process_btn.setToolTip("Apply all enabled rules and generate output GCODE")
        act_layout.addWidget(self._process_btn)

        save_row = QHBoxLayout()
        self._save_btn = QPushButton("💾 Save As New")
        self._overwrite_btn = QPushButton("⚠ Overwrite")
        self._overwrite_btn.setObjectName("DangerButton")
        save_row.addWidget(self._save_btn)
        save_row.addWidget(self._overwrite_btn)
        act_layout.addLayout(save_row)

        root.addWidget(actions_box)

        # ── Settings / Help buttons ───────────────────────────────────────────
        bottom_row = QHBoxLayout()
        self._settings_btn = QPushButton("⚙  Settings")
        self._docs_btn = QPushButton("📖  Docs")
        self._docs_btn.setToolTip("Open documentation")
        bottom_row.addWidget(self._settings_btn)
        bottom_row.addWidget(self._docs_btn)
        root.addLayout(bottom_row)

        root.addStretch()

        # ── Wire signals ──────────────────────────────────────────────────────
        self._add_rule_btn.clicked.connect(self._on_add_rule)
        self._edit_rule_btn.clicked.connect(self._on_edit_rule)
        self._del_rule_btn.clicked.connect(self._on_delete_rule)
        self._dup_rule_btn.clicked.connect(self._on_duplicate_rule)
        self._toggle_btn.clicked.connect(self._on_toggle_rule)
        self._move_up_btn.clicked.connect(self._on_move_up)
        self._move_dn_btn.clicked.connect(self._on_move_down)
        self._settings_btn.clicked.connect(self.settings_requested)
        self._docs_btn.clicked.connect(self._on_open_docs)
        self._load_profile_btn.clicked.connect(self._on_load_profile)
        self._save_profile_btn.clicked.connect(self._on_save_profile_requested)
        self._del_profile_btn.clicked.connect(self._on_delete_profile_requested)

    # ── Public API ────────────────────────────────────────────────────────────

    def connect_load(self, fn):
        self._load_btn.clicked.connect(fn)

    def set_load_enabled(self, enabled: bool):
        self._load_btn.setEnabled(enabled)

    def connect_process(self, fn):
        self._process_btn.clicked.connect(fn)

    def connect_save(self, fn):
        self._save_btn.clicked.connect(fn)

    def connect_overwrite(self, fn):
        self._overwrite_btn.clicked.connect(fn)

    def connect_save_profile(self, fn):
        self._save_profile_as_fn = fn

    def connect_delete_profile(self, fn):
        self._delete_profile_fn = fn

    def set_file_info(self, filename: str, layer_count: int):
        self._file_label.setText(filename)
        self._layer_info.setText(f"{layer_count} layers detected")

    def set_profiles(self, profiles: list[Profile]):
        self._profiles = profiles
        self._profile_combo.clear()
        for p in profiles:
            self._profile_combo.addItem(p.name, p.id)

    def get_rules(self) -> list[InjectionRule]:
        rules = []
        for i in range(self._rules_list.count()):
            item = self._rules_list.item(i)
            if isinstance(item, RuleListItem):
                rules.append(item.rule)
        return rules

    def set_rules(self, rules: list[InjectionRule]):
        self._rules_list.clear()
        for rule in rules:
            self._rules_list.addItem(RuleListItem(rule))

    # ── Rule actions ──────────────────────────────────────────────────────────

    def _on_add_rule(self):
        dlg = RuleEditorDialog(parent=self)
        if dlg.exec():
            rule = dlg.get_rule()
            self._rules_list.addItem(RuleListItem(rule))
            self.rules_changed.emit(self.get_rules())

    def _on_edit_rule(self, item=None):
        item = item or self._rules_list.currentItem()
        if not isinstance(item, RuleListItem):
            return
        import copy as _copy
        dlg = RuleEditorDialog(rule=_copy.deepcopy(item.rule), parent=self)
        if dlg.exec():
            item.update_rule(dlg.get_rule())
            self.rules_changed.emit(self.get_rules())

    def _on_delete_rule(self):
        row = self._rules_list.currentRow()
        if row >= 0:
            self._rules_list.takeItem(row)
            self.rules_changed.emit(self.get_rules())

    def _on_duplicate_rule(self):
        item = self._rules_list.currentItem()
        if isinstance(item, RuleListItem):
            import uuid
            new_rule = copy.deepcopy(item.rule)
            new_rule.id = str(uuid.uuid4())
            new_rule.name = item.rule.name + " (copy)"
            self._rules_list.addItem(RuleListItem(new_rule))
            self.rules_changed.emit(self.get_rules())

    def _on_toggle_rule(self):
        item = self._rules_list.currentItem()
        if isinstance(item, RuleListItem):
            item.rule.enabled = not item.rule.enabled
            item._refresh()
            self.rules_changed.emit(self.get_rules())

    def _on_move_up(self):
        row = self._rules_list.currentRow()
        if row > 0:
            item = self._rules_list.takeItem(row)
            self._rules_list.insertItem(row - 1, item)
            self._rules_list.setCurrentRow(row - 1)
            self.rules_changed.emit(self.get_rules())

    def _on_move_down(self):
        row = self._rules_list.currentRow()
        if row < self._rules_list.count() - 1:
            item = self._rules_list.takeItem(row)
            self._rules_list.insertItem(row + 1, item)
            self._rules_list.setCurrentRow(row + 1)
            self.rules_changed.emit(self.get_rules())

    # ── Docs ──────────────────────────────────────────────────────────────────

    def _on_open_docs(self):
        if _DOC_PATH.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(_DOC_PATH)))
        else:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Not Found", f"Documentation not found at:\n{_DOC_PATH}")

    # ── Profile actions ───────────────────────────────────────────────────────

    def _on_load_profile(self):
        idx = self._profile_combo.currentIndex()
        if idx >= 0 and idx < len(self._profiles):
            self.profile_load_requested.emit(self._profiles[idx])

    def _on_save_profile_requested(self):
        if hasattr(self, "_save_profile_as_fn"):
            self._save_profile_as_fn(self.get_rules())

    def _on_delete_profile_requested(self):
        idx = self._profile_combo.currentIndex()
        if idx >= 0 and idx < len(self._profiles) and hasattr(self, "_delete_profile_fn"):
            self._delete_profile_fn(self._profiles[idx].id)
