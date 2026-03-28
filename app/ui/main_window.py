"""
Main Window — orchestrates all UI panels and wires them to core services.
Acts as the application controller.
"""

from __future__ import annotations
import copy
import os
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QSplitter,
    QFileDialog, QMessageBox, QInputDialog, QStatusBar, QLabel
)
from PySide6.QtCore import Qt, QThread, Signal, QObject, QTimer

from app.core.parser import GCodeParser
from app.core.engine import InjectionEngine
from app.core.validator import GCodeValidator
from app.models.models import InjectionRule, Profile, AppSettings
from app.services.file_service import FileService
from app.services.config_service import ConfigService
from app.ui.rules_panel import RulesPanel
from app.ui.preview_panel import PreviewPanel
from app.ui.settings_dialog import SettingsDialog


# ── Background workers ─────────────────────────────────────────────────────────

class LoadWorker(QObject):
    """Reads and parses a GCODE file on a background thread."""

    progress = Signal(str)                        # status message
    finished = Signal(str, str, object, object)   # raw_gcode, filename, parse_result, vr
    error = Signal(str)

    def __init__(self, path: str):
        super().__init__()
        self._path = path

    def run(self):
        try:
            self.progress.emit(f"Reading '{Path(self._path).name}'…")
            raw_gcode = FileService.read_gcode(self._path)

            self.progress.emit("Parsing GCODE…")
            parse_result = GCodeParser().parse(raw_gcode)

            vr = GCodeValidator().validate_parse_result(parse_result)
            self.finished.emit(raw_gcode, Path(self._path).name, parse_result, vr)
        except Exception as ex:
            self.error.emit(str(ex))


class ProcessWorker(QObject):
    """Runs GCODE processing on a background thread."""

    finished = Signal(str, list)   # output_gcode, summary
    error = Signal(str)

    def __init__(self, raw_gcode: str, rules: list[InjectionRule]):
        super().__init__()
        self.raw_gcode = raw_gcode
        self.rules = rules

    def run(self):
        try:
            parser = GCodeParser()
            result = parser.parse(self.raw_gcode)

            validator = GCodeValidator()
            vr = validator.validate_parse_result(result)
            if not vr.is_valid:
                self.error.emit(str(vr))
                return

            engine = InjectionEngine()
            summary = engine.get_injection_summary(result, self.rules)
            blocks = engine.compute_injections(result, self.rules)
            output = result.reassemble(blocks)

            self.finished.emit(output, summary)
        except Exception as ex:
            self.error.emit(str(ex))


# ── Main Window ────────────────────────────────────────────────────────────────

