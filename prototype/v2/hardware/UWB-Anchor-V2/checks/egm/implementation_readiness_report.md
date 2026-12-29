# EGM 9 • Implementation readiness

The three fresh reviewers returned complete reports on lines 21–57. Each confirmed the assigned files were readable. These findings refer to the review copy before resolution, including the earlier data pin. Use the final wiring sheet for the assembly.

## Codebase details

- K1 · Blocker · 53–57. A radio heartbeat can continue after clock marks stop. Without mark expiry the same timestamp range can recur after the roughly 17.2 s DW counter wrap. The collector may falsely synchronize on old marks. Expire marks separately and simulate a full wrap without RF reference.
- K2 · Major · 45, 57. Specify discards during reset or disconnect and the 100 ms in-flight deadline. The bridge FIFO does not retain an outage backlog.
- K3 · Major · 21–57. Name the changed files and connect build, setup and test entry points to clear milestones.
- K4 · Major · 25. State the community STEP provenance and estimated bridge geometry. Confirm physical dimensions and clearances.

## Implementation readiness

- R1 · Major · 41–47, 53, 57. Identify the radio and bridge image map, address plan, instructions, verification and phase boundaries.
- R2 · Major · 41, 55–57. Define antenna delays, bias convention, sample sizes and acceptance tests.
- R3 · Major · 57. Specify fault injections, recovery criteria and downstream solver dependency. The design checklist lacks a reproducible field gate.

Physical review confirmed clearance arithmetic, pin list consistency, length limit, resistor and nominal line load. The supplied evidence does not verify physical performance.

## Style

- L1 · Major · 35–37. Identify the module and replace unclear power criteria with measurable gates.
- L2 · Major · 57. Separate provisional performance thresholds from the limits that govern actual deployment.
- L3 · Nit · 25. Define the offset tolerance by the edges on both boards.
- L4 · Nit · 55. Specify each anchor’s distance to the reference and the sign of the bias before pivot differencing.
