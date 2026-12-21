# DWM3001CDK C2 • R09 M3 enclosures

Use **white lids and black bases** for every enclosure. Print the two Tag-300 decks in **red** and the four anchor decks in **blue**. Use the correct part for each battery size. The STEP and 3MF files carry the colors. The STL files have the same geometry as R08. Existing parts and page 4 wire lengths still fit.

[Filament plan](Filament-plan.png) · [Print instructions](Print/By-color/Print-instructions.txt) · [R08 geometry and STEP color checks](checks/R08-compatible.json)

## Print by color

For two of each model, use the four plates below. Each run needs just one spool. Check the selected filament in your slicer before each run. The previews use representative shades.

| 3MF plate | Contents of one plate | Runs | Finished parts |
|---|---|---:|---:|
| [Black bases](Print/By-color/Black-bases-print-twice.3mf) | One per model | 2 | 6 |
| [White lids](Print/By-color/White-lids-print-twice.3mf) | One per model | 2 | 6 |
| [Blue decks](Print/By-color/Blue-decks-print-once.3mf) | Two Anchor-800 and two Anchor-2200 | 1 | 4 |
| [Red decks](Print/By-color/Red-decks-print-once.3mf) | Two Tag-300 | 1 | 2 |

The three individual case plates further down are another way to print the same parts. Choose one set of plates to avoid making duplicates. Individual STLs are available in each model folder.

## Wire retention

All three cases use alternating C-clamps on the **base and deck**. W1 and W2 pass under one wide pair of hooks. W3 has a separate pair, with a second pair at the bend in the 800. Two deck pairs follow W4 to J1 positive and one guides W5 to J1 negative. Adjacent hooks open on opposite sides. Each hook is integral to its printed part.

The Tag-300 W3 clamp retains the approved 2.75 mm equal arms, 1.85 mm flush uprights and 3.00 mm gap. Color coding in section drawings distinguishes features. Use the filament plan for spool selection. [R07 and R09 sections](Roof-detail.png) · [Clamp lengths](Clamp-lengths.png) · [Approved STEP check](checks/W3-approval.json)

[Interactive 3D viewer](Preview.html) · [Battery hooks](Hook-detail.png) · [W3 hooks](Hook-W3.png) · [Deck hooks](Hook-deck.png) · [Wire guide](Wire-guide.pdf) · [Hardware and materials](Parts.csv)

## Clamp lengths

Measure **along the wire** from the outside end of the first hook to the far end of the second. The gap is the clear space between their facing ends. The dimensions exclude the flared support at floor level. All dimensions are in mm.

| Use | First hook | Gap | Second hook | Total |
|---|---:|---:|---:|---:|
| Battery W1/W2 on all bases | 3.0 | 5.0 | 2.5 | **10.5** |
| Tag-300 W3 on base | 2.75 | 3.0 | 2.75 | **8.5** |
| Standard deck wire | 3.0 | 3.0 | 2.5 | **8.5** |
| Compact single wire | 1.8 | 2.5 | 1.8 | **6.1** |

W4 always uses standard pairs. W3 has equal 2.75 mm arms on the 300 and compact arms on the 800 and 2200. W5 is standard on the 300 and 2200 and compact on the 800. For W1/W2, the 3.00 mm **joint thickness** is measured across the wire path, perpendicular to the lengths in the table.

## First print

1. Measure your 26 AWG wire over the insulation. The model assumes a **1.40 mm outside diameter**. Print [the fit sample](Print/26AWG-fit.stl) in your intended material. On the 20 × 57 mm sample, start at the shallow end. The six rows are standard deck, compact deck, 2.00 mm battery pitch, 2.54 mm battery pitch, Tag-300 W3 and compact W3. The separate [M3 joint sample](Print/M3-joint-sample.stl) checks your hardware.
2. Let the sample cool. Use loose, unpowered wire. Viewed from above, angle a short section across the gap between the open sides. Start about 60° from the groove for a single wire or 70° for two parallel wires. Lower between the tips and turn parallel to seat. Check all six rows. Unseat and reseat it several times. Reject whitening, cracking, separating layers, a collapsed tip, shaved insulation or a lead that comes out during ordinary handling. Keep pulling loads off these guides.
3. Print [Wire-guide.pdf](Wire-guide.pdf) on US Letter at **100% / actual size**. Pages 1–3 show both layers at 1:1. Page 4 has a cut template. Confirm its 50 mm scale with a ruler. [Wire-lengths.csv](Wire-lengths.csv) has the individual dimensions, termination allowances and prewired measurements. [Parts.csv](Parts.csv) covers all six devices.
4. Open Preview.html locally, select the case, then choose **W1/W2 C-hooks**, **W3 C-hooks**, **W4 C-hooks** or **W5 C-hooks**. Toggle the wires or step through multiple pairs. Use the base, deck and full views to check the route and connector orientations.

