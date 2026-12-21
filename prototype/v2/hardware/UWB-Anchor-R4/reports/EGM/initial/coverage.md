# Goldfish R4 review coverage

Scope: standalone non-Git EGM-Lite section 4 review of the supplied 191-row changes.csv inventory. No active checklist. Fresh reviewer did not retrieve memory/history, delegate, use browser/network, or access hardware. Writes were limited to this review/coverage pair and `%TEMP%/goldfish-r4-review`. This is not fabrication approval.

## Required standards read

- `C:/Users/phape/.codex/plugins/cache/openai-curated-remote/egm/0.2.0/docs/codex.md` read in full.
- `C:/Users/phape/.codex/plugins/cache/openai-curated-remote/egm/0.2.0/skills/egm-lite/SKILL.md` read in full, including section 4 persona, rubric and binary finding contract.
- Parent-supplied task requirement, carrier-only five-board RFQ scope, R5 preservation requirement, and file-write restrictions applied. No other standard file was supplied.

## Inventory access and evidence

- All 191 rows were read. All before/after files exist. SHA-256 was independently recomputed for every supplied side at review start and again at review end; all match the inventory. Counts: 57 added, 65 modified, 17 removed, 52 unchanged. Removed entries are baseline files retained outside the new R4 package.
- All 152 entries of `reports/R5-unchanged.csv` and all 212 entries of `reports/R3-unchanged.csv` match current bytes at their workspace-relative paths.
- Board reviewed: `3d8bca6229ae22ac713544c120c57d3fc8afcbec20876794ef2714e675c4913f`.
- Changed Python/shell/documentation content and before/after diffs were inspected. Unchanged software, models and data were scoped by exact byte equality rather than treated as new implementation. All JSON was parsed; generated geometry and native/netlist files were inspected through structural tools and invariants.
- All 28 footprint diffs normalize exactly to UUID changes and the required PTH mask-layer additions; no other footprint text changed.
- The complete XML schematic net-to-pin contract matches R3. KiCad loads both boards. Exact comparison of every footprint reference, value, MPN, position, orientation, and every pad number, position, size, drill, net, shape, attribute and orientation matches R3. The four outline segments match exactly. Layer count changes 4 to 2; thickness stays 1.6 mm.
- Actual four R4 attachment archives were opened with ZIP CRC checks and every member read. XLSX cells, RFQ text, SMT/THT CSVs and all 52 socket map entries were inspected. Every SMT placement and pin-map coordinate/net matches the loaded board. Counts remain 21 fitted parts, 11 MPNs, 13 SMT and 8 THT, six female strips and two switches, with plug-in modules excluded.
- The four old R3 quote archives were opened and their contents/contract compared. The baseline BOM notes named files present in the old Notes archive; the new archive renaming creates finding 1.
- PE/fab source manifests and CAM/assembly/fab attachment manifests all match actual files. All raw native check reports and relevant logs were read. No ignored DRC/ERC checks were found.
- Current and baseline PDFs were accessible; R4 schematic, fit template and review PDF text were extracted. Exported concept PNG and supplier assembly/socket maps, front/back copper, front/back mask and outline PNGs were visually inspected. SVGs and STEP output are covered by the matching native exports/structural evidence and STEP inventory; no physical fit is inferred.
- Loaded vendor Rev N PCB independently confirms R36 (10 kOhm CS pull-up), R46 (220 Ohm GPIO2/SD path) and unpopulated R42. Saved Qorvo guide pages 2, 5 and 10 and saved Olimex schematic were opened; native input board was loaded.
- Local Markdown links were checked for existence. Remote links were not fetched under the explicit no-network scope. No literal UNVERIFIED/ACK lifecycle tags were found in reviewed Markdown; hardware/final DFM limits remain explicitly described in prose.

## Tests independently executed

All generated test artifacts are under `%TEMP%/goldfish-r4-review`, not in the source package.

