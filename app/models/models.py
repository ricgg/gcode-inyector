"""
Core data models for the GCODE Editor application.
All models are plain dataclasses — no UI or I/O logic.
"""

from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class InjectionRule:
    """
    Defines when and what GCODE to inject.

    Priority: lower number = earlier execution.
    interval: inject every N layers (e.g. 5 → layers 5, 10, 15…).
    start_layer / end_layer: optional inclusive bounds.
    z_hop: mm to lift Z before moving to clean position.
    clean_position: (X, Y) to move to before executing GCODE.
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "New Rule"
    enabled: bool = True

    interval: int = 10
    start_layer: Optional[int] = None
    end_layer: Optional[int] = None

    gcode: str = "; custom gcode here"

    priority: int = 0
    z_hop: float = 2.0
    clean_position: tuple[float, float] = (0.0, 0.0)

    def applies_to_layer(self, layer: int) -> bool:
        """Return True if this rule should fire on the given layer number."""
        if not self.enabled:
            return False
        if layer == 0:
            return False
        if layer % self.interval != 0:
            return False
        if self.start_layer is not None and layer < self.start_layer:
            return False
        if self.end_layer is not None and layer > self.end_layer:
            return False
        return True

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "enabled": self.enabled,
            "interval": self.interval,
            "start_layer": self.start_layer,
            "end_layer": self.end_layer,
            "gcode": self.gcode,
            "priority": self.priority,
            "z_hop": self.z_hop,
            "clean_position": list(self.clean_position),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "InjectionRule":
        cp = d.get("clean_position", [0.0, 0.0])
        return cls(
            id=d.get("id", str(uuid.uuid4())),
            name=d.get("name", "Unnamed Rule"),
            enabled=d.get("enabled", True),
            interval=d.get("interval", 10),
            start_layer=d.get("start_layer"),
            end_layer=d.get("end_layer"),
            gcode=d.get("gcode", ""),
            priority=d.get("priority", 0),
            z_hop=d.get("z_hop", 2.0),
            clean_position=(float(cp[0]), float(cp[1])),
        )


@dataclass
class Profile:
    """A named collection of injection rules."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "New Profile"
    description: str = ""
    rules: list[InjectionRule] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "rules": [r.to_dict() for r in self.rules],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Profile":
        rules = [InjectionRule.from_dict(r) for r in d.get("rules", [])]
        return cls(
            id=d.get("id", str(uuid.uuid4())),
            name=d.get("name", "Unnamed Profile"),
            description=d.get("description", ""),
            rules=rules,
        )


@dataclass
class AppSettings:
    """Global application settings."""

    default_interval: int = 10
    default_z_hop: float = 2.0
    default_clean_x: float = 0.0
    default_clean_y: float = 0.0
    default_feedrate: float = 3000.0
    skip_layer_zero: bool = True
    last_directory: str = ""
    theme: str = "light"

    def to_dict(self) -> dict:
        return {
            "default_interval": self.default_interval,
            "default_z_hop": self.default_z_hop,
            "default_clean_x": self.default_clean_x,
            "default_clean_y": self.default_clean_y,
            "default_feedrate": self.default_feedrate,
            "skip_layer_zero": self.skip_layer_zero,
            "last_directory": self.last_directory,
            "theme": self.theme,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "AppSettings":
        return cls(
            default_interval=d.get("default_interval", 10),
            default_z_hop=d.get("default_z_hop", 2.0),
            default_clean_x=d.get("default_clean_x", 0.0),
            default_clean_y=d.get("default_clean_y", 0.0),
            default_feedrate=d.get("default_feedrate", 3000.0),
            skip_layer_zero=d.get("skip_layer_zero", True),
            last_directory=d.get("last_directory", ""),
            theme=d.get("theme", "light"),
        )


@dataclass
class PrinterState:
    """Snapshot of the printer's state at a given point in the GCODE stream."""

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    e: float = 0.0
    f: float = 3000.0

    def is_valid(self) -> bool:
        """Return True if the state contains at least a known Z position."""
        return self.z > 0.0


@dataclass
class GCodeLayer:
    """A parsed layer from the GCODE file."""

    index: int
    z_height: float
    lines: list[str] = field(default_factory=list)
    comment: str = ""

    @property
    def line_count(self) -> int:
        return len(self.lines)
