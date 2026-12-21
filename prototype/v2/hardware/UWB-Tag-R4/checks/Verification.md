# R4 · power and mechanical verification

**Engineering prototype.** R4 implements a nominal 60.0 mA charge setting and removes the former regulator’s 22 µF effective output capacitance ceiling. The native board, netlist and mechanical comparisons pass. The pulse response and twelve-month objective still require hardware measurements.

[Open main circuit](../review/Tag-schematic.pdf) · [Open sensor circuit](../review/RT1-flex.pdf) · [Parts and operation](../README.md) · [Electrical results](electrical.json) · [Physical dimensions](stack.json)

## What was verified

| Requirement | Evidence | Result |
|---|---|---|
| 60 mA nominal | U2 pad 2 goes to R1 and then GND. The [5.00 kΩ resistor](../review/PCB-parts.csv) gives 300 AΩ ÷ 5,000 Ω = 0.060 A. The gain range with initial resistor tolerance gives 53.95–66.07 mA. | Pass for nominal setting. Actual cell current depends on load and charge phase. |
| Stable 3.0 V supply design | U3 TPS78330DDCR, [TI data sheet §§6.5 and 8.2.1](https://www.ti.com/lit/ds/symlink/tps783.pdf). Effective C5 ≥0.1 µF, target C6 >1 µF with ESR <1 Ω. Standard ceramic output network. | Prior upper limit removed. Example derating passes. Physical ESR, bias and transients unmeasured. |
| U3 package and returns | [Saved board audit](review.json) verifies five 1.10 × 0.60 mm lands at 0.95 mm pitch and 2.70 mm between rows against [TI drawing 4220752/C](https://www.ti.com/lit/ds/symlink/tps783.pdf#page=25). Pins 1 and 3 go to VBAT, 2 and 4 to GND with individual vias, 5 to V3. Local paths use 0.30 mm copper width. | Pass |
| Circuit preservation | All 169 net assignments checked against the board. Only U3 pad 4 changed net. All 44 references retained side, XY and angle. Value changes limited to R1 and U3. C2, C5 and C6 now have specific TDK part codes. Five programming pads retain 1.27 mm pitch and V C D R G order. | Pass |
| Saved KiCad projects | Physical Engineering and KiCad CLI 10.0.9 ran on the [main](PE-final/manifest.json) and [flex](PE-flex/manifest.json) sources. No ignored checks, ERC issues, DRC findings, unconnected items or parity errors. Cross-project checks verify sensor identity, TS and GND order, layer and paste choices. | Pass |
| Antenna and outline | All 48 radio lands checked against reference geometry. First carrier copper at Y = 0.63 mm, antenna boundary at Y = 0.40 mm. All eight edge elements and thickness match R3. All four zones filled. | Pass for geometry. RF operation pending. |
| Size with radio | [Physical Engineering STEP inspection](Tag-envelope.json) and separate OCP check give 22.8 × 32.43 × 5.83 mm. The rigid carrier alone is 22.8 × 23.5 × 1.0 mm. | Pass |
| Stack size and fit | [Short](Tag-short-stack.json) 30.5 × 36.73 × 20.02 mm and [slim](Tag-slim-stack.json) 27 × 40.23 × 20.02 mm. The RT1 clearance block clears board solids by 0.633 mm nominal and 0.324 mm after increasing its lateral allowance by 0.25 mm per side and toward the board by 0.20 mm. | Pass for modeled allowance. Wiring and case fit pending. |
| Reproducibility | A separate rebuild produced identical schematic source, placement data, parts CSV and three computed audit results. [Hash comparison](rebuild.csv) | Pass |

The STEP inventory includes 42 solids on the assembled board and 46 in each stack. Five connector references are bare pad sets. The 39 body-bearing parts include the three-block radio proxy. The board adds one solid. The stacks add the NFC, receiver, pack and RT1 envelopes. Lead geometry, pressure points, insulation thickness variation, hand solder and case features need a physical fit build. Physical Engineering's STEP worker ran directly under Windows with build123d 0.13.0 and OCP 8.0.1.1 because the setup launcher looked for a Unix interpreter path. The saved STEP files were separately measured in OCP by [assembly.py](../design/assembly.py).

## Tests before use

1. **Bench supply and load.** Start with a current-limited cell emulator. Capture VBAT at C5, V3 at C6 and VDD at U1 pad 12 with short grounds. Check startup, reset, normal shutdown, reconnection and a low pack. Confirm 2.91–3.09 V DC within TI's accuracy conditions. Separate tests below 3.5 V input and in deep sleep are essential.
2. **Radio pulses.** Measure startup inrush and the largest sustained and pulsed load, including BLE, both UWB channels, sensors, LEDs and NFC. U3 is rated 150 mA, down from 200 mA. Confirm [module supply](https://www.farnell.com/datasheets/4509029.pdf#page=8) remains within 2.5–3.6 V in operation and respects all other loads’ limits without oscillation, brownouts or packet loss. If it does not, hold the build and review regulator, decoupling and shutdown thresholds.
3. **Charge control.** With the battery emulator, check precharge, transition to constant current, 4.20 V taper, termination near 6 mA and restart. Measure OUT current and battery branch separately. Repeat with normal, weak and interrupted wireless coupling, under idle and load. Confirm timeout behavior, recovery and PCM compatibility. Do not infer a 60 mA hard ceiling or a five-hour complete charge.
4. **Sensor and pack.** Verify RT1 resistance and simulated open, short, hot and cold cases first. Then qualify the protected LP502522 pack and sensor contact off-body with temperature instrumentation. The calculated 0 °C and 45 °C initial sensor margins are +160.1 mV and +9.7 mV. The hottest estimated sensor trip is 43.66 °C. Confirm that cell gradients and sensor lag cannot allow charging outside 0–45 °C. Do not bypass the PCM or temperature input.
5. **Runtime.** Integrate the current at J2 across sleep, occupied and quiet periods and service events. On the documented schedule, the estimate is 234.19 mAh per year against 240 mAh usable. Only 5.81 mAh remains before omitted losses or other variation. Recompute from measured charge and real duty cycle before committing to a reporting rate.

## Reading the pulse calculation

[The check](../design/corners.py) treats C6 alone as the energy source during an initial interval with zero incremental regulator response. It uses 2.295 µF, 0.10 Ω ESR and a 2.91 V starting point. For a 100 mA step it gives 2.682 V after 5 µs and **2.464 V after 10 µs**, below the module operating floor. This deliberately tests sensitivity to response delay. C2 and the rest of the rail are omitted, and actual LDO response, inductance and capacitor curves are unknown. The result cannot predict an actual brownout or certify the board. Compare real waveforms to this screening case.

Negative controls include the old charge resistor missing the new target, the old temperature curve failing the limit screen, insufficient effective input or output capacitance, excessive ESR and a 110 µC/report scenario exceeding the assumed annual budget.

