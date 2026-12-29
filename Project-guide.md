# UWB tracking prototypes

The [project overview](README.md) explains the system. Open [Start.html](Start.html) in a browser from a local copy for a clickable index. Each prototype has its own CAD, hardware, firmware, software and documentation.

| Prototype | Hardware | Start here |
|---|---|---|
| [v1 · development kits](prototype/v1/README.md) | DWM3001CDK tags and anchors, R11 enclosures with the [R12 Anchor-2200 base](prototype/v1/CAD/enclosures-M3-R12/README.md) | [Print and assemble](prototype/v1/docs/Build.md) · [Run the bench](prototype/v1/firmware/README.md) |
| [v2 · custom boards](prototype/v2/README.md) | R6 tag, RT1 flex and [Anchor V2](prototype/v2/hardware/UWB-Anchor-V2/README.md) | [Inspect hardware](prototype/v2/hardware/README.md) · [Check readiness](prototype/v2/docs/Qualification.md) · [Quotes](prototype/v2/docs/Procurement.md) |

The **v** number identifies a prototype family. An **R** number identifies a revision within that family. For example, the R4 tag is an earlier v2 board. Anchor V2 is the wired DWM3001CDK design. R4 identifies the separate directional anchor carrier.

## Shared resources

- [Site references](shared/floor-plans/) include the [footprint drawing](shared/floor-plans/CR312B-footprints-meters.dxf) and [site PDF](shared/floor-plans/CR312B-site-reference.pdf). Use measured coordinates for positioning.
- [Local tools](tools/) contains the J-Link probe list script. The [bench setup guide](prototype/v1/firmware/README.md#prepare-a-new-copy) explains how to install the Python environment and get the shared driver.
- [Path map](shared/organization/paths.csv) translates old paths in saved reports and bookmarks. Use the most specific matching row. The [relocation archive](shared/organization/before-move.zip) contains the original versions of the files with updated paths and the pre-move SHA-256 inventory. Use it to interpret recorded hashes. Original ZIPs, supplier submissions, logs and device backups remain unchanged.

Double-click **UWB Map.cmd** to start the [v1 tracking map](prototype/v1/software/README.md). The [v2 software](prototype/v2/software/TODO.md) is still planned. Existing receiver utilities, tests and embedded applications stay with their firmware.

## Repository contents

The repository includes the design revisions, print files, test sources, packaged firmware, supplier records and site references. Review the site and quotation records before sharing them outside the project.

Installed environments, device memory dumps, programming logs and raw receiver sessions stay on the original bench PC. The relocation archive records the earlier local layout. It is not a device recovery image.
