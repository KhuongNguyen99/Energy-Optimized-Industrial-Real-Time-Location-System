# PoE AoA Anchor R1

Editable, fully routed **prototype carrier**, 110 x 112 mm, four copper layers, for the genuine **Qorvo QM33120WEVB with JL359 dual antenna** and **Olimex ESP32-POE-ISO Rev N / ESP32-WROOM**. Both complete purchased modules are required. The bare carrier has no UWB transceiver, MCU, Ethernet PHY or PoE converter populated until these modules are installed. Do not substitute the single-antenna QM33110WEVB or non-isolated ESP32-POE.

Open `KiCad/PoE-AoA-Anchor-R1.kicad_pro`. The schematic, PCB, custom symbols, all used footprints and generator are local and editable. `exports/Anchor-schematic.pdf` is the circuit review; `exports/Anchor-routed.svg` shows actual routed copper. `exports/Anchor-assembly.svg` shows module envelopes; **Qorvo outer dimensions and antenna envelope are estimated**, while Arduino socket geometry is defined by the KiCad stock UNO R3 footprint. This is a prototype design release, not a claim of completed physical RF or throughput validation.

## Verified design checks

KiCad 10.0.9 reports **0 ERC violations, 0 DRC violations, 0 unconnected items and 0 schematic parity issues**. The physical-engineering `board.py verify` independently reran these checks and returned `pass`; see `reports/R1-review/manifest.json`. There are no ERC/DRC exclusions. The PCB contains 148 track segments and 16 vias. These checks verify the carrier under its saved design rules, not correctness inside purchased modules or physical assembly fit. The two STEP models linked into the native footprints are concept envelopes, not manufacturer component models.

Stack: F.Cu signals, In1.Cu continuous GND, In2.Cu 3.3 V, B.Cu signals; nominal 1.6 mm FR4. Track width >=0.25 mm, clearance >=0.20 mm, vias 0.60/0.30 mm, header drills 1.00 mm, four 3.2 mm NPTH holes. Local copper fill ends at x=102 mm, ahead of the antenna-facing edge. The placed revision is retained separately. No carrier RF traces are present; Qorvo owns RF matching and antenna connections.

## Assembly

1. Order one QM33120WDK1 kit per anchor: it contains one QM33120WEVB and one JL359. The other board/antenna in that kit is not this anchor's radio. The guide states the daughter boards/antennas are not separately orderable. Stock status is not a design guarantee.
2. Fit M1 with the **WROOM** variant of ESP32-POE-ISO using its two 1x10 EXT headers, board top upward. The footprint was derived directly from the manufacturer's Rev N native PCB. Carrier M1 pads 1–10 mean EXT1 pins 1–10; pads 11–20 mean EXT2 pins 1–10. EXT1/EXT2 rows are 25.40 mm apart, 2.54 mm pitch. M1's RJ45 faces the bottom carrier edge; micro USB remains accessible from the left.
3. Fit M2 on two 1x8, one 1x6 and one 1x10 Arduino sockets. M2 is rotated 180 degrees in the carrier PCB so its SMA/dual antenna end extends to the right beyond the carrier. Match the standard Arduino POWER/Analog/DigLo/DigH groups, **not** Qorvo header pin numbers to the carrier's combined 1–32 numbering. Inspect the purchased revision before mating. Use at least 8.51 mm socket body height; an unpaired optional COMMS header must not touch the carrier. Confirm installed underside component/pin clearance.
4. Fit the **JL359 dual antenna** in the manufacturer's orientation, with both RF connectors attached. Preserve its matched geometry and do not interchange with two arbitrary separate antennas. Carrier right-side envelope extends beyond the PCB intentionally. Verify the received module dimensions, SMA position, full antenna projection and adjacent-metal clearance before machining an enclosure.
5. M2 power: close J1/J2/J3 current links. Keep J11/J13 in **DC/DC**. Move J15 to **EXT, pins 1–2** so VDD1 uses the host 3.3 V rail; both 5 V and 3.3 V carrier supplies are present. The Qorvo schematic shows J15 pin 1=3V3_External, pin 2=VDD1_supply, pin 3=internal LDO.
6. Keep the Qorvo default crystal configuration: R3 open, R4/R5 fitted, J17 open; R14 fitted and R15 open. Do not select an unfitted TCXO. Preserve J21/J25 open and J22/J23/J24/J26/J32/J33 closed. D1/TCXO_EN is intentionally not driven on the carrier.
7. Do not install a microSD card in M1: SPI shares its interface pins. Do not attach a battery during PoE power-budget testing. Use nylon hardware and verify vertical clearance from the PoE primary side. The carrier connects only the isolated secondary rails; RJ45 shielding and PoE primary copper remain on Olimex.

