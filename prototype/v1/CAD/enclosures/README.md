# DWM3001CDK C2 enclosures  /  R01

These three prototypes use the footprints you checked on paper. Start with one case. Verify the physical stack and the wiring path before committing to the other five.

Open **Preview.html** locally in a WebGL browser to rotate the design, open the lid or see the layers apart. Its downloads work offline. **Assembly.pdf** is the one-page workbench guide. Print the plans on US Letter at 100% and check the 25 mm line with a ruler.

| Kit | Printed shell, W × L × H | Charger | USB-C exit | Pack envelope used in CAD | Space above pack* |
|---|---|---|---|---|---|
| Tag-300 | 54.2 × 74.8 × 30.6 mm | Micro-Lipo 4410 | bottom | 20 × 26 × 6 mm | 3.7 mm |
| Anchor-800 | 54.2 × 79.2 × 31.2 mm | bq25185 6091 | right | 36.5 × 25 × 8 mm | 2.3 mm |
| Anchor-2200 | 58.4 × 76.8 × 33.0 mm | V1008 | bottom | 34 × 52 × 10 mm | 2.1 mm |

\* With a 0.5 mm mounting pad. Shell dimensions omit the switch stem, exposed cable ends and plugs. The anchor pack lengths allow for the taped ends visible in the photos. The 800 mAh pack lies across the case. The enclosure has open ports and no weather seal.

## Print and fit

- **Print** contains one 3MF per design, each with a base, deck and lid in print orientation. The 180 × 180 mm layout uses at least 5 mm between parts. Import as separate objects at 100% in mm. Select your own machine and material settings. Individual STL alternatives sit alongside each plate. Print either the plate or those three STLs per device, twice per design.
- **CAD** contains the three assembled STEP files. Each has only the three printable solids in installed position. The electronics shown in the viewer are simplified references.
- **Optional-fit-sample.stl** is a 24.6 × 23.4 × 12.2 mm corner test. Slide the unpowered switch down into the open pocket, terminals toward the inside. Try one CDK mounting hole on the short peg. The separate tall, round boss tests the screw pilot. The through-hole by the outer wall checks head recess and clearance. Test only a few turns in the blind boss.
- Start with plain nonconductive filament, 0.4 mm nozzle, 0.2 mm layers, three walls and 15–20% infill. The 3MF has geometry only. Print the lid engraved side on the bed, base floor on the bed and deck posts up. Check the slicer preview at the 15 mm USB-C bridge and the small pilots. Keep support material out of blind holes.
- Case fastening is a design choice. Use **4 × M2 × 20 mm pan-head thread-forming screws for plastic per unit** with heads up to 4.0 mm wide and 1.6 mm high. Measure length under the head. Pilots are Ø1.65 mm, clearance Ø2.5 mm and head recesses Ø4.4 × 1.8 mm. The three engagement depths are 7.8 / 7.2 / 5.4 mm in table order. Test the pilot with your actual screws before assembly. Do not force tight screws.
- For the 4410 and 6091 use **4 × M2 × 4 mm thread-forming screws** per charger. The V1008 uses 0.8 mm insulating mounting tape under the PCB on the raised central pad. Confirm solder clearance, USB reach and retention first. Keep conductive parts away from the pouch.

## Dry assembly

1. Work unpowered. With the antenna end up, slide the switch into its right-hand guide and the actuator through the notch. The assumed body is 8.8 × 3.9 × 3.5 mm with a 1.5 mm square stem and 2 mm travel. The pocket spans 9.5 × 4.0 × 4.35 mm. A 4 mm stem projects about 1.95 mm beyond the wall. Shorter stems need a physical check.
2. Test the charger with USB-C outward. Angle the plug housing into the side opening before lowering the board onto its seats. Verify the PH plugs or your adapter, cable bends and slide-switch wiring before securing the pack. The paired 300 mAh plug and Micro-Lipo socket may have different pitches. The V1008 has solder pads. No wiring harness is supplied.
3. Check the taped cell dimensions against the table. Position it per the plan and retain it with a thin removable pad suitable for the pack. Do not clamp the cell or use the screws to pull a bowed deck down. Keep wiring, metal and the pack away from the projecting antenna. Pass the disconnected board harness through the deck slot. In the 2200 layout the lead crosses the lower end of the pack, clear of the right screw boss.
4. The orange deck in the viewer seats on the base rim. Put the main PCB on the three unthreaded locator pins, component side up, USB sockets left. Check J12 lead clearance and the J2 jumper. Available height is 12.6 mm from the PCB underside to the inside roof, or 10.92 mm from the nominal PCB top. Underside clearance is 2.2 mm. Taller accessory headers are outside this design.
5. Check that the lid settles freely. Its three internal stops allow 0.5 mm of nominal board lift. Hold the stack together, install the four long screws through the base and tighten gently by hand. Check both micro-USB ports, charger access, switch travel and LED visibility. SW1/SW2 are recessed and accessible with a narrow, blunt plastic tip. To service, unplug external leads, remove the case screws, lift the lid straight up and free the harness before lifting the deck.

## Scope of verification

The paper check covered footprints. There has been no physical print test. The CAD checks cover rigid envelopes and specified plug gauges. Wiring paths, pouch variation, actual switches, jumper cap, fastener grip, charging behavior, thermal performance and RF range require a bench check. This is a mechanical prototype. Verify the exact pack polarity, connectors, permitted charge current and charger configuration separately before powering it. In particular, the 800 mAh pack's charge rating remains unresolved in the component review.

The local fit report records the hashes of the surveyed [community CDK STEP](https://forum.qorvo.com/t/step-file-cad-data-of-dwm3001cdk/22870) and the [4410](https://learn.adafruit.com/adafruit-microlipo-and-minilipo-battery-chargers/downloads) and [6091](https://learn.adafruit.com/adafruit-bq25185-usb-dc-solar-lithium-ion-polymer-charger/downloads) STEP references. The V1008, switch, installed J2 cap and cells use estimated envelopes. The CDK STEP is approximate. See the neighboring component-review folder for source evidence.

## Rebuild

The design is editable in source/build.py. Its drawing coordinates start at the upper left of the main PCB with X right and the second coordinate down. In exported assemblies this maps to X, negative Y and upward Z from the outside face of the base. The print files move each solid to the bed.

Use Python 3.11 with source/requirements.txt. Run the following from the extracted package root.

```
python source/build.py
python source/plate.py
python source/sample.py
python source/verify.py
python source/sheet.py
python source/viewer.py
```

For the full cross-check, use `python source/verify.py --references` with the existing component-review/inputs folder beside this package. Without the three external STEP files the check covers the built-in envelopes. The archive contains the original verification reports. Rebuilding replaces the reports. The STEP references are not redistributed. The Windows build uses CadQuery and OpenCascade for solid checks, trimesh and manifold3d for mesh checks, and Three.js for the preview. The viewer license is in source/viewer-three.LICENSE.txt.

