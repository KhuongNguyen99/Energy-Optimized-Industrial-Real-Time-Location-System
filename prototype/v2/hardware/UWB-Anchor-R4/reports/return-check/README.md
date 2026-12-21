# SPI return-plane geometry checker

Run after filling and saving the PCB. The checker is read-only and verifies that the board's SHA-256 remains unchanged during the audit.

```powershell
python 'D:\UWB development board\prototype\v2\hardware\UWB-Anchor-R4\reports\return-check\check_return_plane.py' `
  'D:\UWB development board\prototype\v2\hardware\UWB-Anchor-R4\KiCad\PoE-AoA-Anchor-R4.kicad_pcb' `
  --self-test --net-regex '(^|/)(CS|MOSI|MISO|SCK|IRQ|WAKE)(_HOST)?$'
```

Normal Python requires Shapely. KiCad's bundled Python is used only to export the saved filled polygons and native pad geometry. Its default location is `%LOCALAPPDATA%\Programs\KiCad\10.0\bin\python.exe`; override using `--kicad-python` when needed.

The default selection covers F.Cu CS, MOSI, MISO, SCK, IRQ, and their `_HOST` nets, over B.Cu GND. The command above also adds WAKE. Useful options:

- `--layer In1.Cu`: check the original R3 inner reference instead.
- `--output <directory>`: choose the report folder; default is `latest` beside the script.
- `--margin 0.25`: add this many millimetres per side beyond the physical signal trace width for the wider coverage metric.
- `--self-test`: temporarily subtract a 0.40 × 2.00 mm slot from a supported route span and assert at least 0.35 mm additional interior gap is detected. The PCB and its source geometry are not changed.

Outputs:

- `return_plane_report.md`: per-net lengths, coverage, gap coordinates and terminal classifications.
- `return_plane_results.json`: full-precision numeric results, source hash and fault-test outcome.
- `return_plane_map.svg`: blue actual ground fill/copper; green top signal routes; red unsupported spans outside pads.
- `exported_geometry.json`: geometry extracted by KiCad for reproduction.

The checker evaluates against the **largest connected ground copper component** on the selected return layer and separately reports coverage over all ground components. Physical holes are subtracted. Same-net top pad/via bodies are excluded from the routed-span metric, while raw unsupported lengths remain available. Unsupported spans that touch a same-net pad/via are labeled terminal-adjacent and retained in the totals; this does not assert they are harmless. Gaps not touching a terminal are separately counted as interior route gaps.

A successful command means the audit ran, not that every net passed. Consult `all_centerlines_continuous`, `all_interior_centerlines_continuous`, `all_interior_trace_width_supported`, and each net's detailed gap/coverage values. Interior full-width totals include all positive-area voids; individual patch details smaller than 0.00001 mm² are omitted from the list. The boolean interior full-width criterion uses the square of the default 0.002 mm length tolerance (0.000004 mm²). Small rounding/geometry discrepancies are bounded by the documented 0.001 mm shape approximation.

This verifies saved copper geometry; it cannot prove the fill is current or quantify signal integrity, controlled impedance, crosstalk, or return-current inductance. Refill and save immediately before checking.

The `r3-reference` folder demonstrates the checker on the original R3 In1.Cu. It finds zero interior gaps, local terminal antipad gaps, and correctly detects an injected 0.400000 mm interior interruption.
