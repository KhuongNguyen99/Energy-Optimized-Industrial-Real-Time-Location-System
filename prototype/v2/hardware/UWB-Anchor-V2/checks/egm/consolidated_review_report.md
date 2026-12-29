# Anchor V2 • Review disposition

**Five EGM stages completed.** Ten fresh-context reviewers returned reports. No reviewer is missing. The primary engineering review made changes after those reports. These results describe the design and the checks that ran. They do not qualify hardware.

[Architecture](zoom_out_report.md) · [Comprehension](comprehension_report.md) · [Critique](critic_report.md) · [Recheck](intermediate_zoom_out_report.md) · [Readiness](implementation_readiness_report.md)

## Blocker and open holds

- **K1 · Software blocker fixed.** Reference loss could leave marks valid across a 40-bit timer wrap. The collector now expires marks independently after 1.1 seconds and clears conflicting marks. The new regression keeps all heartbeats active, removes reference RF for a full wrap, verifies zero stale groups and verifies recovery on a new pair of marks. See the [test](../../../../firmware/UWB-Anchor-V2/host/test_collector.py) and [log](../software.txt).
- **C2, L1 · Electrical hold remains open.** Kit 35199 and the expected daughterboard are identified. Public product information does not establish maximum output current and isolation for the exact delivered module. The [test plan](../../Verification.md) gives power, measurement and stop conditions. Obtain the rating and verify the real assembly before powering the CDK from the bridge.
- **D2, Z3, R2, R3, L2 · Field approval remains open.** Bench acceptance criteria and a calibration procedure are documented. The solver, site acceptance thresholds, RF trials and fleet tag firmware remain outstanding.

## Traceability

| Finding | Engineering response |
|---|---|
| Z1, Z2, D4 | [Design](../../Design.md) now states fixed-height XY, noncollinear geometry and the limit of the observation collector. |
| I1, Z5 | Keep the bounded 450 ms wait to detect late conflicting copies. A new hold_ms field exposes collector delay. Early emission is deferred pending measurements. |
| C1, D1, S1, S2, Z4 | Documented cost motive, R4 and v1 alternatives, T1/T2 identities, R6 boundary and the reason a carrier is unnecessary. |
| C3, R1, K3 | [Setup procedure](../../../../firmware/UWB-Anchor-V2/README.md) links the toolchains, build map, first four images, site file, test commands and assembly order. New files are limited to the Anchor V2 design, CAD, firmware, test tools and review package. Existing navigation entries point to the new option. No old project is deleted. |
| C4, L4 | Defined the pivot, observation equation, bias fit and maximum mark span. Keep initial antenna delays separate from the residual correction. |
| C5, K4, L3 | Defined the 56 ± 2 mm left-edge offset, minimum gap, approximate STEP sources and separate field checks. |
| D3 | Controlled test network only. No production authentication, replay protection or personnel decision use. |
| T1, T2, T3 | Marked the two-tag test as pending. Added a survey and an adjacent-area comparison trigger. |
| K2 | Documented bridge discard on outage, timeout and diagnostic accounting. No backlog guarantee. |

## Final pin review

The hardware review also identified a low-frequency pin restriction. The first drawing used P0.28. It was withdrawn. A separate reviewer checked the revised radio source, GP1 initialization, harness, PDF, Qorvo table and schematic, and Waveshare schematic and pinout. The final data connection is **CDK J10 pin 19, P0.27, through 470 ohms to RP pin 2, GP1**. There is no inter-board return data path. Both radio images were rebuilt. The three-wire harness and electrical tests agree with the drawings. Measured signal integrity and power sequencing are still required.

## Focused recheck of the final implementation

A new EGM codebase reviewer independently checked the revised 65-line design, harness, radio, bridge and host paths. The reviewer confirmed P0.27 to GP1, independent expiry of clock marks, the outage regression and separation of the common 0xB7 mobile byte from the per-area reference byte. No remaining finding was reported in those three areas. The main review ran the tests separately. The review of code does not establish the PoE rating or RF performance.

The second fixture runs five different reference-domain configurations. Each area has four simulated receivers and 1,000 distinct IDs. All 5,000 groups survived the synthetic ingest and timing test. This test places no radios on air, uses ideal input stamps and assumes the proposed U3 frame.
