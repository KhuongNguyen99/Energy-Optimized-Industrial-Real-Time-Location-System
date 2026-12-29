# R6 · Personal UWB tag

[Interactive LED preview](review/Indicators.html) · [KiCad project](KiCad/Tag.kicad_pro) · [Schematic](review/Tag-schematic.pdf) · [Front](review/Tag-top.png) · [Rear](review/Tag-bottom.png) · [Verification](checks/Verification.md)

The R6 tag has two front indicators. D1 shows battery and charge status. D2 gives the application independent control of red, green and blue. The tag keeps the R5 board outline, radio, button, NFC, pressure sensor, battery monitor, programming pads and 60 mA charging circuit.

**Engineering prototype.** The indicator driver is ready for integration. Test the hardware before approval. The existing PCBWay quotation covers R5.

## Indicators

| Condition | D1 · Battery | D2 · User |
|---|---|---|
| Normal battery operation | Off | Application control |
| Low battery | Red flash for 20 ms every 10 s | Application control |
| Charging | Steady red | Application control |
| Charge complete on the dock | Steady green | Application control |
| Unconfirmed status or detected charger fault | Off | Application control |

The low warning starts below 3.50 V and clears at 3.60 V. Use a rested battery reading. These initial settings control the display only. The protected pack and charger control battery protection.

D2 defaults to off. Each channel has a series resistor. Switch channels separately or together for seven colors and off. Limit the time D2 stays on to preserve battery life. For a preview, open the HTML file locally with the front render in the same folder.

## Assembly

| Item | R6 design |
|---|---|
| Bare PCB | 22.80 × 23.50 × 1.00 mm, four layers |
| [Board with radio](review/Tag-envelope.step) | 22.80 × 32.43 × 5.83 mm |
| [Short stack](review/Tag-short-stack.step) | 30.50 × 36.73 × 20.02 mm |
| [Slim stack](review/Tag-slim-stack.step) | 27.00 × 40.23 × 20.02 mm |
| D1 center | X 2.40, Y 22.00 mm |
| D2 center | X 6.25, Y 22.00 mm |
| Button center | X 11.25, Y 21.55 mm |

View the front with the antenna at the top. Measure X right and Y down from the upper left of the bare PCB. Provide separate light paths, 3.85 mm apart. Put an opaque divider between them. The two small silkscreen dots identify pin 1. The STEP models use simplified package envelopes. Confirm the light paths, button travel, pressure vent and leads in the final enclosure.

Fit two [Vishay VLMRGB1500-GS08 LEDs](https://www.vishay.com/docs/80510/vlmrgb1500.pdf#page=5). Each body measures 1.00 × 1.00 × 0.65 mm. Pin 1 is the common anode at the upper right. Pins 2, 3 and 4 are the red, green and blue cathodes. Leave D1 pin 4 electrically open. Fit and solder all four pads on both packages.

- Use the [fitted BOM](review/Fitted-BOM.csv) and [fitted placements](review/Fitted-placements.csv) for the 44 components. Check supplier rotations before assembly. The placement origin is the lower left, with Y up. Both LED centers are at Y 1.50 mm in this file.
- The [full placement list](review/PCB-parts.csv) includes five bare land sets. Keep J1 through J5 free of paste. The [external parts](review/System-parts.csv) include the battery, receiver and coils.
- Connect the regulated 5 V Qi receiver to J1 and the protected single-cell pack to J2. Connect the unchanged [RT1 sensor flex](../UWB-Tag-R5/RT1-flex/README.md) to J3. Pin 1 is TS and pin 2 is ground. Keep the NFC loop on J4 isolated from ground. J5 is the SWD interface. Its V pad is a voltage reference.
- Keep the radio overhang free of metal. Retain the R5 antenna clearance, insulation, pack growth and Qi spacing allowances. Verify them on a complete unit. The housing is still in development.

## Electrical interface

All five LED channels sink current from the regulated 3.0 V supply. Drive high to turn a channel off. Initialize the output latches high before enabling the outputs. The old R5 red GPIO is now an **input**. Do not install the previous pin configuration on R6.

| Function | DWM3001C pad | nRF52833 | Circuit |
|---|---:|---|---|
| D1 red | 13 | P0.12 | R13, 3.3 kΩ |
| D1 green | 10 | P0.04 | R12, 2.2 kΩ |
| D2 red | 22 | P0.11 | R16, 3.3 kΩ |
| D2 green | 23 | P1.08 | R17, 2.2 kΩ |
| D2 blue | 26 | P0.13 | R18, 2.2 kΩ |
| Charge status | 7 | P0.14 | U2 pin 5, STAT_N, 10 kΩ pull-up R14 |
| Charger power good | 24 | P0.06 | U2 pin 6, PG_N, 10 kΩ pull-up R3 |
| Temperature input check | 9 | P0.05, AIN3 | TS_SNS, R19 4.7 MΩ, R20 910 kΩ, C14 4.7 nF |
| Pack voltage | 33 | P0.28, AIN4 | R4 and R5, switched by P0.23 |

See the [complete pin map](design/DWM3001C_pin_map.csv), [Qorvo pin table](https://www.farnell.com/datasheets/4509029.pdf#page=6) and [indicator firmware](../../firmware/UWB-Tag-R6/README.md).

The [BQ25170 status table](https://www.ti.com/lit/ds/symlink/bq25170.pdf#page=17) gives several meanings for a high STAT signal. The driver checks charger power, both status edges, battery voltage, pack evidence and a new temperature-input sample. It requires 1.5 s of stable status. Green follows a confirmed charging cycle with 4.10 to 4.25 V at the pack. An already-full pack can also qualify after five seconds on the dock and a second measurement. This requires 4.15 to 4.25 V and prior pack evidence. A docked reset without pack confirmation leaves D1 off. No charge indication is available before the processor starts.

The hardware assumes a permanently wired pack. There is no separate pack-detection contact. Keep AIN3 high impedance. Use a 40 µs acquisition time with no pulls. The charger retains direct control of the thermistor. The ADC checks for implausible readings. It cannot replace the hardware temperature limits.

## Design files

[Fabrication archive for review](checks/PE-R6/fabrication.zip) · [Board audit](checks/review.json) · [Electrical calculations](checks/electrical.json) · [CAM results](checks/export-review.json) · [Rebuild instructions](design/BUILD.md)

The two LEDs require firmware. The complete v2 tag application and physical test results are still pending. Keep the R5 quotation and its manufacturing files separate.

