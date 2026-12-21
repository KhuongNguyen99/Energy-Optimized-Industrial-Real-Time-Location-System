# DWM3001C carrier-design data

`PersonalRadio.pretty/DWM3001C_Verified.kicad_mod` is ready to add as a project footprint library. It contains 48 exact copper lands, front paste/mask apertures, a body outline, pin-1 marker, courtyard and antenna rule area. `DWM3001C_pin_map.csv` gives every numbered pad, signal and coordinate. `build_radio_library.py` reproduces the footprint and verifies all 48 coordinates, sizes and rotations against Qorvo's supplied Altium library. See `verification.json` for the completed check.

## Placement and geometry

- View from the top, place on F.Cu; antenna points toward negative Y. Origin is the module body center. Body is 19.13 x 27.10 mm, nominal overall height 3.2 mm. Body X is -9.565..9.565 and Y is -13.55..13.55 mm.
- Exact copper lands come from the official Altium IntLib, not dimensions guessed from a picture: each is 2.54 x 0.75 mm; left/right pitch is 1.00 mm. Bottom pads are rotated 90 degrees. The pad map includes the actual 0.16 mm inset from the module edges and the small asymmetry of the bottom row.
- Datasheet Figure 5 gives the ground/non-ground boundary 17.77 mm above the module bottom. In this centered footprint it is Y=-4.22 mm. Host board copper must stop there beneath the antenna. Ground flood belongs in the remaining host area.
- The all-copper-layer rule area spans X=-19.565..19.565 mm, adding the datasheet's 10 mm side clearance, and Y=-23.55..-4.22 mm. The extra 10 mm ahead of the antenna is a **conservative design choice**, not a dimension specified by Qorvo. It prohibits tracks, vias, pads, copper fills and components. Keep metal, batteries, shields and enclosure hardware away above and below too; KiCad cannot enforce the enclosure clearance.
- The host PCB can terminate at Y=-4.22 mm so the antenna overhangs. Alternatively, retain bare PCB under the antenna with no copper on any layer. The module must remain mechanically supported under its soldered region. Host ground shape and the worn orientation affect RF performance and ranging calibration.
- The physical courtyard is separate from the antenna rule area and includes a nominal 0.5 mm assembly margin around body/pad extremities. This margin is our assembly choice.
- Solder mask expansion is +0.05 mm per side, and paste is 1:1 with copper. These are explicit project defaults, **not a Qorvo stencil prescription**. Manufacturer review of stencil thickness, paste release, solder joints and courtyard is required before fabrication. No hidden center pad or mounting hole is invented.

## Electrical integration

| Function | Module pads | Notes |
|---|---|---|
| Supply | 12 VDD | Operating 2.5-3.6 V; 3.3 V carrier rail is suitable. Do not connect a fully charged Li-ion cell directly. CDK reference uses 10 uF + 100 nF locally. |
| Ground | 1,11,21,38,48 | All are common ground. |
| Debug | 2 SWDCLK,3 SWDIO,47 nRESET | Provide GND and VDD target reference at the programming header. |
| Shared sensor I2C | 14 SDA=P0.24,15 SCL=P1.04 | Already shared with the internal LIS2DH12. External pressure sensor and NFC IC can share after address, pull-up and power-state review. |
| Separate external I2C | 37 P0.26,39 P0.23 | CDK uses these for external host SDA/SCL; programmable Nordic pin routing permits a separate bus. Requires matching firmware. |
| NFC antenna | 4 P0.10/NFC2,5 P0.09/NFC1 | Native NFC-A tag interface available. Antenna/matching must be tuned. It needs the MCU powered; choose an external dynamic NFC tag if battery-off access is required. |
| ADC | 46 AIN0,10 AIN2,9 AIN3,33 AIN4,43 AIN6,42 AIN7 | AIN0/P0.02 is a convenient battery-divider input. Input levels must remain within powered MCU limits; divider leakage and GPIO power states need analysis. |
| Green transmit LED | 10 P0.04 | CDK green D9 connects from 3V3 through LED and 1.8 kohm to P0.04, active low. Current local `custom_board.h` agrees. Turn off in sleep. |
| USB | 18 VUSB,19 D-,20 D+ | Pad18 omitted from datasheet Table2 but clearly present in Figure1 and CDK reference schematic. VUSB is USB VBUS, **not VDD**. Can remain unconnected for SWD-only carrier; do not tie it to the Li-ion cell. |

The datasheet lists 850 nA typical sleep and 40/45 mA typical channel-5/channel-9 continuous TX/RX under its test conditions. These are **not an assembled tag battery-life prediction**. Supply design must cover MCU/BLE, sensors, startup and pulse demand. Preserve firmware's radio deep-sleep behavior, accelerometer wake configuration, disabled LEDs and peripheral power states. Physical radio compatibility does not imply interoperability with a particular Leonardo deployment; protocol, security provisioning and application behavior need separate authorized implementation and validation.

## Sources, revisions and limitations

1. [Qorvo product page](https://www.qorvo.com/products/p/DWM3001C), checked 2026-12-20; lists Rev F October2025 and LIS2DH12TR. Direct current document links returned access errors/HTTP429 in this session.
2. Qorvo DWM3001C datasheet RevB May2022, downloaded from [MikroElektronika's mirror](https://download.mikroe.com/documents/datasheets/DWM3001C_datasheet.pdf). Local `DWM3001C_datasheet_RevB.pdf`; visually checked pp5-7 pinout, p16 layout and p17 package/land drawings. RevC at [Farnell](https://www.farnell.com/datasheets/4509029.pdf) was readable through the web tool. Current RevF indexed revision history lists later changes as logo, sensor naming and certification updates, but the latest PDF itself was not downloaded; compare it before production release.
3. [Qorvo support's DWM3001C library posting, 2023-03-09](https://forum.qorvo.com/t/dwm3001c-symbol-and-footprint/13012) supplies the Altium IntLib and STEP and explicitly describes conversion to another CAD format. Source archive retained as `Qorvo_DWM3001C_library.zip`; extracted source under `qorvo-library/`. `official.pretty` is the unedited KiCad conversion for audit. The deliverable was generated from the factual pad geometry and has fresh annotations. No broad redistribution license was included in the archive; retain attribution and review rights before publishing vendor CAD/STEP publicly. Source ownership remains Qorvo's.
4. Qorvo DWM3001CDK Quick Start Guide RevB May2022, existing local reference at `../../../../v1/CAD/component-review/inputs/qorvo/DWM3001CDK_QSG_RevB_May2022.pdf`, p7. Rendered and inspected the schematic to verify supply bypass, VBUS and D9. Official [CDK page](https://www.qorvo.com/products/ek/DWM3001CDK). The independent module schematic current download could not be obtained; no claim is made to have inspected it.
5. [Nordic nRF52833 pin assignments](https://docs.nordicsemi.com/r/bundle/ps_nrf52833/page/pin.html) and [NFCT peripheral](https://docs.nordicsemi.com/r/bundle/ps_nrf52833/page/nfc.html), plus [Nordic support on NFC power](https://devzone.nordicsemi.com/f/nordic-q-a/97287/is-nrf5283-nfc-interface-able-to-provide-the-power-for-the-soc-core).

The supplied STEP is retained as a source resource but intentionally not attached to the generated footprint: its origin, orientation and height alignment have not been verified. This footprint is verified against manufacturer CAD at the pad level and suitable for feasibility layout; no manufactured assembly, RF measurement, or production release verification has occurred.
