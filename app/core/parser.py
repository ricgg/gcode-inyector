"""
GCODE Parser — converts raw GCODE text into structured GCodeLayer objects.

Parses PrusaSlicer-style GCODE with ;LAYER:<n> comments.
Also tracks ;LAYER_CHANGE and Z moves as fallbacks.
"""

from __future__ import annotations
import re
from app.models.models import GCodeLayer, PrinterState


# Patterns for PrusaSlicer GCODE
_LAYER_COMMENT = re.compile(r"^;LAYER[_ ]?:?\s*(\d+)", re.IGNORECASE)
_LAYER_CHANGE = re.compile(r"^;LAYER_CHANGE", re.IGNORECASE)
_Z_MOVE = re.compile(r"^G[01]\s[^;]*Z([\d.]+)", re.IGNORECASE)
_X_COORD = re.compile(r"X([-\d.]+)", re.IGNORECASE)
_Y_COORD = re.compile(r"Y([-\d.]+)", re.IGNORECASE)
_Z_COORD = re.compile(r"Z([-\d.]+)", re.IGNORECASE)
_E_COORD = re.compile(r"E([-\d.]+)", re.IGNORECASE)
_F_COORD = re.compile(r"F([\d.]+)", re.IGNORECASE)
_MOVE_CMD = re.compile(r"^G[01]\b", re.IGNORECASE)


class GCodeParser:
    """
    Stateless parser that splits a GCODE string into pre-header lines
    and a list of GCodeLayer objects.

    Usage:
        parser = GCodeParser()
        result = parser.parse(raw_text)
    """

    def parse(self, raw: str) -> "ParseResult":
        lines = raw.splitlines(keepends=True)
        return self._split_layers(lines)

    def _split_layers(self, lines: list[str]) -> "ParseResult":
        header: list[str] = []
        layers: list[GCodeLayer] = []
        current_layer_lines: list[str] = []
        current_layer_idx: int | None = None
        current_z: float = 0.0
        in_layers = False

        for line in lines:
            stripped = line.rstrip("\r\n")

            # Detect layer start (PrusaSlicer primary format)
            m = _LAYER_COMMENT.match(stripped)
            if m:
                if in_layers and current_layer_idx is not None:
                    layers.append(GCodeLayer(
                        index=current_layer_idx,
                        z_height=current_z,
                        lines=current_layer_lines,
                    ))
                current_layer_idx = int(m.group(1))
                current_layer_lines = [stripped]
                in_layers = True
                continue

            # Fallback: ;LAYER_CHANGE (some slicer variants)
            if _LAYER_CHANGE.match(stripped):
                if in_layers and current_layer_idx is not None:
                    layers.append(GCodeLayer(
                        index=current_layer_idx,
                        z_height=current_z,
                        lines=current_layer_lines,
                    ))
                current_layer_idx = len(layers)
                current_layer_lines = [stripped]
                in_layers = True
                continue

            # Track Z height
            zm = _Z_COORD.search(stripped)
            if zm and _MOVE_CMD.match(stripped):
                current_z = float(zm.group(1))

            if in_layers:
                current_layer_lines.append(stripped)
            else:
                header.append(stripped)

        # Flush last layer
        if in_layers and current_layer_idx is not None and current_layer_lines:
            layers.append(GCodeLayer(
                index=current_layer_idx,
                z_height=current_z,
                lines=current_layer_lines,
            ))

        return ParseResult(header=header, layers=layers)


class ParseResult:
    def __init__(self, header: list[str], layers: list[GCodeLayer]):
        self.header = header
        self.layers = layers

    @property
    def layer_count(self) -> int:
        return len(self.layers)

    def reassemble(self, injected_blocks: dict[int, str]) -> str:
        """
        Reassemble the full GCODE, inserting injection blocks after the
        corresponding layer's LAST line.

        injected_blocks: {layer_index: injection_gcode_string}
        """
        parts: list[str] = []

        # Header
        for line in self.header:
            parts.append(line)

        for layer in self.layers:
            for line in layer.lines:
                parts.append(line)
            if layer.index in injected_blocks:
                parts.append(injected_blocks[layer.index])

        return "\n".join(parts)


def extract_printer_state(lines: list[str]) -> PrinterState:
    """
    Walk a list of GCODE lines and return the last known printer state.
    Scans the entire list to get the most recent coordinates.
    """
    state = PrinterState()
    for line in lines:
        stripped = line.split(";")[0].strip()  # strip comments
        if not _MOVE_CMD.match(stripped):
            continue
        m = _X_COORD.search(stripped)
        if m:
            state.x = float(m.group(1))
        m = _Y_COORD.search(stripped)
        if m:
            state.y = float(m.group(1))
        m = _Z_COORD.search(stripped)
        if m:
            state.z = float(m.group(1))
        m = _E_COORD.search(stripped)
        if m:
            state.e = float(m.group(1))
        m = _F_COORD.search(stripped)
        if m:
            state.f = float(m.group(1))
    return state
