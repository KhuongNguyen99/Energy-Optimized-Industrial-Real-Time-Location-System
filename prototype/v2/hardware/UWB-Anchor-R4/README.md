# R4  /  High-density directional UWB receiver with isolated PoE

**Prototype for qualification. Keep fabrication on hold pending the physical fit check.** The anchor design targets 5,000 registered tags across the facility and up to 1,000 together. No field capacity, battery life or positioning accuracy has been certified.

[One-page review](exports/Anchor-R4-review.pdf) · [KiCad](KiCad/PoE-AoA-Anchor-R4.kicad_pro) · [Schematic](exports/Anchor-schematic.pdf) · [Fit template](exports/Anchor-fit-1to1.pdf) · [3D assembly](exports/Anchor-concept.step) · [Model results](../../firmware/UWB-Anchor-R4/analysis/Results.md) · [Acceptance checks](Verification.md)

R4 retains the **Olimex ESP32-POE-ISO Rev N WROOM** and the **Qorvo QM33120WEVB with JL359** from the QM33120WDK1 kit. Each carrier uses one complete host and one complete radio shield. Each receiver listens to one channel at a time. The two antenna ports measure phase on the same received packet. The custom board routes low-voltage power, SPI, control and test connections. The modules retain the PoE primary, PHY, MCU and both antenna feeds.

## Two-layer routing

The **126 × 112 × 1.6 mm** carrier retains the R3 outline, four M3 holes, both module positions, all 52 header positions, two resets, status LED, seven test points and every passive. Its mounting geometry and connector directions are unchanged. Allow for the estimated 37 mm antenna overhang on the right. The application keeps its existing packet format, pins, queues and operating assumptions.

The clock, data, chip select, IRQ and WAKE routes stay on F.Cu. The ground fill on B.Cu provides a connected return under these routes. The 3.3 V trunk, short 5 V bridge and reset/enable lines also use B.Cu away from this bus. The top ground pour and return vias connect the two faces. There are no inner layers or vias in pads. The 67 plated terminals have openings in both solder masks, matching the corrected R3 quote. Normal vias are tented. The radio, antenna and isolated power sections retain their carrier clearance areas.

| Routed net | R3 mm | R4 mm | R4 signal vias |
| --- | ---: | ---: | ---: |
| SCK | 27.109 | 24.473 | 0 |
| MOSI | 22.047 | 32.097 | 0 |
| MISO | 30.151 | 30.151 | 0 |
| Chip select | 51.916 | 69.751 | 0 |
| IRQ | 25.590 | 25.590 | 0 |
| WAKE | 50.631 | 81.896 | 0 |

[Lengths](reports/lengths.csv) include branches and both sides of series resistors. They exclude headers, resistor bodies and module traces. The longer MOSI, CS and WAKE paths let the bus cross the shield header without signal layer changes. The 0.25 mm WAKE trace passes between the pads of resistor R3. Inspect the solder mask and the 0.245 mm nominal clearances beside the shield header routes during fabrication review. The [ground check](reports/return-check/latest/return_plane_report.md) shows local voids at through-hole terminals. The interior of each examined trace has ground below its full nominal width. This geometric check cannot determine timing margin or impedance. Measure SPI waveforms on assembled hardware before increasing the clock.

**Quote scope for five carriers.** Per board, fit the 13 top SMT parts, six female socket strips and two switches. The two module designators in KiCad represent socket interfaces. Supply the complete Olimex board, radio shield, antenna, mating male headers and mounting hardware separately. The production hold includes physical module fit, power measurements, timing and RF checks.

[Gerbers and drill files](RFQ/R4-Gerbers.zip) · [Board assembly BOM](RFQ/R4-BOM.xlsx) · [Placements](RFQ/R4-Centroids.zip) · [Assembly maps](RFQ/R4-Notes.zip) · [CAM checks](reports/CAM.json)

## Two operating cases

**Existing bench.** The R5 tag hardware and existing tag firmware have not been edited. Current U2 packets carry one of two tag IDs and have STS disabled. R4 defaults to channel 5 reception of that format. It reports timestamps and motion. Direction and 5,000 distinct identities require compatible tag transmissions. No anchor firmware can infer a missing identity or recover phase information from an incompatible packet.

**Fleet design.** The earlier tag battery estimate uses a 2.5 s active interval and 60 s idle interval. That produces 400 attempted reports/s for 1,000 active tags and 2,000/s for 5,000. The actual bench firmware uses 2 Hz while moving. The future U3 profile, synchronized slots and dual-channel assignments would require separate tag provisioning and firmware changes. They remain proposals. No estimates from the original 12-month calculation cover those extra listening and session costs.

## Recommended crowded-zone qualification

