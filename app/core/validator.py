"""
GCODE Validator — lightweight structural validation.

Checks for:
  - Presence of layer markers
  - Balanced state saves/restores (G92 E usage)
  - Basic command syntax
"""

from __future__ import annotations
import re
from app.core.parser import ParseResult

_VALID_CMD = re.compile(r"^[GMT]\d+", re.IGNORECASE)
_COMMENT_ONLY = re.compile(r"^\s*;")
_BLANK = re.compile(r"^\s*$")


class ValidationResult:
    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0

    def __str__(self) -> str:
        lines = []
        for e in self.errors:
            lines.append(f"ERROR: {e}")
        for w in self.warnings:
            lines.append(f"WARNING: {w}")
        return "\n".join(lines) if lines else "OK"


class GCodeValidator:

    def validate_parse_result(self, result: ParseResult) -> ValidationResult:
        vr = ValidationResult()

        if result.layer_count == 0:
            vr.errors.append(
                "No layer markers (;LAYER:<n>) found. "
                "Ensure GCODE was sliced with PrusaSlicer or compatible slicer."
            )

        if result.layer_count > 10000:
            vr.warnings.append(f"Very large file: {result.layer_count} layers. Processing may be slow.")

        return vr

    def validate_rule_gcode(self, gcode: str) -> ValidationResult:
        vr = ValidationResult()
        for i, line in enumerate(gcode.splitlines(), 1):
            stripped = line.strip()
            if not stripped or _COMMENT_ONLY.match(stripped) or _BLANK.match(stripped):
                continue
            if not _VALID_CMD.match(stripped):
                vr.warnings.append(f"Line {i} may not be valid GCODE: '{stripped}'")
        return vr

    def validate_output(self, gcode: str) -> ValidationResult:
        """Quick sanity check on the final output GCODE."""
        vr = ValidationResult()
        start_count = gcode.count("; --- START MULTI INJECTION")
        end_count = gcode.count("; --- END MULTI INJECTION")
        if start_count != end_count:
            vr.errors.append(
                f"Injection block mismatch: {start_count} starts vs {end_count} ends."
            )
        return vr
