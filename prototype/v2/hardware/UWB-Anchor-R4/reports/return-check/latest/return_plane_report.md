# Filled return-plane geometry audit

Board: `D:\UWB development board\UWB-Anchor-R4\KiCad\PoE-AoA-Anchor-R4.kicad_pcb`
SHA-256: `3d8bca6229ae22ac713544c120c57d3fc8afcbec20876794ef2714e675c4913f`

F.Cu SPI routes over B.Cu; saved filled polygons, GND pads/tracks/vias, physical drills and board outline.
1 connected ground copper component(s); largest 8522.662 mm² of 8522.662 mm² total.
Coverage below is against the largest connected return-plane component. Other islands never count as continuous return.

| Net | Route mm | Terminal excluded mm | Unsupported raw mm | Unsupported after terminals mm | Centerline % | Full trace width % | Width + margin % |
|---|---:|---:|---:|---:|---:|---:|---:|
| /CS | 66.3537 | 1.9241 | 1.1105 | 0.2114 | 99.6720 | 99.6672 | 98.8384 |
| /CS_HOST | 3.3975 | 1.4116 | 1.1105 | 0.2114 | 89.3569 | 89.2854 | 89.1943 |
| /IRQ | 25.5896 | 5.2726 | 4.6910 | 0.8477 | 95.8278 | 95.7797 | 95.6925 |
| /MISO | 30.1508 | 3.7964 | 4.6420 | 0.8456 | 96.7914 | 96.7568 | 96.6884 |
| /MOSI | 27.0907 | 1.5991 | 1.1105 | 0.2114 | 99.1709 | 99.1600 | 97.0778 |
| /MOSI_HOST | 5.0060 | 1.4137 | 1.1105 | 0.2114 | 94.1163 | 93.9835 | 93.6996 |
| /SCK | 20.5253 | 1.6138 | 1.1105 | 0.2114 | 98.8824 | 98.8698 | 98.8428 |
| /SCK_HOST | 3.9475 | 1.4116 | 1.1105 | 0.2114 | 91.6653 | 91.6069 | 91.5137 |
| /WAKE | 81.8958 | 4.3089 | 4.6420 | 0.8456 | 98.9101 | 98.8966 | 98.1632 |

Margin is 0.25 mm per side beyond physical trace width. Gap tolerance is 0.002 mm.
Terminal exclusion is restricted to that net's actual F.Cu pad/via copper projection, with no additional keepout radius. Raw gaps remain reported.
An unsupported component touching a same-net terminal is labeled terminal-adjacent; this is a location classification, not an exemption or proof that a gap is harmless. Interior gaps touch no same-net terminal.
Pad outlines are approximated inside copper by up to 0.001 mm; physical hole approximations are conservative. Arc centerlines use at most 0.01 mm chords.

## /CS

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 0.211356 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.211356 | [83.149242, 59.214758] | [82.999791, 59.36421] | terminal-clearance-adjacent | M2.25 |

## /CS_HOST

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 0.211357 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.211357 | [79.08, 103.810858] | [79.08, 103.599501] | terminal-clearance-adjacent | M1.10 |

## /IRQ

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 0.847675 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.213509 | [69.241976, 70.945524] | [69.392949, 70.794551] | terminal-clearance-adjacent | TP4.1 |
| 0.211452 | [70.0, 69.000952] | [70.0, 68.7895] | terminal-clearance-adjacent | TP4.1 |
| 0.211357 | [77.284, 61.1105] | [77.284, 60.899143] | terminal-clearance-adjacent | M2.23 |
| 0.211357 | [68.919999, 78.410858] | [68.919999, 78.199501] | terminal-clearance-adjacent | M1.16 |

## /MISO

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 0.845618 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.211452 | [74.706434, 66.293566] | [74.855953, 66.144047] | terminal-clearance-adjacent | TP5.1 |
| 0.211452 | [74.0, 68.2105] | [74.0, 67.999048] | terminal-clearance-adjacent | TP5.1 |
| 0.211357 | [87.444, 61.1105] | [87.444, 60.899143] | terminal-clearance-adjacent | M2.27 |
| 0.211357 | [74.0, 78.410858] | [74.0, 78.199501] | terminal-clearance-adjacent | M1.18 |

## /MOSI

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 0.211356 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.211356 | [85.689242, 59.214758] | [85.53979, 59.36421] | terminal-clearance-adjacent | M2.26 |

## /MOSI_HOST

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 0.211357 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.211357 | [79.08, 78.410858] | [79.08, 78.199501] | terminal-clearance-adjacent | M1.20 |

## /SCK

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 0.211357 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.211357 | [89.984, 61.1105] | [89.984, 60.899143] | terminal-clearance-adjacent | M2.28 |

## /SCK_HOST

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 0.211357 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.211357 | [76.539999, 78.410858] | [76.539999, 78.199501] | terminal-clearance-adjacent | M1.19 |

## /WAKE

Centerline continuous outside terminals: **NO**. Terminal-adjacent gaps: 0.845618 mm; interior route gaps: 0.000000 mm.
Interior unsupported area under the physical trace width: **0.00000000 mm²**.

| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |
|---:|---|---|---|---|
| 0.211453 | [77.246433, 99.806433] | [77.395953, 99.955953] | terminal-clearance-adjacent | TP7.1 |
| 0.211452 | [76.54, 100.3105] | [76.54, 100.099048] | terminal-clearance-adjacent | TP7.1 |
| 0.211357 | [76.539999, 103.810858] | [76.539999, 103.599501] | terminal-clearance-adjacent | M1.9 |
| 0.211356 | [80.609242, 59.214758] | [80.45979, 59.36421] | terminal-clearance-adjacent | M2.24 |

## Deliberate fault

Detected: **True**. A temporary 0.40 × 2.00 mm slot at XY [84.6, 85.525] under /WAKE increased unsupported line length from 0.845618 to 1.245618 mm. PCB unchanged.

## Scope

This is a geometric continuity and coverage check of saved fills, not a field solver or impedance/EMC certification. Coverage does not quantify return-current concentration, path inductance, crosstalk, reference transitions, connector return pins, or waveform quality. The checker cannot establish that saved fill is up to date; refill and save immediately before auditing. Narrow gaps below tolerance are still included in numeric totals.
