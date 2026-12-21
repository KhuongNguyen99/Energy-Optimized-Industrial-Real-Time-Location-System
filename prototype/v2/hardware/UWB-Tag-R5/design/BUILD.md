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


Stop at any failure. Verify the delivered files before regeneration with `python -B corners.py` and `& $kp -B audit.py` in this directory. Run `& $kp -B verify_pair.py` to check the two delivered projects and report hashes together. They read saved inputs and rewrite electrical.json and review.json. R4-pins.json and reference.json freeze the earlier pin assignments, geometry and radio land pattern for the regression check. Inspect a library change against the supplier independently.

After regeneration export a fresh KiCad XML netlist with `& $env:KCLI sch export netlist --format kicadxml -o ../checks/tag.xml ../KiCad/Tag.kicad_sch`. Verify both native projects using Python 3.14 with the Physical Engineering plugin in a working copy. Set $pe to the plugin root.

```powershell
$py = uv python find 3.14
& $py "$pe/scripts/board.py" verify ../KiCad/Tag.kicad_pro ../checks/PE-repeat --kicad $env:KCLI
& $py "$pe/scripts/board.py" verify ../RT1-flex/RT1-flex.kicad_pro ../checks/flex-repeat --kicad $env:KCLI
```

Use fresh output directories. For a regenerated board, point the copy of audit.py to the new main verification directory in place of PE-final and update the paths in verify_pair.py to the new reports before checking again. Generated UUIDs can change. Hashes apply only to the delivered sources. Keep the final route dataset or manually reroute after changing placement. The accessory flex is edited separately in KiCad. Review its sensor, cross-board net order and installed dimensions each time.

The U3 footprint uses the KiCad TSOT-23-5 body model and modified artwork with TI DDC0005A pad dimensions. Use the included Wearable library. Replacing it with the R3 footprint invalidates the pad and ground checks. Use the PE-final and PE-flex reports for the delivered boards. The comparison and rendered images are snapshots. Regenerate them after edits. The STEP check uses the specified nominal dimensions and will reject changed bounds.



## R5 validation

Keep the U2 SolidPad footprint, including two paste apertures. Do not reintroduce thermal drills into the footprint. The two external vias belong to routes.json. The R4 family UUID namespace stays unchanged to preserve schematic identities.

Run the CAM checker with Python 3 and Shapely 2 on the unzipped Gerbers. Run from design/ and write results into a fresh file.

```powershell
python ../checks/CAM/check_via_in_pad.py ../RFQ/Gerber --self-test --output ../checks/CAM/new-check.json
& $kp -B compare.py
```

compare.py expects the original sibling UWB-Tag-R4 project for the historical comparison. Pass a regenerated R5 directory to compare a rebuild instead. The saved PE manifests are relative to the delivered files. Running KiCad in a working copy keeps that record intact.
