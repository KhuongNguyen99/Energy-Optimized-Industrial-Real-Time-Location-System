# R3 verification record

**Disposition — engineering prototype.** The three R2 findings have design changes and passing static checks. Keep production and on-body use on hold until physical qualification. No fabricated unit, delivered firmware, charge test, RF test or measured battery-life result is implied.

## Independent review

Three fresh-context EGM Goldfish reviews compared the R2 and R3 files. They covered the temperature circuit and sensor assembly, the clock and ADC interfaces, and the board integration and regression evidence. All three returned clean for the reviewed changes. The regulator, charge setting, report assumptions and programming access were held constant. The two projects use stricter KiCad checks for the final evidence. The flex was also checked again after activating all nine normally ignored checks. This tightened its rule settings without changing copper or the schematic.

| Finding | Evidence in this package | What remains |
|---|---|---|
| Pack temperature | [Calculation](electrical.json) uses initial sensor and charger tolerances. The former curve fails the same limit test. RT1 now uses a specific resistance curve. | Test cold, hot, hysteresis and sensor faults using a cell emulator. Confirm the hottest and coldest cell points remain inside 0–45 °C throughout actual charging. Verify current-lot sensor limits, attachment and thermal lag. |
| NFC clock | [Saved pin comparison](review.json) moves SCL to U1.41 and reserves U1.39 for a slowly changing enable signal. | Use R3 firmware mapping. Check bus rise, acknowledge and sleep with VNFC on and off, including exposure to a reader field. |
| Battery transients | [Divider response](electrical.json) gives 2.22 µs nominal versus 222 ms. [Schematic](../review/Tag-schematic.pdf) shows enable, default off and discharge paths. | Compare ADC minima against the battery rail during TX and measure the radio's regulated rail separately. Include actual timing, tolerances and sleep current. |
| Size | [CAD audit](review.json) checks all original positions, eight edge elements, board thickness, programming order and 48 module lands. [Stack study](stack.json) checks both arrangements and sensor clearance in a tolerance case. | Fit real cell, insulated wires, adhesive and housing. Verify clearance and strain relief with pack growth and manufacturing tolerances. |

## Checks repeated

- [Main project](PE-final/manifest.json) and [flex project](PE-flex/manifest.json) passed Physical Engineering using KiCad CLI 10.0.9. Both have zero ERC, DRC, unconnected, parity and ignored checks. The [superseded first pass](history/first-pass/drc.json) documents a V3 track end off the debug via center by 0.01 mm. The routed source aligns the endpoints.
- The independent regeneration in a separate working directory reproduced the schematic source, parts CSV, placed pad data and all three JSON results for main PCB, electrical and assembly checks byte for byte. Regenerated KiCad PCB identifiers can vary.
- [Pair verification](../design/verify_pair.py) checks saved hashes, flex RT1 identity, pad order at J3 and J1, paste, copper side and the 4.00 × 3.40 × 0.15 mm flex. The flex's [schematic](../review/RT1-flex.pdf) is part of the assembly. The [assembly notes](../RT1-flex/README.md) specify the placement and package.
- [File inventory](inventory.csv) indexes the local before and after files by SHA-256. It omits itself, this summary, transient files and scratch work. Use the relative references in the native projects after extracting the package.

## Unchanged items to qualify

The [regulator and charging notes](../README.md) explain why actual effective output capacitance, startup, dropouts, pack compatibility, charge timeout and pulse energy still need measurement. The full-temperature upper charger setting can reach 4.2336 V under the broadest data sheet tolerance. The pack protector can begin tripping at 4.225 V. These independent bounds overlap. Check the relevant temperature range, voltage margin and termination with the actual pack and charger. A current change alone cannot resolve a voltage tolerance overlap. Check normal polarity at the solder lands and use a protected pack. Bench qualification should precede fitting the assembly to a person.
