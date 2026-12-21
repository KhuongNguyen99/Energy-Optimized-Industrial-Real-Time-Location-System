# DWM3001CDK C2 enclosures / R02 M3

Use the **M3 × 20 mm socket-head machine bolts and ordinary M3 hex nuts** in the photographed kit. Each enclosure takes four bolts and four nuts. For two tags and four anchors, set aside 24 of each. The pictured label lists 30 bolts in this length. Leave out both types of washer.

Use all three printed parts from the same R02 variant. The bolt spacing and outside dimensions changed. R01 parts cannot be mixed into an R02 assembly. The original revision remains in the neighboring enclosures folder.

## Start with one joint

The optional **Print/Optional-fit-sample.stl** contains two separate pieces laid out for printing. Leave the gap between them and print both at 100% in millimeters. They reproduce one working joint using the same 16 mm grip as the complete case.

1. Seat one nut flat in the hexagonal recess on the underside of the larger piece. A small strip of temporary tape over the recess keeps the nut in place.
2. Turn the small part over after printing. Its circular foot faces the large piece and its wide bolt opening faces up. Line up the two holes.
3. Insert one 20 mm bolt through the wide opening. Use the long end of the matching hex key. Start the thread by hand and tighten only until the pieces touch. The nut should stay put and the tip should stop about 1 mm inside the back surface. Remove the temporary tape.
4. The switch fits in the open side pocket with the pins facing inward. Try one corner of the radio board on the taller peg and one Adafruit mounting hole on the shorter peg. Test each separately, away from power. If a peg or fastener binds, check for first-layer spread, loose strands or material sag before printing a full set.

## Files and printing

Open **Preview.html** in a WebGL browser. Choose a variant, rotate the model or select Underside to see the nuts. It includes the matching print plate, fit sample and guide as offline downloads. **Assembly.pdf** prints on US Letter at 100%. Check its 25 mm reference line. **Parts.csv** lists quantities for all six.

| Design | Shell W × L × H (mm) | Charger | USB-C | Modeled pack W × L × H (mm) | Gap above pack* |
|---|---|---|---|---|---|
| Tag-300 | 62.7 × 74.8 × 30.6 | Micro-Lipo 4410 | bottom | 20 × 26 × 6 | 3.7 mm |
| Anchor-800 | 62.7 × 82.7 × 31.2 | bq25185 6091 | right | 36.5 × 25 × 8 | 2.3 mm |
| Anchor-2200 | 62.7 × 79.2 × 33.0 | V1008 | bottom | 34 × 52 × 10 | 2.1 mm |

\* With a 0.5 mm removable pad under the pack. Shell dimensions exclude the switch stem and cables. The anchor pack lengths include an allowance for the taped ends. The 800 mAh pack sits crosswise.

- **Print** contains one 3MF plate per case and equivalent separate STLs. Use one format per print. Each plate contains one base, deck and lid, placed on a 180 × 180 mm bed with at least 5 mm between parts. Use your own printer and material settings. Scale is 100% in mm. Make one for fit before the second copy.
- Start with nonconductive unfilled filament, a 0.4 mm nozzle, 0.2 mm layers, three walls and 15–20% infill. Print the base and deck facing up and the lid on its engraved face. Check the 15 mm USB-C bridge, the hex and cap recesses and the narrow shoulder inside each bore in the slicer preview. Keep supports out of the hardware seats.
- **CAD** contains the three printable solids per STEP assembly, positioned as installed. The preview also shows simplified electronics and the kit hardware.

## Assembly

