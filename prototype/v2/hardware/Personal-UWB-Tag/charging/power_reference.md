# Personal tag power reference — 2026-12-20

Reference design for schematic integration; not a released or bench-validated battery charger. The receiving agent owns the native schematic and PCB. Local references and pin mappings are supplied here.

## Selected architecture

Adafruit 1901 Qi receiver → BQ25170DSGR charger → protected 300 mAh, 1-cell, 4.20 V LiPo pack → TPS7A0230PDBVR 3.0 V LDO → tag.

The commercial receiver provides accessible V+/GND terminals and an advertised 4.8–5.2 V, 500 mA output. Its shield is 48 × 32 mm, coil 40 × 29 mm, and electronics 19 × 12 × 1.3 mm. Advertised operation ends at 40°C. Preserve its ferrite/shield and orient its coil toward the charging surface. Its chipset changed over production revisions: do not treat the early BQ51013B description as the current delivered chip. This module is selected for functional prototyping, with fit and transmitter compatibility still to verify. [Adafruit 1901](https://www.adafruit.com/product/1901)

Use the **BQ25170DSGR**, whose normal NTC window is nominally 0–45°C. Set VSET with 27 kΩ, 1%, and ISET with 4.12 kΩ, 1%. Calculation: 300/4120 = **72.82 mA**, about 0.243C for a 300 mAh pack. Including the 270–330 AΩ gain range and 1% resistor, estimated setting range is 64.9–80.9 mA. Nominal termination is 7.28 mA and precharge 14.56 mA. Use the exact protected cell's charge limits before release. [TI BQ25170, sections 5–7](https://www.ti.com/lit/ds/symlink/bq25170.pdf)

The selected charger avoids the BQ25100's 6-ball assembly and its JEITA behavior that can continue reduced-voltage charging above 45°C. BQ25100B is also unsuitable for an ordinary 4.20 V pack because its regulation setting is 4.284 V. [TI BQ25100](https://www.ti.com/lit/ds/symlink/bq25100.pdf), [TI BQ25100B](https://www.ti.com/product/BQ25100B)

## Integration values and footprints

See `pin_map.csv` for all pins. Suggested design choices:

| Item | Value / implementation |
|---|---|
| Charger | BQ25170DSGR, WSON-8, 2 × 2 mm, 0.5 mm pitch |
| Charger footprint | `Package_SON:Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm` |
| Charger input bypass | 4.7 µF / 10 V X7R at IN; verify ≥1 µF effective capacitance |
| Charger battery bypass | 4.7 µF / 6.3 V X7R at OUT; verify ≥1 µF effective capacitance |
| NTC | Semitec 103AT-2, 10 kΩ at 25°C, attached thermally to cell pouch |
| LDO | TPS7A0230PDBVR, `Package_TO_SOT_SMD:SOT-23-5` |
| LDO bypass | 1 µF / 6.3 V input, 10 µF / 6.3 V output, X7R |
| Additional RF bypass | Per DWM3001C reference design, physically at module |
| Battery connector | Polarized two-pin; pin 1 protected-pack positive, pin 2 protected-pack negative |
| Qi connector | Two-pin; pin 1 receiver V+, pin 2 receiver GND |

The charger footprint above exists in this host's KiCad 10 library and its exposed pad is numbered 9. Solder that pad to ground; assembly review must address the exposed pad and via treatment. A thermistor merely located on the main PCB does not prove cell temperature supervision: place its sensing body against the cell with electrical insulation and strain relief. A generic 10 kΩ NTC with a different resistance-temperature curve is not an automatic substitution. Do not populate a fixed resistor in its place.

The LDO is rated 200 mA. Its 3.0 V version has up to 310 mV specified dropout at 200 mA over -40 to 85°C, defined at 95% nominal output. Therefore this circuit cannot maintain a guaranteed 3.0 V across the pack's entire discharge range. Adopt a provisional **3.5 V under-load battery warning/stop threshold**, then measure actual burst droop. Its output needs at least 0.5 µF effective capacitance for stability. No-load current is 25 nA typical, 46 nA maximum at 25°C and 60 nA maximum through 85°C; current consumed internally increases under load. [TI TPS7A02, sections 5–6](https://www.ti.com/lit/ds/symlink/tps7a02.pdf)

At a 4.2 V battery and 150 mA radio pulse, the LDO dissipates approximately (4.2−3.0)×0.15 = 180 mW during the pulse. At 200 mA it is 240 mW. Check duty cycle and board thermal rise. A buck converter can improve active energy efficiency, but is not populated in this simple reference.

## Charging behavior

There is no separate system power path. For the first reference, require the tag to be **switched off while charging**: a switch opens the LDO EN-to-VBAT connection and pulls EN to ground. This preserves charge termination and avoids a firmware dependency. Do not open the battery-to-charger path. Hardware automatic disable using receiver voltage and an NMOS on LDO EN is an optional future revision requiring an exact FET and leakage check.

STAT and /PG may initially be test pads with no pullups. If firmware status sensing is added, pull only to the MCU's switched 3.0 V rail; never to Qi 5 V. Power-off GPIO backfeed must be checked. Do not directly connect /PG to LDO EN and assume a guaranteed shutdown: the charger specifies VOL up to 0.4 V at 5 mA while the LDO guarantees low at 0.3 V; a dedicated qualified interface or bench-only assumption would be needed.

The selected 300 mAh pack must have documented overcharge, overdischarge, and overcurrent protection, suitable pulse discharge capability, permitted charging current at least 81 mA, and compatible 4.20 V charging. No exact pack is selected, so dimensions, protection quiescent current, connector polarity, thresholds, and temperature limits remain procurement constraints. Never route around the protected terminals to bare-cell tabs.

## Leakage and runtime limits

Charger battery current is 0.350 µA typical; maximum is 0.600 µA at 25°C and 0.800 µA below 105°C under its stated conditions. Each pulled-up status output adds a separately specified maximum leakage of 1 µA. [TI BQ25170, electrical characteristics](https://www.ti.com/lit/ds/symlink/bq25170.pdf)

With status outputs unconnected and LDO enabled but unloaded, the two ICs have approximately **0.375 µA typical** baseline consumption (0.350 + 0.025). This is not the whole tag's sleep current: add the module, motion sensor, protected-pack circuit, sensing divider, switch-control circuitry, PCB contamination and cell self-discharge. A permanent 1 MΩ + 1 MΩ battery divider alone adds 2.1 µA at full charge. Prefer switched measurement and avoid an always-on power LED.

A 300 mAh cell allows 417 µA ideal average for 30 days, or 208 µA for 60 days. These arithmetic limits assume all nominal capacity is usable and omit aging and self-discharge. The LDO battery cutoff reduces usable capacity. No runtime or advertised Sewio equivalence is established by this reference.

## Required evidence before fabrication release / battery operation

1. Recheck pin numbers, footprint orientation, EP grounding, capacitor DC-bias values, and connector polarity in the actual schematic and PCB.
2. Initially use a current-limited bench supply and a battery simulator. Verify 4.20 V regulation and 65–81 mA normal charge current; verify NTC-open, NTC-short, hot and cold inhibit behavior. Establish a tighter effective temperature window if tolerance can exceed the selected cell's safe limits.
3. Verify charge termination with the system disabled, safety-timer behavior, and reconnect behavior. Verify unpowered-receiver reverse leakage with the actual module.
4. Measure 3.0 V startup and TX/RX pulses at low battery, including LEDs/sensor peaks. Stay below the LDO's 200 mA rating and the module's supply minimum. Repeat with intended decoupling and interconnect lengths.
5. Test the receiver/transmitter pair through the actual enclosure: alignment, gap, minimum load, dropout, surface heating and full charge taper. Do not claim Qi product certification from using a compatible receiver module.
6. Measure total sleep current, temperature and charging behavior with the final protected pack before making runtime claims.

Only the two selected TI reference PDFs and their text extractions are copied in this directory. No native circuit or board file was created by this research task.
