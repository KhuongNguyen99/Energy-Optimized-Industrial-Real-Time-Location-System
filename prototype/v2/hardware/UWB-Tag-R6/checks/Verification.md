# R6 verification record

[Design](../README.md) · [Indicator code and tests](../../../firmware/UWB-Tag-R6/README.md) · [Rebuild](../design/BUILD.md)

**Prototype status.** The saved design passes the digital checks below. Physical qualification remains open.

| Check | Acceptance criterion | Result |
|---|---|---|
| Board and interfaces | Preserve R5 outline, thickness, four layers and existing functions outside the indicator change | [Pass](review.json). All eight outline elements match. All 38 unaffected component and land locations match. The radio has 48 matching pads. The first copper is at Y 0.63 mm beyond the 0.40 mm antenna boundary. |
| KiCad 10.0.9 and Physical Engineering | Zero ERC, DRC, unconnected or parity findings | [Mainboard](PE-R6/manifest.json) and [unchanged sensor flex](PE-flex/manifest.json) pass. All four mainboard zones are filled. No ignored checks. |
| Assembly | Two LED packages, five channels. Match the BOM, schematic and placed board | [Pass](review.json). All 183 numbered pad assignments agree. The [export check](export-review.json) matches 44 fitted parts, 10 on top and 34 on the back. J1 through J5 are bare land sets. |
| Via-in-pad | No drill or annulus overlaps an SMT land. Minimum nominal annulus gap 0.125 mm | [Pass](CAM/R6-final.json). All 75 plated holes clear both faces. Minimum gap 0.130 mm. Minimum drill-to-mask gap 0.205 mm. All eight LED pads have matched copper, mask and paste. Check drill and mask registration with the assembler. |
| Mechanical | Keep the R5 board and both stack sizes. Modeled RT1 clearance greater than 0.15 mm | [Pass](stack.json). Board with radio 22.80 × 32.43 × 5.83 mm. RT1 gap 0.633 mm nominal and 0.324 mm with the specified allowances. LED and radio shapes are simplified. |
| Firmware | Correct indication, independent D2 channels, no battery polling loop | [Tests](../../../firmware/UWB-Tag-R6/tests/test_indicator.c) passed on the host. The GPIO adapter passed mock tests. Both C units compiled for Cortex-M4 with Nordic SDK 17.1.0. No firmware was installed. |

## Electrical calculations

[Calculation output](electrical.json) · [Calculation source](../design/corners.py)

- **Charging.** R1 remains 5.00 kΩ. The [BQ25170](https://www.ti.com/lit/ds/symlink/bq25170.pdf) sets 60 mA nominal, about 53.95–66.07 mA with initial gain and resistor tolerances. Typical termination is 6 mA. The system shares the charger output. The example D1 red load plus the two pull-ups is 0.92 mA. All D2 channels together add about 0.68 mA. Measure total load during precharge and near termination. Suppress optional radio and RGB activity if necessary.
- **Temperature.** With the specified 4480 K sensor and the sense divider, the initial estimated trip margins at 0 and 45 °C are 152.43 and 9.83 mV. The initial hot trip can approach 43.65 °C at the sensor. Validate sensor contact, board leakage, lag and actual cell temperature before charging. Do not bypass RT1. The original pack protection and charge-voltage tolerance overlap of 8.6 mV still requires testing.
- **TS observation.** The AIN3 divider gives 0.1622 of TS. The modeled source resistance reaches 771.1 kΩ with a 40 kΩ sensor and 1% resistor tolerance. The [Nordic SAADC](https://docs.nordicsemi.com/r/bundle/ps_nrf52833/page/saadc.html?section=topic) permits up to 800 kΩ for 40 µs acquisition. After 100 ms, accept 18–215 mV. Active charger thresholds map to 28.1–179.8 mV. Disabled and open-sensor examples give at most 9.9 and at least 366.9 mV respectively. A 10 nA leak can move the ADC reading by 7.7 mV. Use a high-impedance probe. A 10 MΩ meter can reduce the reading by about 7%.
- **Visibility.** At 3.0 V, the illustrative calculation assumes a 50 mV GPIO drop and 1.90 V red or 2.55 V green/blue. It gives 0.32 mA red and 0.18 mA for each other channel. The [LED curves and production limits](https://www.vishay.com/docs/80510/vlmrgb1500.pdf) do not guarantee brightness at these currents. Green and blue can reach 3.2 V forward voltage at 5 mA. Qualify low-current lots at the actual rail limits, temperature extremes and through the case.
- **Battery life.** A 20 ms pulse every 10 seconds gives 0.2% duty and about 0.64 µA LED current averaged during the warning. An example with 14 days of warning and all RGB channels on for 10 seconds daily adds 0.91 mAh per year. This leaves 4.90 mAh of the earlier 240 mAh usable budget if the load is additional. This estimate excludes wake and ADC energy. The underlying example assumes 100 µC per report, a report every 2.5 seconds for eight hours on 260 days, and one per minute otherwise. Twelve months is an unverified target.

## Bench acceptance

1. Use a current-limited supply and a battery emulator before connecting the protected cell. Check J1 polarity, the 3.0 V rail, SWD pad order and both LED orientations. Check for light during reset and voltage droop during radio operation.
2. Test all eight D2 states with D1 off, red and green. Inspect cross-light between windows. Reject indistinguishable colors, insufficient visibility and unwanted D1 changes.
3. Step the rested cell voltage through 3.49, 3.55 and 3.60 V. Measure the warning width and period. Confirm that a short radio burst does not start a new warning. Verify the measured idle and pulse current at the pack.
4. Capture both charger signals and pack current during attach, charge, termination, automatic recharge and removal. Check the 1.5 s qualification time. Confirm that fresh ADC readings prevent false green after a status edge. Test boot on the dock with and without a verified pack. Confirm continuous red and green between refreshes.
5. With the emulator, test TS open, short, hot and cold, a missing cell, loss of Qi coupling and a 1 Hz fault. Verify that the hardware suspends charging when required. Check TS bias after termination and all fault recovery paths. Do not charge a worn tag.
6. Check the receiver, pressure port, antenna clearance, NFC tuning and BLE and UWB operation in the enclosure. Measure charge temperature and runtime with the intended duty cycle. Use the recorded results for release decisions.
