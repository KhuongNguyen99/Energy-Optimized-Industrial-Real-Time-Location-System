# Independent zero via-in-pad CAM check

Run with Python and Shapely (`python -m pip install shapely` if needed):

```powershell
python .\check_via_in_pad.py 'D:\UWB development board\prototype\v2\hardware\PCBWay-RFQ\Tag-R5\Gerber' --self-test --output .\R5-final.json
```

Exit codes: **0 pass**, **1 geometric contact or missing land**, **2 unsupported input/error**. The report includes all contacts, the closest pad/opening for every drill on both sides, copper-land separations, coordinates in millimetres, drill classes, and SHA-256 input and checker hashes. Bottom coordinates remain in the original Gerber/drill frame and are not mirrored.

The check reads actual copper SMDPad and HeatsinkPad apertures and mask/paste apertures; supports circle, rectangle, obround, polygon, KiCad RoundRect macros, macro rotations and RS274X aperture transforms. It compares the complete circular drill footprint, including an off-pad drill centre whose edge crosses a pad. It checks the complete copper via land separately, distinguishing annular-only contact from actual drill overlap. Curved boundaries use 256 segments per quadrant; a 0.00001 mm guard is applied. This is a nominal geometry check, not a tolerance or manufacturing-process qualification.

**All plated holes are checked.** On this tag there are no true through-hole component leads. R4's two U2 thermal holes use the Excellon `ComponentDrill` class even though they occupy the SMT exposed pad; ignoring that class produces a false pass. Their own circular copper lands are excluded only from self-comparison, while the larger overlapping exposed pad remains checked. A different board with actual through-hole components would require explicit lead classification before interpreting this checker. Non-plated drills are not part of this via check.

Both the legacy `Tag-PTH.drl` and combined `Tag.drl` names are supported. Unsupported pad or opening geometry raises an error; the parser intentionally does not render conductor tracks or poured zones because those are not the SMT pad extents. The check covers all via nets, so power and ground are covered even when the CAM export lacks net attributes.

## Calibration and results

- `--self-test` validates drill overlap, tangency, clearance, annular-only contact, macro and flash rotation, the rounded-corner bounding-box false-positive case, Gerber parsing, and ComponentDrill classification.
- `R4-baseline.json` / `R4-baseline.txt`: **FAIL**. U2 holes at **(8.50, 9.30)** and **(8.50, 10.40)** intersect the exposed copper pad centred **(8.50, 9.85)** on both sides. Signed drill clearance is **-0.350 mm**. They intersect the B mask opening (**-0.350 mm**) and the two B paste apertures at Y9.45/Y10.25 (**-0.320 mm**). No additional conventional ViaDrill contact was found.
- `R5-final.json` / `R5-final.txt`: **PASS**, 73 plated ViaDrill holes and no ComponentDrill holes. Minimum drill-to-pad/paste clearance: **F 0.255 mm**, **B 0.260227 mm**. Minimum drill-to-mask clearance: **F 0.205 mm**, **B 0.260227 mm**. Minimum via copper land-to-pad clearance: **F 0.130 mm**, **B 0.135227 mm**.

The F minima occur at via **(2.80, 5.75)** versus pad **(1.995, 6.48)**; B minima occur at via **(4.70, 3.65)** versus pad **(5.33, 3.85)**. Negative drill clearance indicates penetration; land distance is zero for overlap and has a separate overlap-area field. Only checked input hashes, rather than file names alone, identify the certified data.
