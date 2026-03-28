"""
Injection Engine — deterministic, stateless GCODE transformation engine.

Given a ParseResult and a list of InjectionRules, this engine:
  1. Evaluates which rules fire per layer.
  2. Batches ALL applicable rules into a single injection block per layer.
  3. Performs ONE Z-hop and ONE state save/restore per injection point.
  4. Returns a mapping {layer_index: injection_gcode} for reassembly.

Key design decisions:
  - The engine is fully stateless (no instance state between calls).
  - It never reads from disk or talks to the UI.
  - All state extraction is done from parsed layer lines.
"""

from __future__ import annotations
from app.models.models import InjectionRule, PrinterState
from app.core.parser import ParseResult, extract_printer_state


class InjectionEngine:
    """
    Core transformation engine.

    Usage:
        engine = InjectionEngine()
        blocks = engine.compute_injections(parse_result, rules)
        output_gcode = parse_result.reassemble(blocks)
    """

    def compute_injections(
        self,
        parse_result: ParseResult,
        rules: list[InjectionRule],
    ) -> dict[int, str]:
        """
        Compute injection blocks for all layers.

        Returns a dict mapping layer_index → injection GCODE string.
        """
        # Only consider enabled rules, sorted by priority ascending.
        active_rules = sorted(
            [r for r in rules if r.enabled],
            key=lambda r: r.priority,
        )

        if not active_rules:
            return {}

        injected: dict[int, str] = {}

        # Build cumulative line history for state tracking.
        # We walk layers in order and accumulate lines so we can extract
        # the last known state just before each injection point.
        cumulative_lines: list[str] = list(parse_result.header)

        for layer in parse_result.layers:
            # Determine which rules apply to this layer.
            firing_rules = [r for r in active_rules if r.applies_to_layer(layer.index)]

            if firing_rules:
                # Extract printer state from all lines seen so far + this layer.
                state_lines = cumulative_lines + layer.lines
                state = extract_printer_state(state_lines)

                block = self._build_injection_block(layer.index, layer.z_height, state, firing_rules)
                injected[layer.index] = block

            # Accumulate this layer's lines for the next iteration.
            cumulative_lines.extend(layer.lines)

        return injected

    def _build_injection_block(
        self,
        layer_idx: int,
        layer_z: float,
        state: PrinterState,
        rules: list[InjectionRule],
    ) -> str:
        """
        Build the complete batched injection GCODE block for one layer.

        Structure:
          ; --- START MULTI INJECTION (layer N) ---
          [state comment]
          [single Z-hop using max z_hop of all rules]
          FOR EACH RULE (priority order):
            [move to rule.clean_position]
            [execute rule.gcode]
          [restore Z]
          [restore X, Y]
          [restore extruder position via G92 E]
          ; --- END MULTI INJECTION ---
        """
        lines: list[str] = []
        rule_names = ", ".join(r.name for r in rules)

        lines.append(f"; --- START MULTI INJECTION layer={layer_idx} rules=[{rule_names}] ---")
        lines.append(f"; Saved state: X={state.x:.3f} Y={state.y:.3f} Z={state.z:.3f} E={state.e:.6f} F={state.f:.0f}")

        # Use the maximum z_hop among all firing rules.
        max_z_hop = max(r.z_hop for r in rules)
        hop_z = (layer_z if layer_z > 0 else state.z) + max_z_hop
        restore_z = layer_z if layer_z > 0 else state.z

        # Safety: switch to relative extrusion mode is NOT done here —
        # we rely on absolute E positioning throughout (standard PrusaSlicer output).

        # Lift Z once.
        lines.append(f"G1 Z{hop_z:.3f} F600 ; Z-hop for injection")

        for rule in rules:
            cx, cy = rule.clean_position
            lines.append(f"; >> Rule: {rule.name} (priority={rule.priority})")
            lines.append(f"G1 X{cx:.3f} Y{cy:.3f} F{state.f:.0f} ; move to clean position")
            # Inject the user GCODE, preserving its line structure.
            for gline in rule.gcode.splitlines():
                lines.append(gline)

        # Restore Z.
        lines.append(f"G1 Z{restore_z:.3f} F600 ; restore Z after injection")
        # Restore X, Y position.
        lines.append(f"G1 X{state.x:.3f} Y{state.y:.3f} F{state.f:.0f} ; restore XY position")
        # Restore extruder position (absolute mode assumed).
        lines.append(f"G92 E{state.e:.6f} ; restore extruder position")
        lines.append(f"; --- END MULTI INJECTION layer={layer_idx} ---")
        lines.append("")  # blank line after block

        return "\n".join(lines)

    def get_injection_summary(
        self,
        parse_result: ParseResult,
        rules: list[InjectionRule],
    ) -> list[dict]:
        """
        Return a summary of where injections will occur, without generating
        the full GCODE. Useful for UI previews.

        Returns list of: {layer, z_height, rules: [name, ...]}
        """
        active_rules = sorted(
            [r for r in rules if r.enabled],
            key=lambda r: r.priority,
        )
        summary = []
        for layer in parse_result.layers:
            firing = [r for r in active_rules if r.applies_to_layer(layer.index)]
            if firing:
                summary.append({
                    "layer": layer.index,
                    "z_height": layer.z_height,
                    "rules": [r.name for r in firing],
                })
        return summary

    def detect_conflicts(self, rules: list[InjectionRule]) -> list[str]:
        """
        Detect rules that share the same interval AND clean_position.
        These are not errors but may cause unexpected moves.
        Returns list of warning strings.
        """
        warnings = []
        active = [r for r in rules if r.enabled]
        seen: dict[tuple, list[str]] = {}
        for r in active:
            key = (r.interval, r.clean_position)
            seen.setdefault(key, []).append(r.name)
        for key, names in seen.items():
            if len(names) > 1:
                warnings.append(
                    f"Rules {names} share interval={key[0]} and clean_position={key[1]}. "
                    "They will execute sequentially at the same position."
                )
        return warnings
