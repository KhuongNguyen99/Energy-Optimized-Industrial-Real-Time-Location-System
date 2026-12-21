# Physical Engineering geometry worker check

Result: **pass**.

Direct, unmodified installed Physical Engineering assembly_fit.py functions on Windows.

The standard pinned runtime was not used. See `standard-cli.json` for its actual result and `environment.json` for this runtime.

| Assembly | Minimum allowed (mm) | Measured (mm) | Intersections | Result |
| --- | ---: | ---: | ---: | --- |
| Tag-300 | 0.100 | 0.220000 | 0 | pass |
| Anchor-800 | 0.100 | 0.240000 | 0 | pass |
| Anchor-2200 | 0.100 | 0.240000 | 0 | pass |

All five named wires W1-W5 are measured against Base, Keeper, Deck and Lid. Both W1/W2 solids in Anchor-2200 are included; the report records per-wire solid counts and total measured pairs.

All input STEP bytes and plugin source files were hashed before and after measurement. Per-pair distances, closest points, source hashes and placed STEP previews are in `fits/`.

The three analytic qualification cases passed: 2 mm gap at a 2 mm limit; expected failure at a 2.1 mm limit; expected failure with 100 mm³ solid overlap.

- Plugin's supported macOS arm64/Python 3.14 pinned Text-to-CAD runtime was not run; its standard CLI rejection is retained.
- Windows build123d/OCP versions differ from plugin pins. Known analytic cases qualify only the geometry APIs exercised here.
- Inventories validate exported solids, not component completeness, manufacturing drawings or the physical device.
- Clearance is the shortest 3D nominal CAD gap, not a directional gap, FDM tolerance stack, insertion study or flexible wire simulation.
- W1-W5 nominal 1.40 mm insulation OD is a design assumption; measure the actual AWG26 wire and print a fit coupon.
- Fits cover W1-W5 against printed parts only; wire-to-wire and other component clearances, fasteners, electrical connections and thermal/structural performance need separate evidence.
