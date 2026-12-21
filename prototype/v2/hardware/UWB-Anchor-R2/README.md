# R2  /  Directional UWB anchor with isolated PoE

**Engineering prototype. Hold fabrication until the actual headers, shield and module clearances are checked.**
Use [the KiCad project](KiCad/PoE-AoA-Anchor-R2.kicad_pro), [schematic](exports/Anchor-schematic.pdf), [paper fit check](exports/Anchor-fit-1to1.pdf) and [concept view](exports/Anchor-concept.png).

R2 restores the custom carrier for an **Olimex ESP32-POE-ISO Rev N, WROOM** and the **QM33120WEVB plus JL359 dual antenna** from the Qorvo QM33120WDK1 kit. Both complete modules are required. Ethernet, the isolated PoE converter and the MCU live on M1. The QM33120W, matching network and dual RF connectors live on M2. Keep that RF path on the evaluation board. Neither a bare QM33120W nor the single-antenna QM33110WEVB fits this design. The R4 tag is unchanged.

## What changed

- R1's radio socket pattern was reflected for a face-up shield. R2 uses four top sockets checked against the independent Arduino Uno shield template. The POWER row is above DIGITAL with the SMA end on the right. All coordinates are in mm from the upper left looking down at the component side.
- R2 corrects SPI direction. The chip names CDO and CDI refer to the controller. Qorvo B7 accepts MOSI and A6 drives MISO. **Do not use the R1 assignments.**
- GPIO reassignment is mandatory in the anchor firmware. Use **GPIO32 for IRQ** with R7 to ground and **GPIO4 for WAKE** with R5 to ground. Olimex GPIO16 has a fitted 2.2 kΩ pull-up, unsuitable for the desired low idle state when the radio IRQ floats in sleep. The prior hand-wiring worksheet does not apply to R2.
- The 126 × 112 mm carrier is 16 mm wider than R1. A photo-based 100 × 54 mm shield estimate would overlap the host at the old placement. The board now leaves a nominal 6 mm lateral gap. The estimated assembly reaches x = 183 mm including JL359, 57 mm beyond the carrier. **Check the enclosure against the assembly, not just the PCB outline.**
- Short-tail SSQ sockets, dedicated copper keepouts, an IRQ pull-down, test labels on both sides, local bypass components and explicit signal routes replace the earlier arrangement.

## Electrical map

| Function | ESP32 | M1 pad / header | M2 pad / Qorvo header | Circuit |
| --- | --- | --- | --- | --- |
| 5 V | 5 V out | 1 / EXT1-1 | 5 / POWER-4 | C3, TP3 |
| 3.3 V | 3V3 out | 2 / EXT1-2 | 4 / POWER-5 | C1, C2, TP2 |
| Return | ground | 3 / EXT1-3 | 6, 7, 29 / POWER-3, POWER-2, DigH-7 | TP1 |
| SPI SCK | 14 | 19 / EXT2-9 | 28 / DigH-6 D13 | R1, 33 Ω |
| MOSI | 13 | 20 / EXT2-10 | 26 / DigH-4 D11 | R2, 33 Ω to SPICDO |
| MISO | 15 | 18 / EXT2-8 | 27 / DigH-5 D12 | SPICDI to host, TP5 |
| Active-low CS | 5 | 10 / EXT1-10 | 25 / DigH-3 D10 | R3, 33 Ω and R4, 10 kΩ up |
| Radio IRQ | 32 | 16 / EXT2-6 | 23 / DigH-1 D8 | Active high, R7 100 kΩ down, TP4 |
| Wake | 4 | 9 / EXT1-9 | 24 / DigH-2 D9 | Active high, R5 100 kΩ down, TP7 |
| Radio reset | 33 | 15 / EXT2-5 | 22 / DigLo-8 D7 | Open drain, SW2, TP6 |
| MCU reset | EN | 4 / EXT1-4 | — | SW1 |

See [all 32 shield pins](Radio-Pinout.csv). The Qorvo POWER header numbers run opposite to the carrier's combined M2 numbers. In particular **3.3 V is POWER-5**. The POWER reset position is unused. Only D7 resets the radio. D2 duplicates WAKE on the shield and has no carrier route. Drive GPIO33 **low or high impedance only**. Do not enable a reset pull-up or drive it high. M1's own R36 and carrier R4 give about 5 kΩ CS pull-up. Allow for the onboard bias on GPIO13 and GPIO15. Verify GPIO5 and GPIO15 strapping and CS high during power-up. Leave UEXT and microSD empty and confirm R42 is unpopulated.

## Fit and assembly

1. Print the [A4 fitting sheet](exports/Anchor-fit-1to1.pdf) at 100%. Measure both bars. With power disconnected, offer up the actual modules. Check the 25.4 mm spacing between EXT rows, 48.26 mm spacing between shield rows, 4.064 mm D7-to-D8 offset, tail lengths, connector sexes and 1.0 mm finished holes. Check exact shield revision, optional COMMS pins, bottom solder tails, Ethernet latch, USB access, cables, underside PoE clearances, mounting hardware and antenna support. Revise the layout if a check fails.
2. Use [BOM.csv](BOM.csv) for the carrier reference designators and [Assembly-BOM.csv](Assembly-BOM.csv) for modules, sockets and hardware. Count M1 and M2 once. TP pads and hole locations require no separate electronic components. The two M1 male strips are needed only if the correct downward pins are absent. M2 is assumed to have the factory downward pins. Check part availability before buying.
3. Fit passives first, including those underneath the modules. D1 cathode is pad 1, grounded. Fit the resets and six female strips on top. Inspect joints, check for shorts and trace all three supply connections, SPI and control with an unpowered continuity meter. TP3, TP4 and TP5 lie beneath the shield and can be probed from the back.
4. Seat M1 component-side up with the RJ45 toward the bottom. Fit M2 component-side up, SMA connectors on the right. Support the overhang mechanically. Use the orientation shown in Qorvo's guide for JL359. Qorvo recommends a 1 N·m torque wrench. Counterhold the connectors to keep torque off the board and headers.
5. On **M2**, close J1/J2/J3, set J11/J13 to DC/DC and J15 to **EXT 1–2** for VDD1 from the carrier. Confirm the selector and pin 1 against the physical revision before applying power. Retain the factory crystal links and leave the TCXO supply disabled. Keep the remaining solder bridges at the guide's defaults. M2 jumper and resistor numbers are local to that module.

