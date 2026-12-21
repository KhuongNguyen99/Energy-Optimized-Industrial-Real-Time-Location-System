# R4 RT1 temperature sensor flex

Separate, editable KiCad 10 schematic and routed PCB accessory for the R4 tag. It replaces the off-board pack thermistor arrangement used on R2. It connects to the rigid board at J3. **RT1 is required for charging.** This flex carries the specified NTC against the cell. Do not bridge J3 or substitute a fixed resistor.

## Electrical and pad order

- RT1: TDK B57371V2103H060, 0603 NTC, 10 kΩ at 25 °C, ±3% resistance tolerance, B25/100 = 4480 K (±3%).
- Looking at the **component/top side**, with RT1 at the top and the two J1 wire lands at the bottom: **left J1 pad 1 = TS**, **right J1 pad 2 = GND**. Connect insulated fine wires to main-board J3 pad 1 (TS) and J3 pad 2 (GND), respectively. Check continuity and polarity before attaching to a cell.
- Both RT1 and J1 have 2.00 mm pad pitch. RT1 uses the TDK 0603 recommended pattern of two 1.00 × 1.00 mm lands. J1 lands are 0.90 × 0.65 mm, top copper and mask only; **no paste openings**. Hand solder and mechanically restrain the wires outside the small flex before installation.
- All routing is on F.Cu. B.Cu is unused and there are no vias or through holes. The pouch-facing side has no exposed copper; keep the pouch-facing insulation intact after assembly.

## Mechanical and fabrication intent

- Finished flat outline: **4.00 × 3.40 mm**. PCB thickness target: **0.15 mm total**, including polyimide, conductor and insulation/coverlay. The KiCad board thickness field is 0.15 mm. The two-layer KiCad stack is for editor compatibility; only top copper is patterned.
- Nominal installed height allowance, measured from the cell pouch outward: insulating adhesive **0.10 mm** + finished flex **0.15 mm** + solder standoff **0.10 mm** + RT1 body **0.90 mm maximum** + external electrical insulation **0.10 mm** = **1.35 mm maximum nominal allowance**. Select and measure real adhesive, solder process and insulation so their assembled sum stays within this allowance. The RT1 body height comes from the TDK 0603 data; the remaining thicknesses are design allocations, not supplier guarantees.
- Have the flex fabricator review 0.15 mm finished thickness, coverlay openings, minimum conductor/edge clearances, and handling/panelization before fabrication. Keep the underside insulated against the pouch and ensure exposed top lands and wire joints are insulated after assembly. Do not put wire strain into the RT1 solder joints.
- The thermistor is intended to sense the cell surface. Validate the attachment method and charging temperature response on the real protected cell. There is no 3D model or STEP deliverable for this accessory.

Source: [TDK standard SMD NTC data sheet](https://product.tdk.com/system/files/dam/doc/product/sensor/ntc/chip-ntc-thermistor/data_sheet/50/db/ntc/ntc_smd_standard_series_0402-0803.pdf), recommended pad layout and 0603 electrical table.

## Files and validation

Open `RT1-flex.kicad_pro` in KiCad 10. The project-relative `Flex.kicad_sym`, `Flex.pretty/`, and library tables are editable and travel with the project. There are no fabrication/release outputs.

Verified with KiCad CLI 10.0.9 and the physical-engineering `scripts/board.py verify` checker using `uv python find 3.14`: **0 ERC violations, 0 DRC violations, 0 unconnected items, 0 schematic parity issues**. See the [independent checks](../checks/PE-flex/manifest.json). No board-rule or schematic-rule exclusions were added.

