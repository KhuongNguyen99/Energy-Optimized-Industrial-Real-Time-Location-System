# Alternating C-hooks • Review 02

This is a separate fit study for a loose 26 AWG wire. Both the previous C-clip draft and the R03 assemblies remain unchanged.

Open **Review.html** offline. Select **Your STEP** to see the supplied geometry or **26 AWG draft** to see the new sample. Both section views look along the same axis. The cross sections are cut from the STEP solids at 3.5 and 9.25 mm. Use **Hide wire** to see the staggered hooks. Select **Top view** and **Show fit** to watch the insertion. The slider also works in reverse.

## What changed

| Feature | Supplied example | Proposed sample |
|---|---:|---:|
| Length along wire | 12 mm | 12 mm |
| Front hook, open left | 2–5 mm | 2–5 mm |
| Rear hook, open right | 8–10.5 mm | 8–10.5 mm |
| Wire diameter | 1.00 mm | 1.40 mm assumed |
| Hook inside radius | 0.70 mm | 1.025 mm |
| Hook wall | 0.50 mm | 0.80 mm |
| Rounded tip radius | 0.25 mm | 0.40 mm |

The proposed base is 5.6 mm wide and 1.8 mm thick. Its rounded groove fits the 2.05 × 0.94 mm R03 channel envelope. A shallow 0.64 mm recess on each entry side lets the wire rotate under the two hooks. The hook crown is 1.825 mm above the rim, leaving 0.375 mm to the nominal flat board underside. There is no continuous roof.

## Try the fit

Print **Alternating-hooks-test.stl** alone, flat side down at 100% in millimeters. The same part is available as **Alternating-hooks-test.step**. The **wired STEP** is an assembly for CAD review only. Its wire is a separate solid.

1. Use a short, loose piece of your insulated wire. Compare its outside diameter to 1.40 mm. Inspect both tips for sag and check for sharp edges.
2. Angle the free wire about 50° across the groove, with the near end to the left and far end to the right in the top view. Lower it between the two tips, turn it parallel to the groove, then settle it into the channel. Reverse the turn for removal. Stop if the jacket scrapes or the hook has to be forced.
3. Check whether the wire stays in the channel when handled. The hooks guide the wire and oppose direct lift. They do not provide axial strain relief.

The motion check uses the exported sample and a straight, rigid Ø1.40 × 20 mm cylinder with free ends. It samples 289 positions with an allowance for movement between samples. The conservative minimum geometric clearance is 0.103 mm. At the seated position the modeled wire has 0.24 mm clearance to the channel. The geometry blocks a straight upward lift at both hooks. The test excludes the board, adjacent enclosure walls, constrained ends, print variation and material deformation. Physical retention and fit at each installed location still need confirmation.

## Rebuild

The reference copy is in inputs/Untitled.step. Run source/model.py, source/motion.py, then source/view.py in the R03 CadQuery 2.6.1 environment. The optional source/test_ui.py check uses Playwright with Chrome. Rebuilding writes only within this study folder. The checks folder contains the geometry and motion data.
