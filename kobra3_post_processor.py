#!/usr/bin/env python3
"""Micro-Planar Post Processing Script for Anycubic Kobra 3

Processes G-code files to apply micro-planar bed mesh corrections, improving
print quality by compensating for bed surface irregularities.

Compatible with:
  - PrusaSlicer  (Print Settings > Output options > Post-processing scripts)
  - OrcaSlicer   (Process > Others > Post-processing scripts)
  - Cura         (Extensions > Post Processing > Modify G-Code)

Usage:
  python kobra3_post_processor.py <gcode_file> [options]

  PrusaSlicer / OrcaSlicer example:
    /path/to/python3 /path/to/kobra3_post_processor.py;

Configuration:
  Edit the KOBRA3_CONFIG section below to match your printer's settings, or
  override individual settings via command-line flags (see --help).
"""

import argparse
import re
import sys
from typing import Optional

# ─── Kobra 3 Configuration ────────────────────────────────────────────────────
KOBRA3_CONFIG: dict = {
    # Build plate dimensions (mm)
    "bed_x_min": 0.0,
    "bed_x_max": 220.0,
    "bed_y_min": 0.0,
    "bed_y_max": 220.0,

    # Firmware type: "marlin" (stock Kobra 3) or "klipper" (custom firmware)
    # Stock Kobra 3 firmware is Marlin-based and uses G29 for bed leveling.
    # Switch to "klipper" only if you have installed a custom Klipper firmware
    # (e.g. DuckPro-Kobra3) that exposes BED_MESH_CALIBRATE.
    "firmware": "marlin",

    # Probe reachable area (inner limits of the probe, not the nozzle)
    "mesh_min": (10.0, 10.0),
    "mesh_max": (210.0, 210.0),

    # Number of probe points along X and Y
    "probe_count": (5, 5),

    # Adaptive mesh: probe only the detected object print area
    "adaptive_mesh": True,

    # Extra margin (mm) to add around the detected print area
    "adaptive_margin": 5.0,

    # Global Z-offset in mm (negative = closer to the bed, positive = further)
    "z_offset": 0.0,

    # Bed mesh profile name used when loading a saved mesh (Klipper only)
    "mesh_profile": "default",

    # First layer height (mm) — used to limit area detection to layer 1
    "first_layer_height": 0.2,
}

# ─── G-code Utilities ─────────────────────────────────────────────────────────

_MOVE_RE = re.compile(r"^\s*G[01]\s", re.IGNORECASE)
_PARAM_RE_CACHE: dict[str, re.Pattern] = {}


def _param_pattern(param: str) -> re.Pattern:
    """Return (and cache) a compiled regex for extracting a G-code parameter."""
    if param not in _PARAM_RE_CACHE:
        _PARAM_RE_CACHE[param] = re.compile(
            rf"(?<![A-Z]){re.escape(param)}([+-]?\d+\.?\d*)", re.IGNORECASE
        )
    return _PARAM_RE_CACHE[param]


def parse_value(line: str, param: str) -> Optional[float]:
    """Extract the numeric value of a named G-code parameter from *line*.

    Returns ``None`` when the parameter is absent.

    >>> parse_value("G1 X100.5 Y200 E0.5", "X")
    100.5
    >>> parse_value("G1 X100 Y200", "Z") is None
    True
    """
    match = _param_pattern(param).search(line)
    return float(match.group(1)) if match else None


def strip_comment(line: str) -> str:
    """Return the G-code portion of *line* without the trailing comment."""
    return line.split(";")[0].strip()


def is_move(line: str) -> bool:
    """Return ``True`` if *line* is a G0 or G1 move command.

    >>> is_move("G1 X100 Y100 E1.0")
    True
    >>> is_move("G28")
    False
    """
    return bool(_MOVE_RE.match(strip_comment(line)))


def is_extrusion_move(line: str) -> bool:
    """Return ``True`` if *line* is a move that extrudes filament (has E param).

    >>> is_extrusion_move("G1 X10 Y10 E0.5")
    True
    >>> is_extrusion_move("G0 X10 Y10")
    False
    """
    code = strip_comment(line)
    return bool(_MOVE_RE.match(code)) and "E" in code.upper()


# ─── Print Area Detection ─────────────────────────────────────────────────────

