# EGM 8 • Architecture recheck

The independent reviewer confirmed the required persona, standard, lines 1–57, the three previous reviews and baseline readings. No files were missing. The review covered the original design and the proposed changes before editing.

- Z2 · Major · 7–9, 55–57. State fixed-height XY, usable horizontal geometry and observation-only output.
- Z3 · Major · 11, 17–19, 55–57. Separate observation acceptance from downstream positioning. There is no connected V2 solver or agreed application threshold.
- Z4 · Major · 3, 7, 15. Explain the economic and functional tradeoff against the earlier directional option.
- Z5 · Nit · 53. Keep the 450 ms waiting policy until measurements justify the complexity of early output.

Retain the other proposed clarifications. Reuse bench.json and plan.py. The collector supports one to three periods and uses the lowest aligned ID as pivot. The v1 fixed-height solver would require adaptation. Keep wire details in the protocol reference.