class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("GCODE Injection Editor")
        self.setMinimumSize(1100, 700)
        self.resize(1300, 800)

        self._file_service = FileService()
        self._config_service = ConfigService()
        self._settings = self._config_service.load_settings()
        self._profiles = self._config_service.load_profiles()

        self._source_path: str | None = None
        self._raw_gcode: str | None = None
        self._output_gcode: str | None = None
        self._parse_result = None
        self._worker_thread: QThread | None = None
        self._load_thread: QThread | None = None

        self._build_ui()
        self._wire_signals()
        self._refresh_profiles()
        self._update_status("Ready. Open a GCODE file to begin.")

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._splitter = QSplitter(Qt.Horizontal)

        # Left panel
        self._rules_panel = RulesPanel()
        self._rules_panel.setMinimumWidth(280)
        self._rules_panel.setMaximumWidth(400)
        self._splitter.addWidget(self._rules_panel)

        # Right panel
        self._preview_panel = PreviewPanel()
        self._splitter.addWidget(self._preview_panel)

        self._splitter.setStretchFactor(0, 0)
        self._splitter.setStretchFactor(1, 1)
        self._splitter.setSizes([400, 900])

        layout.addWidget(self._splitter)

        # Status bar
        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)
        self._status_label = QLabel("Ready")
        self._status_bar.addWidget(self._status_label, 1)

    def _wire_signals(self):
        rp = self._rules_panel
        rp.connect_load(self._on_load_file)
        rp.connect_process(self._on_process)
        rp.connect_save(self._on_save_as)
        rp.connect_overwrite(self._on_overwrite)
        rp.connect_save_profile(self._on_save_profile)
        rp.connect_delete_profile(self._on_delete_profile)
        rp.profile_load_requested.connect(self._on_load_profile)
        rp.settings_requested.connect(self._on_open_settings)
        rp.rules_changed.connect(self._on_rules_changed)

    # ── File operations ────────────────────────────────────────────────────────

    def _on_load_file(self):
        start_dir = self._settings.last_directory or os.path.expanduser("~")
        path, _ = QFileDialog.getOpenFileName(
            self, "Open GCODE File", start_dir, "GCODE Files (*.gcode *.g *.nc);;All Files (*)"
        )
        if not path:
            return

        self._settings.last_directory = str(Path(path).parent)
        self._config_service.save_settings(self._settings)
        self._source_path = path
        self._output_gcode = None

        self._rules_panel.set_load_enabled(False)
        self._update_status(f"Opening '{Path(path).name}'…")
        QApplication.processEvents()

        self._load_thread = QThread()
        self._load_worker = LoadWorker(path)
        self._load_worker.moveToThread(self._load_thread)
        self._load_thread.started.connect(self._load_worker.run)
        self._load_worker.progress.connect(self._update_status)
        self._load_worker.finished.connect(self._on_load_done)
        self._load_worker.error.connect(self._on_load_error)
        self._load_worker.finished.connect(self._load_thread.quit)
        self._load_worker.error.connect(self._load_thread.quit)
        self._load_thread.start()

    def _on_load_done(self, raw_gcode: str, filename: str, parse_result, vr):
        self._raw_gcode = raw_gcode
        self._parse_result = parse_result

        self._update_status("Loading preview…")
        QApplication.processEvents()

        self._rules_panel.set_file_info(filename, parse_result.layer_count)
        self._preview_panel.set_original_gcode(raw_gcode)
        self._preview_panel.set_output_gcode(raw_gcode)
        self._preview_panel.set_injection_summary([])

        msg = f"Loaded '{filename}' — {parse_result.layer_count} layers"
        if vr.warnings:
            msg += f" | ⚠ {vr.warnings[0]}"
        self._update_status(msg)
        self._rules_panel.set_load_enabled(True)

    def _on_load_error(self, msg: str):
        self._rules_panel.set_load_enabled(True)
        self._update_status("Load failed.")
        QMessageBox.critical(self, "Load Error", f"Failed to load file:\n{msg}")

    def _on_process(self):
        if not self._raw_gcode:
            QMessageBox.warning(self, "No File", "Please load a GCODE file first.")
            return

        rules = self._rules_panel.get_rules()
        if not any(r.enabled for r in rules):
            QMessageBox.information(self, "No Active Rules", "Enable at least one injection rule.")
            return

        # Check for conflicts
        warnings = InjectionEngine().detect_conflicts(rules)
        if warnings:
            msg = "\n".join(warnings)
            ret = QMessageBox.question(
                self, "Rule Conflicts Detected",
                f"{msg}\n\nContinue anyway?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if ret != QMessageBox.Yes:
                return

        self._update_status("⚙ Processing…")
        self._run_worker(self._raw_gcode, rules)

    def _run_worker(self, raw_gcode: str, rules: list[InjectionRule]):
        self._worker_thread = QThread()
        self._worker = ProcessWorker(raw_gcode, rules)
        self._worker.moveToThread(self._worker_thread)
        self._worker_thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_process_done)
        self._worker.error.connect(self._on_process_error)
        self._worker.finished.connect(self._worker_thread.quit)
        self._worker.error.connect(self._worker_thread.quit)
        self._worker_thread.start()

    def _on_process_done(self, output: str, summary: list[dict]):
        self._output_gcode = output
        self._preview_panel.set_output_gcode(output)
        self._preview_panel.set_injection_summary(summary)
        self._update_status(
            f"✓ Done — {len(summary)} injection point(s) inserted."
        )

    def _on_process_error(self, msg: str):
        QMessageBox.critical(self, "Processing Error", msg)
        self._update_status("Error during processing.")

    # ── Save operations ────────────────────────────────────────────────────────

    def _on_save_as(self):
        if not self._output_gcode:
            QMessageBox.warning(self, "Nothing to Save", "Process the file first.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save GCODE As", self._source_path or "",
            "GCODE Files (*.gcode);;All Files (*)"
        )
        if path:
            self._file_service.write_gcode(path, self._output_gcode)
            self._update_status(f"✓ Saved to {Path(path).name}")

    def _on_overwrite(self):
        if not self._output_gcode or not self._source_path:
            QMessageBox.warning(self, "Nothing to Save", "Process the file first.")
            return
        ret = QMessageBox.question(
            self, "Overwrite Original?",
            f"This will overwrite:\n{self._source_path}\n\nA .bak backup will be created first.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if ret == QMessageBox.Yes:
            backup = self._file_service.backup(self._source_path)
            self._file_service.write_gcode(self._source_path, self._output_gcode)
            self._update_status(f"✓ Overwritten. Backup at {Path(backup).name}")

    # ── Profile operations ─────────────────────────────────────────────────────

    def _on_save_profile(self, rules: list[InjectionRule]):
        name, ok = QInputDialog.getText(self, "Save Profile", "Profile name:")
        if not ok or not name.strip():
            return
        profile = Profile(name=name.strip(), rules=copy.deepcopy(rules))
        self._profiles = self._config_service.add_or_update_profile(profile)
        self._refresh_profiles()
        self._update_status(f"Profile '{name}' saved.")

    def _on_load_profile(self, profile: Profile):
        self._rules_panel.set_rules(copy.deepcopy(profile.rules))
        self._update_status(f"Profile '{profile.name}' loaded.")

    def _on_delete_profile(self, profile_id: str):
        self._profiles = self._config_service.delete_profile(profile_id)
        self._refresh_profiles()
        self._update_status("Profile deleted.")

    def _refresh_profiles(self):
        self._profiles = self._config_service.load_profiles()
        self._rules_panel.set_profiles(self._profiles)

    # ── Settings ───────────────────────────────────────────────────────────────

    def _on_open_settings(self):
        dlg = SettingsDialog(copy.deepcopy(self._settings), parent=self)
        if dlg.exec():
            self._settings = dlg.get_settings()
            self._config_service.save_settings(self._settings)
            self._update_status("Settings saved.")

    # ── Rules changed (live summary update) ───────────────────────────────────

    def _on_rules_changed(self, rules: list[InjectionRule]):
        if self._parse_result:
            engine = InjectionEngine()
            summary = engine.get_injection_summary(self._parse_result, rules)
            self._preview_panel.set_injection_summary(summary)

    # ── Status bar ─────────────────────────────────────────────────────────────

    def _update_status(self, msg: str):
        self._status_label.setText(msg)
