# v2 · Custom tag and directional PoE anchor

[All prototypes](../../README.md) · [Qualification](docs/Qualification.md) · [Procurement](docs/Procurement.md)

| Current design | Editable project | Reference |
|---|---|---|
| R5 personal tag | [Tag in KiCad](hardware/UWB-Tag-R5/KiCad/Tag.kicad_pro) | [Schematic](hardware/UWB-Tag-R5/review/Tag-schematic.pdf) · [Design notes](hardware/UWB-Tag-R5/README.md) |
| Battery temperature flex | [RT1 in KiCad](hardware/UWB-Tag-R5/RT1-flex/RT1-flex.kicad_pro) | [Flex drawing](hardware/UWB-Tag-R5/review/RT1-flex.pdf) · [Assembly](hardware/UWB-Tag-R5/RT1-flex/README.md) |
| R4 directional anchor | [Carrier in KiCad](hardware/UWB-Anchor-R4/KiCad/PoE-AoA-Anchor-R4.kicad_pro) | [Schematic](hardware/UWB-Anchor-R4/exports/Anchor-schematic.pdf) · [Design notes](hardware/UWB-Anchor-R4/README.md) |

The tag uses a DWM3001C module. The carrier connects the Olimex PoE host and the Qorvo directional radio board. The drawings are for prototype review. Physical fit, firmware integration, battery life and crowded-area performance remain open.

- [Hardware](hardware/README.md) covers each board, its parts and previous revisions.
- [CAD](CAD/README.md) contains the current STEP exports and anchor fit template.
- [Firmware](firmware/README.md) contains the R4 receiver project and its bench tests. The R5 tag port is pending.
- [Software](software/TODO.md) is TODO.
- [Documents](docs/Qualification.md) cover prototype checks and [purchasing records](docs/Procurement.md).