def detect_print_area(
    lines: list[str],
    first_layer_height: float,
) -> tuple[float, float, float, float]:
    """Scan *lines* for first-layer extrusion moves and return a bounding box.

    Tracking stops once the Z height exceeds ``first_layer_height`` by more
    than 0.05 mm, so only the first layer is considered.

    Returns:
        ``(x_min, y_min, x_max, y_max)``

    Falls back to the full bed dimensions when no extrusion moves are found.
    """
    x_min = y_min = float("inf")
    x_max = y_max = float("-inf")

    current_x = current_y = current_z = 0.0
    first_layer_done = False

    for line in lines:
        code = strip_comment(line)
        if not code:
            continue

        upper = code.upper()
        if not upper.startswith("G"):
            continue

        z_val = parse_value(code, "Z")
        if z_val is not None:
            current_z = z_val
            if current_z > first_layer_height + 0.05:
                first_layer_done = True

        if first_layer_done:
            continue

        x_val = parse_value(code, "X")
        y_val = parse_value(code, "Y")
        if x_val is not None:
            current_x = x_val
        if y_val is not None:
            current_y = y_val

        if is_extrusion_move(code):
            x_min = min(x_min, current_x)
            y_min = min(y_min, current_y)
            x_max = max(x_max, current_x)
            y_max = max(y_max, current_y)

    if x_min == float("inf"):
        # Fallback: no extrusion moves found — use the full bed
        cfg = KOBRA3_CONFIG
        return (
            cfg["bed_x_min"],
            cfg["bed_y_min"],
            cfg["bed_x_max"],
            cfg["bed_y_max"],
        )

    return x_min, y_min, x_max, y_max


# ─── Adaptive Mesh Calibration Command Builders ───────────────────────────────

def _mesh_bounds(
    x_min: float, y_min: float, x_max: float, y_max: float
) -> tuple[float, float, float, float]:
    """Return mesh bounds clamped to the probe-reachable area."""
    cfg = KOBRA3_CONFIG
    margin = cfg["adaptive_margin"]
    return (
        max(cfg["mesh_min"][0], x_min - margin),
        max(cfg["mesh_min"][1], y_min - margin),
        min(cfg["mesh_max"][0], x_max + margin),
        min(cfg["mesh_max"][1], y_max + margin),
    )


def build_klipper_mesh_command(
    x_min: float, y_min: float, x_max: float, y_max: float
) -> str:
    """Return a Klipper ``BED_MESH_CALIBRATE`` command for the given area."""
    cfg = KOBRA3_CONFIG
    mx, my, Mx, My = _mesh_bounds(x_min, y_min, x_max, y_max)
    px, py = cfg["probe_count"]
    return (
        f"BED_MESH_CALIBRATE "
        f"mesh_min={mx:.1f},{my:.1f} "
        f"mesh_max={Mx:.1f},{My:.1f} "
        f"probe_count={px},{py}\n"
    )


def build_marlin_mesh_command(
    x_min: float, y_min: float, x_max: float, y_max: float
) -> str:
    """Return a Marlin ``G29`` bilinear bed leveling command for the given area."""
    mx, my, Mx, My = _mesh_bounds(x_min, y_min, x_max, y_max)
    return f"G29 L{mx:.1f} R{Mx:.1f} F{my:.1f} B{My:.1f}\n"


# ─── G-code Injection ─────────────────────────────────────────────────────────

def inject_mesh_commands(lines: list[str], mesh_command: str) -> list[str]:
    """Insert *mesh_command* into *lines* immediately after the first ``G28``.

    When no ``G28`` home command is found the mesh command is prepended to the
    output so it still runs before any printing moves.
    """
    result: list[str] = []
    injected = False

    for line in lines:
        result.append(line)
        code = strip_comment(line).upper()
        if not injected and code.startswith("G28"):
            result.append("; Micro-Planar: adaptive bed mesh calibration\n")
            result.append(mesh_command)
            injected = True

    if not injected:
        result = (
            ["; Micro-Planar: adaptive bed mesh calibration\n", mesh_command]
            + result
        )

    return result


# ─── Z-offset Application ─────────────────────────────────────────────────────

