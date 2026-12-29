# Anchor V2 | Wired UWB receiver

**Decision** • Use one Qorvo DWM3001CDK and one Waveshare RP2350-POE-ETH-Kit (35199) at each receiver. Join them with a short soldered harness. This is a bench design. Hold connection of the boards until the power checks below pass.

## Why change the anchor?

The aim is to reduce the cost of each wired receiver while keeping the R6 tag unchanged. The [R4 directional carrier](../UWB-Anchor-R4/README.md) uses a two-antenna evaluation board and adds a custom PCB. Keep that option for installations that require a bearing. The [first prototype](../../../v1/firmware/tdoa/README.md) can use Bluetooth for two mobile development boards named T1 and T2. Its ten-blink batch is too small for a busy area. V2 uses the same single-antenna radio kit and forwards the timestamps by Ethernet. A three-wire harness avoids a carrier fabrication run. A carrier becomes useful only if measured power, routing or mechanical retention requires it.

Use an isolated test network and controlled radio area. The receiver cannot authenticate a tag or reject every replay. Use synthetic test IDs and keep this equipment out of safety control and personnel decisions.

## Function and limits

Tags transmit short ultra-wideband (UWB) messages. Each receiver records when a message arrives. A reference receiver also sends a clock mark every 100 ms. A central computer compares arrival times from at least three synchronized receivers. This is time difference of arrival (TDoA). The computer uses timestamps from the DW3110 radio. Ethernet transports records and has no timing role. Each board has one UWB antenna and cannot measure an arrival angle. The previous directional R4 assembly remains a separate option.

Use four receivers as the planning unit for a crowded area, including one reference. Mount the antennas around the occupied space, with clear sight lines and different horizontal positions. Survey antenna centers in one coordinate system. For horizontal positioning at a known tag height, three noncollinear receivers can supply two independent time differences. A fourth receiver gives one spare observation when the remaining geometry is usable. Unconstrained 3D would need at least four suitably placed receivers without that spare. Losing the sole reference stops new timing groups. No automatic failover is enabled.

The planning case is 5,000 tags distributed across five radio areas with up to 1,000 active in each. Twenty receivers illustrate five independent areas. Confirm receiver count and boundaries in a site survey. Two rooms that can hear each other share airtime even if they have distinct network identifiers. Every receiver accepts mobile frames with facility byte 0xB7. Only clock marks use an area-specific value. A tag can cross coverage boundaries without selecting a new clock. Downstream software must reconcile duplicate observations from neighboring cells. The first planned demonstration uses a single cell with the existing T1 and T2 bench tags. It does not implement roaming.

## Traffic decision

Use channel 5, independent tag transmissions and a nominal 0.4 messages per second per moving tag for the design study. These are modeled inputs. The [R6 personal tag](../UWB-Tag-R6/README.md) and its indicator source remain unchanged. R6 has no complete radio application. Existing U2 bench images have two identities and use 2 Hz in motion. Fleet operation requires transmitters with unique IDs, such as the proposed U3 format. No R6 image is part of this project.

In the [60-second simulation](../../firmware/UWB-Anchor-V2/analysis/Results.md), 51.9% of attempts in an isolated 1,000-tag area had enough synchronized receptions with adjacent marks. Allowing gaps of up to three mark intervals increased the estimate to 79.2%. In the all-audible 5,000-tag case the corresponding estimates fell to 5.8% and 20.7%. These fractions count attempts with adequate timing observations. Position accuracy, delivery and response time require separate tests.

Start with consecutive marks. A longer interval can recover observations after a missed mark, but clock changes during the gap can cause position error. Enable a longer interval only for comparative measurement until a surveyed test validates it. Compare matched trials with adjacent cells silent and active. Investigate a decrease above five percentage points in usable observations before expanding coverage. This is a provisional engineering trigger. A second network ID alone cannot prevent RF collisions.

Use the [acceptance procedure](Verification.md) to judge a bench run. The proposed first checks require at least 95% eligible attempts for each of T1 and T2 in clear line of sight, and at least 0.18 synchronized groups per second per moving tag on average during the 1,000-tag test. The proposed 95th percentile collector delay limit is 550 ms. These are trial criteria. No site acceptance limits have been agreed.

## Detailed Implementation Plan

### Mechanical and electrical interfaces

Use a nonconductive mounting surface. Face both component sides outward. Align the main PCB top edges, with the Qorvo antenna up, Waveshare to its right and RJ45 down. Offset the Waveshare left edge 56 mm to the right of the Qorvo PCB left edge. Keep the measured left-edge offset at 56 ± 2 mm with parallel board edges. The CDK model comes from an unofficial community STEP. The network board uses the manufacturer outline and estimated heights. Check each real assembly for at least 10 mm between the boards and for daughterboard, underside and lead clearance. The [fit record](checks/clearance.json) checks a 10 mm board separation target. The nominal gap is 12.87 mm. The STEP envelopes exclude harnesses and attached cables. Keep metal, cables and supports away from the protruding antenna. Confirm access to both USB connectors and the Ethernet latch with real parts.

| Wire | Source | Destination | Implementation |
|---|---|---|---|
| Red | Waveshare pin 31, VSYS | Qorvo J10 pin 2, VRPI | Supply after Waveshare D2 |
| Black | Waveshare pin 3, GND | Qorvo J10 pin 9, GND | Shared return |
| Yellow | Qorvo J10 pin 19, SPI1_MOSI, nRF P0.27 | Waveshare pin 2, GP1, UART0 RX | Fit 470 ohms in series near J10 |

