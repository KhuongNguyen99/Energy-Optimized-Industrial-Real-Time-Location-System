# Compact personal UWB tag · R3

[Verification record](checks/EGM-review.md) · [Size comparison](review/Size.html) · [1:1 print sheet](review/Size-1to1.pdf) · [KiCad project](KiCad/Tag.kicad_pro) · [Circuit diagram](review/Tag-schematic.pdf) · [Front](review/Tag-top.png) · [Rear](review/Tag-bottom.png) · [PCB parts](review/PCB-parts.csv) · [External parts](review/System-parts.csv)

**Engineering prototype for review.** R3 keeps the rigid outline, radio overhang, both stack envelopes and all 42 original part positions. It adds U7 and R15 on the rear. The existing regulator, charge setting, reporting assumptions and five programming pads are unchanged. The DWM3001C provides UWB, BLE, processing and motion sensing. The circuit keeps pressure measurement, NFC, a user button, two user LEDs, charge indication, battery sensing, a protected 300 mAh pack and a Qi receiver input. This is a functional design based on [Sewio's published features](https://docs.sewio.net/docs/tag-leonardo-personal-30146967.html). Firmware, compatibility with Sewio systems, certification and battery life remain unverified.

## Changes from R2

1. **Cell temperature.** Fit the specified TDK sensor to the [RT1 flex](RT1-flex/RT1-flex.kicad_pro) and wire it to J3. [Assembly notes](RT1-flex/README.md) include insulation, orientation and the 1.35 mm height budget. A generic 10 kΩ part with a different curve can permit charging outside the pack limits. Do not fit the R2 sensor.
2. **NFC clock.** NFC_SCL is now on U1.41 / P0.27. U1.39 / P0.23 now enables the battery monitor at low frequency only. The [Nordic pin table](https://docs.nordicsemi.com/r/bundle/ps_nrf52833/page/pin.html?contentId=TZeKobhriHJ3ZPn50qnTKw) recommends low frequency and standard drive on P0.23. Do not load a firmware build that clocks the old pin.
3. **Battery droop.** U7 switches VBAT into a lower impedance divider. Firmware must enable it before transmit and sample through the pulse. The battery monitor reads the charger/pack rail. A separate scope probe must check 3.0 V at the radio.

## Choosing the outline

| Design | Width × length × thickness in mm | Basis |
|---|---|---|
| R1 carrier | 42 × 50 × 1.6 | Baseline rectangle, 2,100 mm² |
| R3 bare carrier | 22.8 × 23.5 × 1.0 | 531.79 mm² after rounding, 74.68% less PCB area |
| [R3 with radio](review/Tag-envelope.step) | 22.8 × 32.43 × 5.83 | Bounding box from KiCad STEP, 64.79% less plan area than R1 |
| [Short stack](review/Tag-short-stack.step) | 30.5 × 36.73 × 20.02 | Smallest maximum dimension, Qi receiver across the tag |
| [Slim stack](review/Tag-slim-stack.step) | 27 × 40.23 × 20.02 | Smallest width and bounding area of the two, receiver rotated 90° |

Choose the short layout for a compact badge or the slim layout for a narrow clip. Both use the same board. The housing can taper toward the 19.13 mm wide antenna. The 21.35 mm span of the radio lands plus 0.4 mm copper clearance per edge already needs 22.15 mm of carrier width. The receiver now determines the outer width and length.

The stack files add **clearance blocks** to the exported board. They include the pack body, the insulated flex envelope, the NFC loop and the receiver. They exclude lead exits and bends, connectors, plunger, mechanical supports, strain relief, case walls and final assembly tolerances. The radio and WSON use simplified models. The stack is already thicker than the 17 mm Leonardo reference case. Reducing thickness further would benefit from a receiver and ferrite system qualified for closer spacing to the pouch.

## Layout and assembly

- With the antenna at the top, front-view X runs right and Y down from the carrier's upper left. Upper corner radius is 1.10 mm, lower radius is 2.85 mm. U1 is centered at (11.4, 4.62) and extends to Y = −8.93. Its antenna zone ends at Y = 0.40 and the first carrier copper starts at 0.63. Support the overhang with dielectric material. Maintain 10 mm lateral metal clearance on both sides of the antenna. Keep batteries, coils, clips, wires, foil and screws clear above and below it.
- The [Qorvo layout guide, §7.1](https://download.mikroe.com/documents/datasheets/DWM3001C_datasheet.pdf#page=16) allows the antenna to project beyond the carrier. R3 sacrifices the larger ground-plane margins suggested for severe multipath. Test both UWB channels, packet loss, BLE range and directional error with the worn tag rotated, including corridors and crowds. Compare with R1 before deployment.
- Seven front and 37 rear footprints share four layers. The outer layers carry signals and ground. In1 carries GND and In2 carries 3.0 V. Minimum track 0.15 mm, clearance 0.125 mm, normal vias 0.45/0.20 mm. Confirm the 1.0 mm stack and drill tolerances with the fabricator. U2 has two additional thermal holes in its exposed ground pad. Specify filled, capped and flat construction there and review stencil coverage, double-sided reflow and panel support. Verify effective capacitance after DC bias for C2–C6 and C9.
- R3 retains the [ST25DV04KC](https://www.st.com/resource/en/datasheet/st25dv04kc.pdf) in TSSOP-8, uses 0402 passives where practical and retains solder lands for the wire pairs. Secure and insulate leads independently of the pads. See the [front copper](review/Tag-routed.svg) and [mirrored rear copper](review/Tag-rear.svg). There are no mounting holes or reverse-polarity protection.

| Connection viewed from the indicated side with antenna up | First pad | Other pads |
|---|---|---|
| J1 rear, lower right, QI | Left, regulated 5 V from receiver | Right, GND. Never attach the raw coil here. |
| J2 rear, bottom, BAT | Left, protected 1S pack positive | Right, GND |
| J3 rear, right edge | Upper, TS | Lower, GND |
| J4 front, lower right | Left, AC0 | Right, AC1. Keep both isolated from GND. |
| J5 rear, 1.27 mm pitch | Left, V3 sense | SWCLK, SWDIO, nRESET, GND from left to right. Program before fitting the battery. |

## Stack coordinates

The STEP origin is the carrier's lower left, Y up, Z toward the front. The table uses **front-view Y** from the upper edge for comparison to the parts list. The blocks are centered on X = 11.4 except for RT1 at X = 10.6. All values are mm.

| Block | Front-view Y range | STEP Z range | Basis |
|---|---|---|---|
| NFC | 1.95 to 16.95 | 4.35 to 4.62 | Ferrite toward radio, loop toward front cover |
| Radio and board | −8.93 to 23.50 | −1.635 to 4.195 | KiCad export |
| RT1 assembly | 8.70 to 12.10 | −2.55 to −1.20 | Insulated back fixed to pack, component toward PCB. Verify lead exits, relief and absence of pressure points. |
| Protected pack | 1.1 to 25.1 | −7.85 to −2.55 | Body including protection circuit |
| Qi module | 0.8 to 27.8 or 31.3 | −15.4 to −13.4 | Receiving face toward rear case |

The [LinkCom U05QR-6065 specification, §9.1](https://www.linkcom.com.tw/data/goods/spec/file/1748400186792687761.pdf#page=8) calls for at least 4.5 mm from the receiver to other metal and 3.0–4.5 mm between transmitter and receiver coil surfaces. R3 reserves 5.55 mm to the pouch including a provisional 0.8 mm growth allowance and 0.25 mm placement margin. Confirm growth with the cell supplier. Keep conductive hardware and wiring out of the required gap. Confirm the 2.0 mm receiver allocation, face orientation and lead exits against samples. Design the case and dock together.

The [Molex 1462360151](https://www.molex.com/en-us/products/part-detail/1462360151) loop is 2.10 µH nominal. At 13.56 MHz the total capacitance is about 65.6 pF. Start with C13 = 33 pF C0G, 28.5 pF from the IC and about 4.1 pF for parasitics. Tune with the cover and battery installed using [ST AN2972](https://www.st.com/resource/en/application_note/an2972-how-to-design-an-antenna-for-dynamic-nfc-tags-stmicroelectronics.pdf). The two coils overlap in projection on opposite faces. Check interference, heating and phone access unpowered and charging. Vent the pressure port at (2.12, 15.05) to the side. Provide a plunger at (11.25, 21.55) and three light windows.

## Charging and service life

- Use a protected [LiPol LP502522 300 mAh pack](https://www.lipobattery.us/wp-content/uploads/2021/03/LP502522-300mAh-JST-ACHR-02V-S.pdf) or a verified equivalent. The drawing shows a JST harness outside the pack dimensions. Request short insulated factory leads. Do not solder to pouch tabs. Verify polarity, lead exits, insulation and swelling before fitting the case.
- The [BQ25170](https://www.ti.com/lit/ds/symlink/bq25170.pdf) has 4.12 kΩ at ISET for approximately 72.8 mA, 27 kΩ at VSET for 4.20 V and about 7.28 mA nominal termination. The pack lists 60 mA standard and 150 mA maximum. Obtain supplier approval for the charge profile or target approximately 60 mA with 4.99 kΩ and revalidate. Test cutoff, weak coupling, timer, recharge and heat. The system shares the charger output, so suspend high loads during charging to allow termination.
- The [TPS7A0230 regulator](https://www.ti.com/lit/ds/symlink/tps7a02.pdf#page=5) supplies 3.0 V as long as the pack has enough headroom. The regulator dissipates about (VBAT − 3.0 V) × load current while regulating. The known nominal load is 21.3 µF plus 0.2 µF when NFC is on, before module capacitance. TI specifies up to 22 µF effective output capacitance. Verify effective minimum and maximum with actual parts, DC bias, temperature, tolerance and the module, then scope startup and load steps. Near discharge, verify radio supply under pulse load and usable pack capacity.
- One year allows 27.40 µA average if 80% of 300 mAh is usable. Reserving 5 mAh for service and assuming 15 µA base load and 100 µC per report, 2.5 s moving for 8 hours on 260 days and 60 s otherwise would use 230.73 mAh including service. The limit under these assumptions is about 109.8 µC per report. Measure at the pack with actual directional packets, startup, deep sleep, protection load, LEDs and receive windows. Verify retention, cold performance and crowd capacity separately.

**Charge setting retained.** R1 and TI's current-setting tolerance give approximately 64.9 to 80.9 mA during regulated fast charge. Actual cell current can be lower as the tag shares the rail. For the same starting and ending charge, reducing current mainly adds charging time and reduces resistive heating. The pack's 60 mA standard profile is the conservative choice for aging. There is no measured life difference for these two currents on this pack. At constant current alone 300 mAh divided by 72.8 or 60 mA gives 4.12 or 5.00 hours. These are only comparisons. Taper, shared load, initial state, temperature and charge timeout affect actual times. A lower-current build would require rechecking termination and the safety timer.

## Temperature limits

The [pack](https://www.lipobattery.us/wp-content/uploads/2021/03/LP502522-300mAh-JST-ACHR-02V-S.pdf) permits 0–45 °C charging. The [TDK part](https://product.tdk.com/en/search/sensor/ntc/chip-ntc-thermistor/info?part_no=B57371V2103H060) is B57371V2103H060, 10 kΩ ±3%, B25/100 = 4480 K. Require the [specified resistance limits, p. 27](https://www.farnell.com/datasheets/91916.pdf#page=27) for the purchased lot. The [charger thresholds](https://www.ti.com/lit/ds/symlink/bq25170.pdf#page=7) give the following initial component limits.

| Sensor condition | Adverse combination | Margin to inhibit charging |
|---|---|---|
| 0 °C | 34,249 Ω × 36.5 µA = 1.250 V versus 1.090 V | 160 mV cold |
| 45 °C | 4,210 Ω × 39.5 µA = 0.1663 V versus 0.176 V | 9.7 mV hot |

Log-resistance interpolation versus reciprocal absolute temperature estimates cold and hot trips near 5.4 and 40.1 °C nominal, with initial ranges 2.55–8.08 and 36.73–43.66 °C at the **sensor**. Typical restart is about 8.5 and 36.6 °C. The narrowest predicted allowance for sensor error relative to the pack is ~1.34 °C on heating. Validate temperature gradients, lag, aging, contact, tolerances and leakage before accepting this assembly. The table is an older published curve. Confirm the current lot with TDK. Test TS open, short, limit and recovery with an emulator before using a live cell. No charging on a person.

## Firmware interface

| Function | DWM3001C pad and nRF pin | Implementation |
|---|---|---|
| Motion and UWB | Internal connections | Keep the internal LIS2DH12 bus and interrupts intact. Keep the DW3110 asleep between blinks. |
| Button | 43 / P0.30 | Active low, 100 kΩ external pull-up. Enable GPIO sense wake. |
| Green and red LEDs | 10 / P0.04 and 7 / P0.14 | Both sink current. Set inactive before sleep. D3 is independent. |
| Charger present | 24 / P0.06 | PG_N, active low. Wake on attachment, handle field loss and pack recovery. |
| Battery monitor | 33 / P0.28 AIN4 | Scale by 101 / 33 only while enabled. |
| MON_EN | 39 / P0.23 | High enables the pack divider. Keep low during reset initialization and sleep. |
| Pressure SDA / SCL | 16 / P0.21 and 17 / P0.20 | [LPS22DF](https://www.st.com/resource/en/datasheet/lps22df.pdf), I²C 0x5C. Use one-shot conversions. |
| NFC SDA / SCL | 37 / P0.26 and 41 / P0.27 | Separate GPIO bus. Float pins and disable internal pulls before removing power. |
| NFC enable | 40 / P0.07 | Active high [TPS22919](https://www.ti.com/lit/ds/symlink/tps22919.pdf) powers VNFC and its pull-ups. QOD ties to VNFC. Verify no backfeed into the unpowered tag. |
| Debug | 2, 3, 47 | SWCLK, SWDIO and active-low reset. |

Use independent I²C pins in software when hardware serial blocks are taken. Read persistent NFC EEPROM at boot and validate settings before applying them. Implement press timing, startup and shutdown, provisioning, reset, BLE update and optional downlink separately. The bench firmware targets the development kit. Do not assume it configures these new peripherals or STS automatically.

### Capturing droop

- [U7 TPS22917](https://www.ti.com/lit/ds/symlink/tps22917.pdf) shares C5 on the battery rail. CT is open, QOD connected to OUT. R15 holds ON low when the MCU releases it. R4/R5 are 68 kΩ and 33 kΩ at 0.1%, C11 is 100 pF C0G ±5%. Equivalent source is 22.22 kΩ, 1.372 V at 4.20 V. Nominal time constant falls from 222 ms to 2.22 µs. The ideal divider settles to 99% in 10.23 µs after the switch has risen. Layout, ADC and switch startup add uncertainty.
- Start with MON_EN high 1 ms before TX. Confirm rise and settling by scope. Use [nRF52833 SAADC](https://docs.nordicsemi.com/r/bundle/ps_nrf52833/page/saadc.html?section=topic) single-ended AIN4, 12 bits, internal 0.6 V, gain 1/4, 10 µs acquisition. Discard the first conversion. Trigger 50 ksamples/s using TIMER, PPI and EasyDMA over baseline, TX and recovery. No averaging when seeking minima. Keep the samples and timestamp the RF event. Then stop sampling and drive MON_EN low. Calibrate offset and gain. Check MCU pin multiplexing and timing against the real firmware.
- A 100 µs rectangular pulse spans about five sample intervals. Compare the recorded minimum to simultaneous probes at J2, C5 and U1. Sweep pulse width, charge state, temperature and NFC switching. Shorter transients may be missed. At 4.2 V the enabled divider alone draws 41.6 µA. A 2 ms measurement twice per second would add approximately 0.30 µA for divider, pull-down and switch at typical values. This example excludes CPU and ADC and does not change the reporting schedule.

## Verification and release limits

[Physical Engineering main board](checks/PE-final/manifest.json) · [Flex](checks/PE-flex/manifest.json) · [Connectivity and dimensions](checks/review.json) · [Electrical calculations](checks/electrical.json) · [Stack checks](checks/stack.json) · [Rebuild](design/BUILD.md)

KiCad 10.0.9 returned zero ERC, DRC, unconnected and schematic parity findings on each project. The main board has 169 pin assignments. Only R4.2, U1.39 and U1.41 changed among the existing pins. The flex allowance clears the populated board by 0.633 mm nominal and 0.324 mm with 0.25 mm lateral expansion each side and 0.20 mm toward the PCB. Verify with final leads, real components, adhesive, pack growth and enclosure tolerances.

The design is ready for prototype review. It still needs supplier footprint and assembly review, mechanical fit and drop checks, charger and battery qualification, antenna tuning, firmware and on-body tests. These files do not authorize a production build.