1. KiCad 10.0.9 `pcb drc --refill-zones --schematic-parity --all-track-errors --severity-all --exit-code-violations --format json` against a scratch copy: 0 violations, 0 unconnected items, 0 parity issues. `sch erc --severity-all --exit-code-violations --format json`: 0 violations.
2. Independently exported all eight Gerbers and two Excellon files from a scratch native copy. Exact contents equal the uploaded archive members after removing only creation timestamp lines. Copper, mask, paste, silk, outline and drill contents are unchanged by the comparison.
3. `design/check_rfq.py` in scratch project: passes source/attachment hashes, mask/paste coordinates, drill coordinates, references and wrong-position rejection.
4. `design/audit.py` using bundled KiCad Python in scratch project: passes native electrical map, vendor/Uno coordinate contract, all layers/keepouts/masks, zero via-in-pad, preserved features, 52 modeled header pins, STEP hash and two deliberately incorrect net maps rejected.
5. `reports/return-check/check_return_plane.py` with `--self-test --net-regex (^|/)(CS|MOSI|MISO|SCK|IRQ|WAKE)(_HOST)?$` and output redirected to scratch: exact result JSON equality to saved latest report. One connected B.Cu ground region; all examined interior nominal-width routes supported; terminal antipad gaps remain explicitly reported; deliberate 0.40 mm WAKE slot detected.
6. `python -B -m unittest discover -s <scratch>/project/analysis -p test_capacity.py -v`: all 11 tests pass.

Not rerun: full native C/mock/UDP/Xtensa suites (production source is byte-identical to R3; supplied passing logs and changed runner were reviewed). No target link, hardware measurements, network submission, physical-fit validation, impedance analysis or manufacturing approval was performed. The report does not claim them.

## Rubric disposition

- Thread/state: no receive/runtime logic changes. Build scripts use synchronous subprocesses, source hashes, fresh output requirements, and fail-closed checks. No new concurrency defect established.
- Boundaries/tests: geometry, archive contents, source/attachment identity, two incorrect net maps, wrong-position fixture, and return-slot negative control checked. Failures were not hidden or exclusions added.
- Scope: size, features and electrical interfaces preserved; tag baseline verified; quote remains five carriers and excludes modules.
- Factual/link contract: two material regressions are reported in review.md. Remaining physical/firmware release gates stay open and are not confused with quote readiness.

## Per-target coverage

Every row below includes recomputed before/after hashes. Methods describe content inspection in addition to that universal integrity check.