Socket and module-header parts are in `Assembly-BOM.csv`, in addition to the carrier circuit `BOM.csv`. Samtec -03 tails are long; trim protruding carrier tails to an appropriate assembled length. Do not change socket body height. Mechanical supports must not bear against module components.

## Firmware pinout

| Signal | Olimex ESP32 | Carrier M1 pad | Qorvo shield signal | Carrier M2 pad |
|---|---:|---:|---|---:|
| Clock | GPIO14 | 19 / EXT2-9 | D13 / SPICLK_Ext | 28 |
| Host MOSI | GPIO13 | 20 / EXT2-10 | **D12 / SPICDI_Ext** | 27 |
| Host MISO | GPIO15 | 18 / EXT2-8 | **D11 / SPICDO_Ext** | 26 |
| Chip select, active low | GPIO5 | 10 / EXT1-10 | D10 / SPICSn_Ext | 25 |
| IRQ, active high | GPIO16, configured input | 17 / EXT2-7 | D8 / IRQ | 23 |
| Wakeup | GPIO32 | 16 / EXT2-6 | D9 / Wakeup | 24 |
| Reset, open drain only | GPIO33 | 15 / EXT2-5 | D7 / RESET | 22 |
| 3.3 V | EXT1-2 | 2 | POWER 3V3 | 4 |
| 5 V | EXT1-1 | 1 | POWER 5V | 5 |
| Ground | EXT1-3 | 3 | POWER GND and DigH GND | 6,7,29 |

**Qorvo D11/D12 are reversed from ordinary Arduino SPI names in the published schematic.** The circuit follows the radio's CDI/CDO direction, not the usual Arduino MOSI/MISO convention. Confirm device-ID reads at low SPI frequency on first power. R1–R3 are 33 ohm host-side series options; the Qorvo shield already has 49.9 ohm series resistors. Start slow (<=2 MHz) and validate waveform/setup/hold before raising SPI rate. GPIO5 has a 10k carrier CS pull-up; wake has 100k pull-down. GPIO15 is a boot strap, so confirm MISO remains high impedance while CS is high through reset. GPIO33 must only pull RESET low or release it; never drive RESET high. GPIO16 is available only on the required WROOM variant and has the module's 2.2 kΩ UEXT pull-up R31 (1.50 mA when IRQ is held low). Confirm a valid low level and IRQ operation after wake. GPIO13 also has a 2.2 kΩ pull-up R35 and GPIO5 has an additional 10 kΩ pull-up R36. Leave R42 unpopulated on M1 so GPIO33 stays separate from GPIO16. GPI35 is intentionally unused because the module connects it to battery measurement through an RC network. GPIO4 is unused because the UEXT TX pull-up would defeat the intended weak wake pull-down. UEXT itself is not mated or used.

M1 Ethernet retains its native PHY pin map and 50 MHz clock configuration. USB programming/autoboot and reset live on M1. Carrier SW1 resets the ESP32; SW2 resets the UWB radio. D1 indicates 3.3 V power; the Qorvo board provides RX/TX LEDs and Olimex provides Ethernet link/activity indication. TP1–TP7 are respectively GND, 3V3, 5V, IRQ, MISO, RESET, WAKE. Other module pins are intentionally unused, not deleted.

## Directional tracking and 1,000 transmit-only tags

This is the hardware platform for **TDoA reception plus PDoA/AoA measurements**. DWM3001C tags must transmit a common compatible channel, preamble, SFD, data rate and STS frame configuration. A legacy blink with no suitable STS does not become a directional measurement merely by changing the anchor radio. Select an established Qorvo PDoA mode and supported STS format, provision keys/counters using the supported SDK, validate the per-tag receive association, and calibrate antenna delay and PDoA offset. No proprietary implementation, security analysis or custom cryptography is included.

