# R4 release and field qualification

**Disposition — reviewed prototype. Fabrication and field deployment remain open.** No physical module was measured. The field tests below are proposed acceptance work. The project makes no claim of 5,000-tag field performance or 12 months of tag life.

## Completed digital checks

| Evidence | Result | Boundary |
| --- | --- | --- |
| [KiCad native verification](reports/PE/manifest.json) | KiCad 10.0.9, zero ERC/DRC violations, no unconnected items, no parity discrepancies, no ignored checks | Checks the saved schematic, copper and project settings |
| [Independent contract](reports/contract.json) | 28 references, 15 connected nets, 52 socket positions, 115 segments and 36 vias, two GND pours, 67 through-hole mask openings per face, zero vias in pads | Compared to Olimex native Rev N PCB and a separate Uno shield template. Two deliberately wrong net maps rejected |
| [Assembly inspection](reports/STEP/inventory.json) | 144 solids, 52 modeled header pins aligned, nearest intermodule box distance 15.007 mm and minimum component to module box distance 1.87 mm | Approximate module geometry, 11.05 and 9 mm stack assumptions, no case, plugs, COMMS header or screws |
| [Route lengths](reports/lengths.csv) | SCK 24.473 mm, MOSI 32.097 mm, MISO 30.151 mm | Planar copper on carrier only |
| [Rebuild in separate directory](reports/rebuild.json) | Identical pad and routing inventories, native checks clean | Rebuild used the packaged model blocks |
| [Software tests](reports/native-tests.log) | Native optimized and sanitized C, simulated radio, Python packet and capacity tests, real loopback capture | Synthetic arrivals with no RF receiver, network switch or ESP32 execution |
| [Xtensa object check](reports/software/local-checks.log) | GCC 14.2.0 compiled six source files against IDF 5.5.4 headers and a separate directional entry object. Default object set passed relocatable linking | External symbols remain unresolved, including the QM33120W driver and IDF runtime. No flash binary. The final directional configuration needs the site session provider |
| [RF sensitivity](../../firmware/UWB-Anchor-R4/analysis/Results.md) | Simulated 1,000 and 5,000 offered tag loads, simultaneous starts and mixed motion | No airtime, current, position or rearm timing was measured on devices |

## Two-layer verification

The [independent return-plane audit](reports/return-check/independent-review.md) uses the filled bottom copper of the saved KiCad file. The nine evaluated nets retain ground under their routed interiors at nominal width. The through-hole terminal clearances interrupt the ground at pad approaches. The checker detects a deliberate 0.40 mm slot. The full geometry and coordinates are in the [results](reports/return-check/latest/return_plane_report.md). Connector return inductance, manufacturing registration, crosstalk and RF interference require prototype measurements.

The R3 and R4 pad and part inventories match byte for byte. The [R3 anchor](reports/R3-unchanged.csv) and [R5 tag](reports/R5-unchanged.csv) manifests record unchanged SHA-256 digests for the designs, archives and quotation files, excluding dependency caches and installed packages. The [software report](reports/software/README.md) documents the source comparison and test boundaries.

Run `python design/check_rfq.py` to check the exact [quotation attachments](RFQ) against the [export manifest](reports/fab.json) and pad data. The [independent check](reports/CAM.json) compares mask, paste and drill positions and matches assembly references. Its deliberate wrong-position fixture must fail.

## Before the first board order

1. Match the PCB revision and every header against actual parts. Confirm nose direction, socket insertion and pin lengths with the [printed template](exports/Anchor-fit-1to1.pdf). M1 retains the R3 rotation of 90 degrees. Check the power header with a meter. Check H4 screw access, Ethernet plug latch, cable exit, USB plug, shield underside, removable antenna support and plane cutouts. Keep the cable and metalwork clear of the radiating element.
2. Confirm the shop's two-layer stack, copper weight, plated hole tolerances, annular rings, mask webs, drill files and minimum clearances. Retest the PCB after any layout changes. The schematic and SVG copper plots are inspection artifacts. The four supplier attachments are for quotation only.
3. Before integrating software, obtain an ESP32-compatible QM33120W driver and build the complete application against the selected IDF. The local starter libraries are for ARM processors. Check the linker map, actual stack high-water marks, DMA buffers and atomic runtime. Verify watchdog behavior on a disconnected cable, lost PHY and stuck radio interrupt.

## Prototype qualification

- Start with host-only PoE, then disconnect power and add the shield after confirming polarity and jumper selection. Capture both rails together at startup and during receive plus continuous network load. Require combined external demand within 1 W and verify the separate rail limits in the [manual](https://www.olimex.com/Products/IoT/ESP32/ESP32-POE-ISO/resources/ESP32-POE-user-manual.pdf#page=16). Check the entire converter input and thermal margin. Inspect isolated primary clearance and avoid conductive standoffs.
- Start at 1 MHz with no SD card, UEXT accessory or battery. Verify CS, reset, power sequencing, cold boots and repeated radio ID 0xDECA0314. Confirm valid hardware timestamps across wrap. Scope at R1–R3 and TP1/TP5 under PoE load. Increase SPI speed only after waveform and functional tests. Measure the time from frame end to the next reliable reception using a delayed second transmitter, not only the interrupt-to-queue delay.
- **Timing gate for the proposed schedule** — for 332.245 µs packets at 950 µs spacing, a 300 µs rearm allowance and two opposing 100 µs timing errors leave 117.755 µs. Measure worst-case service including PHY recovery, all SPI reads, session preparation, diagnostics, Ethernet and IRQ contention. The 1 MHz checkout profile cannot be presumed to meet this gate. If the budget fails, reduce per-radio load, use an approved faster transfer configuration, or revise slot spacing and admission before scaling.
- Validate an external 10 Hz reference per channel and its behavior under reference loss and reboot. Compare synchronized timestamps against surveyed static positions. Apply antenna delay, reference propagation and phase calibration. Reject invalid phase measurements. Validate actual height-constrained geometry and ambiguous bearings. Survey collisions and non-line-of-sight bias with crowds.
- Exercise 400 + 10, 1,000 + 10 and 2,000 + 10 records/s at each relevant boundary. Run 1,000 moving devices in one area, synchronized motion, channel imbalance, crossover between adjacent areas, all 5,000 visible as overload, and loss of one receiver. Recover from a network outage longer than the queue budget. Verify counters report the resulting loss. Compare transmitted sequences, RX overrun, bad STS, missing references, network gaps, eligible observations and actual positions. Track latency percentiles, longest stale interval, location error, wrong-zone rate and per-tag fairness. Set service thresholds with the site owner before release.
- Check whole-pack consumption on an actual tag before adopting a new transmission schedule. A fresh synchronization strategy must account for oscillator drift, receive windows and missed wakeups. Do not transfer the original tag battery projection to the future profile without measurements.

## Reproduction

Use the KiCad and Physical Engineering steps in [README](README.md). Run the independent length comparison with KiCad Python and pass the path to the original R3 PCB to design/lengths.py. Run the software tests with bash host/test_all.sh from the R4 root using WSL and the original vendor headers. Run python analysis/capacity.py and python host/slot_plan.py to regenerate the model results and prospective assignments. The directory inventory excludes itself and editor state. The package contains no copied Qorvo driver source, credentials, firmware binaries or R5 tag edits.