## Slicing on a 0.4 mm nozzle

Each individual case plate below contains one base, deck and lid. Dimensions are in millimeters. Use 100% scale. Keep the base and deck flat with the hooks up. Print the lid exterior face down. The layouts fit 180 × 180 mm. Each 3MF stores part positions directly in the mesh to preserve spacing across slicers. Individual STLs are alongside each plate.

| Case | Outside mm, excluding stem | Pack envelope mm | Charger | W5 hooks |
|---|---|---|---|---|
| [Tag-300](Print/Tag-300/Tag-300.3mf) | 62.7 × 74.8 × 30.6 | 20 × 26 × 6 | 4410, USB down | Standard |
| [Anchor-800](Print/Anchor-800/Anchor-800.3mf) | 62.7 × 82.7 × 31.2 | 36.5 × 25 × 8 | 6091, USB right | Compact |
| [Anchor-2200](Print/Anchor-2200/Anchor-2200.3mf) | 62.7 × 79.2 × 33.0 | 34 × 52 × 10 | V1008, USB down | Standard |

PrusaSlicer 2.9.6 was checked with 0.15 mm layers including the first layer, 0.45 mm nominal extrusion width, Arachne, four perimeters, six top and six bottom layers, 25% infill and supports off. The 3MF files include geometry and display colors. No printer or spool slots are assigned. Choose your machine and filament profile before slicing. Check the hook paths, USB port lintels, screw and nut seats, and lettering. Test one unit before making its duplicate.

## FDM reinforcement

[Sections through the battery hooks](Base-sections.png) · [Sections through the deck hooks](Hook-sections.png)

- Every hook roof has a continuous bevel between two tangent rounds. The two-wire profile uses radii of 0.72 mm at the crown and 0.48 mm at the upright. Tag-300 W3 uses 0.55 mm and 0.39 mm. The other single-wire hooks use 0.50 mm and 0.32 mm. The bevel is on the outer surface.
- Both battery hooks meet their support across **3.00 mm**. The full width continues at least 0.50 mm above wire center. The rear hook on the 2200 remains integral with the switch fence. Its outer bevel is partly hidden by the fence. Both battery hook positions are unchanged.
- The inner profile and nose radius are unchanged. The ramp advances 0.20 mm horizontally per 0.15 mm layer. Side entry lets the wire turn into place without prying the hooks apart.
- Tag-300 W3 has 1.85 mm uprights flush with both feet and 0.88 mm rounds on the tapered support. The other single-wire uprights remain 1.40 mm thick. Deck feet measure 1.85 mm. Compact W3 feet measure 1.60 mm to preserve the 0.45 mm pack allowance on each side. The flared shelves extend to the base floor.
- Each wide pair has a 5 mm gap between the 3.0 and 2.5 mm arms. The two leads keep their connector pitch of 2.00 mm for the 300 and 800, or 2.54 mm for the 2200. The crown sits 3.03 or 3.2325 mm above the wire centerline. W3 hooks rise 2.025 mm and clear the underside of the deck by 0.375 mm.
- Standard deck hooks measure 3.0 and 2.5 mm along the wire with a 3.0 mm gap. Compact pairs have 1.8 mm arms with a 2.5 mm gap. The 800 and 2200 use compact W3 pairs. Only the 800 uses a compact W5 pair. The deck hooks rise 1.95 mm above the deck, leaving 0.25 mm to the board. Grooves are 2.05 mm wide and 0.94 mm deep except for the 1.05 mm deep W5 groove in the 800. A 0.64 mm recess on each open side gives the jacket room to turn.
- The M3 bosses retain their tapered roots. The three locator posts flare into the deck. The stencil lettering keeps small letter centers attached to the first layer. See [Prusa’s guidance on orientation, overhangs and extrusion width](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135).

