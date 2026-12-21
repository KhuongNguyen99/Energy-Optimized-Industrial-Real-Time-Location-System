# R5 verification · 10-board prototype quotation

**Decision.** R5 meets the layout and feature-preservation targets for quotation. Manufacturing, electrical safety and field performance still need qualification.

| Requirement | Measurement | Outcome |
|---|---|---|
| Preserve R4 | [Native comparison](R4-comparison.json) and [pin audit](review.json) compare all 44 placements, 169 pin assignments, eight edge elements, four layers, 1 mm thickness, regulator, external BOM and flex. Existing 472 traces and 71 vias retained. Only three ground tracks and two external ground vias added. Two U2 holes and the redundant reverse-side land removed. | Pass |
| Zero via-in-pad | [Independent CAM check](CAM/R5-final.json) of 73 drills against the outer copper lands, mask and paste on both faces. No overlap. Minimum via annulus to SMT copper gap 0.130 mm, design guard 0.125 mm. Minimum drill edge to mask opening 0.205 mm. [R4 control](CAM/R4-baseline.json) detects both old holes. [Method](CAM/README.md). | Pass for nominal artwork |
| Electrical and routing checks | Physical Engineering verified the [rigid board](PE-final/manifest.json) and [sensor flex](PE-flex/manifest.json) with KiCad 10.0.9. Both have zero ERC, DRC, unconnected and schematic parity findings and no ignored checks. All four main copper zones are filled. | Pass |
| Charger | U2 pins 1 to 9 connect to QI5, ISET, TS, GND, STAT_N, PG_N, VSET, VBAT and GND in order. Pin 2 uses 5.00 kΩ to ground. R2 is 27 kΩ. Nominal 60 mA at 4.20 V setting. [TI pin functions](https://www.ti.com/lit/ds/symlink/bq25170.pdf#page=3). R1 tolerance and programming gain give 53.95–66.07 mA before thermal effects and system load. | Pass for circuit. Verify temperatures and actual current |
| Interfaces | SWD pads retain V C D R G order and 1.27 mm pitch. All 48 radio lands match the stored reference. First copper begins at Y = 0.63 mm beyond the 0.40 mm antenna boundary. RT1 and J3 both use TS then GND. | Pass for geometry and nets |
| Dimensions | [STEP inventory](step-Tag-envelope/inventory.json) and [separate OCP checks](stack.json) measure 22.8 × 32.43 × 5.83 mm populated. Short stack 30.5 × 36.73 × 20.02 mm. Slim stack 27 × 40.23 × 20.02 mm. RT1 clearance 0.633 mm nominal and 0.324 mm with modeled lateral and height allowances. | Pass for modeled envelopes |
| Independent regeneration | A clean generation in a separate folder reproduced the schematic, PCB pad list, parts list, routed primitives, outlines and electrical calculation. [Rebuild check](rebuild.json). | Pass |
| Battery and regulator | [Electrical sensitivities](electrical.json) include startup, transient, charge and temperature assumptions and negative controls. No measured board data. | Open |

## Thermal qualification

The solder land and two-window stencil geometry remain unchanged. The ground paths are approximately 1.44 and 1.35 mm from pad center to via center. The offset differs from TI’s illustrated thermal-via locations. Copper pours, the enclosure, the cell, the Qi receiver and the actual solder coverage all affect heat flow. A nominal screen of (5.0 − 3.0) V × 60 mA gives 0.120 W of linear charging loss at that operating point, excluding other losses. This is neither a worst-case bound nor a temperature prediction. Confirm pad wetting and voids, supplier tolerances and thermal performance before production. Compare charger, board and cell temperatures at maximum qualified input with a low cell, worst load, RF activity and the intended enclosure. Stop for unexpected heating or thermal regulation.

The 42-solid board export includes simplified radio and package models. Physical Engineering’s STEP inspection worker ran directly under its installed Windows CAD runtime. The clearance models omit wires, case, lead bends, adhesive variability and fastening details.

## Tests before use

1. **Bench supply and load.** Start with a current-limited cell emulator. Capture VBAT at C5, V3 at C6 and VDD at U1 pad 12 with short grounds. Check startup, reset, normal shutdown, reconnection and a low pack. Confirm 2.91–3.09 V DC within TI's accuracy conditions. Separate tests below 3.5 V input and in deep sleep are essential.
2. **Radio pulses.** Measure startup inrush and the largest sustained and pulsed load, including BLE, both UWB channels, sensors, LEDs and NFC. U3 is rated 150 mA, down from 200 mA. Confirm [module supply](https://www.farnell.com/datasheets/4509029.pdf#page=8) remains within 2.5–3.6 V in operation and respects all other loads’ limits without oscillation, brownouts or packet loss. If it does not, hold the build and review regulator, decoupling and shutdown thresholds.
3. **Charge control.** With the battery emulator, check precharge, transition to constant current, 4.20 V taper, termination near 6 mA and restart. Measure OUT current and battery branch separately. Repeat with normal, weak and interrupted wireless coupling, under idle and load. Confirm timeout behavior, recovery and PCM compatibility. Do not infer a 60 mA hard ceiling or a five-hour complete charge.
4. **Sensor and pack.** Verify RT1 resistance and simulated open, short, hot and cold cases first. Then qualify the protected LP502522 pack and sensor contact off-body with temperature instrumentation. The calculated 0 °C and 45 °C initial sensor margins are +160.1 mV and +9.7 mV. The hottest estimated sensor trip is 43.66 °C. Confirm that cell gradients and sensor lag cannot allow charging outside 0–45 °C. Do not bypass the PCM or temperature input.
5. **Runtime.** Integrate the current at J2 across sleep, occupied and quiet periods and service events. On the documented schedule, the estimate is 234.19 mAh per year against 240 mAh usable. Only 5.81 mAh remains before omitted losses or other variation. Recompute from measured charge and real duty cycle before committing to a reporting rate.

## Reading the pulse calculation

[The check](../design/corners.py) treats C6 alone as the energy source during an initial interval with zero incremental regulator response. It uses 2.295 µF, 0.10 Ω ESR and a 2.91 V starting point. For a 100 mA step it gives 2.682 V after 5 µs and **2.464 V after 10 µs**, below the module operating floor. This deliberately tests sensitivity to response delay. C2 and the rest of the rail are omitted, and actual LDO response, inductance and capacitor curves are unknown. The result cannot predict an actual brownout or certify the board. Compare real waveforms to this screening case.

Negative controls include the old charge resistor missing the new target, the old temperature curve failing the limit screen, insufficient effective input or output capacitance, excessive ESR and a 110 µC/report scenario exceeding the assumed annual budget.