| Inventory line | Status | Target | Content inspection |
|---:|---|---|---|
| 2 | unchanged | `UWB-Anchor-R4/Assembly-BOM.csv` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 3 | unchanged | `UWB-Anchor-R4/Assembly/M1-concept.step` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 4 | unchanged | `UWB-Anchor-R4/Assembly/M2-concept.step` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 5 | modified | `UWB-Anchor-R4/Assembly/envelopes.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 6 | unchanged | `UWB-Anchor-R4/BOM.csv` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 7 | unchanged | `UWB-Anchor-R4/KiCad/Anchor.kicad_sym` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 8 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/C1_C_0805_2012Metric.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 9 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/C2_C_0805_2012Metric.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 10 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/C3_C_0805_2012Metric.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 11 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/C4_C_0805_2012Metric.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 12 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/C5_C_0805_2012Metric.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 13 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/D1_LED_0805_2012Metric.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 14 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/H1_MountingHole_3.2mm_M3.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 15 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/H2_MountingHole_3.2mm_M3.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 16 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/H3_MountingHole_3.2mm_M3.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 17 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/H4_MountingHole_3.2mm_M3.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 18 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/Olimex_ESP32_POE_ISO_RevN.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 19 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/QM33120WEVB_Arduino.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 20 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/R1_R_0805_2012Metric.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 21 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/R2_R_0805_2012Metric.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 22 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/R3_R_0805_2012Metric.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 23 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/R4_R_0805_2012Metric.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 24 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/R5_R_0805_2012Metric.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 25 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/R6_R_0805_2012Metric.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 26 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/R7_R_0805_2012Metric.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 27 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/SW1_SW_PUSH_6mm.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 28 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/SW2_SW_PUSH_6mm.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 29 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/TP1_TestPoint_THTPad_D2.0mm_Drill1.0mm.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 30 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/TP2_TestPoint_THTPad_D2.0mm_Drill1.0mm.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 31 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/TP3_TestPoint_THTPad_D2.0mm_Drill1.0mm.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 32 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/TP4_TestPoint_THTPad_D2.0mm_Drill1.0mm.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 33 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/TP5_TestPoint_THTPad_D2.0mm_Drill1.0mm.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 34 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/TP6_TestPoint_THTPad_D2.0mm_Drill1.0mm.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 35 | modified | `UWB-Anchor-R4/KiCad/Anchor.pretty/TP7_TestPoint_THTPad_D2.0mm_Drill1.0mm.kicad_mod` | Normalized before/after text plus loaded board pad inventory; only UUID/mask change |
| 36 | unchanged | `UWB-Anchor-R4/KiCad/M1-concept.step` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 37 | unchanged | `UWB-Anchor-R4/KiCad/M2-concept.step` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 38 | removed | `UWB-Anchor-R3/KiCad/PoE-AoA-Anchor-R3.kicad_pcb` | Native load, full pad/net/outline comparison, project rules, independent ERC/DRC/parity |
| 39 | removed | `UWB-Anchor-R3/KiCad/PoE-AoA-Anchor-R3.kicad_pro` | Native load, full pad/net/outline comparison, project rules, independent ERC/DRC/parity |
| 40 | removed | `UWB-Anchor-R3/KiCad/PoE-AoA-Anchor-R3.kicad_sch` | Native load, full pad/net/outline comparison, project rules, independent ERC/DRC/parity |
| 41 | added | `UWB-Anchor-R4/KiCad/PoE-AoA-Anchor-R4.kicad_pcb` | Native load, full pad/net/outline comparison, project rules, independent ERC/DRC/parity |
| 42 | added | `UWB-Anchor-R4/KiCad/PoE-AoA-Anchor-R4.kicad_pro` | Native load, full pad/net/outline comparison, project rules, independent ERC/DRC/parity |
| 43 | added | `UWB-Anchor-R4/KiCad/PoE-AoA-Anchor-R4.kicad_sch` | Native load, full pad/net/outline comparison, project rules, independent ERC/DRC/parity |
| 44 | modified | `UWB-Anchor-R4/KiCad/fp-lib-table` | Native load, full pad/net/outline comparison, project rules, independent ERC/DRC/parity |
| 45 | unchanged | `UWB-Anchor-R4/KiCad/sym-lib-table` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 46 | modified | `UWB-Anchor-R4/README.md` | Text/diff read; factual claims, qualification boundaries and local links checked |
| 47 | removed | `PCBWay-RFQ/Upload/AnchorR3_5_BOM.xlsx` | ZIP CRC and every member read; package contract, cells, mappings/native outputs compared |
| 48 | removed | `PCBWay-RFQ/Upload/AnchorR3_5_CPL.zip` | ZIP CRC and every member read; package contract, cells, mappings/native outputs compared |
| 49 | removed | `PCBWay-RFQ/Upload/AnchorR3_5_Gerber.zip` | ZIP CRC and every member read; package contract, cells, mappings/native outputs compared |
| 50 | removed | `PCBWay-RFQ/Upload/AnchorR3_5_Notes.zip` | ZIP CRC and every member read; package contract, cells, mappings/native outputs compared |
| 51 | added | `UWB-Anchor-R4/RFQ/R4-BOM.xlsx` | ZIP CRC and every member read; package contract, cells, mappings/native outputs compared |
| 52 | added | `UWB-Anchor-R4/RFQ/R4-Centroids.zip` | ZIP CRC and every member read; package contract, cells, mappings/native outputs compared |
| 53 | added | `UWB-Anchor-R4/RFQ/R4-Gerbers.zip` | ZIP CRC and every member read; package contract, cells, mappings/native outputs compared |
| 54 | added | `UWB-Anchor-R4/RFQ/R4-Notes.zip` | ZIP CRC and every member read; package contract, cells, mappings/native outputs compared |
| 55 | modified | `UWB-Anchor-R4/Radio-Pinout.csv` | Rows parsed; before/after hash/coordinate/net/report values inspected |
| 56 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/R4-AssemblyMap.png` | Image viewed; corresponding native/assembly output inspected |
| 57 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/R4-AssemblyMap.svg` | SVG structure read; corresponding rendered/native geometry inspected |
| 58 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/R4-SocketMap.png` | Image viewed; corresponding native/assembly output inspected |
| 59 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/R4-SocketMap.svg` | SVG structure read; corresponding rendered/native geometry inspected |
| 60 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/commands.log` | Log/report content read; scope and reported outcomes compared with source and current checks |
| 61 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/drc.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 62 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/erc.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 63 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/final_audit.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 64 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/native_smt.csv` | Rows parsed; before/after hash/coordinate/net/report values inspected |
| 65 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/report.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 66 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/svg/PoE-AoA-Anchor-R4-B_Cu.png` | Image viewed; corresponding native/assembly output inspected |
| 67 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/svg/PoE-AoA-Anchor-R4-B_Cu.svg` | SVG structure read; corresponding rendered/native geometry inspected |
| 68 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/svg/PoE-AoA-Anchor-R4-B_Mask.png` | Image viewed; corresponding native/assembly output inspected |
| 69 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/svg/PoE-AoA-Anchor-R4-B_Mask.svg` | SVG structure read; corresponding rendered/native geometry inspected |
| 70 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/svg/PoE-AoA-Anchor-R4-Edge_Cuts.png` | Image viewed; corresponding native/assembly output inspected |
| 71 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/svg/PoE-AoA-Anchor-R4-Edge_Cuts.svg` | SVG structure read; corresponding rendered/native geometry inspected |
| 72 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/svg/PoE-AoA-Anchor-R4-F_Cu.png` | Image viewed; corresponding native/assembly output inspected |
| 73 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/svg/PoE-AoA-Anchor-R4-F_Cu.svg` | SVG structure read; corresponding rendered/native geometry inspected |
| 74 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/svg/PoE-AoA-Anchor-R4-F_Mask.png` | Image viewed; corresponding native/assembly output inspected |
| 75 | added | `PCBWay-RFQ/Anchor-R4/ChecksFinal/svg/PoE-AoA-Anchor-R4-F_Mask.svg` | SVG structure read; corresponding rendered/native geometry inspected |
| 76 | added | `PCBWay-RFQ/Anchor-R4/audit_final.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 77 | removed | `PCBWay-RFQ/Anchor-R3/bom.mjs` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 78 | added | `PCBWay-RFQ/Anchor-R4/build_rfq.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 79 | removed | `PCBWay-RFQ/Anchor-R3/finalize.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 80 | removed | `PCBWay-RFQ/Anchor-R3/fix_mask.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 81 | removed | `PCBWay-RFQ/Anchor-R3/map.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 82 | removed | `PCBWay-RFQ/Anchor-R3/prepare.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 83 | modified | `UWB-Anchor-R4/Verification.md` | Text/diff read; factual claims, qualification boundaries and local links checked |
| 84 | modified | `UWB-Anchor-R4/analysis/README.md` | Text/diff read; factual claims, qualification boundaries and local links checked |
| 85 | modified | `UWB-Anchor-R4/analysis/Results.md` | Text/diff read; factual claims, qualification boundaries and local links checked |
| 86 | unchanged | `UWB-Anchor-R4/analysis/capacity-results.csv` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 87 | unchanged | `UWB-Anchor-R4/analysis/capacity.py` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 88 | unchanged | `UWB-Anchor-R4/analysis/coordinated-slots.csv` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 89 | unchanged | `UWB-Anchor-R4/analysis/load-sensitivity.csv` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 90 | unchanged | `UWB-Anchor-R4/analysis/scheduled-diversity.csv` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 91 | unchanged | `UWB-Anchor-R4/analysis/test_capacity.py` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 92 | unchanged | `UWB-Anchor-R4/analysis/transport-budget.csv` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 93 | unchanged | `UWB-Anchor-R4/app/CMakeLists.txt` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 94 | modified | `UWB-Anchor-R4/app/README.md` | Text/diff read; factual claims, qualification boundaries and local links checked |
| 95 | modified | `UWB-Anchor-R4/app/check_objects.sh` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 96 | unchanged | `UWB-Anchor-R4/app/main/CMakeLists.txt` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 97 | modified | `UWB-Anchor-R4/app/main/Kconfig.projbuild` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 98 | unchanged | `UWB-Anchor-R4/app/main/app_main.c` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 99 | unchanged | `UWB-Anchor-R4/app/sdkconfig.defaults` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 100 | modified | `UWB-Anchor-R4/design/audit.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 101 | modified | `UWB-Anchor-R4/design/build_anchor.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 102 | added | `UWB-Anchor-R4/design/check_rfq.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 103 | modified | `UWB-Anchor-R4/design/draw_anchor.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 104 | modified | `UWB-Anchor-R4/design/fit_sheet.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 105 | modified | `UWB-Anchor-R4/design/lengths.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 106 | unchanged | `UWB-Anchor-R4/design/pads.json` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 107 | modified | `UWB-Anchor-R4/design/router.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 108 | modified | `UWB-Anchor-R4/design/routes.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 109 | unchanged | `UWB-Anchor-R4/design/shield.json` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 110 | modified | `UWB-Anchor-R4/design/summary.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 111 | removed | `UWB-Anchor-R3/exports/Anchor-R3-review.pdf` | PDF parsed; R4 page text and source-generation delta inspected |
| 112 | added | `UWB-Anchor-R4/exports/Anchor-R4-review.pdf` | PDF parsed; R4 page text and source-generation delta inspected |
| 113 | modified | `UWB-Anchor-R4/exports/Anchor-concept.png` | Image viewed; corresponding native/assembly output inspected |
| 114 | modified | `UWB-Anchor-R4/exports/Anchor-concept.step` | STEP bytes/hash, generation delta and matching 144-solid inventory/bounds inspected |
| 115 | modified | `UWB-Anchor-R4/exports/Anchor-fit-1to1.pdf` | PDF parsed; R4 page text and source-generation delta inspected |
| 116 | modified | `UWB-Anchor-R4/exports/Anchor-schematic.pdf` | PDF parsed; R4 page text and source-generation delta inspected |
| 117 | modified | `UWB-Anchor-R4/exports/B.Cu.svg` | SVG structure read; corresponding rendered/native geometry inspected |
| 118 | modified | `UWB-Anchor-R4/exports/F.Cu.svg` | SVG structure read; corresponding rendered/native geometry inspected |
| 119 | removed | `UWB-Anchor-R3/exports/In1.Cu.svg` | SVG structure read; corresponding rendered/native geometry inspected |
| 120 | removed | `UWB-Anchor-R3/exports/In2.Cu.svg` | SVG structure read; corresponding rendered/native geometry inspected |
| 121 | modified | `UWB-Anchor-R4/firmware/README.md` | Text/diff read; factual claims, qualification boundaries and local links checked |
| 122 | unchanged | `UWB-Anchor-R4/firmware/espidf/r3_rx/CMakeLists.txt` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 123 | unchanged | `UWB-Anchor-R4/firmware/espidf/r3_rx/r3_ethernet.c` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 124 | unchanged | `UWB-Anchor-R4/firmware/espidf/r3_rx/r3_ethernet.h` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 125 | unchanged | `UWB-Anchor-R4/firmware/include/r3_rx.h` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 126 | unchanged | `UWB-Anchor-R4/firmware/src/r3_rx.c` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 127 | unchanged | `UWB-Anchor-R4/firmware/tests/RESULTS.md` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 128 | unchanged | `UWB-Anchor-R4/firmware/tests/generate_stream.c` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 129 | unchanged | `UWB-Anchor-R4/firmware/tests/generate_stream.sh` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 130 | unchanged | `UWB-Anchor-R4/firmware/tests/golden.hex` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 131 | unchanged | `UWB-Anchor-R4/firmware/tests/run.sh` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 132 | unchanged | `UWB-Anchor-R4/firmware/tests/test_rx.c` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 133 | modified | `UWB-Anchor-R4/host/README.md` | Text/diff read; factual claims, qualification boundaries and local links checked |
| 134 | unchanged | `UWB-Anchor-R4/host/brackets.py` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 135 | unchanged | `UWB-Anchor-R4/host/collector.py` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 136 | unchanged | `UWB-Anchor-R4/host/fleet_fixture.c` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 137 | unchanged | `UWB-Anchor-R4/host/proposed-5000.csv` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 138 | unchanged | `UWB-Anchor-R4/host/slot_plan.py` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 139 | unchanged | `UWB-Anchor-R4/host/test_all.sh` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 140 | unchanged | `UWB-Anchor-R4/host/test_system.py` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 141 | unchanged | `UWB-Anchor-R4/host/test_udp.py` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 142 | unchanged | `UWB-Anchor-R4/inputs/ESP32-PoE-ISO_Rev_N.kicad_pcb` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 143 | unchanged | `UWB-Anchor-R4/inputs/ESP32-PoE-ISO_Rev_N.pdf` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 144 | unchanged | `UWB-Anchor-R4/inputs/Qorvo-guide.pdf` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 145 | unchanged | `UWB-Anchor-R4/radio/CMakeLists.txt` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 146 | modified | `UWB-Anchor-R4/radio/README.md` | Text/diff read; factual claims, qualification boundaries and local links checked |
| 147 | unchanged | `UWB-Anchor-R4/radio/esp_idf/r3_esp_radio.c` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 148 | unchanged | `UWB-Anchor-R4/radio/include/r3_esp_radio.h` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 149 | unchanged | `UWB-Anchor-R4/radio/include/r3_qm33120.h` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 150 | unchanged | `UWB-Anchor-R4/radio/include/r3_u3.h` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 151 | unchanged | `UWB-Anchor-R4/radio/src/r3_qm33120.c` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 152 | unchanged | `UWB-Anchor-R4/radio/src/r3_u3.c` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 153 | unchanged | `UWB-Anchor-R4/radio/tests/test_qm33120.c` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 154 | added | `UWB-Anchor-R4/reports/CAM.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 155 | modified | `UWB-Anchor-R4/reports/PE/drc.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 156 | modified | `UWB-Anchor-R4/reports/PE/drc.log` | Log/report content read; scope and reported outcomes compared with source and current checks |
| 157 | modified | `UWB-Anchor-R4/reports/PE/erc.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 158 | modified | `UWB-Anchor-R4/reports/PE/erc.log` | Log/report content read; scope and reported outcomes compared with source and current checks |
| 159 | modified | `UWB-Anchor-R4/reports/PE/manifest.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 160 | unchanged | `UWB-Anchor-R4/reports/PE/version.log` | Exact before/after byte equality; baseline retained; relevant contracts cross-checked |
| 161 | added | `UWB-Anchor-R4/reports/R3-unchanged.csv` | Rows parsed; before/after hash/coordinate/net/report values inspected |
| 162 | removed | `UWB-Anchor-R3/reports/R4-unchanged.csv` | Rows parsed; before/after hash/coordinate/net/report values inspected |
| 163 | added | `UWB-Anchor-R4/reports/R5-unchanged.csv` | Rows parsed; before/after hash/coordinate/net/report values inspected |
| 164 | modified | `UWB-Anchor-R4/reports/STEP/inventory.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 165 | added | `UWB-Anchor-R4/reports/assembly-audit.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 166 | added | `UWB-Anchor-R4/reports/build-drc.txt` | Log/report content read; scope and reported outcomes compared with source and current checks |
| 167 | modified | `UWB-Anchor-R4/reports/contract.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 168 | added | `UWB-Anchor-R4/reports/fab.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 169 | modified | `UWB-Anchor-R4/reports/lengths.csv` | Rows parsed; before/after hash/coordinate/net/report values inspected |
| 170 | modified | `UWB-Anchor-R4/reports/native-tests.log` | Log/report content read; scope and reported outcomes compared with source and current checks |
| 171 | modified | `UWB-Anchor-R4/reports/netlist.xml` | XML parsed; full schematic net contract compared |
| 172 | added | `UWB-Anchor-R4/reports/rebuild.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 173 | added | `UWB-Anchor-R4/reports/return-check/README.md` | Text/diff read; factual claims, qualification boundaries and local links checked |
| 174 | added | `UWB-Anchor-R4/reports/return-check/audit_manifest.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 175 | added | `UWB-Anchor-R4/reports/return-check/check_return_plane.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 176 | added | `UWB-Anchor-R4/reports/return-check/independent-drc.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 177 | added | `UWB-Anchor-R4/reports/return-check/independent-review.md` | Text/diff read; factual claims, qualification boundaries and local links checked |
| 178 | added | `UWB-Anchor-R4/reports/return-check/inspect_routing.py` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 179 | added | `UWB-Anchor-R4/reports/return-check/latest/exported_geometry.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 180 | added | `UWB-Anchor-R4/reports/return-check/latest/return_plane_map.svg` | SVG structure read; corresponding rendered/native geometry inspected |
| 181 | added | `UWB-Anchor-R4/reports/return-check/latest/return_plane_report.md` | Text/diff read; factual claims, qualification boundaries and local links checked |
| 182 | added | `UWB-Anchor-R4/reports/return-check/latest/return_plane_results.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 183 | added | `UWB-Anchor-R4/reports/return-check/r3-reference/exported_geometry.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 184 | added | `UWB-Anchor-R4/reports/return-check/r3-reference/return_plane_map.svg` | SVG structure read; corresponding rendered/native geometry inspected |
| 185 | added | `UWB-Anchor-R4/reports/return-check/r3-reference/return_plane_report.md` | Text/diff read; factual claims, qualification boundaries and local links checked |
| 186 | added | `UWB-Anchor-R4/reports/return-check/r3-reference/return_plane_results.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 187 | added | `UWB-Anchor-R4/reports/return-check/routing_details.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 188 | added | `UWB-Anchor-R4/reports/return-check/routing_geometry.json` | JSON parsed; source hashes, structured invariants and associated generation/audit compared |
| 189 | added | `UWB-Anchor-R4/reports/software/README.md` | Text/diff read; factual claims, qualification boundaries and local links checked |
| 190 | added | `UWB-Anchor-R4/reports/software/local-checks.log` | Log/report content read; scope and reported outcomes compared with source and current checks |
| 191 | added | `UWB-Anchor-R4/reports/software/run-local-checks.sh` | Source/diff read; direct consumers, output contracts and relevant checks inspected |
| 192 | removed | `UWB-Anchor-R3/reports/xtensa-check.log` | Log/report content read; scope and reported outcomes compared with source and current checks |
