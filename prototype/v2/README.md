# v2 · R6 personal tag and Anchor V2

[All prototypes](../../README.md) · [Qualification](docs/Qualification.md) · [Procurement](docs/Procurement.md)

| Current design | Editable project | Reference |
|---|---|---|
| R6 personal tag | [Tag in KiCad](hardware/UWB-Tag-R6/KiCad/Tag.kicad_pro) | [Schematic](hardware/UWB-Tag-R6/review/Tag-schematic.pdf) · [Design notes](hardware/UWB-Tag-R6/README.md) · [LED preview](hardware/UWB-Tag-R6/review/Indicators.html) |
| Battery temperature flex | [RT1 in KiCad](hardware/UWB-Tag-R5/RT1-flex/RT1-flex.kicad_pro) | [Flex drawing](hardware/UWB-Tag-R5/review/RT1-flex.pdf) · [Assembly](hardware/UWB-Tag-R5/RT1-flex/README.md) |
| Anchor V2 | [Design and parts](hardware/UWB-Anchor-V2/README.md) | [Wiring and setup](hardware/UWB-Anchor-V2/Anchor-V2.pdf) · [Firmware](firmware/UWB-Anchor-V2/README.md) · [Tests](hardware/UWB-Anchor-V2/Verification.md) |
| R4 directional option | [Carrier in KiCad](hardware/UWB-Anchor-R4/KiCad/PoE-AoA-Anchor-R4.kicad_pro) | [Schematic](hardware/UWB-Anchor-R4/exports/Anchor-schematic.pdf) · [Design notes](hardware/UWB-Anchor-R4/README.md) |

The tag uses a DWM3001C module. Anchor V2 connects the DWM3001CDK and the RP2350-POE-ETH-Kit with a three-wire harness. The separate R4 design retains the directional radio. The drawings are for prototype review. Physical fit, firmware integration, battery life and crowded-area performance remain open.

- [Hardware](hardware/README.md) covers each board, its parts and previous revisions.
- [CAD](CAD/README.md) contains the current STEP exports and anchor fit template.
- [Firmware](firmware/README.md) contains the Anchor V2 radio, PoE bridge, test receiver and the previous R4 project. The [R6 tag indicator driver](firmware/UWB-Tag-R6/README.md) is available for integration. The full tag application is pending.
- [Software](software/TODO.md) is TODO.
- [Documents](docs/Qualification.md) cover prototype checks and [purchasing records](docs/Procurement.md).
