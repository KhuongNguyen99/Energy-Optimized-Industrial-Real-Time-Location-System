# v1 build and bench checks

[Prototype overview](../README.md) · [R11 instructions](../CAD/enclosures-M3-R11/README.md) · [Wiring drawings](../hardware/wiring/Rev-A/UWB-Wiring.pdf)

## Select the enclosure

Use the size printed on the case to choose the matching drawing and print set. The number is the battery capacity label in mAh.

| Case | Wired assembly | Print set | KiCad wiring |
|---|---|---|---|
| Tag-300 | [STEP](../CAD/enclosures-M3-R11/CAD/Tag-300-Wired.step) | [Print](../CAD/enclosures-M3-R11/Print/Tag-300/) | [Project](../hardware/wiring/Rev-A/KiCad/Tag-300/Tag-300.kicad_pro) |
| Anchor-800 | [STEP](../CAD/enclosures-M3-R11/CAD/Anchor-800-Wired.step) | [Print](../CAD/enclosures-M3-R11/Print/Anchor-800/) | [Project](../hardware/wiring/Rev-A/KiCad/Anchor-800/Anchor-800.kicad_pro) |
| Anchor-2200 | [R12 STEP](../CAD/enclosures-M3-R12/CAD/Anchor-2200-Wired.step) | [Base only](../CAD/enclosures-M3-R12/Print/Anchor-2200-R12-Base.3mf) · [All four STLs](../CAD/enclosures-M3-R12/Print/Anchor-2200/) | [Project](../hardware/wiring/Rev-A/KiCad/Anchor-2200/Anchor-2200.kicad_pro) |

## Assemble one sample

For the Anchor-2200, use the [R12 fit sample and assembly instructions](../CAD/enclosures-M3-R12/README.md) and [R12 wire schedule](../CAD/enclosures-M3-R12/Wire-lengths.csv). The new base retains the V1008 during unplugging. Reuse the R11 keeper, deck and lid. The R11 viewer and combined print plates show the earlier base.

1. Compare the actual board, charger, switch and pack against [Parts.csv](../CAD/enclosures-M3-R11/Parts.csv) and the [wiring guide](../hardware/wiring/Rev-A/README.md). The three chargers have different output terminals.
2. Use the [R11 preview](../CAD/enclosures-M3-R11/Preview.html) to inspect the base and deck. Print the sample joint before a full batch if you have changed the material or printer profile.
3. Use the [R11 wire schedule](../CAD/enclosures-M3-R11/Wire-lengths.csv) for Tag-300 and Anchor-800, or the R12 schedule above for Anchor-2200. Seat W3 in its clamps before placing the battery. Check the switch, connector polarity, wire clearance and the matching pack specifications against the Rev A instructions.
4. Follow the [bench guide](../firmware/README.md). Check both tag IDs and motion reports before entering measured geometry. Confirm the stationary interval, then compare calculated positions at known points.

## Record the result

For each run, record the board role and serial, image version, case size, battery and charger, measured anchor coordinates, tag height and capture filename. Keep the measured results separate from the reference drawings.
