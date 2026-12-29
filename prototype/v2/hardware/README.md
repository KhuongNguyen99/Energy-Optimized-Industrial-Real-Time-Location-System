# v2 hardware and revisions

[Prototype overview](../README.md) · [Current CAD](../CAD/README.md) · [Purchasing](../docs/Procurement.md)

## Current projects

| Build | Board parts | Final assembly |
|---|---|---|
| [R6 tag](UWB-Tag-R6/README.md) | [Fitted BOM](UWB-Tag-R6/review/Fitted-BOM.csv) · [Placements](UWB-Tag-R6/review/Fitted-placements.csv) | [External parts](UWB-Tag-R6/review/System-parts.csv) · [RT1 flex](UWB-Tag-R5/RT1-flex/README.md) |
| [Anchor V2](UWB-Anchor-V2/README.md) | [Kit and harness BOM](UWB-Anchor-V2/BOM.csv) | [Wiring](UWB-Anchor-V2/Anchor-V2.pdf) · [Verification](UWB-Anchor-V2/Verification.md) · [Local package](packages/UWB-Anchor-V2.zip) |
| [R4 directional option](UWB-Anchor-R4/README.md) | [Carrier BOM](UWB-Anchor-R4/BOM.csv) | [Assembly BOM](UWB-Anchor-R4/Assembly-BOM.csv) · [Radio wiring](UWB-Anchor-R4/Radio-Pinout.csv) |

R6 adds a red and green battery light and a separate RGB user light. It keeps the R5 size, nominal 60 mA charging and zero via-in-pad. Open the [indicator preview](UWB-Tag-R6/review/Indicators.html) locally. R4 retains the R3 carrier outline and moves to two layers. The [R4 tag](UWB-Tag-R4/README.md) and [R4 anchor](UWB-Anchor-R4/README.md) are separate designs.

## Design history

| Scope | Earlier work |
|---|---|
| Starting designs | [Personal tag study](Personal-UWB-Tag/README.md) · [R1 combined boards](UWB-Boards-R1/README.md) |
| Tag | [R2](UWB-Tag-R2/README.md) · [R2 audit](UWB-Tag-R2-Audit/) · [R3](UWB-Tag-R3/README.md) · [R4](UWB-Tag-R4/README.md) · [R5 quoted design](UWB-Tag-R5/README.md) · [R5 CAM checks](UWB-R5-CAM-check/README.md) |
| Anchor | [Direct wiring study](UWB-Anchor-Direct-Wiring/PoE-anchor-wiring.pdf) · [R2](UWB-Anchor-R2/README.md) · [R3](UWB-Anchor-R3/README.md) |

The project directories stay together for cross-revision comparisons. The [original ZIPs](packages/) preserve exported revisions. Use [PCBWay's submitted snapshots](../docs/Procurement.md) when comparing supplier files. Regenerating from source may overwrite manual changes or change archive hashes.

Use the [R6 verification record](UWB-Tag-R6/checks/Verification.md) for the new layout. The [R5 CAM instructions](UWB-R5-CAM-check/README.md) apply to the quoted files. The original R5 verification snapshot records their older path.
