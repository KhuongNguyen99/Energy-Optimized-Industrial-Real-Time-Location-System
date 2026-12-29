# Anchor V2 single-channel capacity sensitivity

This is an engineering model, not a population rating or a measured receiver benchmark. It stays on the checked-in DWM3001CDK **channel 5, preamble 128, 8-symbol SFD, 6.8 Mb/s, standard PHR, STS off** v1 profile. The sibling radio and bridge projects implement reception and forwarding. The R6 directory has the indicator driver only. The U3 frame and 0.4 Hz moving rate are **prospective inputs**, not an installed tag schedule. No tag modification is assumed by the proposed near-term improvements.

Run from this directory with Python 3.11+ (standard library only):

```powershell
python -B capacity.py
python -B -m unittest discover -s . -p test_capacity.py -v
```

The first command regenerates [Results.md](Results.md), [scenarios.csv](scenarios.csv), and [transport.csv](transport.csv) with seed 20261221. Tests include PHY known answers, a pairwise interval collision oracle including nested and touching frames, deterministic output, UART known answers, forced total receiver loss, synchronized-start collision, and invalid inputs.

## Source and input contract

The [v1 radio configuration](../../../../v1/firmware/tdoa/radio.c) supplies the checked-in PHY. [uplink.h](../../../../v1/firmware/tdoa/uplink.h) asserts 16 bytes for the U2 tag frame and 10 bytes for the reference, both **before** the two hardware FCS bytes. This U2 framing identifies only two bench tags; 1,000 and 5,000 U2 rows are RF stress extrapolations, not a deployable identity plan. The prospective U3 row uses 20 bytes before FCS with a 32-bit tag ID. The [v1 schedule](../../../../v1/firmware/tdoa/tag_schedule.h) sets 2 Hz active, 60 s idle, jitter up to 45 ms and a 0–20 ms motion-start delay. The 0.4 Hz moving rate and 1/60 Hz idle rate here are planning assumptions; 2 Hz rows explicitly stress the checked-in active behavior. The local reference transmits at 10 Hz.

Each cell has **four receiving anchors, including the reference transmitter**. The reference anchor knows its own TX timestamp; the three other anchors receive it over air when available. A tag needs valid reception on at least three of the four anchors, with a valid preceding and following reference mark at those same anchors. The reference anchor is radio off for an assumed upper 600 µs before its beacon, cannot hear its own transmission, and is rearmed after TX. The modeled record path is one 1 Mbaud 8N1 UART per anchor, 32-byte records, one 32-byte heartbeat per second, and UDP datagrams with a 32-byte header and up to 40 records. These V2 transport values are requirements supplied to the model, not confirmed firmware throughput.

| Input | Base value | Sensitivity / reason |
| --- | ---: | --- |
| Observation | 60 s, fixed seed | One minute is a finite sample, especially for idle tags. |
| Moving rate | 0.4 Hz | 2 Hz stress; 10% moving and all idle. |
| Tag phase | Independent uniform over own period | Coincident-start fault uses zero phase and ±45 ms jitter. |
| Tag jitter | Uniform ±45 ms, rounded to 32,768 Hz | Taken from v1 schedule; oscillator drift and motion episode dynamics omitted. |
| Receiver rearm | Uniform 50–150 µs after every sensed frame | Nominal 25, 100, 250 µs cases. No measured SPI/ISR distribution. |
| Reference TX preblank | 600 µs before each beacon, local anchor only | Supplied upper lead bound; model treats whole lead as radio off. |
| Independent link erasure | 5% after RF collision and receiver availability | No capture credit; common body blockage omitted. |
| External leakage | 0, 1,000 or 4,000 other tags | 1,000 means 25% of four neighboring 1,000-tag cells audible; four asynchronous external references included. |
| RF collision | Every overlapping frame loses both | Common to all four anchors; ignores capture, spatial diversity and near/far effects. |

The five isolated 1,000-person cells are represented by the `isolated_cell_1000` row applied five times. The `crowded_1000` duplicate intentionally shows the same local RF population. Perfect cell isolation is an **assumption to verify**, not a consequence of directional antennas. The `all_5000_audible` case puts the entire population within the local receivers' interference domain, plus four other cells' 10 Hz references. The U2 and U3 comparison changes only length; it does not give U2 a scalable ID. With the same seed, the random-number stream can diverge between cases as receiver events change, so tiny differences should not be treated as precise effects.

## Equations and interpretation

For `L` bytes **before FCS**, `B = 8(L + 2)` and

```text
coded bits = B + 48 ceil(B / 330)
T_us = (128 + 8) 1.01763 + 21(1.02564) + coded_bits(0.12821)
```