Use three insulated 26 AWG wires, each at most 100 mm. Sleeve the resistor, route signal with ground and provide strain relief. Identify pin 1 on each physical assembly before counting. Check power, ground and data for continuity with power removed. Leave all other inter-board pins open. Keep the CDK default bridges including J4 closed. J10 pins 8 and 10 share debugger functions. The alternate data pin keeps them free.

Disconnect the entire harness before USB programming or powering one board alone. Remove the CDK battery. Use only the PoE Module (B) included in kit 35199. Confirm its orientation, electrical rating and permitted power source against the exact supplied revision as described in [power checks](Verification.md). Keep the Ethernet primary on the purchased assembly. Never tap H2, the RJ45, pin 32 VBUS or either 3.3 V output to power the radio. Verify the supplied module type, isolation, current rating and equipment compatibility before energizing. The 800 mA figure for the onboard 3.3 V regulator does not establish PoE capacity.

First qualify each board separately. With the radio disconnected, qualify the network board under traffic and a current-limited 150 mA test load on VSYS. Require 4.35 to 5.25 V there, total peak load at most 80% of verified module capacity, no excursions above 5.25 V including startup and no thermal shutdown. Verify the CDK separately at the proposed supply limits and require at most 150 mA peak including startup, at least 3.70 V at the CDK buck input and 3.15 to 3.45 V on both logic rails in operation. These thresholds are design gates, not measured ratings. Stop on failure. Only then connect the harness with power off and repeat under PoE. Scope supply transitions, idle and loaded data levels, including power loss. Reject current into an unpowered interface, logic rail overshoot above 3.45 V or resets during steady load. No field release without this check.

### Firmware and wire format

Follow the [ordered build, test, provisioning and capture procedure](../../firmware/UWB-Anchor-V2/README.md). Use the [radio build](../../firmware/UWB-Anchor-V2/radio/build.sh) for standalone nRF52833 reference and listener roles. Select exactly one transmitter per domain. Both receive. Each reference uses hardware TX completion for its clock mark. A listener uses the received hardware timestamp. Discard failed frames, rearm before serialization and reserve eight of 256 radio queue slots for clock and health reports. Antenna delays start at 16385 device ticks and require calibration.

Use preamble 128, SFD 8, code 9, 6.8 Mb/s, standard header and STS off. The [radio parser](../../firmware/UWB-Anchor-V2/radio/protocol.c) accepts 10-byte U2 marks, 16-byte U2 blinks and 20-byte U3 blinks before FCS. U3 uses bytes C5, sequence low byte, B7 and 04, then a little-endian 32-bit sequence, ASCII U3, a little-endian 32-bit ID from 1 through 5000 and six motion bytes. U2 and U3 IDs use separate namespaces. Use one protocol for each identity.

Send one 32-byte [record](../../firmware/UWB-Anchor-V2/common/wire.h) at 1 Mbaud, 8N1, without flow control. Include the full 40-bit timestamp, serial number and CRC. The [bridge](../../firmware/UWB-Anchor-V2/bridge/bridge_core.c) discards bad records, reacquires framing and queues 1,024 records. Drop newest on overflow. Batch at most 40 records or send after 5 ms when the network is available. The maximum UDP payload is 1,312 bytes. During a disconnect or initialization the bridge drains the queue and counts the rejected records as network losses. A send in progress has a 100 ms deadline. Send to the configured collector on port 47002. Use a private test network. This transport has no authentication, acknowledgments or replay protection.

Provision a unique bridge ID, static IPv4 address and derived MAC per receiver. The first bench cell uses IDs 1 to 4 on 192.168.42.11 to .14, collector .2, subnet /24, no gateway, domain 0xB7 and reference ID 1. Keep the CDK and its assigned bridge together. Label both with their role, ID and domain. A receiver in a different domain requires a matching radio build and an updated site file.

At 400 blinks plus ten clock records and a heartbeat each second, the UART carries 13.15% of its nominal line rate before losses. At 2,011 records per second the load is 64.35%. The Ethernet link cannot recover frames that collide at the antenna. Track radio queue drops, UART errors, bridge losses, packet sequence gaps and silent receivers separately.

### Timing and verification

The [collector](../../firmware/UWB-Anchor-V2/host/collector.py) validates sender, domain, channel and message integrity. Group by cell, protocol, tag and sequence. Wait 450 ms from first receipt for the closing marks. Use matching beacon indices and measured TX timestamps to interpolate each bracketing pair. Accept only a 1 to 3 period span within the configured limit, a transmitter interval within 1024 ticks of nominal and relative clock difference within 100 ppm. Reject extrapolation. Handle 40-bit wrap. Flush timing history on detected restarts and conflicting references. Expire each clock mark after 1.1 s even when heartbeat packets continue.

Output raw tick differences for bench inspection. For surveyed configurations add each receiver’s surveyed distance to the reference, subtract its [measured residual bias](Verification.md) and compare with the lowest aligned receiver ID in the group. Use the [site file and collector settings](../../firmware/UWB-Anchor-V2/README.md) for the span and calibration fields. Discard pair differences beyond the antenna separation plus 2 m. The collector emits observations for a downstream solver. It does not estimate coordinates. Do not treat an observation count as a position count.

Before a field trial, reproduce the logic tests and the deliberate bad-frame, missed-clock and power faults. Compare 100 and 300 ms windows with the same surveyed positions during warm-up and changes in temperature. Measure per-tag loss, longest gap, 95th percentile position error, latency, reference loss and receiver restarts. Use a calibrated source to test 411 and 2,011 records per second on the serial link. Require zero unexplained transport loss for one hour at nominal load and explicit drop accounting under overload. Test all 5,000 IDs, clock wrap, disabled reference, disconnected Ethernet, restore and sustained RF traffic. Keep fleet approval open until measured site performance satisfies the application requirements.
