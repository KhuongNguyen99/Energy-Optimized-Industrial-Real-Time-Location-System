# Compact personal UWB tag · R2

[Size comparison](review/Size.html) · [1:1 print sheet](review/Size-1to1.pdf) · [KiCad project](KiCad/Tag.kicad_pro) · [Circuit diagram](review/Tag-schematic.pdf) · [Front](review/Tag-top.png) · [Rear](review/Tag-bottom.png) · [PCB parts](review/PCB-parts.csv) · [External parts](review/System-parts.csv)

R2 keeps all 42 R1 component references and 161 pin assignments. The DWM3001C provides UWB, BLE, processing and motion sensing. The circuit keeps pressure measurement, NFC, a user button, two user LEDs, charge indication, battery sensing, a protected 300 mAh pack and a Qi receiver input. This is a functional design based on [Sewio's published features](https://docs.sewio.net/docs/tag-leonardo-personal-30146967.html). Firmware, compatibility with Sewio systems, certification and battery life remain unverified.

## Choosing the outline

| Design | Width × length × thickness in mm | Basis |
|---|---|---|
| R1 carrier | 42 × 50 × 1.6 | Baseline rectangle, 2,100 mm² |
| R2 bare carrier | 22.8 × 23.5 × 1.0 | 531.79 mm² after rounding, 74.68% less PCB area |
| [R2 with radio](review/Tag-envelope.step) | 22.8 × 32.43 × 5.83 | Bounding box from KiCad STEP, 64.79% less plan area than R1 |
| [Short stack](review/Tag-short-stack.step) | 30.5 × 36.73 × 20.02 | Smallest maximum dimension, Qi receiver across the tag |
| [Slim stack](review/Tag-slim-stack.step) | 27 × 40.23 × 20.02 | Smallest width and bounding area of the two, receiver rotated 90° |

Choose the short layout for a compact badge or the slim layout for a narrow clip. Both use the same board. The housing can taper toward the 19.13 mm wide antenna. The 21.35 mm span of the radio lands plus 0.4 mm copper clearance per edge already needs 22.15 mm of carrier width. The receiver now determines the outer width and length.

The stack files add **clearance blocks** to the exported board. They include the pack body, an NTC channel, the NFC loop and the receiver. They exclude lead exits and bends, connectors, plunger, mechanical supports, strain relief, case walls and final assembly tolerances. The radio and WSON use simplified models. The stack is already thicker than the 17 mm Leonardo reference case. Reducing thickness further would benefit from a receiver and ferrite system qualified for closer spacing to the pouch.

## Layout and assembly

- With the antenna at the top, front-view X runs right and Y down from the carrier's upper left. Upper corner radius is 1.10 mm, lower radius is 2.85 mm. U1 is centered at (11.4, 4.62) and extends to Y = −8.93. Its antenna zone ends at Y = 0.40 and the first carrier copper starts at 0.63. Support the overhang with dielectric material. Maintain 10 mm lateral metal clearance on both sides of the antenna. Keep batteries, coils, clips, wires, foil and screws clear above and below it.
- The [Qorvo layout guide, §7.1](https://download.mikroe.com/documents/datasheets/DWM3001C_datasheet.pdf#page=16) allows the antenna to project beyond the carrier. R2 sacrifices the larger ground-plane margins suggested for severe multipath. Test both UWB channels, packet loss, BLE range and directional error with the worn tag rotated, including corridors and crowds. Compare with R1 before deployment.
- Seven front and 35 rear footprints share four layers. The outer layers carry signals and ground. In1 carries GND and In2 carries 3.0 V. Minimum track 0.15 mm, clearance 0.125 mm, normal vias 0.45/0.20 mm. Confirm the 1.0 mm stack and drill tolerances with the fabricator. U2 has two additional thermal holes in its exposed ground pad. Specify filled, capped and flat construction there and review stencil coverage, double-sided reflow and panel support. Verify effective capacitance after DC bias for C2–C6 and C9.
- R2 moves the [ST25DV04KC](https://www.st.com/resource/en/datasheet/st25dv04kc.pdf) to TSSOP-8, uses 0402 passives where practical and replaces through-hole wire pairs with solder lands. Secure and insulate leads independently of the pads. See the [front copper](review/Tag-routed.svg) and [mirrored rear copper](review/Tag-rear.svg). There are no mounting holes or reverse-polarity protection.

| Connection viewed from the indicated side with antenna up | First pad | Other pads |
|---|---|---|
| J1 rear, lower right, QI | Left, regulated 5 V from receiver | Right, GND. Never attach the raw coil here. |
| J2 rear, bottom, BAT | Left, protected 1S pack positive | Right, GND |
| J3 rear, right edge | Upper, TS | Lower, GND |
| J4 front, lower right | Left, AC0 | Right, AC1. Keep both isolated from GND. |
| J5 rear, 1.27 mm pitch | Left, V3 sense | SWCLK, SWDIO, nRESET, GND from left to right. Program before fitting the battery. |

## Stack coordinates

The STEP origin is the carrier's lower left, Y up, Z toward the front. The table uses **front-view Y** from the upper edge for comparison to the parts list. The blocks are centered on X = 11.4. All values are mm.

| Block | Front-view Y range | STEP Z range | Basis |
|---|---|---|---|
| NFC | 1.95 to 16.95 | 4.35 to 4.62 | Ferrite toward radio, loop toward front cover |
| Radio and board | −8.93 to 23.50 | −1.635 to 4.195 | KiCad export |
| Film NTC channel | 17 to 22 | −2.55 to −2.05 | Insulated strip against cell. Verify tail and strain relief. |
| Protected pack | 1.1 to 25.1 | −7.85 to −2.55 | Body including protection circuit |
| Qi module | 0.8 to 27.8 or 31.3 | −15.4 to −13.4 | Receiving face toward rear case |

The [LinkCom U05QR-6065 specification, §9.1](https://www.linkcom.com.tw/data/goods/spec/file/1748400186792687761.pdf#page=8) calls for at least 4.5 mm from the receiver to other metal and 3.0–4.5 mm between transmitter and receiver coil surfaces. R2 reserves 5.55 mm to the pouch including a provisional 0.8 mm growth allowance and 0.25 mm placement margin. Confirm growth with the cell supplier. Keep conductive hardware and wiring out of the required gap. Confirm the 2.0 mm receiver allocation, face orientation and lead exits against samples. Design the case and dock together.

The [Molex 1462360151](https://www.molex.com/en-us/products/part-detail/1462360151) loop is 2.10 µH nominal. At 13.56 MHz the total capacitance is about 65.6 pF. Start with C13 = 33 pF C0G, 28.5 pF from the IC and about 4.1 pF for parasitics. Tune with the cover and battery installed using [ST AN2972](https://www.st.com/resource/en/application_note/an2972-how-to-design-an-antenna-for-dynamic-nfc-tags-stmicroelectronics.pdf). The two coils overlap in projection on opposite faces. Check interference, heating and phone access unpowered and charging. Vent the pressure port at (2.12, 15.05) to the side. Provide a plunger at (11.25, 21.55) and three light windows.

## Charging and service life

- Use a protected [LiPol LP502522 300 mAh pack](https://www.lipobattery.us/wp-content/uploads/2021/03/LP502522-300mAh-JST-ACHR-02V-S.pdf) or a verified equivalent. The drawing shows a JST harness outside the pack dimensions. Request short insulated factory leads. Do not solder to pouch tabs. Verify polarity, lead exits, insulation and swelling before fitting the case.
- The [BQ25170](https://www.ti.com/lit/ds/symlink/bq25170.pdf) has 4.12 kΩ at ISET for approximately 72.8 mA, 27 kΩ at VSET for 4.20 V and about 7.28 mA nominal termination. The pack lists 60 mA standard and 150 mA maximum. Obtain supplier approval for the charge profile or target approximately 60 mA with 4.99 kΩ and revalidate. Test cutoff, weak coupling, timer, recharge and heat. The system shares the charger output, so suspend high loads during charging to allow termination.
- The [Semitec 103JT-025](https://www.semitec-global.com/products/thermistor_jt/) film NTC has the 10 kΩ and 3435 K nominal values used by the charger. This alternative to 103AT-2 requires validation across temperature and tolerances. Maintain thermal contact without pressure on the pouch. Respect [bend limits](https://www.semitec-global.com/uploads/2022/01/P9-JT-Thermistor.pdf). Test open and short faults and verify that the actual cell stays within its approved 0–45 °C charging window. Do not charge while worn during evaluation.
- [TPS7A0230](https://www.ti.com/lit/ds/symlink/tps7a02.pdf) produces 3.0 V. Check pulse droop at U1 and measure usable capacity down to system cutoff. R4/R5 draw about 0.416 µA fully charged. C11 gives approximately 0.22 s time constant. Use long ADC acquisition and calibration.
- One year allows 27.40 µA average if 80% of 300 mAh is usable. Reserving 5 mAh for service and assuming 15 µA base load and 100 µC per report, 2.5 s moving for 8 hours on 260 days and 60 s otherwise would use 230.73 mAh including service. The limit under these assumptions is about 109.8 µC per report. Measure at the pack with actual directional packets, startup, deep sleep, protection load, LEDs and receive windows. Verify retention, cold performance and crowd capacity separately.

## Firmware interface

| Function | DWM3001C pad and nRF pin | Implementation |
|---|---|---|
| Motion and UWB | Internal connections | Keep the internal LIS2DH12 bus and interrupts intact. Keep the DW3110 asleep between blinks. |
| Button | 43 / P0.30 | Active low, 100 kΩ external pull-up. Enable GPIO sense wake. |
| Green and red LEDs | 10 / P0.04 and 7 / P0.14 | Both sink current. Set inactive before sleep. D3 is independent. |
| Charger present | 24 / P0.06 | PG_N, active low. Wake on attachment, handle field loss and pack recovery. |
| Battery monitor | 33 / P0.28 AIN4 | Scale by 10.1 / 3.3. Measure while awake and during pulses. |
| Pressure SDA / SCL | 16 / P0.21 and 17 / P0.20 | [LPS22DF](https://www.st.com/resource/en/datasheet/lps22df.pdf), I²C 0x5C. Use one-shot conversions. |
| NFC SDA / SCL | 37 / P0.26 and 39 / P0.23 | Separate GPIO bus. Float pins and disable internal pulls before removing power. |
| NFC enable | 40 / P0.07 | Active high [TPS22919](https://www.ti.com/lit/ds/symlink/tps22919.pdf) powers VNFC and its pull-ups. QOD ties to VNFC. Verify no backfeed into the unpowered tag. |
| Debug | 2, 3, 47 | SWCLK, SWDIO and active-low reset. |

Use independent I²C pins in software when hardware serial blocks are taken. Read persistent NFC EEPROM at boot and validate settings before applying them. Implement press timing, startup and shutdown, provisioning, reset, BLE update and optional downlink separately. The bench firmware targets the development kit. Do not assume it configures these new peripherals or STS automatically.


## Verification scope

[KiCad 10.0.9 and Physical Engineering](checks/PE-final/manifest.json) found zero electrical, design-rule, connectivity or schematic-parity findings, with no ignored rules. The [independent audit](checks/review.json) checks the 11 project file hashes, four filled copper layers, nominal thickness, every R1 pin, both component faces, antenna exclusion and via clearance. [STEP measurements](checks/stack.json) record dimensions after export and re-import. [Build notes](design/BUILD.md) explain how to reproduce the checks.

The design is ready for prototype review. It still needs supplier footprint and assembly review, mechanical fit and drop checks, charger and battery qualification, antenna tuning, firmware and on-body tests. These files do not authorize a production build.