def apply_z_offset(lines: list[str], z_offset: float) -> list[str]:
    """Shift every Z coordinate in G0/G1 moves in *lines* by *z_offset* mm."""
    if z_offset == 0.0:
        return lines

    result: list[str] = []
    for line in lines:
        code = strip_comment(line)
        if is_move(code):
            z_val = parse_value(code, "Z")
            if z_val is not None:
                new_z = z_val + z_offset
                line = re.sub(
                    r"(?<![A-Z])Z([+-]?\d+\.?\d*)",
                    f"Z{new_z:.4f}",
                    line,
                    flags=re.IGNORECASE,
                )
        result.append(line)

    return result


# ─── Main Post-processing Pipeline ────────────────────────────────────────────

def process_gcode(input_path: str) -> None:
    """Read, modify, and overwrite the G-code file at *input_path*.

    Processing steps:
        1. Detect the first-layer print area bounding box.
        2. Build and inject an adaptive bed mesh calibration command.
        3. Apply the configured global Z-offset (if non-zero).
        4. Write the modified G-code back to *input_path*.
    """
    cfg = KOBRA3_CONFIG

    with open(input_path, encoding="utf-8", errors="replace") as fh:
        lines = fh.readlines()

    print(f"[Micro-Planar] Processing : {input_path}")
    print(f"[Micro-Planar] Firmware   : {cfg['firmware']}")

    # Step 1 – detect print area
    x_min, y_min, x_max, y_max = detect_print_area(lines, cfg["first_layer_height"])
    print(
        f"[Micro-Planar] Print area : "
        f"X({x_min:.1f}–{x_max:.1f})  Y({y_min:.1f}–{y_max:.1f})"
    )

    # Step 2 – inject adaptive bed mesh command
    if cfg["adaptive_mesh"]:
        if cfg["firmware"] == "klipper":
            mesh_cmd = build_klipper_mesh_command(x_min, y_min, x_max, y_max)
        else:
            mesh_cmd = build_marlin_mesh_command(x_min, y_min, x_max, y_max)
        lines = inject_mesh_commands(lines, mesh_cmd)
        print(f"[Micro-Planar] Mesh cmd   : {mesh_cmd.strip()}")

    # Step 3 – apply global Z-offset
    if cfg["z_offset"] != 0.0:
        lines = apply_z_offset(lines, cfg["z_offset"])
        print(f"[Micro-Planar] Z-offset   : {cfg['z_offset']:+.3f} mm")

    # Step 4 – write output
    with open(input_path, "w", encoding="utf-8") as fh:
        fh.writelines(lines)

    print(f"[Micro-Planar] Done       : {input_path}")


# ─── CLI Entry Point ──────────────────────────────────────────────────────────

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kobra3_post_processor",
        description="Micro-Planar Post Processing Script for Anycubic Kobra 3",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("gcode_file", help="Path to the G-code file to post-process")
    parser.add_argument(
        "--firmware",
        choices=["klipper", "marlin"],
        default=KOBRA3_CONFIG["firmware"],
        help="Printer firmware type",
    )
    parser.add_argument(
        "--z-offset",
        type=float,
        default=KOBRA3_CONFIG["z_offset"],
        metavar="MM",
        help="Global Z-offset adjustment in mm (negative = closer to bed)",
    )
    parser.add_argument(
        "--no-adaptive-mesh",
        action="store_true",
        help="Disable adaptive bed mesh injection",
    )
    parser.add_argument(
        "--margin",
        type=float,
        default=KOBRA3_CONFIG["adaptive_margin"],
        metavar="MM",
        help="Extra margin around the detected print area for adaptive mesh",
    )
    parser.add_argument(
        "--probe-count",
        type=int,
        nargs=2,
        default=list(KOBRA3_CONFIG["probe_count"]),
        metavar=("X", "Y"),
        help="Number of probe points along X and Y axes",
    )
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    # Apply CLI overrides to config
    KOBRA3_CONFIG["firmware"] = args.firmware
    KOBRA3_CONFIG["z_offset"] = args.z_offset
    KOBRA3_CONFIG["adaptive_mesh"] = not args.no_adaptive_mesh
    KOBRA3_CONFIG["adaptive_margin"] = args.margin
    KOBRA3_CONFIG["probe_count"] = tuple(args.probe_count)

    try:
        process_gcode(args.gcode_file)
    except FileNotFoundError:
        print(f"[Micro-Planar] ERROR: File not found: {args.gcode_file}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"[Micro-Planar] ERROR: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
