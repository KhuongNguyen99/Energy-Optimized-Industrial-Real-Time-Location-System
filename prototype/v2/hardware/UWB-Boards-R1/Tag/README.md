# Personal UWB tag R1

[Editable KiCad project](KiCad/Tag.kicad_pro) · [Circuit diagram](review/Tag-schematic.pdf) · [Top view](review/Tag-top.png) · [Front copper and markings](review/Tag-routed.svg) · [Assembly STEP](review/Tag-envelope.step) · [Board parts](review/PCB-parts.csv) · [Off-board parts](review/System-parts.csv)

This is a 42 × 50 mm four-layer carrier for the [Qorvo DWM3001C](https://www.qorvo.com/products/p/DWM3001C). It targets the hardware functions in the [Leonardo Personal specification](https://docs.sewio.net/docs/tag-leonardo-personal-30146967.html). See [feature evidence](../References/Tag-features.md) for the public behavior. There is no original Sewio netlist or firmware in this design. RTLS Studio, the Sewio NFC application, case dimensions, charging time, certification, update rate and finished weight are unverified.

## Assembly and power

From the front with the antenna at the top, the origin for the parts list is the top left. X increases right and Y increases downward. Four through-hole wire pairs have a square pin 1. They have no reverse-polarity protection. Use a keyed harness and strain relief in the housing. Verify before mating. Apply the J1 and J2 voltages only to their own inputs.

| Interface | Pad 1 | Pad 2 | Required assembly |
|---|---|---|---|
| J1, left | QI5 | GND | Regulated 5 V DC from the external Qi receiver. Never connect a raw Qi coil here. |
| J2, bottom | VBAT | GND | Protected 300 mAh, 1S, 4.20 V Li-polymer pack. No raw pouch or higher-voltage pack. |
| J3, bottom left | TS | GND | Insulated Semitec 103AT-2 NTC in thermal contact with the cell. |
| J4, right | AC0 | AC1 | Separate NFC antenna. Neither end connects to ground. |
| J5, left | V3 reference | SWCLK | Pins 3–5 are SWDIO, nRESET and GND. Top to bottom, 2 mm pitch. Use a pogo fixture that senses target voltage. |

The [BQ25170](https://www.ti.com/lit/ds/symlink/bq25170.pdf) has a grounded exposed pad. R1 at 4.12 kΩ gives 300 / 4,120 A = 72.8 mA nominal, near Sewio's published 73 mA. R2 at 27 kΩ selects 4.20 V. D3 runs from the receiver supply and indicates STAT. PG_N is pulled up to 3.0 V and falls on valid input. The nominal termination current is 7.28 mA. The system shares the charger output. It has no independent load sharing. Use low-load charge mode, defer radio and update activity, and validate termination, recharge, NTC limits and the safety timer under weak coupling and worst-case load. A powered-off state is firmware-controlled, so the charger can wake the MCU. Low-cell start at 3.3 V requires a firmware state machine and measurement. The circuit alone does not reproduce that behavior.

The [DNK602030 protected pack](https://www.dnkpower.com/wp-content/uploads/2023/11/DNK602030-3.7V-300mAh-Lipo-Battery-Specification.pdf) is a sample candidate. The listed 0.2 C recommended charge is 60 mA and 0.5 C maximum is 150 mA. Confirm the selected pack permits 72.8 mA including tolerance and termination behavior. For a 60 mA target use 4.99 kΩ and repeat charge timing and thermal tests. The specified charging range is 0–45 °C. Actual tolerance, gradients and sensor placement must keep the cell inside the approved range. Require product-level thermal validation before charging a worn or enclosed unit. Do not bypass the NTC, substitute an unprotected cell, or rely on pack cutoff for routine shutdown.

The [TPS7A0230](https://www.ti.com/lit/ds/symlink/tps7a02.pdf) provides 3.0 V, 200 mA rated. Enable follows pack voltage. Check RF pulse droop at the module, not only at J2. Start low-battery tests with a provisional 3.5 V under-load warning and verify usable capacity against the actual system cutoff. The divider R4/R5 and C11 present about 1.37 V at full charge, a 0.416 µA DC draw and about 0.22 s time constant. Use a long ADC acquisition, allow settling and calibrate the divider and ADC together. Avoid unnecessary status LEDs and continuous receive windows.

## Board and enclosure integration

- F.Cu carries components, local ground and signals. In1.Cu is ground. In2.Cu is 3.0 V. B.Cu carries signals and ground. Board thickness is nominally 1.6 mm. Minimum track 0.15 mm, clearance 0.125 mm, normal vias 0.50/0.25 mm. U2 uses the TI DSG land pattern with two 0.20 mm thermal holes in the exposed ground land. Agree on fill, cap and stencil treatment with assembly to avoid solder loss. The generic WSON STEP body is a size proxy.
- U1 is centered at (21, 13.84) mm. Its 48 lands follow the Qorvo geometry. The antenna boundary is y = 9.62 mm. The inner pours start at y = 9.70 mm. Maintain a full-width 10 mm metal-free band from the top edge on both faces outside U1 itself. No battery, screws, clip, metallic ink, NFC loop, magnet or Qi ferrite there. Hold by nonmetallic edge supports. This design has no mounting holes. Insulate clipped wire ends from the pouch and allow for swelling. The U1 STEP is a simplified envelope.
- A candidate [LinkCom U05QR-6065](https://www.linkcom.com.tw/jp/product.php?act=view&id=167) receiver measures 30 × 26.5 × 1.5 mm. Place the receiving face toward the rear case. Keep the NFC antenna facing the front, ferrite toward the electronics. Provide a pressure vent at U4 and a plunger at SW1. Prototype the complete stack before promising the 46 × 55 × 17 mm reference housing. Neither charger nor antenna, battery, leads, NTC or enclosure is included in the PCB STEP.
- For [Molex 1462360151](https://www.molex.com/en-us/products/part-detail/1462360151), 2.10 µH nominal requires about 65.6 pF total at 13.56 MHz. The [ST25DV04KC](https://www.st.com/resource/en/datasheet/st25dv04kc.pdf) contributes 28.5 pF. C13 starts at 33 pF C0G, allowing about 4.1 pF for stray capacitance. Measure and select C13 with short finished leads, ferrite, battery and enclosure present. Check phone access with power disconnected and while charging. See [ST AN2972](https://www.st.com/resource/en/application_note/an2972-how-to-design-an-antenna-for-dynamic-nfc-tags-stmicroelectronics.pdf). The two coils are separate assemblies.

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

## Checks and regeneration

[Final Physical Engineering report](checks/PE-final/manifest.json) records zero ERC, DRC, unconnected and parity findings in KiCad 10.0.9. This is a prototype review, not a safety, RF or manufacturing approval. [Project build steps](design/BUILD.md) regenerate the sources. After any change repeat the checks and review the placement, effective capacitor values and charger behavior.