1. Begin with four surveyed, geometrically separated receiver positions. If testing the future two-channel plan, use one R4 per channel at each position, eight boards in total. Include a separate, compatible timing transmitter on each channel. The included R4 application is a receiver. An existing A1 U2 reference can be used for the channel 5 bench only. The directional trial needs matching U3, STS and channel-specific reference transmissions. All receivers participating in a fix must observe a common timing source. Plan reference coverage and synchronization across the entire facility before sizing a deployment.
2. For the 5,000-row [proposed admission map](../../firmware/UWB-Anchor-R4/host/proposed-5000.csv), alternate channels 5 and 9, 2,500 tag IDs per channel. Reserve 100 transmission opportunities per 100 ms per channel, spaced 950 µs apart. At 0.4 Hz all 5,000 identities have a distinct channel and time slot. Moving tags keep their assignment between areas. The plan covers up to 1,000 tags in one area in any local mix without assuming perfect RF isolation. The nominal 2.5 s cycle has no spare assignments. See the [timing budget](../../firmware/UWB-Anchor-R4/host/README.md) for guard, rearm, drift, and loss-of-sync assumptions.
3. The [RF simulation](../../firmware/UWB-Anchor-R4/analysis/README.md) estimates that only **40.63%** of randomly timed 1,000-tag reports would yield usable timing at three of four listeners, assuming a 32-byte STS128 packet, 5% independent link loss and unprotected 10 Hz timing marks. The equivalent all-5,000-audible case gives **1.53%**. Nearby tags can be blocked at several receivers simultaneously. Adding Ethernet bandwidth cannot repair these losses.
4. Assuming successful coordination removes overlaps and the same independent 5% loss applies to each clean reception, three usable observations are available for **89.99% with four listeners**, **97.68% with five**, or **99.51% with six** per channel. Test six useful positions per channel in high-demand zones if the service target requires it. These [analytical estimates](../../firmware/UWB-Anchor-R4/analysis/scheduled-diversity.csv) exclude common shadowing, geometry, phase quality failures, reference outages and processing gaps. They are not measured location delivery rates. Each figure describes a fraction of attempted reports, not a fraction of people tracked.
5. Measure site coverage with the installed antennas. An R4 pair at the same position counts as one geometric position for a tag. A facility-wide anchor quantity cannot be inferred from headcount. Survey entrances, intersections, queues and adjacent floors with people present.

## Software and evidence

- [Firmware core](../../firmware/UWB-Anchor-R4/firmware/README.md) provides 32-bit IDs, independent sequences, 40-bit timestamps, a 1,024-record queue and binary UDP batches of up to 29 records. At 410 total records/s a previously empty queue gives 2.50 s of theoretical buffering. At 2,010/s it gives 0.51 s. Overflow is counted. This queue only protects records already captured.
- [Radio adapter](../../firmware/UWB-Anchor-R4/radio/README.md) uses the QM33120W driver interface and explicit phase validity. [Application](../../firmware/UWB-Anchor-R4/app/README.md) covers ESP32 configuration, PHY startup and fault reporting. The directional build requires a matching provisioned session and vendor component. No target binary or secret material is supplied.
- [Collector and tests](../../firmware/UWB-Anchor-R4/host/README.md) include a UDP decoder, reference bracketing and fault fixtures. Offline tests cover the queue, packetizer, decoder and timestamp wrap. No complete localization server or calibrated direction solver is included.
- [R5 tag baseline](reports/R5-unchanged.csv) records the hashes checked against the original workspace. No flashing, purchasing or fabrication was performed.


## Electrical map

| Function | ESP32 | M1 pad / header | M2 pad / Qorvo header | Circuit |
| --- | --- | --- | --- | --- |
| 5 V | 5 V out | 1 / EXT1-1 | 5 / POWER-4 | C3, C5, TP3 |
| 3.3 V | 3V3 out | 2 / EXT1-2 | 4 / POWER-5 | C1, C2, C4, TP2 |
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
3. Fit passives first, including those underneath the modules. D1 cathode is pad 1, grounded. Fit the resets and six female strips on top. Inspect joints, check for shorts and trace all three supply connections, SPI and control with an unpowered continuity meter. TP2 and TP3 lie beneath the shield. Use the back for access. TP7 is beneath the host.
4. Seat M1 component-side up with the RJ45 toward the right. Fit M2 component-side up, SMA connectors on the right. Support the overhang mechanically. Use the orientation shown in Qorvo's guide for JL359. Qorvo recommends a 1 N·m torque wrench. Counterhold the connectors to keep torque off the board and headers.
5. On **M2**, close J1/J2/J3, set J11/J13 to DC/DC and J15 to **EXT 1–2** for VDD1 from the carrier. Confirm the selector and pin 1 against the physical revision before applying power. Retain the factory crystal links and leave the TCXO supply disabled. Keep the remaining solder bridges at the guide's defaults. M2 jumper and resistor numbers are local to that module.

## Electrical and deployment gates