## Wire lengths and assembly

**Route** is the length along the 3D centerline, including circular bends. The numbers describe the model. The pack lead runs from the taped exit to the back face of the plug. Retain the pack leads intact and check their reach. The 2200 model includes a removable, two-piece socket. Its body separates the factory and adapter spans. The schedule lists each span independently and excludes the connector body.

**Cut** is the estimated straight wire stock before stripping, rounded to 0.1 mm. It includes 2.5 mm per PCB termination, 2.0 mm per switch lug, 3.0 mm at a new PH contact or 3.5 mm at a new inline adapter contact. These are provisional end allowances. For prewired parts use the shorter rear-face-to-cut-tip value on page 4. Use only one method per wire. No service loop is included. Leave an extra 5 mm on new loose leads for the first dry fit. Trim after seating and confirming bend radius, connector engagement and terminal reach. Keep extra length away from the pack, screw seats and antenna.

**Before assembly** remove all USB power and unplug the pack. The battery lead itself stays live. Never cut or strip an attached battery wire. Use a compatible insulated mating connector. Check the plug pitch and pin order, particularly on the 300 mAh pack. A different adapter changes the lengths. Confirm the pack protection, charging limits and charger setting before connecting. See [the existing Rev A electrical drawings](Electrical/UWB-Wiring.pdf) and [6091 setting detail](Electrical/bq25185-250mA.pdf). Use the two dedicated deck slots shown in the R09 guide.

1. With the antenna up and micro-USB ports left, test SW1 on the bench. The model uses the center lug for W4, the end toward the cable end for W3 and the unused lug insulated. Identify the ON pair by continuity. Fit the switch with the stem outward. Check the charger and cable fit. Use a 0.8 mm insulating tape patch only on the raised charger pad, clear of joints. Approximate patch sizes are 8 × 12, 15 × 21 and 10 × 11 mm respectively.
2. Dry-fit the cell on a removable 0.5 mm pad. Keep its plug disconnected. Follow the lower-bay plan. Angle W1/W2 together across the 5 mm opening, lower them, then rotate into the channel. Fit W3 the same way through its own staggered pair or pairs. Keep slack at both ends. If a terminated lead cannot turn freely, stop and adjust component placement before fastening anything. On the 300, W3 passes above the charger socket. On the 800, W3 dips **under** the W1/W2 pair. On the 2200, W4 passes **above** the pair. Keep the cell away from tools and heat during termination.
3. Feed the free J1 ends of W4 and W5 through their own slots from below. With slack at J1, lay one short section diagonally between each alternating pair. Rotate it into the groove through the open sides. Work from the slot toward J1. Reverse this motion for removal. Do not push straight down on a hook or pry it upward. Check all bends before trimming. The deck closes over W3. J1 positive goes to the lower square pad, negative to the upper round pad. Verify the board marks. Leave J12 empty. Position the board on the three deck pins and check no lead or solder tail lifts it.
4. Verify continuity and isolation with the pack disconnected. On V1008, confirm B+ and OUT+ against the exact physical pinout and verify the common positive connection before relying on it. Keep B− separate from OUT−. Verify polarity before mating any plug. Keep the switch off while charging. Stop if any lead pulls tight, the deck rocks or the pouch is squeezed.
5. Seat four plain M3 nuts in the back recesses. Insert four M3 × 20 mm socket head bolts from the lid without washers. Hand-start all threads and tighten gently in a cross pattern. Use 24 bolts and 24 nuts for six.

## Verification

