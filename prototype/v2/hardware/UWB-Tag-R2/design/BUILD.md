# Rebuilding the compact tag

Open the delivered KiCad project directly. No scripts are needed for normal editing. Regeneration overwrites the project and any manual edits. Use a working copy. The populated board and both stack studies have separate STEP files.

## Inputs

Use KiCad 10 with standard footprints and 3D models, its bundled Python and system Python 3. The KiCad directory includes local symbols, special footprints, tables and a simplified radio envelope. The TI DSG footprint uses KiCad's library geometry with a generic WSON body proxy. See the [KiCad library license](https://www.kicad.org/libraries/license/).

The pin map and parts.py specify the circuit. placement.py overrides all legacy positions, angles and sides. Coordinates are from the front, Y down. shape.json defines both pairs of corner radii. pads.json is derived from the placed footprints. routes.json contains the final copper including manual SWD and ground adjustments. Keep the final routes when rebuilding unchanged geometry. Replacing placements or packages invalidates the route data.

## Windows PowerShell from this directory

```powershell
$ki = Join-Path $env:LOCALAPPDATA 'Programs\KiCad\10.0'
$env:KCLI = "$ki\bin\kicad-cli.exe"
$env:KICAD10_FOOTPRINT_DIR = "$ki\share\kicad\footprints"
$env:KICAD10_SYMBOL_DIR = "$ki\share\kicad\symbols"
$env:KICAD10_3DMODEL_DIR = "$ki\share\kicad\3dmodels"
$kp = "$ki\bin\python.exe"
python sheet.py
& $kp layout.py --pads
& $kp layout.py
& $env:KCLI pcb drc ../KiCad/Tag.kicad_pcb --refill-zones --save-board --schematic-parity --all-track-errors --exit-code-violations --format json -o ../checks/drc.json
& $env:KCLI pcb export step ../KiCad/Tag.kicad_pcb --drill-origin --subst-models -f -o ../review/Tag-envelope.step
uv run --python 3.11 --with cadquery-ocp==7.8.1.1.post1 python assembly.py
```

Stop on errors. For a fresh verification, run the Physical Engineering plugin's scripts/board.py verify with the KiCad project path, an unused report directory and --kicad followed by the CLI path. Set the PE-final path in audit.py to the new directory before running with KiCad Python. The accepted audit expects the R2 geometry and R1-pins.json snapshot. KiCad object identifiers may change during regeneration. The original hashes apply only to delivered files.

The optional router.py and router.cpp explore alternate surface tracks and vias using Visual Studio x64 tools. Use python router.py pads.json trial.json for experiments. A candidate can contain failed pads and cannot reproduce hand edits. Check every change with a fresh zone fill, DRC, schematic parity and review of antenna clearance.

The visual comparison and print sheet are snapshots. Inspect size and placement again after editing. The STEP script uses the saved nominal dimensions and fails on unexpected bounds.
