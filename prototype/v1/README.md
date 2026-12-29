# v1 · DWM3001CDK bench

[All prototypes](../../README.md) · [Build guide](docs/Build.md) · [Bench guide](firmware/README.md) · [R11 interactive model](CAD/enclosures-M3-R11/Preview.html)

Qorvo DWM3001CDK boards serve as both tags and anchors. The current bench uses two tags and four anchors. The Anchor-2200 uses the [R12 replacement base](CAD/enclosures-M3-R12/README.md) with the R11 keeper, deck and lid. Tag-300 and Anchor-800 use R11 throughout.

| Area | Contents |
|---|---|
| [CAD](CAD/README.md) | R12 Anchor-2200 base, R11 geometry, Bambu H2D files, earlier cases and clamp studies |
| [Hardware](hardware/README.md) | Rev A wiring, KiCad, component references and harness drawings |
| [Firmware](firmware/README.md) | TDoA source, packaged images, board assignments, BLE receiver tools, tests and backups |
| [UWB Tracker](software/README.md) | Run **UWB Map.cmd** from the project root for BLE discovery and the live XY grid |
| [Documents](docs/Build.md) | Assembly sequence, bring-up and checks |

The U2 radio frame version belongs to this bench. It is independent of the v2 custom hardware revision. Check the [board assignments](firmware/tdoa/README.md) before using a programmer.
