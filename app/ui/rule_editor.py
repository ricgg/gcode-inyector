"""
Rule Editor Dialog — create or edit an InjectionRule.
"""

from __future__ import annotations
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QGroupBox,
    QLineEdit, QSpinBox, QDoubleSpinBox, QTextEdit, QCheckBox,
    QPushButton, QLabel, QDialogButtonBox, QFrame
)
from PySide6.QtCore import Qt
from app.models.models import InjectionRule


class RuleEditorDialog(QDialog):
    """Modal dialog for creating/editing an injection rule."""

    def __init__(self, rule: InjectionRule | None = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Injection Rule" if rule else "New Injection Rule")
        self.setMinimumWidth(480)
        self.setModal(True)

        self._rule = rule or InjectionRule()
        self._build_ui()
        self._populate(self._rule)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        # ── Basic settings ───────────────────────────────────────────────────
        basic_box = QGroupBox("Rule Settings")
        form = QFormLayout(basic_box)
        form.setSpacing(8)

        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("e.g. Nozzle Clean, Purge, Inspection…")
        form.addRow("Name:", self._name_edit)

        self._enabled_cb = QCheckBox("Enabled")
        form.addRow("", self._enabled_cb)

        self._priority_spin = QSpinBox()
        self._priority_spin.setRange(0, 999)
        self._priority_spin.setToolTip("Lower = executes first when multiple rules trigger on same layer")
        form.addRow("Priority:", self._priority_spin)

        layout.addWidget(basic_box)

        # ── Trigger conditions ───────────────────────────────────────────────
        trigger_box = QGroupBox("Trigger Conditions")
        trigger_form = QFormLayout(trigger_box)
        trigger_form.setSpacing(8)

        self._interval_spin = QSpinBox()
        self._interval_spin.setRange(1, 9999)
        self._interval_spin.setToolTip("Inject every N layers (e.g. 10 → layers 10, 20, 30…)")
        trigger_form.addRow("Every N layers:", self._interval_spin)

        range_layout = QHBoxLayout()
        self._start_layer_spin = QSpinBox()
        self._start_layer_spin.setRange(0, 99999)
        self._start_layer_spin.setSpecialValueText("None")
        self._start_layer_spin.setToolTip("First layer to consider (0 = no lower bound)")
        self._end_layer_spin = QSpinBox()
        self._end_layer_spin.setRange(0, 99999)
        self._end_layer_spin.setSpecialValueText("None")
        self._end_layer_spin.setToolTip("Last layer to consider (0 = no upper bound)")
        range_layout.addWidget(QLabel("From:"))
        range_layout.addWidget(self._start_layer_spin)
        range_layout.addWidget(QLabel("  To:"))
        range_layout.addWidget(self._end_layer_spin)
        range_layout.addStretch()
        trigger_form.addRow("Layer range:", range_layout)

        layout.addWidget(trigger_box)

        # ── Movement settings ─────────────────────────────────────────────────
        move_box = QGroupBox("Movement")
        move_form = QFormLayout(move_box)
        move_form.setSpacing(8)

        self._z_hop_spin = QDoubleSpinBox()
        self._z_hop_spin.setRange(0.0, 20.0)
        self._z_hop_spin.setSingleStep(0.5)
        self._z_hop_spin.setSuffix(" mm")
        self._z_hop_spin.setToolTip("Z-lift before moving to clean position")
        move_form.addRow("Z-hop:", self._z_hop_spin)

        pos_layout = QHBoxLayout()
        self._clean_x_spin = QDoubleSpinBox()
        self._clean_x_spin.setRange(-500, 500)
        self._clean_x_spin.setSuffix(" mm")
        self._clean_y_spin = QDoubleSpinBox()
        self._clean_y_spin.setRange(-500, 500)
        self._clean_y_spin.setSuffix(" mm")
        pos_layout.addWidget(QLabel("X:"))
        pos_layout.addWidget(self._clean_x_spin)
        pos_layout.addWidget(QLabel("  Y:"))
        pos_layout.addWidget(self._clean_y_spin)
        pos_layout.addStretch()
        move_form.addRow("Clean position:", pos_layout)

        layout.addWidget(move_box)

        # ── GCODE block ───────────────────────────────────────────────────────
        gcode_box = QGroupBox("GCODE Block")
        gcode_layout = QVBoxLayout(gcode_box)
        hint = QLabel("Enter the GCODE commands to execute at the clean position:")
        hint.setStyleSheet("color: #666; font-size: 12px;")
        gcode_layout.addWidget(hint)

        self._gcode_edit = QTextEdit()
        self._gcode_edit.setMinimumHeight(140)
        self._gcode_edit.setPlaceholderText(
            "; Example:\nT0\nG1 E-2 F1800  ; retract\nG1 X0 Y0 F6000\n; ... your cleaning routine"
        )
        gcode_layout.addWidget(self._gcode_edit)
        layout.addWidget(gcode_box)

        # ── Buttons ──────────────────────────────────────────────────────────
        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(self._on_accept)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)

    def _populate(self, rule: InjectionRule):
        self._name_edit.setText(rule.name)
        self._enabled_cb.setChecked(rule.enabled)
        self._priority_spin.setValue(rule.priority)
        self._interval_spin.setValue(rule.interval)
        self._start_layer_spin.setValue(rule.start_layer or 0)
        self._end_layer_spin.setValue(rule.end_layer or 0)
        self._z_hop_spin.setValue(rule.z_hop)
        self._clean_x_spin.setValue(rule.clean_position[0])
        self._clean_y_spin.setValue(rule.clean_position[1])
        self._gcode_edit.setPlainText(rule.gcode)

    def _on_accept(self):
        self._rule.name = self._name_edit.text().strip() or "Unnamed Rule"
        self._rule.enabled = self._enabled_cb.isChecked()
        self._rule.priority = self._priority_spin.value()
        self._rule.interval = self._interval_spin.value()

        sl = self._start_layer_spin.value()
        el = self._end_layer_spin.value()
        self._rule.start_layer = sl if sl > 0 else None
        self._rule.end_layer = el if el > 0 else None

        self._rule.z_hop = self._z_hop_spin.value()
        self._rule.clean_position = (
            self._clean_x_spin.value(),
            self._clean_y_spin.value(),
        )
        self._rule.gcode = self._gcode_edit.toPlainText()
        self.accept()

    def get_rule(self) -> InjectionRule:
        return self._rule
