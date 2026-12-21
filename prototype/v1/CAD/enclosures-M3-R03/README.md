# DWM3001CDK C2 • M3 enclosures with 26 AWG wiring

**R03 covers two of each design.** The shell dimensions, M3 hardware and lid match R02. The base now holds the leads in the lower bay. The deck has two wire passages, curved recesses and integral bridges. Use the R03 base and deck together. No extra clamp hardware is required.

## Start here

1. Open [the 3D viewer](Preview.html) locally. Select a variant. **Base** shows the cell and switch wiring. **Deck** shows the wires passing under the bridges. **All wiring** shows paths through the board. Select a wire to highlight it. Colors in the preview and plans identify the routes. Physical colors are red for W1, W3 and W4, black for W2 and W5.
2. Print [the 26 AWG sample](Print/26AWG-fit.stl) first in the intended material. Try loose wire through both small bridges. Tuck two leads individually into each paired clip. Use the wider one to check the 2200 adapter spacing. Stop if the jacket is marked or the conductor has to be forced. Check the clips retain the pair when handled. The separate [M3 joint sample](Print/M3-joint-sample.stl) tests one R02-compatible bolt, nut and board locator. AWG identifies conductor size. The assumed **1.40 mm outside diameter** comes from [one example of 26 AWG flexible stranded wire](https://www.adafruit.com/product/1970). Measure your insulated leads as well. Verify the actual crimp contact range in the [JST PH drawing](https://www.jst-mfg.com/product/pdf/eng/ePH.pdf).
3. Print [Wire-guide.pdf](Wire-guide.pdf) on US Letter at **100% / actual size**. Pages 1–3 show both layers at 1:1. Page 4 has a cut template. Confirm its 50 mm scale with a ruler. [Wire-lengths.csv](Wire-lengths.csv) has the individual dimensions, termination allowances and prewired measurements. [Parts.csv](Parts.csv) covers all six devices.
4. Use the three-part 3MF plate in each Print subfolder, or use the separate STLs. Print one first before making the duplicate. Millimeters, 100%, base and deck upright, lid face down. Each plate fits 180 × 180 mm. Try a 0.4 mm nozzle, 0.2 mm layers, three walls and 15–20% infill in nonconductive filament. Check bridge paths in the slicer. Keep supports out of the grooves, passages, fastener seats and clip openings.

| Case | Outside mm, excluding switch stem | Pack envelope mm | Charger | Printed wire retainers |
|---|---|---|---|---|
| Tag-300 | 62.7 × 74.8 × 30.6 | 20 × 26 × 6 | 4410, USB down | Paired clip, switch cradle, five deck bridges |
| Anchor-800 | 62.7 × 82.7 × 31.2 | 36.5 × 25 × 8 | 6091, USB right | Paired clip, two switch cradles, five deck bridges |
| Anchor-2200 | 62.7 × 79.2 × 33.0 | 34 × 52 × 10 | V1008, USB down | Paired clip, switch cradle, six deck bridges |

## Wire lengths and assembly

**Route** is the length along the 3D centerline, including circular bends. The numbers describe the model. The pack lead runs from the taped exit to the back face of the plug. Retain the pack leads intact and check their reach. The 2200 model includes a removable, two-piece socket. Its body separates the factory and adapter spans. The schedule lists each span independently and excludes the connector body.

**Cut** is the estimated straight wire stock before stripping, rounded to 0.1 mm. It includes 2.5 mm per PCB termination, 2.0 mm per switch lug, 3.0 mm at a new PH contact or 3.5 mm at a new inline adapter contact. These are provisional end allowances. For prewired parts use the shorter rear-face-to-cut-tip value on page 4. Use only one method per wire. No service loop is included. Leave an extra 5 mm on new loose leads for the first dry fit. Trim after seating and confirming bend radius, connector engagement and terminal reach. Keep extra length away from the pack, screw seats and antenna.

**Before assembly** remove all USB power and unplug the pack. The battery lead itself stays live. Never cut or strip an attached battery wire. Use a compatible insulated mating connector. Check the plug pitch and pin order, particularly on the 300 mAh pack. A different adapter changes the lengths. Confirm the pack protection, charging limits and charger setting before connecting. See [the existing Rev A electrical drawings](Electrical/UWB-Wiring.pdf) and [6091 setting detail](Electrical/bq25185-250mA.pdf). The R03 guide supersedes the earlier mechanical feed-through directions. Use the two dedicated deck slots.

1. With the antenna up and micro-USB ports left, test SW1 on the bench. The model uses the center lug for W4, the end toward the cable end for W3 and the unused lug insulated. Identify the ON pair by continuity. Fit the switch with the stem outward. Check the charger and cable fit. Use a 0.8 mm insulating tape patch only on the raised charger pad, clear of joints. Approximate patch sizes are 8 × 12, 15 × 21 and 10 × 11 mm respectively.
2. Dry-fit the cell on a removable 0.5 mm pad. Keep its plug disconnected. Follow the lower-bay plan. Put W1/W2 under the retaining lips one at a time. Seat W3 in the open cradle or cradles. On the 300, W3 passes above the charger socket. On the 800, W3 dips **under** the W1/W2 pair. On the 2200, W4 passes **above** the pair. Keep the cell away from tools and heat during termination.
3. Feed the free J1 ends of W4 and W5 through their own slots from below. Thread each bare-ended lead under the short bridges, then settle it into the groove. Check all bends before trimming. The deck closes over W3. J1 positive goes to the lower square pad, negative to the upper round pad. Verify the board marks. Leave J12 empty. Position the board on the three deck pins and check no lead or solder tail lifts it.
4. Verify continuity and isolation with the pack disconnected. On V1008, confirm B+ and OUT+ against the exact physical pinout and verify the common positive connection before relying on it. Keep B− separate from OUT−. Verify polarity before mating any plug. Keep the switch off while charging. Stop if any lead pulls tight, the deck rocks or the pouch is squeezed.
5. Seat four plain M3 nuts in the back recesses. Insert four M3 × 20 mm socket head bolts from the lid without washers. Hand-start all threads and tighten gently in a cross pattern. Use 24 bolts and 24 nuts for six.

## What was checked

The three wired STEP assemblies contain the printed parts, hardware, component envelopes, plugs and swept wire solids. The plain STEP files contain only the three printed parts. Only the Print folder is for slicing. Grooves are 2.05 mm wide and 0.94 mm deep. The bridges have a nominal 1.97 mm clear height measured from the channel floor. The narrowest modeled wire-to-print gap is 0.24 mm. The small fit sample duplicates the relevant cross sections.

The exported housing passed 499 geometry checks. Separate checks reloaded the wired STEP solids, tested the installed wire routes against each other, plugs, housings, screws, component envelopes and available external board models, and compared swept volumes with the centerline lengths. The 15 logical connections match the included KiCad schematics. KiCad ERC passed for each. See [wire results](checks/wire-check.json), [fit report](source/fit-check.json), [plate report](source/plate-check.json), [terminal references](checks/terminal_coordinates.json) and [connectivity](checks/connectivity.json).

The J1 positions are photo-based estimates within roughly 0.25 mm and the V1008 positions within roughly 0.4 mm. The switch, pack exits, insulated diameters, connector backs and 8 × 12 × 5.6 mm mated adapter envelope need bench confirmation. The PH wires assume 3.6 mm protrusion beyond each socket. The smallest modeled centerline bend is 2.0 mm. Use flexible wire and check its allowed bend radius. No print, pull test, powered test or charging test was performed.

## Rebuild

Use Python 3.11 with source/requirements.txt. Run source/build.py followed by source/plate.py, source/guide.py, source/viewer.py, source/verify.py, source/verify_wires.py and source/verify_print.py. The two geometry checks take --references to require the component-review/inputs folder beside the enclosure folder. Without it they use available local references. Run source/verify_nets.py with the KiCad CLI path as its argument. The optional browser smoke check uses Playwright and Chrome. CAD generation uses CadQuery and OpenCascade. The Physical Engineering exchange record in inputs/records identifies the exported files.

