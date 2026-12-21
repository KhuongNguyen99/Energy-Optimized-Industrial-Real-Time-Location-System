# R10 · Deck retention for all three UWB cases

[Open the offline viewer](Preview.html) · [See the stops](Deck-fit.png) · [Print and assemble](Print/By-color/Print-instructions.txt)

## What changed

The deck now has two flat-backed pieces that share the four existing M3 × 20 mm screws and nuts. The upper **Deck** carries the UWB board and wire clamps. The lower **Keeper** faces the battery, switch and charger. Print each piece with its raised features up. Assemble the two flat faces together. The screw holes and outside edges line up without glue or extra fasteners.

For an R09 upgrade, **replace the old deck with both pieces**. Adding the Keeper to an R09 deck would make the stack too tall. Base and lid STL files and the [wire lengths](Wire-lengths.csv) are byte-for-byte unchanged from R09. The same nominal 1.40 mm insulated 26 AWG wires, alternating clamps, 0.5 mm battery pad and 0.8 mm charger mounting tape apply. See [Parts.csv](Parts.csv) for quantities.

## Where the stops land

The bumps limit movement when a part lifts. The screws tighten against the case walls and bosses. The deck pieces occupy 1.80 mm at that interface, split into a 1.35 mm upper deck and a 0.45 mm keeper flange. The keeper thickens to 1.05 mm across its main reinforced areas and has relief around the existing wire holders, screw bosses and switch pocket.

| Model | Battery headroom | Closest wire to keeper | Charger restraint |
| --- | ---: | ---: | --- |
| [Tag-300](CAD/Tag-300-Wired.step) | 1.75 mm | 0.33 mm | Four posts on or beside mounting holes, clear of the red wire |
| [Anchor-800](CAD/Anchor-800-Wired.step) | 1.70 mm | 0.32 mm | Three posts above mounting holes and a fourth beside the hole crossed by the red wire |
| [Anchor-2200](CAD/Anchor-2200-Wired.step) | 1.50 mm | 0.65 mm | Four small feet at the two long edges, plus a separate stop over the adapter body |

The charger can lift 0.43 mm and the switch body 0.30 mm in the nominal model. The 2200 adapter has 0.68 mm of lift. Rounded side guides leave a nominal 1.00 mm around each pouch where they are present. Retain the battery pad as the primary restraint. The deck leaves space for the cell, following the [Jauch housing guidance](https://www.digikey.com/Site/Global/Layouts/DownloadPdf.ashx?pdfUrl=37C724A8069B48A2A820E9786A6905DA#page=7). Verify your actual pack's maximum dimensions, required expansion space and lead exit.

**Check the 2200 charger first.** Its small edge components are only partly represented in CAD. Confirm all four feet align with clear board edges on your exact part. The modeled edge overlap is about 0.8 mm. Stop if a foot could touch a component, wire, joint or the metal socket. Check the fit without power or screw force. The switch must slide freely and no part should squeeze the pouch. Clearances here are nominal CAD distances. Layer height, first-layer spread, shrinkage, warping, mounting tape and real part variation affect the finished fit.

## Files and use

- Choose **Deck underside** in Preview.html to see the stops. **Exploded** separates the two deck pieces. **Deck · W4–5** shows the wires above. **Circuit diagram** shows the connections.
- The [red plate](Print/By-color/Red-deck-keepers-print-once.3mf) makes both tag pairs. Run the [blue plate](Print/By-color/Blue-deck-keepers-print-twice.3mf) twice to make two of each anchor pair. Both decks use the same color within each case. For just one case, use Deck.stl and Keeper.stl in its Print subfolder. Each full case 3MF contains four parts.
- The CAD folder contains a matching deck pair, four-piece enclosure and wired assembly for each battery size. STEP files use installed positions. Only the Print folder contains print-oriented meshes. Use the correct variant for each battery size.
- [The existing wiring drawings](Electrical/UWB-Wiring.pdf) and [wire list](Electrical/Wires.csv) still apply. The red and black wires to the battery stay intact. Any new length on the 2200 battery side refers to the short adapter only.

## First fit

1. Disconnect the battery and USB cables. Fit the charger on the raised pad using the same 0.8 mm insulating tape. Approximate patch sizes are 8 × 12 mm for Tag-300, 15 × 21 mm for Anchor-800 and 10 × 11 mm for Anchor-2200. Keep tape clear of solder joints. Retain the removable pad under the battery.
2. Route the lower wires and feed the free ends of W4 and W5 through their respective slots in both deck pieces. Lower the Keeper with its stops facing the components. Fit the Deck with the open wire clamps facing up. Seat the wires sideways through the alternating openings.
3. Check that the assembly rests flat without screw pressure. Verify the charger feet, switch movement, battery clearance and cable access. If anything binds, take the assembly apart and find the contact before tightening. Fit the UWB board, lid and original hardware only after this check.

Print at 100% scale with a 0.4 mm nozzle and 0.15 mm layers, including the first layer. Both pieces print with the raised features up. Use eight top and eight bottom solid layers for the red tag pair. This removed bridge infill from the tag keeper in the trial slice. Six top and six bottom layers worked for the blue anchor pairs. Apply these settings in your slicer when opening the model files.

## Checks and limitations

- [Stop probes](checks/stop-check.json) use the exported solids. At 0.01 mm before each specified lift there was no contact. At 0.015 mm beyond it, all four charger stops engaged in each case. The same check covers the switch, battery top and 2200 adapter. Side checks used 0.98 and 1.03 mm shifts. Five sampled approach positions were checked with the lower wires and plug bodies in place. Feed W4 and W5 through the two slots as loose ends.
- [Housing checks](source/fit-check.json) cover fasteners, component models, switch travel, openings and clearances. [Wire checks](checks/wire-check.json) cover W1–W5. The board checks use local Adafruit models and a community UWB board model. The switch, battery and small 2200 charger remain estimates.
- The [Physical Engineering check](checks/plugin/final/README.md) found zero interference between the five wires and all four printed parts. The smallest distance in each case was 0.24 mm at the existing upper wire guides. The standard pinned runtime was unavailable on Windows. The unmodified geometry worker ran directly in the existing isolated Windows environment and passed the three reference tests. A temporary compound export warned about color. The print files are checked separately.
- [Plate checks](source/plate-check.json) verify four closed, separate print volumes per case, 5 mm minimum plate spacing and a 180 × 180 mm bed. [Slice review](checks/slice-check.json) covers the twelve case STLs and seven 3MF files. See the print instructions for settings. Review the unchanged port openings and lid bridges in your printer profile.
- No physical print, battery fit, loading, drop, fatigue, heat or powered test was performed. Print and check one pair before making duplicates.

## Rebuild

Keep the R10 folder separate from earlier revisions. In a working copy with Python 3.11 and source/requirements.txt, run source/build.py, source/deck_pair.py, source/plate.py, source/verify.py --references, source/verify_wires.py --references, source/verify_stops.py and source/deck_map.py. The editable stops are in source/retention.py. Coordinates use X right, V toward the cable end and Z from the case back. CAD Y equals −V. The external reference tests need the original sibling component-review/inputs, and the unchanged-file comparison needs enclosures-M3-R09.

For the print tests use source/slice_check.py with the PrusaSlicer console path, then source/verify_print.py. For the plugin use source/plugin_check.py --out checks/plugin/new-run with the configured geometry environment. Keep the previous reports. The viewer builds with source/viewer.py followed by work/viewer/share_view.py and work/viewer/test_share.py. The last test requires Chrome and Playwright. Only Preview.html is needed for offline viewing.