- Use a compliant PoE source into the Olimex RJ45. No raw PoE is routed on the carrier. Never feed the test pads or apply a second supply there. Start with M1 alone and no battery or USB power. Check the unloaded rails, then disconnect power before fitting M2. Verify rail sequences, inrush, ripple, brownouts and temperature on repeated starts and under continuous receive plus Ethernet load.
- **Combined external load must stay within 1 W** on this ISO host. Measure both external currents, including the radio, LED and bias circuits. Require 5 × I5 + 3.3 × I3V3 ≤ 1 W with currents in amperes, I5 ≤ 0.20 A and I3V3 ≤ 0.33 A. For example 140 mA at 5 V and 60 mA at 3.3 V would draw 0.898 W. This example is illustrative. The 2 W converter also serves the host. Check total demand and transient margin on hardware. Reject the build if either limit is exceeded. The carrier keepouts do not establish safety certification.
- Start SPI at 1 MHz. Verify the device ID, pull-up states, interrupt clearing, wake, both resets, SD/UEXT sharing and Ethernet link. Check edges at the shield with a scope before increasing speed. R1–R3 allow series tuning in addition to the radio board's series components.
- Integrate and link the receiver with the matching ESP32-compatible QM33120W driver. Verify compatible tag frames including STS for the selected PDoA mode. Calibrate angle against known bearings with the antenna installed. Establish anchor clock synchronization for TDoA independently of Ethernet message arrival. Check non-line-of-sight performance and crowded-zone packet loss before a crowded-zone trial. Firmware, RF range, capacity and service life still require hardware qualification.


## Native checks and regeneration

Nominal 1.6 mm FR-4, F.Cu signals with GND fill on both faces and selected rear power and control traces, 0.25 mm minimum routed width, 0.20 mm design clearance, 0.60/0.30 mm vias, four 3.2 mm mounting holes. Confirm stack, drills and finished copper against the chosen fabricator. Copper SVGs use the same top-view coordinate system. They are inspection plots. Separate manufacturing files are for quotation only.

- [Physical Engineering and KiCad](reports/PE/manifest.json) recorded the native project hashes, ERC, DRC and schematic parity. No ignored checks or exclusions were used. [Independent audit](reports/contract.json) verifies the electrical map, fitted references, all 52 header coordinates, STEP pins, plane fills, keepouts and two deliberately injected wrong connections. The [independent rebuild](reports/rebuild.json) matched the pad and route inventories and passed native checks.
- [STEP inspection](reports/STEP/inventory.json) covers 144 solids. [Assembly STEP](exports/Anchor-concept.step) uses approximate module blocks and 11.05 mm / 9 mm nominal socket stacks for M1 / M2 respectively. Cables, enclosure, screw hardware, optional COMMS header and detailed module underside parts are omitted. The model gap is a bounding-box check only. Verify the physical stack before fabrication.
- To regenerate in a copy, use KiCad 10.0.9's bundled Python with the standard libraries and Arduino_Uno template installed on Windows. Run design/build_anchor.py, which rewrites the native project from design/shield.json, draw_anchor.py and router.py. The generator normalizes PTH mask layers and runs KiCad CLI DRC with --refill-zones --save-board --all-track-errors --schematic-parity. Recheck both masks after saving through other tools. Regenerate the PDF, SVG, PNG and STEP exports. To change the module estimates, use Assembly/envelopes.py with cadquery-ocp and regenerate the board afterwards. Run design/fit_sheet.py with PyMuPDF.
- For fresh reports, use Physical Engineering 0.5.0-preview.3 scripts/board.py verify on the saved .kicad_pro with a new reports/PE directory. Run scripts/assembly_fit.py on an empty reports/STEP directory with --inspect-step exports/Anchor-concept.step, then run design/audit.py using the KiCad Python. The audit checks the native project hashes against the report. Any KiCad edits require new verification.

## Sources

- [Texas Instruments high-speed layout guidance, p. 9](https://www.ti.com/lit/an/scaa082a/scaa082a.pdf#page=9) explains how breaks in a reference plane affect return currents.

- [Qorvo development kit](https://www.qorvo.com/products/ek/QM33120WDK1) and [saved guide](inputs/Qorvo-guide.pdf), especially pp. 2, 5 and 10 for mounting, jumpers and the shield schematic.
- [QM33120W datasheet, pp. 6–8](https://www.mouser.com/datasheet/2/412/QM33120_Data_Sheet-3106253.pdf#page=8) for radio-side signal directions and reset.
- [Olimex Rev N hardware](https://github.com/OLIMEX/ESP32-POE-ISO/tree/master/HARDWARE/ESP32-PoE-ISO-Rev.N), [saved schematic](inputs/ESP32-PoE-ISO_Rev_N.pdf), native PCB in inputs, and [ISO manual, p. 16](https://www.olimex.com/Products/IoT/ESP32/ESP32-POE-ISO/resources/ESP32-POE-user-manual.pdf#page=16) for the combined external rail limits.
- [Samtec short-tail socket](https://www.samtec.com/products/ssq-110-01-g-s) and [socket drawing](https://suddendocs.samtec.com/prints/ssq-mkt.pdf).


