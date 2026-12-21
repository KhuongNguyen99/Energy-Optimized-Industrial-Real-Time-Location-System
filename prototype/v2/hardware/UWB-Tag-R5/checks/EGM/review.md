# R5 standalone Goldfish review evidence

Verdict: [✅ LGTM]

No material findings in the supplied R4-to-R5 change or ten-mainboard quotation package. This verdict applies to engineering quotation review, not fabrication release, thermal/RF performance certification or hardware qualification.

## Scope

Reviewed on 2026-12-20 against `checks/EGM/changes.csv`, with sibling `UWB-Tag-R4` as the before state and `UWB-Tag-R5` as the after state. Read installed EGM `docs/codex.md` and `skills/egm-lite/SKILL.md`, including section 4 persona and binary contract. No conversation history, memory files, website interactions or additional reviewers were consulted. No checklist was used for the standalone review.

All listed hashes matched before and after validation. The inventory accounts for every supplied project file outside the EGM evidence directory. No supplied material was inaccessible.

## Actual files read

Every inventoried before/after file was read for SHA-256 verification. Substantive inspection additionally covered:

- Both revisions of `KiCad/Tag.kicad_pcb` and `Tag.kicad_sch`, using complete S-expression comparison, native loading and exports. Mainboard and flex `.kicad_pro`, schematics, PCBs and linked local symbol/footprint libraries were read by KiCad ERC/DRC and the native audits. The complete U2 `Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm_SolidPad.kicad_mod` was read directly, together with its R4 predecessor comparison and both library tables.
- `design/compare.py`, `audit.py`, `corners.py`, `verify_pair.py`, `assembly.py`, `BUILD.md`; before/after source diffs of `parts.py`, `placement.py`, `sheet.py`, `legend.py`; `R4-pins.json`, `reference.json`, native pad/route data, `review/PCB-parts.csv` and `System-parts.csv`.
- `README.md`, `RT1-flex/README.md`, `checks/Verification.md`, `R4-comparison.json`, `review.json`, `electrical.json`, `tag.xml`, `rebuild.json`, `stack.json`; both PE manifests, their ERC/DRC reports/logs and recorded source/report hashes.
- Entire `checks/CAM/check_via_in_pad.py`, CAM `README.md`, both R4 baseline reports and both R5 final reports.
- All 12 files in `RFQ/Gerber`: four copper layers, two masks, two pastes, two silkscreens, outline and Excellon drill. Both upload ZIP member lists/content were read. Both copies of `Tag-RFQ.txt` were read in full, as were the notes ZIP top/bottom SVG XML files.
- `RFQ/TagR5_10_BOM.xlsx` directly through workbook OOXML and both worksheet contents; complete `TagR5_10_CPL.csv` and `RFQ/files.json`.
- Viewed `review/Tag-top.png` and `Tag-bottom.png`. Extracted and reviewed text from `Tag-schematic.pdf` and `RT1-flex.pdf`. Directly loaded `Tag-envelope.step`, `Tag-short-stack.step` and `Tag-slim-stack.step` with OpenCascade and compared their three `checks/step-*/inventory.json` records.

## Tests and results

Tools: KiCad CLI and Python from `%LOCALAPPDATA%/Programs/KiCad/10.0/bin`, version 10.0.9; Python/Shapely; OpenCascade via `uv run --python 3.11 --with cadquery-ocp==7.8.1.1.post1`.

