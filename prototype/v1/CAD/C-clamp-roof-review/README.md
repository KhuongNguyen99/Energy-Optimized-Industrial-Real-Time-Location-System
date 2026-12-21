# W1/W2 clamp roof review

Open [Review.html](Review.html) locally. Choose **Side by side** to rotate the selected concept and R06 together. [The profile drawing](Roof-comparison.png) cuts through the first hook so you can compare the outlines directly.

**B · Soft bevel** removes the step above the 3.00 mm joint and retains the current hook positions in all three cases. The smallest modeled distance to the 2200 mAh switch insertion envelope is 0.371 mm.

**A · Round shoulder** replaces the step with a continuous circular arc. It fits the 300 and 800 in the current positions. On the 2200, the arc touches the switch volume. Shifting the rear hook 0.85 mm toward the connector cleared it in the local CAD check. That change would widen the gap from 5.00 to 5.85 mm on that case and needs separate assembly validation.

## Small test prints

Both 18 × 16 mm samples use the 2.00 mm wire pitch from the 300 and 800. Their 5.00 mm gap, 3.00 mm joint, tip and wire-facing curve match R06. The 2200 uses a 2.54 mm pitch. These samples isolate the clamp shape and have a wider print foot for adhesion.

Print the STL flat as supplied, hooks up, at 100%. The slicer check used a 0.4 mm nozzle, 0.15 mm layers, 0.45 mm nominal line width, four perimeters and no supports. Use two loose pieces of unpowered wire measuring about 1.40 mm over the insulation. Angle them together across the gap at about 70° as seen from above, lower between the tips and turn parallel.

The CAD checks cover local component envelopes, a short insertion path on the sample and slicer paths. Physical retention, strength and full assembly remain untested. The R06 release is unchanged.

