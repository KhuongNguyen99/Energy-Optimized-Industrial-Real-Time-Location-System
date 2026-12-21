# Anchor R4 PCBWay quotation package

**PCBWay received these four attachments for a quotation on five R4 carriers.** The replacement quote is under review at $70.55 before parts, with fabrication W1126002AS1Y9 at $41.55 and assembly T-1Y10W1126002A at $29.00. No purchase or production release. See the [quote record](../PCBWay-quote-record.md) and [submitted copies](../Submitted-Anchor-R4).

Authoritative source: `D:\UWB development board\prototype\v2\hardware\UWB-Anchor-R4\KiCad\PoE-AoA-Anchor-R4.kicad_pcb`  
Confirmed board SHA-256: `3d8bca6229ae22ac713544c120c57d3fc8afcbec20876794ef2714e675c4913f`

The four files to upload for a **quotation only** are in `Upload`:

- `R4-Gerbers.zip` — eight Gerber layers and separate PTH/NPTH drill files, plus RFQ note.
- `R4-BOM.xlsx` — 11 MPN lines, 21 fitted parts per board.
- `R4-Centroids.zip` — native KiCad SMT positions (13) and calculated THT positions (8).
- `R4-Notes.zip` — RFQ specifications, 52-contact pin map, socket map and full assembly map.

The package asks for five fabricated and assembled carrier boards. It specifies
two copper layers, a 126 × 112 × 1.6 mm board, FR-4 TG150, 1 oz copper,
lead-free HASL, green mask and white silk. It excludes plug-in modules, male
headers and mounting hardware. All fitted components are on top. Physical
module/socket fit and final manufacturer DFM remain to be confirmed before any
production release.

`ChecksFinal/final_audit.json` is the authoritative audit. KiCad 10.0.9 found
zero ERC/DRC violations, zero unconnected items and zero schematic parity
differences. Independent coordinate checks matched all 67 PTH mask openings
on each side, 26 SMT paste openings, 103 plated drill hits and four NPTH drill
hits to the native board. The 13 SMT rotations and all eight THT positions
matched the R3 assembly configuration. Copper and mask plots, socket map and
assembly map were rendered and reviewed. The source files were not edited.

`WorkFinal`, `ChecksFinal` and `UploadFinal` are final build evidence and staging.
`Work`, `Checks` (including `Checks/Smoke`) and any earlier artifacts are
preliminary scratch. `Upload` contains byte-identical copies of the four
audited files in `UploadFinal`. The build scripts run locally. The four reviewed files were submitted separately in Chrome.
