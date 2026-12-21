# Independent R4 routing and return-plane review

Audited board: `UWB-Anchor-R4/KiCad/PoE-AoA-Anchor-R4.kicad_pcb`.

Source SHA-256: `3d8bca6229ae22ac713544c120c57d3fc8afcbec20876794ef2714e675c4913f`.

## Findings

- KiCad 10 native DRC reports **0 violations and 0 unconnected items** (`independent-drc.json`).
- Actual saved B.Cu GND fill plus GND pads/tracks/vias forms **one connected copper component**, 8522.662 mm² after physical drill subtraction and board-outline clipping.
- All eight selected SPI/HOST/IRQ nets, plus WAKE, have **zero interior centerline interruptions and zero interior void area beneath the full physical trace width**. Explicit terminal antipad gaps remain reported. Most are about 0.211 mm per terminal approach; IRQ, MISO and WAKE traverse additional through-hole test pads. These terminal gaps prevent a claim of literally uninterrupted copper all the way into every through-hole terminal.
- All signal traces remain 0.25 mm. With **0.21 mm B.Cu GND pour clearance**, the M2 header channels provide approximately 0.32 mm of return copper between adjacent non-ground pad clearances. The previously observed 5–5.5 µm edge overhangs are absent in the current saved geometry. The wider, optional corridor extending 0.25 mm per side beyond the physical trace is not fully copper-covered near the header pads; its separate coverage metric is not a controlled-impedance or signal-integrity pass criterion.
- Negative control: removing a temporary **0.40 × 2.00 mm** plane slot under WAKE at **(84.6, 85.525) mm** adds **0.400000 mm** of interior unsupported centerline. The checker detects it; the board is unchanged.

## M2.29–32 clearances

Measured native copper geometry is conservatively approximated outside by at most 0.001 mm. These are nominal layout values, not manufacturing tolerances.

| Pad | F.Cu closest routed other-net copper | Minimum distance mm |
|---|---|---:|
| M2.29 GND | MOSI | 0.245 |
| M2.30 unused AREF | WAKE | 0.245 |
| M2.31 unused SDA | WAKE | 0.245 |
| M2.32 unused SCL | WAKE | 2.785 |

M2.30–32 have approximately **0.21 mm** clearance to B.Cu GND (conservative polygon measurement 0.209677 mm). M2.29 is on GND. The unused pins remain their own net identities; they are not shorted to ground. All coordinate pairs and nearest objects are in `routing_details.json`.

## Main power paths

| Path | Trace path mm | Narrowest trace mm | Trace-only resistance at 35 µm copper, 20 °C |
|---|---:|---:|---:|
| M1.2 → M2.4, +3V3 | 126.425 | 0.75 | 0.0830 Ω |
| M1.1 → M2.5, +5V | 112.907 | 0.60 | 0.0751 Ω |

The 0.35–0.50 mm +3V3 traces found elsewhere are branches to pullups/local capacitors; they do not choke the identified M1-to-M2 main rail path. At an illustrative 0.30 A, the estimated trace-only drops would be 24.9 mV and 22.5 mV respectively. The calculation is not an ampacity rating and excludes vias, plated holes, header contacts, ground-return resistance, temperature rise and branch loading. No load-current or regulator-margin assumption was used to declare the rails acceptable.

SPI routes stay on F.Cu with no signal vias in the inspected nets. Physical main-side lengths are CS 66.354 mm, MOSI 27.091 mm, MISO 30.151 mm and SCK 20.525 mm; HOST segments add their respective few millimetres. The geometry check does not validate clock rate, waveform ringing or crosstalk. There is no geometric evidence here of a major plane slot crossing these routes, but the long CS detour and two-layer reference spacing still require ordinary electrical timing/signal-integrity judgment.

## Reproduction

```powershell
python '.\UWB-Anchor-R4\reports\return-check\check_return_plane.py' `
  '.\UWB-Anchor-R4\KiCad\PoE-AoA-Anchor-R4.kicad_pcb' `
  --self-test --net-regex '(^|/)(CS|MOSI|MISO|SCK|IRQ|WAKE)(_HOST)?$'

python '.\UWB-Anchor-R4\reports\return-check\inspect_routing.py' `
  '.\UWB-Anchor-R4\KiCad\PoE-AoA-Anchor-R4.kicad_pcb'
```

The first checker requires Shapely in normal Python; the supplementary path checker also requires NetworkX. Both use KiCad's bundled Python solely for native geometry extraction. This audit makes no KiCad file changes.