This gives 178.398 µs for the 10-byte reference, 184.552 µs for U2, and 188.655 µs for U3. The durations exclude turnaround and receiver processing. `offered_airtime_pct = 100 [tag rate × tag airtime + all reference rates × reference airtime] / 10^6`. As a loose Poisson cross-check for tag-to-tag overlap only, `P(clean) ≈ exp(−2 λ T)`; the simulator also includes discrete reference frames, independent tag phases, quantized jitter, and receiver rearm. A decoded tag has a usable timing bracket at listener `i` only when its tag frame and valid earlier and later reference marks are decoded at `i`. The strict case requires the immediately adjacent marks. The 300 ms case selects the nearest received mark on each side, with a total span of at most three mark periods. It does not extrapolate. Eligibility is `sum_i usable_i >= 3`, with four anchors. The reference receiver may be in those three or may miss the tag while the other three qualify. Geometry, calibration, timestamp quality, NLOS, position solving and latency are outside this count.

The model sorts half-open frame intervals (touching is allowed), marks all overlaps, and then processes each anchor's receive readiness separately. Every sensed frame induces a uniformly distributed rearm gap of 0.5–1.5 times the scenario nominal gap. A collided frame can still occupy a receiver. The local reference anchor rejects any frame that overlaps its 600 µs pre-TX radio-off interval. Local reference TX is taken from its hardware timestamp even if an over-air collision prevents other anchors from hearing it. An outage scenario forces one remote listener's reference marks invalid. This is a simplified receiver state machine, not a verified DWM3001CDK fault model.

The 300 ms bracket rows are an **anchor/host optimization case** against the same RF events, not a tag behavior change. Each anchor must match reference identity and sequence, retain measured local RX and reference TX timestamps, then interpolate only between real received marks on opposite sides of the tag. The simulation uses exact 100 ms reference epochs, so it grants no penalty for longer clock holdover. Before enabling the wider window, measure differential anchor clock drift and interpolation error versus bracket span, reference TX jitter, timestamp wrap handling, propagation and antenna-delay calibration, missed sequence detection, out-of-order UDP delivery, and solved position error. Gate the maximum span by an error budget from those measurements; a 300 ms span should never be accepted merely because both marks exist. One nanosecond of differential timestamp error is about 0.30 m of range-difference error before geometric amplification.

Per-tag fairness reports the 10th, 50th and 90th percentiles of `eligible/attempted` over tags that attempted at least one frame. `zero_eligible_tags` includes tags with no opportunity in this finite window; `zero_attempt_tags` is separate in the CSV. These figures are more useful than the fleet mean for discovering persistent collision and reference-bracket starvation, but one minute is too short to specify a service level. Repeat with independent seeds and longer runs before treating tails as stable.

## Transport and practical path

At 1 Mbaud 8N1, a 32-byte record consumes `32 × 10 / 10^6 = 320 µs` on one UART. Including 10 references and one heartbeat per second, the ideal per-anchor offered utilization is `100 × (tag reports/s + 11) × 320 / 10^6`; the ideal tag-report ceiling is **3,114/s** per anchor. `transport.csv` gives 13.15% for 1,000 moving tags at 0.4 Hz, 64.35% for 5,000 at 0.4 Hz (or 1,000 at 2 Hz), and 320.35% for all 5,000 at 2 Hz. These are offered record budgets assuming every tag is decoded; the `Results.md` UART column uses **actually decoded** records and can look deceptively low when RF has failed. Each UDP payload is `32 + 32 × records`, capped at 1,312 bytes for 40 records. The CSV bounds UDP bytes per second between full batches and one record per datagram. The 5 ms flush usually limits batch size. The singleton Ethernet bound includes 66 bytes for IPv4, UDP, Ethernet, FCS, preamble and interframe gap per packet, without VLAN or retries. Four receiving anchors multiply cell report ingress by four; five cells multiply facility ingress further. A finite queue does not cure sustained UART overload.

The actionable path without altering tags is to instrument RX IRQ-to-rearm latency, reference sequence reception, per-tag attempted/decoded sequence gaps, UART occupancy, UDP drops and fresh 3-of-4 brackets on every anchor. Reduce measured rearm time through the anchor receive path, and verify the reference transmitter's RX turnaround. Deploy enough physically separated cells and survey cross-cell reception at crowd boundaries before promising 5,000. Add receiving anchors where geometry or occlusion demands it, and test reference placement and phase so adjacent cells do not erase each other's timing marks. These changes can improve observed service but cannot remove same-channel tag collisions or make the two-ID U2 format scalable. A 32-bit-ID U3 tag image, new schedule, channels, STS, managed slots and handover are **future tag and system work**, shown here only as constraints; they are not assumed available. No capacity claim is supported until hardware tests show a specified fraction of accurate, fresh positions across isolated cells, crowd mixing, 2 Hz motion bursts, reference failures, and the all-5,000 audible stress case.

Adjacent cells use the same mobile byte 0xB7 and distinct clock bytes. The eligible fraction counts only local attempts. Decoded foreign blinks add serial load in leakage cases. The model assumes different reference phases. Two synchronized transmitters accidentally using the same phase can repeatedly erase each other's marks. Verify phase spacing and the local mark reception fraction during commissioning.
