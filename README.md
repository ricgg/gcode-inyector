# GCODE Injection Editor

A Windows desktop application for injecting custom GCODE routines into PrusaSlicer-generated GCODE files using a deterministic, rule-based transformation engine.

---

## Features

- **Multi-rule injection system** — define multiple independent rules, each with its own interval, layer range, priority, Z-hop, and clean position
- **Batched injection** — all rules firing at the same layer are merged into a single injection block (one Z-hop, one state save/restore)
- **State preservation** — captures X, Y, Z, E, F before injection and fully restores them after
- **Profiles** — save/load sets of rules as named profiles (stored in `%APPDATA%\GCodeEditor\profiles.json`)
- **Syntax-highlighted preview** — injected sections are visually distinguished in amber
- **Injection summary** — shows every layer where injection will occur before processing
- **Diff view** — side-by-side original vs modified GCODE
- **Conflict detection** — warns when rules share the same interval and clean position
- **Settings** — configurable global defaults for interval, Z-hop, feedrate, clean position

---

## Requirements

- Python 3.11+
- PySide6 ≥ 6.6.0

```bash
pip install -r requirements.txt
```

---

## Running

```bash
python main.py
```

---

## Project Structure

```
gcode_editor/
├── main.py                     # Entry point
├── requirements.txt
├── GCodeEditor.spec            # PyInstaller packaging spec
├── tests/
│   └── test_core.py            # 29 unit tests for core engine
└── app/
    ├── core/
    │   ├── parser.py           # GCodeParser — splits GCODE into layers
    │   ├── engine.py           # InjectionEngine — deterministic transformer
    │   └── validator.py        # GCodeValidator — structural validation
    ├── models/
    │   └── models.py           # InjectionRule, Profile, AppSettings, PrinterState
    ├── services/
    │   ├── file_service.py     # File I/O (read, write, backup, save-as)
    │   └── config_service.py   # JSON persistence for profiles + settings
    └── ui/
        ├── style.py            # QSS application stylesheet
        ├── highlighter.py      # GCODE syntax highlighter
        ├── main_window.py      # Main window + controller
        ├── rules_panel.py      # Left sidebar — rule management
        ├── preview_panel.py    # Right panel — GCODE preview, summary, diff
        ├── rule_editor.py      # Dialog for creating/editing a rule
        └── settings_dialog.py  # Global settings dialog
```

---

## Injection Rule Model

| Field | Type | Description |
|---|---|---|
| `name` | str | Human-readable label |
| `enabled` | bool | Toggle without deleting |
| `interval` | int | Fire every N layers |
| `start_layer` | int \| None | Optional lower layer bound (inclusive) |
| `end_layer` | int \| None | Optional upper layer bound (inclusive) |
| `gcode` | str | GCODE block to execute |
| `priority` | int | Execution order (lower = earlier) |
| `z_hop` | float | Z lift in mm before moving to clean position |
| `clean_position` | (float, float) | X, Y coordinates for safe injection zone |

---

## Injection Block Structure

For each layer where one or more rules fire:

```gcode
; --- START MULTI INJECTION layer=10 rules=[Nozzle Clean, Purge] ---
; Saved state: X=123.456 Y=67.890 Z=2.000 E=1234.567890 F=1800
G1 Z4.000 F600           ; Z-hop (max of all rule z_hops)

; >> Rule: Nozzle Clean (priority=0)
G1 X0.000 Y0.000 F1800   ; move to clean position
<your GCODE here>

; >> Rule: Purge (priority=1)
G1 X10.000 Y0.000 F1800  ; move to clean position
<your GCODE here>

G1 Z2.000 F600            ; restore Z
G1 X123.456 Y67.890 F1800 ; restore XY
G92 E1234.567890          ; restore extruder
; --- END MULTI INJECTION layer=10 ---
```

**Key design decisions:**
- Layer 0 is always skipped
- Z-hop uses the **maximum** z_hop value across all firing rules
- Only ONE Z-hop and ONE state restore per injection point, regardless of how many rules fire
- Rules execute in ascending `priority` order

---

## Packaging (Windows .exe)

```bash
pip install pyinstaller
pyinstaller GCodeEditor.spec
```

Output: `dist/GCodeEditor.exe`

---

## Running Tests

```bash
python -m pytest tests/ -v
```

All 29 tests cover: rule evaluation logic, serialization, parser layer detection, engine injection batching, priority ordering, conflict detection, Z-hop selection, and validator checks.

---

## Supported GCODE Formats

Primary: **PrusaSlicer** — uses `;LAYER:<n>` markers.

Fallback: `;LAYER_CHANGE` markers (some slicer variants).

Files without layer markers will fail validation with a clear error message.