1. All before/after inventory hashes pass; no unlisted non-EGM files. Gerber ZIP members equal the delivered folder bytes. All four RFQ artifact hashes match.
2. Executed original assertions in `compare.py`, `audit.py`, `corners.py` and `verify_pair.py`, intercepting only report writes in memory. All pass. Verified 44 unchanged placements, 169 unchanged pin assignments, part values/specifications, eight unchanged outline elements, four layers and 1.0 mm thickness. Existing 472 traces and 71 conventional vias remain; precisely three GND tracks and two GND vias are added. The two U2 thermal drill pads and reverse-side duplicate land are removed.
3. Full native structural comparison ignoring UUIDs limits PCB changes to U2, two zone fills, the two vias, three tracks and revision text. Schematic changes are limited to title revision, revision text and U2 footprint property. No additional circuit/setup change was found.
4. Fresh `sch erc --severity-all --exit-code-violations --format json` and `pcb drc --all-track-errors --schematic-parity --severity-all --exit-code-violations --format json` on mainboard and flex: zero violations, unconnected items, parity issues or ignored checks. Mainboard DRC repeated with `--refill-zones` also passes. No board save was requested.
5. Fresh XML netlist matches all 169 saved pin nets. Main J3, flex J1 and RT1 retain TS/GND order. Flex contains no vias and remains unchanged.
6. Fresh KiCad exports of all 11 delivered Gerber layers and plot-origin drill match supplied CAM after removing only generation dates and project metadata. The final comparison retains X2 object/net attributes; an initial `--no-netlist` export was superseded by this matching export.
7. CAM regression on fresh R4 export fails as expected: 73 plated holes including two ComponentDrill holes, contact records only at (8.50, 9.30) and (8.50, 10.40) mm. Fresh R5 export passes: 73 ViaDrill holes, zero contacts. Rerunning the delivered RFQ CAM yields JSON identical to `R5-final.json`, including input/checker hashes. Minimum via-land-to-pad gaps: 0.130 mm front, 0.135227 mm rear. Minimum drill-to-mask gaps: 0.205 mm front, 0.260227 mm rear.
8. CAM self-tests pass: overlap, tangency, clearance, annular-only contact, rotation, macros, rounded-corner bounding-box false positives, actual Gerber parser and ComponentDrill classification. Additional inch-unit and unsupported macro-primitive-7 fixtures reject correctly. Only the self-test temporary-directory location was redirected outside the project; geometric assertions were unchanged.
9. Fresh placement export matches every CPL coordinate, rotation and side: 39 fitted references, six top and 33 bottom; only J1–J5 bare lands excluded. BOM reconciliation passes for all 39 unique references across 26 procurement rows, quantities, values, footprints and source part specifications. Exactly 12 specification-only rows are explicitly subject to approval. No fitted DNP variant is added.
10. Direct STEP inspection reproduces 42 mainboard solids and 22.80 × 32.43 × 5.83 mm populated size, 46 solids per stack and the 30.50 × 36.73 × 20.02 mm / 27.00 × 40.23 × 20.02 mm stack dimensions. Recomputed RT1 clearances: 0.632949 mm nominal, 0.324230 mm with the documented expansion. STEP hashes match their inventories.
11. Electrical assertions include negative controls for old charge target/resistor, old thermistor curve, insufficient effective capacitance, excess ESR, delayed regulator response and the 110 µC/report annual-budget failure. The relocated thermal path is explicitly unqualified; 0.120 W is correctly described as an operating-point screen, not a worst-case heat bound. Supplier review and measurements remain open.
12. Both RFQ note copies specify exactly ten rigid mainboard assemblies, quotation only, with no authorization to purchase parts or manufacture. Sensor flex, battery/PCM, Qi receiver, NFC loop, wiring, fixture, enclosure and supports are excluded. Normal tenting is requested; filled/capped via-in-pad processing is absent. Stencil, pin-1, panel support, exact unspecified MPNs and stackup/finish remain explicit review items.

## Limits and source preservation

Full script-driven regeneration was not repeated; its saved report was reviewed. Native geometry, circuit, CAM, placement, source hashes, electrical checks and mechanical bounds were independently rerun. Hardware, solder-process, thermal, RF/NFC, enclosure and supplier-commercial acceptance were not certified. These remain explicit open items in the quotation documentation. Unchanged external component specifications were not revalidated on websites.

Temporary reports/exports were created outside the project and removed. KiCad created `RT1-flex/RT1-flex.kicad_prl` during validation; that generated UI-state file was removed, restoring the exact supplied inventory. Final hash verification confirms no supplied file was changed. The only retained review edit is this report.
