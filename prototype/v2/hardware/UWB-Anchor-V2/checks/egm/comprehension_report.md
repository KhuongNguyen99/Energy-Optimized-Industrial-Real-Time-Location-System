## What this proposes

Build each V2 receiver from a Qorvo DWM3001CDK and a Waveshare RP2350 PoE board joined by a three-wire harness. Qualify power before connecting them, then send radio timestamps through UART, Ethernet and a collector for TDoA processing. Plan four receivers per radio area and validate coverage, timing and loss before a fleet trial.

## How the existing system works, per this document

Tags transmit UWB messages, receivers timestamp arrivals, and one reference receiver sends clock marks. The R6 hardware remains unchanged, but has no complete radio application. Existing U2 bench images support two identities at 2 Hz in motion. V2 can demonstrate one cell with T1 and T2. The directional R4 assembly remains a separate option.

- C1 · Major · Lines 7, 11, 15. R4, R6, T1 and T2 are project-specific names without definitions or documentation links. A new reader cannot tell which existing devices or firmware are available for the proposed bench demonstration.
- C2 · Major · Lines 35–37. The PoE qualification gate requires a verified module capacity and specified daughterboard orientation, but gives no module identification or source for those specifications. The reader cannot establish the pass criteria from this document.
- C3 · Major · Line 47. Provisioning requires a matching radio build and an updated site file, but neither the site file nor the update procedure is identified. This leaves the steps for adding a receiver or domain unclear.
- C4 · Major · Lines 53–55. The configured limit, calibrated per-anchor residual bias and common pivot lack definitions or a calibration procedure. The intended timing checks are understandable at a high level, but a reader cannot reproduce the observation calculation from the plan.
- C5 · Nit · Line 25. Combined lateral approach within 2 mm does not specify which edges or measurement define that tolerance.

I read only the assigned Design.md after the comprehension instructions. I did not inspect linked files, history or other context.