Firmware must be ported to ESP32. Qorvo's supplied evaluation application targets nRF52840 DK; it does not run unchanged on Olimex. Continuous RX, interrupt latency, timestamp extraction, PDoA quality checks, queued Ethernet transport and recovery need development and stress tests. Raw packet time-of-arrival is generated by the QM33120W, not by ESP32 GPIO timing.

Assume **over-air synchronization among anchors** with a reference anchor and timestamp/skew estimation. Ethernet transports measurements; ordinary Ethernet/NTP timestamps do not provide the radio-clock synchronization required by TDoA. Sync transmissions create receive gaps on this half-duplex radio and must be budgeted. A hardware SYNC pin remains unused and is accessible on the purchased shield; this revision does not implement precision wired synchronization.

At 1,000 tags and 2 Hz there are 2,000 packets/s in a single collision domain. Every 100 microseconds of on-air packet time consumes 20% nominal channel airtime before collisions, sync traffic and processing overhead. Transmit-only tags cannot receive scheduling or STS resynchronization commands. Design provisioning, sequence/counter handling and distributed randomized reporting accordingly. Multiple RF cells/channels may be necessary. **No 1,000-tag capacity or directional accuracy has been demonstrated by this PCB.**

## Power and release gates

Olimex publishes an isolated **2 W, 5 V / 400 mA** converter shared by its MCU, PHY and external circuitry. It is not a 400 mA radio-only allowance. Disable Wi-Fi/BLE and avoid battery charging. Measure worst-case total power, 3.3 V ripple, start-up surge and temperature under continuous dual-antenna reception, maximum Ethernet traffic and sync transmission. Establish margin below the module rating; if insufficient, use a higher-power isolated module in a revised carrier. The existing board has not been tested under those conditions.

Before fabrication/volume release: verify purchased module revision and pin orientation, true shield outline and underside clearance, headers and standoff stack, radio SPI ID/reset/IRQ/wake, PoE startup/brownout/margin, packet capture under load, anchor clock synchronization, antenna/PDoA calibration, STS interoperability and the 1,000-tag collision budget. ERC/DRC passing does not close those gates. No manufacturing or firmware flashing has been performed.

## Sources and regeneration

- [Qorvo QM33120WDK1 official product/kit information](https://www.qorvo.com/products/ek/QM33120WDK1).
- Qorvo User Guide Rev B, pp. 2, 5, 8 and 10: saved as `inputs/Qorvo-guide.pdf`; [accessible manufacturer-document mirror](https://resources.ampheo.com/static/datasheets/qorvo-us-inc/qm33120wdk1.pdf). Page 10 connector schematic establishes CDI/CDO, reset, IRQ and wake. Page 8 establishes the rail selectors. This is the primary circuit source, rather than search-result OCR.
- [Olimex module specifications](https://www.olimex.com/Products/IoT/ESP32/ESP32-POE-ISO/) and [Rev N official native CAD](https://github.com/OLIMEX/ESP32-POE-ISO/tree/master/HARDWARE/ESP32-PoE-ISO-Rev.N). The schematic and PCB source are saved in `inputs/`; header pad coordinates and net names were read from the native PCB.
- [QM33120W product and supported location modes](https://www.qorvo.com/products/p/QM33120W); [datasheet Rev D p.17, PDoA/STS conditions](https://cdn.promelec.ru/upload/grab/datasheet.lcsc.com/lcsc/2512231651_Qorvo-QM33120WTR13_C18212631.pdf).
- [Samtec SSQ socket drawing](https://suddendocs.samtec.com/prints/ssq-mkt.pdf), 2.54 mm pitch, 8.51 mm body.
- Arduino pad coordinates come from KiCad 10's `Module:Arduino_UNO_R3`. The Qorvo guide specifies Arduino shield format; the outer Qorvo envelope is explicitly estimated from the guide photo.

Run `design/build_anchor.py` with the KiCad 10 bundled Python. The generator rebuilds this project and the local footprints, exports a native netlist, places parts, runs the conservative router and fills inner copper planes. `design/router.cpp` requires the installed Microsoft C++ compiler to rebuild; it builds locally on first use when the executable is absent. Native CLI verification and export must be repeated after regeneration. `reports/R1-review/manifest.json` captures the verified source hashes.
