# v2 hardware and revisions

[Prototype overview](../README.md) · [Current CAD](../CAD/README.md) · [Purchasing](../docs/Procurement.md)

## Current projects

| Build | Board parts | Final assembly |
|---|---|---|
| [R5 tag](UWB-Tag-R5/README.md) | [PCB parts](UWB-Tag-R5/review/PCB-parts.csv) | [External parts](UWB-Tag-R5/review/System-parts.csv) · [RT1 flex](UWB-Tag-R5/RT1-flex/README.md) |
| [R4 carrier](UWB-Anchor-R4/README.md) | [Carrier BOM](UWB-Anchor-R4/BOM.csv) | [Assembly BOM](UWB-Anchor-R4/Assembly-BOM.csv) · [Radio wiring](UWB-Anchor-R4/Radio-Pinout.csv) |

R5 keeps the R4 tag size and nominal 60 mA charging design while removing via-in-pad. R4 retains the R3 carrier outline and moves to two layers. The [R4 tag](UWB-Tag-R4/README.md) and [R4 anchor](UWB-Anchor-R4/README.md) are separate designs.

## Design history

| Scope | Earlier work |
|---|---|
| Starting designs | [Personal tag study](Personal-UWB-Tag/README.md) · [R1 combined boards](UWB-Boards-R1/README.md) |
| Tag | [R2](UWB-Tag-R2/README.md) · [R2 audit](UWB-Tag-R2-Audit/) · [R3](UWB-Tag-R3/README.md) · [R4](UWB-Tag-R4/README.md) · [R5 CAM checks](UWB-R5-CAM-check/README.md) |
| Anchor | [Direct wiring study](UWB-Anchor-Direct-Wiring/PoE-anchor-wiring.pdf) · [R2](UWB-Anchor-R2/README.md) · [R3](UWB-Anchor-R3/README.md) |

The project directories stay together for cross-revision comparisons. The [original ZIPs](packages/) preserve exported revisions. Use [PCBWay's submitted snapshots](../docs/Procurement.md) when comparing supplier files. Regenerating from source may overwrite manual changes or change archive hashes.

Use the [current CAM instructions](UWB-R5-CAM-check/README.md) to locate the Gerbers. The original R5 verification snapshot records their older path.