1. Check the loose hardware on the sample. Install four regular hex nuts into the recessed pockets on the **outside of the base**, holding them temporarily with tape. Check that they sit square. The pockets are blind to the electronics except for the through-holes.
2. With power disconnected and the antenna end up, drop the switch into its right-hand guide. Its stem faces out and the terminals point inward. The model assumes an 8.8 × 3.9 × 3.5 mm body, a 1.5 mm square stem and 2 mm travel. Shorter stems need a reach check.
3. Dry-fit the charger and a cable first. The Adafruit boards have 2.5 mm holes. Four 2 mm printed pins locate them. Leave those holes unchanged. Hold the board just above the pins, slide the USB-C shell into its opening, then lower the board onto the pins. The V1008 fits between rails. All three use **0.8 mm double-sided insulating mounting tape** on the raised pad under the board. Trim the patch to the flat area, avoiding terminals and solder joints. Approximate patch sizes are 8 × 12 mm for 4410, 15 × 21 mm for 6091 and 10 × 11 mm for V1008. Verify retention when unplugging.
4. Check wiring and plug reach, then position the unconnected cell with a thin removable pack pad. Keep the antenna end clear of wires, battery and metal. Pass the loose board lead through the opening at the bottom of the deck. Keep the lead clear of screw posts. Stop if the deck rocks, bows or presses on the pouch.
5. Seat the three radio board holes on the unthreaded deck pins, with both micro-USB sockets left. Check clearance above the J2 jumper and below the PCB. The design provides 12.6 mm from the board underside to the inside roof and 2.2 mm under the board. Access the recessed switches with a narrow blunt plastic tip.
6. Place the lid so it rests flat. Lower **four M3 × 20 bolts through the lid**. Start all four by hand and snug them gently in a diagonal sequence. Remove the tape holding the nuts. Check all ports, switch travel, buttons and LED visibility. Before service, disconnect power and tape the nuts in place so they stay in the case when the bolts come out.

## Hardware fit and limits

- The nut seat is 5 mm from the back and the bolt-head seat is 21 mm from the back. A 20 mm bolt reaches 1 mm from the back. With a 2.4 mm nut, 1.6 mm of thread extends beyond it inside the recess. The 16 mm bolts end at the near face of the nut. The 25 mm bolts extend beyond the back.
- All shell passages are Ø3.5 mm. Head recesses are Ø6.4 mm, and hex pockets are 5.9 mm across flats. The nominal hardware envelopes assume a [socket cap](https://www.woodstockindustrial.com/specs/din-912) 5.5 mm across by 3 mm high and a [standard nut](https://shop.reca.fr/Hexagon-nut-DIN-934-strength-class-8/03103.sku/en/US/EUR/) 5.5 mm across flats by 2.4 mm thick. Check the actual kit pieces with the sample.
- The paper check covered component footprints. No physical M3 assembly has been printed or tested here. The fit report checks exported STEP against rigid envelopes, hardware, access gauges, charger entry positions and the surveyed external STEP models. The screw model represents the envelope and socket. It omits thread detail and torque behavior.
- The [community CDK STEP](https://forum.qorvo.com/t/step-file-cad-data-of-dwm3001cdk/22870) is approximate. The [4410](https://learn.adafruit.com/adafruit-microlipo-and-minilipo-battery-chargers/downloads) and [6091](https://learn.adafruit.com/adafruit-bq25185-usb-dc-solar-lithium-ion-polymer-charger/downloads) use manufacturer references. The V1008, installed switch and jumper, battery packs and wiring need bench checks.
- This is a mechanical fit design. Check the actual connectors, polarity, pack charge limits and charger settings separately before applying power. In particular, the 300 mAh plug may require an adapter, and the 800 mAh pack's permitted charge current remains unconfirmed. Wiring, retention under load, heat, weather sealing and RF performance have not been validated.

## Rebuild

Use Python 3.11 with source/requirements.txt. Edit source/build.py to change the hardware or layout. The drawing origin is at the upper left of the main PCB, X right and the second coordinate down. Assemblies use X, negative Y and upward Z from the base back. Run from the extracted root.

```
python source/build.py
python source/plate.py
python source/sample.py
python source/verify.py
python source/sheet.py
python source/viewer.py
```

The full check used `python source/verify.py --references` with the external component-review/inputs folder alongside this directory. A stand-alone replay without those files checks the built-in envelopes. Rebuilding replaces the local reports. Reference STEP models are not redistributed. CadQuery and OpenCascade provide the solids, trimesh and manifold3d check the meshes, and Three.js runs the viewer. Its license is included in source/viewer-three.LICENSE.txt.

