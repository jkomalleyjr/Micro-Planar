# Micro-Planar

**An amazing 3D printing optimization tool**

Micro-Planar is a post-processing script for the **Anycubic Kobra 3** that improves
first-layer adhesion and print quality by automatically injecting *adaptive bed mesh
calibration* commands into your G-code and optionally applying a global Z-offset
correction.

## Features

| Feature | Description |
|---|---|
| **Adaptive bed mesh** | Probes only the area under your model — faster start-up and finer compensation where it matters |
| **Klipper & Marlin** | Generates `BED_MESH_CALIBRATE` (Klipper) or `G29 L R F B` (Marlin) commands |
| **Global Z-offset** | Fine-tune the first-layer squish without re-flashing firmware |
| **Non-destructive** | Preserves all original G-code; only adds/modifies what is necessary |
| **Slicer agnostic** | Works with PrusaSlicer, OrcaSlicer, Cura, and any slicer that supports post-processing scripts |

## Requirements

* Python 3.10 or newer (uses built-in modules only — no `pip install` needed)

## Quick Start

```bash
python kobra3_post_processor.py your_model.gcode
```

The script overwrites the file in place with the modified G-code.

## Slicer Integration

### PrusaSlicer / OrcaSlicer

1. Open **Print Settings → Output options → Post-processing scripts**.
2. Add the full path to the script followed by a semicolon:

   ```
   /usr/bin/python3 /path/to/kobra3_post_processor.py;
   ```

   On Windows:

   ```
   "C:\Python312\python.exe" "C:\path\to\kobra3_post_processor.py";
   ```

The slicer passes the output G-code file path as the first argument automatically.

### Cura

Use the **Modify G-Code** post-processing plugin and call the script via a
`[Command]` action, or run it as an external post-processing script.

## Configuration

Edit the `KOBRA3_CONFIG` dictionary near the top of `kobra3_post_processor.py`
to match your printer and probe:

```python
KOBRA3_CONFIG = {
    # Build plate dimensions (mm) — Kobra 3 defaults
    "bed_x_min": 0.0,
    "bed_x_max": 220.0,
    "bed_y_min": 0.0,
    "bed_y_max": 220.0,

    # "klipper" or "marlin"
    "firmware": "klipper",

    # Probe reachable area (inner limits of probe travel)
    "mesh_min": (10.0, 10.0),
    "mesh_max": (210.0, 210.0),

    # Probe point grid size
    "probe_count": (5, 5),

    # Adaptive mesh: probe only the print object's footprint
    "adaptive_mesh": True,

    # Extra margin (mm) around the detected print area
    "adaptive_margin": 5.0,

    # Global Z-offset in mm (negative = closer to bed)
    "z_offset": 0.0,

    # First layer height (mm) — stops area detection after layer 1
    "first_layer_height": 0.2,
}
```

## Command-Line Options

All configuration values can also be overridden at the command line:

```
usage: kobra3_post_processor [-h] [--firmware {klipper,marlin}]
                             [--z-offset MM] [--no-adaptive-mesh]
                             [--margin MM] [--probe-count X Y]
                             gcode_file

positional arguments:
  gcode_file            Path to the G-code file to post-process

options:
  -h, --help            show this help message and exit
  --firmware {klipper,marlin}
                        Printer firmware type (default: klipper)
  --z-offset MM         Global Z-offset adjustment in mm (default: 0.0)
  --no-adaptive-mesh    Disable adaptive bed mesh injection
  --margin MM           Extra margin around the detected print area (default: 5.0 mm)
  --probe-count X Y     Number of probe points along X and Y axes (default: 5 5)
```

### Examples

Apply a −0.05 mm Z-offset (move nozzle slightly closer to bed):

```bash
python kobra3_post_processor.py model.gcode --z-offset -0.05
```

Use Marlin firmware with a larger mesh margin:

```bash
python kobra3_post_processor.py model.gcode --firmware marlin --margin 10
```

Skip mesh injection, only apply Z-offset:

```bash
python kobra3_post_processor.py model.gcode --no-adaptive-mesh --z-offset 0.1
```

## How It Works

```
Input G-code
    │
    ▼
1. Scan first-layer G0/G1 extrusion moves
   → compute bounding box (x_min, y_min, x_max, y_max)
    │
    ▼
2. Build adaptive mesh command
   Klipper: BED_MESH_CALIBRATE mesh_min=… mesh_max=… probe_count=…
   Marlin:  G29 L… R… F… B…
   → insert immediately after G28 (home)
    │
    ▼
3. (Optional) Shift all Z coordinates by z_offset
    │
    ▼
Output G-code (file overwritten in place)
```

## Running Tests

```bash
python -m pytest tests/ -v
```

## License

MIT — see [LICENSE](LICENSE).
