# Filled return-plane geometry audit

Board: `D:\UWB development board\UWB-Anchor-R3\KiCad\PoE-AoA-Anchor-R3.kicad_pcb`
SHA-256: `472f79c11fcdcb5f96f01880d109d1e94cb486baa8d42664845725a452c1aeaf`

F.Cu SPI routes over In1.Cu; saved filled polygons, GND pads/tracks/vias, physical drills and board outline.
1 connected ground copper component(s); largest 8742.448 mm² of 8742.448 mm² total.
Coverage below is against the largest connected return-plane component. Other islands never count as continuous return.

| Net | Route mm | Terminal excluded mm | Unsupported raw mm | Unsupported after terminals mm | Centerline % | Full trace width % | Width + margin % |
|---|---:|---:|---:|---:|---:|---:|---:|
| /CS | 11.7189 | 1.3241 | 0.5505 | 0.2514 | 97.5812 | 97.4798 | 96.7831 |
| /CS_HOST | 3.3975 | 1.4116 | 1.1505 | 0.2514 | 87.3426 | 87.2666 | 87.1649 |
| /IRQ | 25.5896 | 5.2726 | 4.8515 | 1.0082 | 95.0378 | 94.9851 | 94.8839 |
| /MISO | 30.1508 | 3.7964 | 4.8020 | 1.0056 | 96.1842 | 96.1462 | 96.0662 |
| /MOSI | 1.3375 | 0.8116 | 0.5505 | 0.2514 | 52.1938 | 51.9061 | 50.0352 |
| /MOSI_HOST | 5.0060 | 1.4137 | 1.1505 | 0.2514 | 93.0028 | 92.8498 | 92.5163 |
| /SCK | 23.1613 | 1.6138 | 1.1505 | 0.2514 | 98.8335 | 98.8216 | 98.7946 |
| /SCK_HOST | 3.9475 | 1.4116 | 1.1505 | 0.2514 | 90.0879 | 90.0255 | 89.9199 |

Margin is 0.25 mm per side beyond physical trace width. Gap tolerance is 0.002 mm.
Terminal exclusion is restricted to that net's actual F.Cu pad/via copper projection, with no additional keepout radius. Raw gaps remain reported.
An unsupported component touching a same-net terminal is labeled terminal-adjacent; this is a location classification, not an exemption or proof that a gap is harmless. Interior gaps touch no same-net terminal.
Pad outlines are approximated inside copper by up to 0.001 mm; physical hole approximations are conservative. Arc centerlines use at most 0.01 mm chords.

## /CS

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 0.251425 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.251425 | [81.8135, 96.8] | [82.064925, 96.8] | terminal-clearance-adjacent | signal via |

## /CS_HOST

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 0.251357 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.251357 | [79.08, 103.810858] | [79.08, 103.559501] | terminal-clearance-adjacent | M1.10 |

## /IRQ

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 1.008173 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.254007 | [69.213339, 70.974161] | [69.392949, 70.794551] | terminal-clearance-adjacent | TP4.1 |
| 0.251452 | [70.0, 69.000952] | [70.0, 68.7495] | terminal-clearance-adjacent | TP4.1 |
| 0.251357 | [77.284, 61.1505] | [77.284, 60.899143] | terminal-clearance-adjacent | M2.23 |
| 0.251357 | [68.919999, 78.410858] | [68.919999, 78.159501] | terminal-clearance-adjacent | M1.16 |

## /MISO

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 1.005618 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.251452 | [74.706434, 66.293566] | [74.884237, 66.115763] | terminal-clearance-adjacent | TP5.1 |
| 0.251452 | [74.0, 68.2505] | [74.0, 67.999048] | terminal-clearance-adjacent | TP5.1 |
| 0.251357 | [87.444, 61.1505] | [87.444, 60.899143] | terminal-clearance-adjacent | M2.27 |
| 0.251357 | [74.0, 78.410858] | [74.0, 78.159501] | terminal-clearance-adjacent | M1.18 |

## /MOSI

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 0.251425 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.251425 | [83.4995, 75.35] | [83.750925, 75.35] | terminal-clearance-adjacent | signal via |

## /MOSI_HOST

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 0.251357 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.251357 | [79.08, 78.410858] | [79.08, 78.159501] | terminal-clearance-adjacent | M1.20 |

## /SCK

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 0.251357 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.251357 | [89.984, 61.1505] | [89.984, 60.899143] | terminal-clearance-adjacent | M2.28 |

## /SCK_HOST

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 0.251357 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.251357 | [76.539999, 78.410858] | [76.539999, 78.159501] | terminal-clearance-adjacent | M1.19 |

## Deliberate fault

Detected: **True**. A temporary 0.40 × 2.00 mm slot at XY [74.0, 73.20500050000001] under /MISO increased unsupported line length from 1.005618 to 1.405618 mm. PCB unchanged.

## Scope

This is a geometric continuity and coverage check of saved fills, not a field solver or impedance/EMC certification. Coverage does not quantify return-current concentration, path inductance, crosstalk, reference transitions, connector return pins, or waveform quality. The checker cannot establish that saved fill is up to date; refill and save immediately before auditing. Narrow gaps below tolerance are still included in numeric totals.
