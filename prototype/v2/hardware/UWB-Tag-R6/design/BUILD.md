# Build and check R6

Open [Tag.kicad_pro](../KiCad/Tag.kicad_pro) in KiCad 10 for normal editing. The native design uses the local Wearable library and the stock KiCad 10 libraries. Use [the supplied R6 LED footprint](../KiCad/Wearable.pretty/Vishay_VLMRGB1500_0404.kicad_mod) and its STEP envelope. The external sensor uses the unchanged R5 flex.

## Verify the saved files

Use PowerShell in this directory. The scripts require Python 3.11, Shapely 2, the KiCad 10.0.9 Python runtime and the original sibling R5 project for comparison. The last three commands regenerate the review summaries in place. Use a copy to preserve the original evidence.

~~~powershell
$ki = Join-Path $env:LOCALAPPDATA 'Programs\KiCad\10.0'
$env:KCLI = "$ki\bin\kicad-cli.exe"
$env:KICAD10_FOOTPRINT_DIR = "$ki\share\kicad\footprints"
$env:KICAD10_SYMBOL_DIR = "$ki\share\kicad\symbols"
$env:KICAD10_3DMODEL_DIR = "$ki\share\kicad\3dmodels"
$kp = "$ki\bin\python.exe"
& $kp -B audit.py
python -B corners.py
python -B verify_exports.py
~~~

The audit compares the native pads with the XML netlist and the expected R5 changes. It checks the four zones, antenna clearance, radio, regulator, temperature connection, new LED pads and external thermal vias. The export check reads the exact fabrication ZIP. It uses temporary names for the Protel extensions required by the CAM checker. The [alias list](../checks/export-review.json) maps each tested file to its source.

## Regenerate in a separate working copy

Use the same environment. Preserve all local footprints, the radio model and the source data. Start with fresh checks and review directories. Include the CAM checker under checks/CAM and System-parts.csv under review. Set PE_PLUGIN to the Physical Engineering installation directory. Install uv with Python 3.14 for the plugin. Stop if a command fails.

~~~powershell
python -B sheet.py
& $kp -B layout.py --pads
& $kp -B layout.py
& $env:KCLI pcb drc ../KiCad/Tag.kicad_pcb --refill-zones --save-board --schematic-parity --all-track-errors --exit-code-violations --format json -o ../checks/drc.json
$py = uv python find 3.14
& $py "$env:PE_PLUGIN/scripts/board.py" export ../KiCad/Tag.kicad_pro ../checks/PE-R6 --kicad $env:KCLI --bom-fields "Reference,Value,Footprint,Part,Datasheet"
& $py "$env:PE_PLUGIN/scripts/board.py" verify ../../UWB-Tag-R5/RT1-flex/RT1-flex.kicad_pro ../checks/PE-flex --kicad $env:KCLI
& $env:KCLI pcb export step ../KiCad/Tag.kicad_pcb --drill-origin --subst-models -f -o ../review/Tag-envelope.step
uv run --python 3.11 --with cadquery-ocp==7.8.1.1.post1 python assembly.py
foreach ($side in 'top','bottom') {
    & $env:KCLI pcb render ../KiCad/Tag.kicad_pcb -o "../review/Tag-$side.png" --width 1040 --height 1400 --zoom 0.64 --pan "0,-1.8,0" --side $side --quality high --background opaque
}
~~~

Repeat all three verification scripts. The plugin requires a new destination for each run. Generated IDs and timestamps can change hashes. If you change the placement, update routes.json or reroute in KiCad. Save and recheck the new board. The preview uses percentage positions aligned to the supplied front render. Check the overlay after changing the camera or model.

Parts and nets are in parts.py. Placement and orientation are in placement.py. The route data records the final copper. Use led_model.py with the same OCP runtime to recreate the simplified LED body only when necessary. The delivered STEP is already in the KiCad directory.

Run the [firmware tests](../../../firmware/UWB-Tag-R6/README.md) independently. They do not program hardware.
