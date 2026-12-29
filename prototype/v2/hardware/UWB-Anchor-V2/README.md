# Anchor V2 · DWM3001CDK with wired PoE

[Wiring and setup PDF](Anchor-V2.pdf) · [Parts list](BOM.csv) · [Harness](Harness.csv) · [Mechanical study](../../CAD/anchor-v2/Anchor-V2.step) · [Firmware](../../firmware/UWB-Anchor-V2/README.md) · [Verification](Verification.md)

**Bench prototype.** Use a DWM3001CDK and a Waveshare RP2350-POE-ETH-Kit (35199) for each anchor. A short three-wire harness connects the two boards. No custom PCB is needed for this prototype. Leave the harness disconnected until the [power tests](Verification.md) pass. The PoE module output rating still needs supplier confirmation.

## How the system works

```mermaid
flowchart LR
    T["Mobile tag"] -->|UWB| A["DWM3001CDK"]
    R["Local clock reference"] -.->|Clock marks| A
    A -->|Time records| P["RP2350 + W6300"]
    P -->|Ethernet| S["PoE switch"]
    S -->|UDP| H["Timing collector"]
    S -.->|Power| P
    P -.->|VSYS after checks| A
```

One of the four receivers in each test area sends the clock marks and also receives tags. Each radio records arrival times. The collector compares those times to support horizontal positioning at a known height. This solution does not provide a bearing from one receiver. Keep the [directional R4 design](../UWB-Anchor-R4/README.md) for that capability.

## First build

1. Review the [electrical and mechanical gates](Verification.md). Buy one complete PoE kit per radio. Check the supplied module before energizing it.
2. Prepare one reference and three listeners. Use [the matched firmware pairs](../../firmware/UWB-Anchor-V2/README.md) for the four network addresses. Back up any development board before reprogramming. Do not use these images on a personal tag.
3. With both boards isolated and unpowered, prepare the three leads. Connect only after separate supply tests pass. Use VSYS pin 31 to J10.2, GND pin 3 to J10.9 and J10.19 through 470 ohms to GP1 pin 2.
4. Collect T1 and T2 bench observations. Compare actual reception and calibration against the [acceptance procedure](Verification.md) before adding more areas.

## Capacity target

The planning example uses five independent areas with four anchors each. Coverage and capacity require a site survey. Mobile tags share a common network byte. Each area uses its own clock marks. Different marks do not prevent RF collisions.

| Modeled traffic at 0.4 transmissions/s per tag | Consecutive marks | Up to three mark periods |
|---|---:|---:|
| 1,000 moving tags in an isolated area | 51.9% | 79.2% |
| 1,000 local and 1,000 additional audible tags | 29.8% | 59.1% |
| All 5,000 moving tags audible | 5.8% | 20.7% |

These are the fractions of attempted messages with enough timing observations. No positions were measured. Use the 100 ms window first. The 300 ms option needs a clock and accuracy test. The [simulation](../../firmware/UWB-Anchor-V2/analysis/README.md) assumes future U3 messages and a reporting interval of 2.5 seconds. The first prototype provides two U2 tag identities. The unchanged R6 tag has an indicator component and no full fleet transmitter.

[Design rationale](Design.md) · [EGM findings and fixes](checks/egm/consolidated_review_report.md) · [Physical Engineering](checks/clearance.json) · [Offline test results](checks/software.txt) · [Address plan](../../firmware/UWB-Anchor-V2/host/addresses.csv)