| Check | Criterion | R09 result |
|---|---|---|
| [Tag-300 W3](checks/W3-approval.json) | Compare base and fit sample row five with the approved STEP above the floor | No solid volume added or missing in either comparison. Page 4 matches R08 after revision relabeling |
| [Soft bevels](checks/R08-compatible.json) | Sampled STL outline within 0.01 mm of the nominal roof curve | 32 installed hooks and 12 sample hooks passed. Maximum sampled deviation below 0.001 mm. This checks file geometry only |
| [Housing and mounting fit](source/fit-check.json) | No failed interference, seating or gauge checks | 499 passed |
| [Wire solids](checks/wire-check.json) | At least 0.10 mm to plastic for nominal jackets | Smallest 0.240 mm at deck and 0.260 mm at base in all three cases |
| [Physical Engineering](checks/plugin/verified/README.md) | Valid STEP inventories and minimum W1–W5 gap of 0.10 mm | Seven inventories passed. No intersections. 0.240 mm minimum in every case |
| [Hook geometry and local entry](checks/hook-check.json) | Alternating roots, clearance and local entry | 14 base hooks and 18 deck hooks. All six sample rows permit the local turn and obstruct a straight lift at both hooks |
| [Mesh integrity](source/plate-check.json) | One closed volume per part on the bed, at least 5 mm plate spacing | Nine parts and seven 3MF plates passed, including color readback |
| [Slicer](checks/slice-check.json) | Separate footprints and continuous hook paths | 17 jobs completed without warnings. 13 layers for deck hooks, 14 for W3, 20 or 22 for W1/W2 above the wire center. At least four extrusion paths cross the middle of each W1/W2 root in the first four layers above wire center. Both Tag-300 W3 uprights also have four in the base, 3MF and sample. The other W3 and deck hooks have at least three |
| [KiCad](checks/connectivity.json) | Existing wire endpoints and ERC | All 15 connections match and all three schematics passed ERC |

The plugin’s unmodified assembly fit worker ran directly on Windows in an isolated environment. The worker warned that a temporary compound preview could lack color. The geometric fit checks and the supplied colored assembly are separate. Its pinned macOS launcher was unavailable here. The [report](checks/plugin/verified/report.json) includes known gap and interference tests, and the [exchange record](inputs/records/uwb-cases-r09.json) ties source and output files to this revision.

The local entry check covers short straight pieces of 1.40 mm diameter loose wire, 5 mm on the deck and 7 mm on the base. Both battery wires turn together in the sample. The sample checks local entry geometry only. Actual routing with long leads, solder, component tolerances and assembly slack requires a bench test. No interlayer shear, pullout, fatigue or impact rating has been established. Use the wired STEP models for review and the Print folder for printing.

The J1 positions are photo-based estimates within roughly 0.25 mm and the V1008 positions within roughly 0.4 mm. The switch, pack exits, insulated diameters, connector backs and 8 × 12 × 5.6 mm mated adapter envelope need bench confirmation. The PH wires assume 3.6 mm protrusion beyond each socket. The smallest modeled centerline bend is 2.0 mm. Use flexible wire and check its allowed bend radius. No print, pull test, powered test or charging test was performed.

## Rebuild and repeat the review

Use Python 3.11 with source/requirements.txt in a new copy of the folder. Run source/build.py, source/plate.py, source/guide.py, source/viewer.py, source/verify.py, source/verify_wires.py, source/check_hooks.py and source/verify_print.py. The housing and wire checks take --references to require the external component-review/inputs folder beside this project. Supplier STEP files stay outside the archive. Pass the KiCad CLI path to source/verify_nets.py. The viewer smoke test uses Playwright and Chrome.

Run source/slice_check.py with the PrusaSlicer console executable path, then source/sections.py. Run source/clamp_lengths.py to redraw the length diagram. Run source/verify_bevels.py and source/verify_w3.py with the sibling enclosures-M3-R08 folder. The historical section comparison in source/roof_detail.py uses enclosures-M3-R07. After building the viewer, run source/filament_plan.py and source/viewer-test/test_viewer.py with Playwright and Chrome. Keep temporary review G-code in work/slice off the printer. Follow [the worker setup](checks/plugin/README.md) for independent STEP reinspection. Use a new plugin report directory and a fresh exchange ID after a design change. Run source/package.py on an intact copy to check the original R09 record and regenerate the full bundle and the single-color print pack. Rebuilding the STEP files may change timestamps and hashes.
