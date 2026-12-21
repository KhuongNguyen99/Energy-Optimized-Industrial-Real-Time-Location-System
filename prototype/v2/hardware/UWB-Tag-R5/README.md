# Compact personal UWB tag · R5

[Open in KiCad](KiCad/Tag.kicad_pro) · [Schematic](review/Tag-schematic.pdf) · [Front](review/Tag-top.png) · [Rear](review/Tag-bottom.png) · [PCB parts](review/PCB-parts.csv) · [External parts](review/System-parts.csv) · [Verification](checks/Verification.md)

**Prototype for quotation.** This revision removes both holes from the charger solder land. It retains the 22.80 × 23.50 × 1.00 mm four-layer PCB, all 44 locations, 169 electrical pin assignments and the same fitted components as R4. The DWM3001C provides UWB, BLE, motion sensing and processing. Pressure sensing, NFC, the pushbutton, status LEDs, switched battery measurement, SWD, regulated Qi input and 60 mA nominal charging remain. Firmware, measured runtime and system interoperability are outside this board change.

## Charger layout change

| Item | R4 | R5 |
|---|---|---|
| U2 exposed GND pad | Two plated holes in the pad | Solid 0.90 × 1.60 mm land |
| Ground connection | Two holes under solder paste | Two external tented through vias with 0.50 and 0.55 mm copper paths |
| Total drill hits | 73 | 73 |
| Via-in-pad | Filled and capped | None on either face |
| Placement | 39 parts plus five bare land sets | Unchanged |

The two new 0.45 mm vias with 0.20 mm drills sit at (8.05, 12.40) and (8.50, 15.00) mm, measured from the carrier’s upper left with Y down. Do not mirror those coordinates for placement data. The manufacturing origin at lower left instead gives (8.05, 11.10) and (8.50, 8.50) mm. U2 is on the bottom. Use the R5 library footprint ending in SolidPad and the R5 Gerbers together. The two paste windows and pin 1 orientation are unchanged.

