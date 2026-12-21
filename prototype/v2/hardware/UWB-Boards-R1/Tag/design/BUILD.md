# Tag generator

The delivered KiCad project opens directly without running scripts. Regeneration replaces the saved CAD files. Use a working copy for modifications.

On this Windows system use PowerShell in the design directory with KiCad 10, its bundled Python, a system Python 3 and Visual Studio C++ build tools. The scripts use the local radio footprint, symbol and component sources and KiCad's standard libraries. The WSON footprint under Wearable.pretty reuses KiCad's TI DSG footprint with its STEP path mapped to the dimensionally matching generic WSON model. See [KiCad library license](https://www.kicad.org/libraries/license/).

```powershell
$ki = Join-Path $env:LOCALAPPDATA 'Programs\KiCad\10.0'
$env:KCLI = "$ki\bin\kicad-cli.exe"
$env:KICAD10_FOOTPRINT_DIR = "$ki\share\kicad\footprints"
$env:KICAD10_3DMODEL_DIR = "$ki\share\kicad\3dmodels"
$kp = "$ki\bin\python.exe"
python sheet.py
& $kp layout.py --pads
python router.py
& $kp layout.py
& $env:KCLI pcb drc ../KiCad/Tag.kicad_pcb --schematic-parity --refill-zones --save-board --all-track-errors --format json -o ../checks/drc.json
```

Stop on errors and inspect every report. The route planner uses conservative rectangular envelopes. The layout stage extends angled entries into round pogo lands. KiCad resolves copper pours and is authoritative for board connectivity. The physical-engineering plugin's board.py verify takes the project path, a new report directory and --kicad followed by the full CLI path. Rerun it after edits. The review exports are snapshots.
