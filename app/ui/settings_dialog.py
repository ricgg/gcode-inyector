"""
Settings Dialog — edit global application defaults.
"""

from __future__ import annotations
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QGroupBox,
    QSpinBox, QDoubleSpinBox, QCheckBox, QDialogButtonBox, QLabel
)
from app.models.models import AppSettings


class SettingsDialog(QDialog):
    def __init__(self, settings: AppSettings, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumWidth(380)
        self.setModal(True)
        self._settings = settings
        self._build_ui()
        self._populate()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        # ── Defaults ─────────────────────────────────────────────────────────
        box = QGroupBox("Default Rule Values")
        form = QFormLayout(box)
        form.setSpacing(8)

        self._interval_spin = QSpinBox()
        self._interval_spin.setRange(1, 9999)
        form.addRow("Default interval:", self._interval_spin)

        self._z_hop_spin = QDoubleSpinBox()
        self._z_hop_spin.setRange(0.0, 20.0)
        self._z_hop_spin.setSuffix(" mm")
        form.addRow("Default Z-hop:", self._z_hop_spin)

        self._clean_x_spin = QDoubleSpinBox()
        self._clean_x_spin.setRange(-500, 500)
        self._clean_x_spin.setSuffix(" mm")
        form.addRow("Default clean X:", self._clean_x_spin)

        self._clean_y_spin = QDoubleSpinBox()
        self._clean_y_spin.setRange(-500, 500)
        self._clean_y_spin.setSuffix(" mm")
        form.addRow("Default clean Y:", self._clean_y_spin)

        self._feedrate_spin = QDoubleSpinBox()
        self._feedrate_spin.setRange(100, 20000)
        self._feedrate_spin.setSuffix(" mm/min")
        form.addRow("Default feedrate:", self._feedrate_spin)

        layout.addWidget(box)

        # ── Behavior ──────────────────────────────────────────────────────────
        beh_box = QGroupBox("Behavior")
        beh_form = QFormLayout(beh_box)
        self._skip_layer0_cb = QCheckBox("Skip layer 0")
        self._skip_layer0_cb.setToolTip("Never inject on the first layer (recommended)")
        beh_form.addRow("", self._skip_layer0_cb)
        layout.addWidget(beh_box)

        # ── Buttons ───────────────────────────────────────────────────────────
        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(self._on_accept)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)

    def _populate(self):
        s = self._settings
        self._interval_spin.setValue(s.default_interval)
        self._z_hop_spin.setValue(s.default_z_hop)
        self._clean_x_spin.setValue(s.default_clean_x)
        self._clean_y_spin.setValue(s.default_clean_y)
        self._feedrate_spin.setValue(s.default_feedrate)
        self._skip_layer0_cb.setChecked(s.skip_layer_zero)

    def _on_accept(self):
        s = self._settings
        s.default_interval = self._interval_spin.value()
        s.default_z_hop = self._z_hop_spin.value()
        s.default_clean_x = self._clean_x_spin.value()
        s.default_clean_y = self._clean_y_spin.value()
        s.default_feedrate = self._feedrate_spin.value()
        s.skip_layer_zero = self._skip_layer0_cb.isChecked()
        self.accept()

    def get_settings(self) -> AppSettings:
        return self._settings