This moves the thermal path away from the [TI package example on page 33](https://www.ti.com/lit/ds/symlink/bq25170.pdf#page=33). The thermal pad still solders to ground and connects through both vias to the inner ground plane. Confirm the offset design with the assembler and measure charge temperature on the intended PCB before releasing a build. See [TI’s assembly guidance, §3.4.1](https://www.ti.com/lit/an/slua271c/slua271c.pdf#page=7). Keep the [separate RT1 sensor flex](RT1-flex/README.md) bonded to a protected cell during operation. It is excluded from the mainboard quotation.

## Choosing the outline

| Design | Width × length × thickness in mm | Basis |
|---|---|---|
| R1 carrier | 42 × 50 × 1.6 | Baseline rectangle, 2,100 mm² |
| R5 bare carrier | 22.8 × 23.5 × 1.0 | 531.79 mm² after rounding, 74.68% less PCB area |
| [R5 with radio](review/Tag-envelope.step) | 22.8 × 32.43 × 5.83 | Bounding box from KiCad STEP, 64.79% less plan area than R1 |
| [Short stack](review/Tag-short-stack.step) | 30.5 × 36.73 × 20.02 | Smallest maximum dimension, Qi receiver across the tag |
| [Slim stack](review/Tag-slim-stack.step) | 27 × 40.23 × 20.02 | Smallest width and bounding area of the two, receiver rotated 90° |

Choose the short layout for a compact badge or the slim layout for a narrow clip. Both use the same board. The housing can taper toward the 19.13 mm wide antenna. The 21.35 mm span of the radio lands plus 0.4 mm copper clearance per edge already needs 22.15 mm of carrier width. The receiver now determines the outer width and length.

The stack files add **clearance blocks** to the exported board. They include the pack body, the insulated flex envelope, the NFC loop and the receiver. They exclude lead exits and bends, connectors, plunger, mechanical supports, strain relief, case walls and final assembly tolerances. The radio and WSON use simplified models. U3 uses a TSOT-23-5 body proxy with the TI DDC0005A land pattern. The stack is already thicker than the 17 mm Leonardo reference case. Reducing thickness further would benefit from a receiver and ferrite system qualified for closer spacing to the pouch.

## Layout and assembly

- With the antenna at the top, front-view X runs right and Y down from the carrier's upper left. Upper corner radius is 1.10 mm, lower radius is 2.85 mm. U1 is centered at (11.4, 4.62) and extends to Y = −8.93. Its antenna zone ends at Y = 0.40 and the first carrier copper starts at 0.63. Support the overhang with dielectric material. Maintain 10 mm lateral metal clearance on both sides of the antenna. Keep batteries, coils, clips, wires, foil and screws clear above and below it.
- The [Qorvo layout guide, §7.1](https://download.mikroe.com/documents/datasheets/DWM3001C_datasheet.pdf#page=16) allows the antenna to project beyond the carrier. R5 sacrifices the larger ground-plane margins suggested for severe multipath. Test both UWB channels, packet loss, BLE range and directional error with the worn tag rotated, including corridors and crowds. Compare with R1 before deployment.
- Seven front and 37 rear footprints share four layers. The outer layers carry signals and ground. In1 carries GND and In2 carries 3.0 V. Minimum track 0.15 mm, clearance 0.125 mm, normal vias 0.45/0.20 mm. Confirm the 1.0 mm stack and drill tolerances with the fabricator. Use standard tented vias. Review stencil coverage at U2, double-sided reflow and support under the projecting antenna. Verify effective capacitance after DC bias for C2–C6 and C9.
- R5 retains the [ST25DV04KC](https://www.st.com/resource/en/datasheet/st25dv04kc.pdf) in TSSOP-8, uses 0402 passives where practical and retains solder lands for the wire pairs. Secure and insulate leads independently of the pads. See the [front copper](review/Tag-routed.svg) and [mirrored rear copper](review/Tag-rear.svg). There are no mounting holes or reverse-polarity protection.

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

The [LinkCom U05QR-6065 specification, §9.1](https://www.linkcom.com.tw/data/goods/spec/file/1748400186792687761.pdf#page=8) calls for at least 4.5 mm from the receiver to other metal and 3.0–4.5 mm between transmitter and receiver coil surfaces. R5 reserves 5.55 mm to the pouch including a provisional 0.8 mm growth allowance and 0.25 mm placement margin. Confirm growth with the cell supplier. Keep conductive hardware and wiring out of the required gap. Confirm the 2.0 mm receiver allocation, face orientation and lead exits against samples. Design the case and dock together.

The [Molex 1462360151](https://www.molex.com/en-us/products/part-detail/1462360151) loop is 2.10 µH nominal. At 13.56 MHz the total capacitance is about 65.6 pF. Start with C13 = 33 pF C0G, 28.5 pF from the IC and about 4.1 pF for parasitics. Tune with the cover and battery installed using [ST AN2972](https://www.st.com/resource/en/application_note/an2972-how-to-design-an-antenna-for-dynamic-nfc-tags-stmicroelectronics.pdf). The two coils overlap in projection on opposite faces. Check interference, heating and phone access unpowered and charging. Vent the pressure port at (2.12, 15.05) to the side. Provide a plunger at (11.25, 21.55) and three light windows.

## Charger

- Use a protected [LiPol LP502522 300 mAh pack](https://www.lipobattery.us/wp-content/uploads/2021/03/LP502522-300mAh-JST-ACHR-02V-S.pdf) or a verified equivalent. The drawing shows a JST harness outside the pack dimensions. Request short insulated factory leads. Do not solder to pouch tabs. Verify polarity, lead exits, insulation and swelling before fitting the case.

- The [BQ25170 data sheet, §§6.5 and 7.3](https://www.ti.com/lit/ds/symlink/bq25170.pdf) gives ICHG = KISET / R1. At 300 AΩ / 5,000 Ω this is **60.0 mA** or 0.20C. R2 remains 27 kΩ for 4.20 V. The pack lists 60 mA standard and 150 mA maximum.
- The [Vishay PNM0402E5001BST1](https://www.digikey.com/en/products/detail/vishay-dale-thin-film/PNM0402E5001BST1/4341869) has a [25 ppm/K temperature coefficient](https://www.vishay.com/docs/60057/pnm.pdf). Confirm lead time. Preserve 5.00 kΩ ±0.1% in the same 0402 package if a substitute is qualified. With the IC gain range of 270–330 AΩ, charger output can be 53.95–66.07 mA before resistor drift. A hard ceiling of 60 mA would require a lower nominal target.
- Nominal precharge is 12 mA and termination is 6 mA. The system shares OUT. In firmware, idle the radios, NFC and indicators while recovering a deeply discharged pack or approaching termination. Sustained load can starve the pack or keep total current above termination. Check the 30-minute nominal precharge and 10-hour fast-charge timers under actual Qi coupling. Five hours is the ideal constant-current equivalent only.
- The pack PCM remains required. The 4.20 V charger has a full-junction-range upper bound of 4.2336 V. The PCM's lowest stated overcharge detection is 4.225 V. This 8.6 mV overlap could trigger a premature disconnect at a tolerance corner. Confirm the actual pack and charger combination over the intended temperatures. The lower charge current does not resolve that separate voltage overlap.

## 3.0 V supply

[TI TPS78330DDCR](https://www.ti.com/product/TPS783/part-details/TPS78330DDCR) supplies up to 150 mA under its specified conditions. [TI §§6.5, 7.1 and 8.2.1.1](https://www.ti.com/lit/ds/symlink/tps783.pdf#page=11) specify a ceramic output of at least 1 µF effective with ESR below 1 Ω. The previous [TPS7A02](https://www.ti.com/lit/ds/symlink/tps7a02.pdf#page=5) limited effective output capacitance to 22 µF. The carrier has 21.3 µF nominal, with 0.2 µF more on switched NFC and additional unquantified module capacitance. The TPS783 removes that upper-bound constraint. Total capacitance still affects startup and inrush.

- Use [TDK C1608X7R1C105K080AC](https://product.tdk.com/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c1608x7r1c105k080ac.pdf) for C5, 1 µF 16 V X7R 0603, and [TDK C2012X7R1A106K125AC](https://product.tdk.com/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c2012x7r1a106k125ac.pdf) for C6 and C2, 10 µF 10 V X7R 0805. C5 is shared with U7. C6 has a direct copper path to U3.5. C2 is near the radio. Both regulator returns have their own vias to GND.
- Verify the local capacitors at actual bias, temperature and age. C5 needs at least 0.1 µF and C6 should stay above 1 µF. In an illustrative case with 30% retained after bias and age, minus 10% tolerance and minus 15% temperature deviation applied successively, these give 0.230 and 2.295 µF. These are sensitivity calculations. Verify lot-specific performance, ESR and mounting.
- TI's ±3% DC accuracy applies with input ≥3.5 V at 100 µA through 150 mA over the specified temperature range. Check light sleep and the end of discharge separately. The 250 mV maximum dropout figure at 150 mA cannot establish the radio voltage during a burst.
- [Qorvo DWM3001C Table 4 and current data, p. 8](https://www.farnell.com/datasheets/4509029.pdf#page=8) give a 2.5–3.6 V operating supply and about 40/45 mA typical TX/RX for channel 5/9. These values do not bound total peak draw. Measure the complete rail with RF, MCU, NFC and LEDs under worst intended concurrency. See the [test plan](checks/Verification.md).

## Twelve-month estimate

The existing schedule assumption is one report per 2.5 s while moving for 8 h on 260 days and one per 60 s otherwise. No deployed firmware rate was changed. Keeping 80% of 300 mAh usable, 5 mAh for service and 100 µC per report gives 3,396,000 reports. Adding the typical no-load regulator difference of 0.395 µA to the prior 15 µA base adds 3.46 mAh per year.

| Estimated use in one year | mAh |
|---|---:|
| Base including regulator change | 134.86 |
| Reports | 94.33 |
| Service | 5.00 |
| Total | 234.19 |
| Remaining from 240 usable | 5.81 |

This estimate leaves little margin. The model allows 106.16 µC per report with the assumed base. Measure whole-pack sleep current, radio event charge, battery retention and usable capacity to system cutoff. Include the protection circuit, Qi receiver leakage, Bluetooth, sensor and indicators in the measured base or events. Do not count the regulator twice. The 12-month target remains unproven.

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

KiCad 10.0.9 returned zero ERC, DRC, unconnected or parity findings on each project. All 169 assignments and 44 locations match R4. The flex allowance clears the populated board by 0.633 mm nominal and 0.324 mm with 0.25 mm lateral expansion each side and 0.20 mm toward the PCB. Check the final cell, adhesive, leads, strain relief and case tolerances.

The design is ready for prototype review. It still needs supplier footprint and assembly review, mechanical fit and drop checks, charger and battery qualification, antenna tuning, firmware and on-body tests. These files do not authorize a production build.