## Electrical and deployment gates

- Use a compliant PoE source into the Olimex RJ45. No raw PoE is routed on the carrier. Never feed the test pads or apply a second supply there. Start with M1 alone and no battery or USB power. Check the unloaded rails, then disconnect power before fitting M2. Verify rail sequences, inrush, ripple, brownouts and temperature on repeated starts and under continuous receive plus Ethernet load.
- **Combined external load must stay within 1 W** on this ISO host. Measure both external currents, including the radio, LED and bias circuits. Require 5 × I5 + 3.3 × I3V3 ≤ 1 W with currents in amperes, I5 ≤ 0.20 A and I3V3 ≤ 0.33 A. For example 140 mA at 5 V and 60 mA at 3.3 V would draw 0.898 W. This example is illustrative. The 2 W converter also serves the host. Check total demand and transient margin on hardware. Reject the build if either limit is exceeded. The carrier keepouts do not establish safety certification.
- Start SPI at 1 MHz. Verify the device ID, pull-up states, interrupt clearing, wake, both resets, SD/UEXT sharing and Ethernet link. Check edges at the shield with a scope before increasing speed. R1–R3 allow series tuning in addition to the radio board's series components.
- Port the anchor firmware to this ESP32 pin map and the QM33120W driver. Verify compatible tag frames including STS for the selected PDoA mode. Calibrate angle against known bearings with the antenna installed. Establish anchor clock synchronization for TDoA independently of Ethernet message arrival. Check non-line-of-sight performance and crowded-zone packet loss before a 1,000-tag rollout. No firmware, RF range, capacity or service-life qualification is included.


## Native checks and regeneration

Nominal 1.6 mm FR-4, F.Cu and B.Cu signals, In1.Cu ground, In2.Cu 3.3 V, 0.25 mm minimum routed width, 0.20 mm design clearance, 0.60/0.30 mm vias, four 3.2 mm mounting holes. Confirm stack, drills and finished copper against the chosen fabricator. Copper SVGs use the same top-view coordinate system. They are inspection plots. Fabrication files have been withheld pending the fit check.

- [Physical Engineering and KiCad](reports/PE/manifest.json) recorded the native project hashes, ERC, DRC and schematic parity. No ignored checks or exclusions were used. [Independent audit](reports/contract.json) verifies the electrical map, fitted references, all 52 header coordinates, STEP pins, plane fills, keepouts and two deliberately injected wrong connections. The independent rebuild matched the pad and route inventories and passed native checks.
- [STEP inspection](reports/STEP/inventory.json) covers 142 solids. [Assembly STEP](exports/Anchor-concept.step) uses approximate module blocks and 11.05 mm / 9 mm nominal socket stacks for M1 / M2 respectively. Cables, enclosure, screw hardware, optional COMMS header and detailed module underside parts are omitted. The model gap is a bounding-box check only. Verify the physical stack before fabrication.
- To regenerate in a copy, use KiCad 10.0.9's bundled Python with the standard libraries and Arduino_Uno template installed on Windows. Run design/build_anchor.py, which rewrites the native project from design/shield.json, draw_anchor.py and router.py. Run KiCad CLI PCB DRC with --refill-zones --save-board --all-track-errors --schematic-parity. Regenerate the PDF, SVG, PNG and STEP exports. To change the module estimates, use Assembly/envelopes.py with cadquery-ocp and regenerate the board afterwards. Run design/fit_sheet.py with PyMuPDF.
- For fresh reports, use Physical Engineering 0.5.0-preview.3 scripts/board.py verify on the saved .kicad_pro with a new reports/PE directory. Run scripts/assembly_fit.py on an empty reports/STEP directory with --inspect-step exports/Anchor-concept.step, then run design/audit.py using the KiCad Python. The audit checks the native project hashes against the report. Any KiCad edits require new verification.

## Sources

- [Qorvo development kit](https://www.qorvo.com/products/ek/QM33120WDK1) and [saved guide](inputs/Qorvo-guide.pdf), especially pp. 2, 5 and 10 for mounting, jumpers and the shield schematic.
- [QM33120W datasheet, pp. 6–8](https://www.mouser.com/datasheet/2/412/QM33120_Data_Sheet-3106253.pdf#page=8) for radio-side signal directions and reset.
- [Olimex Rev N hardware](https://github.com/OLIMEX/ESP32-POE-ISO/tree/master/HARDWARE/ESP32-PoE-ISO-Rev.N), [saved schematic](inputs/ESP32-PoE-ISO_Rev_N.pdf), native PCB in inputs, and [ISO manual, p. 16](https://www.olimex.com/Products/IoT/ESP32/ESP32-POE-ISO/resources/ESP32-POE-user-manual.pdf#page=16) for the combined external rail limits.
- [Samtec short-tail socket](https://www.samtec.com/products/ssq-110-01-g-s) and [socket drawing](https://suddendocs.samtec.com/prints/ssq-mkt.pdf).


