# Anchor 2200 · R12 replacement base

**Print the black base only.** Reuse the R11 upper deck, lower keeper, lid and four M3 × 20 mm screws with nuts. No clips, extra fasteners or changes to the electronics are required. This revision applies only to the V1008 in the 2200 mAh enclosure.

[Base 3MF](Print/Anchor-2200-R12-Base.3mf) · [Base STL](Print/Anchor-2200/Base.stl) · [Fit sample STL](Print/Anchor-2200-R12-Fit-Sample.stl) · [Base STEP](CAD/Anchor-2200-Base.step) · [Wired assembly](CAD/Anchor-2200-Wired.step)

![Actual CAD sections showing the old exit path and the two R12 shoulders](Anchor-2200-R12.png)

## What changed

R11 had a 15 mm opening, side rails and four overhead keeper feet. With the adhesive and wires excluded as restraints, the entire 13.5 mm board could translate straight out through the opening. R12 moves the board and tape seat 1.20 mm inward. Two floor-supported shoulders catch the front PCB edge on either side of the metal socket. A center stop between the solder terminals takes the push when you plug in. The R11 keeper still controls lift.

| Feature | Nominal dimension |
|---|---|
| V1008 PCB, based on project photos | 13.50 × 17.50 × 1.57 mm, excluding socket projection |
| Socket model | 8.94 mm wide, 1.60 mm beyond the PCB |
| Clearance at the front and rear | 0.30 mm each from center, 0.60 mm total travel |
| Side clearance at the rails | 0.35 mm per side |
| Inner opening between stops | 10.60 mm, leaving 0.83 mm per side at the socket |
| Engagement at each PCB corner | 1.45 mm nominal lateral overlap before edge radii |
| Shoulder depth and height | 0.95 mm deep, top at Z = 6.30 mm from the case back |
| Unchanged keeper gap above PCB | 0.43 mm with 0.80 mm mounting tape |
| Outer opening and overall base | 15 × 8.4 mm opening in a 62.7 × 79.2 × 14.6 mm base |

## First fit

1. Print the **fit sample** flat, in the same orientation and material as the full base. This is an 18 × 24 mm crop of the actual seat and USB opening. It has no keeper. Use it to check dimensions and connector access only.
2. Disconnect the battery and use a cable disconnected from power. Place a temporary 0.80 mm insulating spacer on the raised seat. Lower the V1008 straight down with the socket between the orange-marked shoulders in the diagram. The flat PCB edges should sit behind both stops. Check for solder, components or wires touching the plastic. The front stops should bear only on the PCB edge.
3. Hold the board flat without pressing on components. Check that your plug seats completely and releases cleanly. The nominal socket projects only 0.35 mm beyond the stops when centered. If the plug boot bottoms out, the board rocks or the stops miss an edge, measure the board, socket projection and actual print before proceeding. Do not force it.
4. Print the full base. Fit a fresh insulating tape patch about 10 × 11 × 0.8 mm on the raised seat, clear of solder. Center the board with the same gaps. The old wires may have about 1 mm of additional slack. Keep them relaxed and clear of the four keeper feet. Use the [R12 wire schedule](Wire-lengths.csv) for new builds. Leave the factory battery leads intact.
5. Seat W3 before fitting the battery. Preserve the 0.5 mm battery pad. Lower the keeper with the four feet toward the board. Check all four feet land over bare PCB edges. The deck and lid must sit flat before tightening. Do not use the screws to force a fit.
6. With power disconnected and the case assembled, mark the socket position relative to the opening. Try ten normal plug and unplug cycles as a first check. Look for progressive movement, plastic damage, a lifted PCB, strained wires or a loose socket. Stop if the connector moves relative to the board. The enclosure cannot repair a loose solder joint.

## Print setup

Use the flat exterior back on the bed, pockets facing up, at 100% in millimeters. The 3MF contains a single mesh. Select your printer and material profile in the slicer. The trial used a 0.4 mm nozzle, 0.15 mm first and subsequent layers, 0.45 mm lines, four walls, six top and bottom layers, 25% infill and no supports. Review the USB bridge in your slicer. The orange areas in the diagram are integral to the black base.

## Verification and limits

- [Motion check](checks/retention.json) compares the installed R11 and R12 STEP models. The 21.5 mm straight pull cleared R11. In R12, the board stops after 0.30 mm from center. A 0.29 mm move was free. A 0.32 mm probe reached both shoulders at all three lateral positions and at 0 and 0.43 mm of lift. The same inward probe reached the rear stop. The two-degree forced tilt also reached the keeper, so it is outside the unconstrained travel.
- [Housing](checks/housing.json), [keeper](checks/keeper.json) and [wires](checks/harness.json) retain the R11 test limits. The original 14 × 7.7 mm cable gauge clears the housing at the original location and extends to the new face at nominal position. A centered 14 × 6.4 mm plug envelope has only 0.05 mm minimum margin with combined play. Real cable boots vary. Battery headroom stays at 1.50 mm. The closest harness gap to a printed part is 0.24 mm.
- The [Physical Engineering result](checks/physical-engineering/result.json) uses the installed STEP geometry worker directly on Windows with three analytic controls. The standard pinned runtime was unavailable. See [environment](checks/physical-engineering/environment.json). A seated fit must clear. The deliberate [0.32 mm overtravel](checks/physical-engineering/R12-pull-0.32.json) must report two PCB intersections. Its clearance failure is the expected indication of blocked travel. Neither intersection is in the socket.
- [Print checks](checks/print.json) verify one watertight solid and the 3MF round trip. PrusaSlicer generated at least two paths across each shoulder on the 26 tested layers in the STL and 3MF. The [sample](checks/fit-sample.json) also sliced without supports.
- This is a prototype based on estimated dimensions. The model omits some small edge parts, actual solder shapes and wire flexibility. Print shrinkage, tape compression, connector forces, strength and cycle life require a physical sample. No hardware was printed, powered or load-tested.

## Editable CAD and rebuild

The CadQuery source uses millimeters, +X to the right, +V toward the cable and +Z from the flat back. CAD Y equals −V. In [original.py](source/original.py), edit the V1008 parameters and the function `charger_cradle`. [routes.py](source/routes.py) controls the local bends. [retention.py](source/retention.py) contains the unchanged keeper geometry. The [case STEP](CAD/Anchor-2200.step) contains the four installed housing solids. The mesh files in Print are bed oriented.

Use a fresh working copy with Python 3.11 and [the project dependencies](source/requirements.txt). Keep the three unchanged R11 meshes in Print/Anchor-2200. Run the following commands from the revision folder.

```text
python source/build.py --bases-only
python source/print_base.py
python source/fit_sample.py
```

The last two commands use PrusaSlicer. Supply the path to its console executable as the first argument on other installations. For project verification, use the sibling enclosures-M3-R10, enclosures-M3-R11 and component-review/inputs folders in the v1 CAD tree. Use a separate build123d 0.10.0 environment with cadquery-ocp 7.8.1.1.post1 for the final command and set PE_PLUGIN to the installed plugin folder.

```text
python source/recheck.py --references
python source/retention_test.py
python source/section.py
python source/physical_fit.py
```
