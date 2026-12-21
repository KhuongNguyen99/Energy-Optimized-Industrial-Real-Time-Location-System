# R4 traffic and positioning capacity

R4 carries forward the R3 software behavior and interfaces unchanged. The 3_ symbols, R3_ configuration keys and R3RX packet signature remain the compatibility contract; this revision does not change pin assignments, receive timing, or the proposed load schedule.

The 5,000-tag facility target needs managed RF domains and a defined tag transmission plan. A 1,000-person zone can overload useful positioning well before Ethernet fills. The current R4 design and all tag firmware remain unchanged. The proposed channel assignment, STS profile and coordinated schedule below are future firmware and provisioning requirements. These files contain an engineering model and no field qualification.

Run from the workspace root using Python 3.11 or later. No packages or hardware are required.

```powershell
python -B prototype/v2/firmware/UWB-Anchor-R4/analysis/capacity.py
python -B -m unittest discover -s prototype/v2/firmware/UWB-Anchor-R4/analysis -p test_capacity.py -v
```

[Results](Results.md), [scenario CSV](capacity-results.csv), [load sensitivity](load-sensitivity.csv), [transport budget](transport-budget.csv) and [coordinated slot budget](coordinated-slots.csv) regenerate from the script. Eleven tests cover interval collision logic against a pairwise oracle, coding boundaries, timing arithmetic, deterministic seeds, result bounds, agreement with ALOHA, coincident starts and the current firmware transport contract.

## Evidence and frame budget

Current source was inspected on 20 December 2026. [tdoa/radio.c](../../../../v1/firmware/tdoa/radio.c) selects channel 5, 128-symbol preamble, code 9, nonstandard 8-symbol SFD, 6.8 Mb/s, standard PHR, STS off and PDoA off. [uplink.h](../../../../v1/firmware/tdoa/uplink.h) defines a 16-byte tag frame. [tag.c](../../../../v1/firmware/tdoa/tag.c) adds a 2-byte FCS in the radio length. [tag_schedule.h](../../../../v1/firmware/tdoa/tag_schedule.h) specifies 2 Hz, nominal-phase jitter up to 45 ms, a 0–20 ms motion-start delay and a 60 s idle period. [main.c](../../../../v1/firmware/tdoa/main.c) supplies a reference every 100 ms. Its two-tag identifiers, ten-record batch and BLE forwarding do not implement this facility design.

The [R4 README](../../../hardware/UWB-Tag-R4/README.md) uses 0.4 Hz moving and one report per minute idle for its battery estimate. This is a planning assumption. The new analysis does not claim that this schedule, STS or assigned channels is installed on R4. STS and scheduled listening add energy that must be included in a new whole-pack measurement.

[Qorvo's QM33120W product page](https://www.qorvo.com/products/p/QM33120W) lists channels 5 and 9, two antenna ports and PDoA support. [Qorvo staff's PDoA explanation](https://forum.qorvo.com/t/details-on-dw3210-pdoa-mode-antenna-diversity/17919) confirms that STS is required and mode 3 switches antennas halfway through an STS whose length is a multiple of 128. Two ports provide angle measurement on one packet and one tuned channel. They do not provide two simultaneous packet receivers. Existing STS-off blinks cannot yield this PDoA measurement.

The future profile uses SP1 with payload, PDoA mode 3, STS128, 64 MHz nominal PRF, code 9, preamble128, 4z 8-symbol SFD, standard 850 kb/s PHR and 6.8 Mb/s data. The 32-byte PSDU including FCS is a sizing assumption for an expanded identity and sequence record. Authentication fields and final application framing require a new byte count. SP1 identifies STS placement and must not be confused with PDoA mode 3 or payload-free SP3.

The [Qorvo-authored QM33120W datasheet Rev C](https://www.mouser.com/datasheet/2/412/QM33120_Data_Sheet-3106253.pdf#page=24) specifies 21 PHR symbols and 48 parity bits per 330 data bits and illustrates PDoA using preamble128, STS256 and mode 3. The [DW3000 datasheet timing table](https://www.mouser.com/catalog/specsheets/Qorvo_DW3000.pdf#page=22) supplies the shared BPRF symbol durations. The [Qorvo-authored QM33100 manual, sections 4.2 and 6.1](https://www.scribd.com/document/697591754/QM33120W-User-Manual) describes the two 512-chip STS end gaps. The official manual endpoint returned HTTP 429 during verification. Its manufacturer-authored mirror supplied those gap details. [Qorvo forum timing example](https://forum.qorvo.com/t/time-of-typical-package/12091) corroborates the frame arithmetic. That community example omits the two STS gaps included here.

```text
PSDU coded bits = 8L + 48 ceil(8L / 330)
Air time in us = (preamble + SFD) 1.01763 + 21(1.02564)
                + coded_bits(0.12821) + (STS + 2)(1.02564)
The final STS term is zero when STS is disabled.
```

| Profile | PSDU including FCS | STS units | Calculated air time |
| --- | --- | --- | --- |
| Current bench tag | 18 bytes | Off | 184.552 us |
| Future PDoA candidate | 32 bytes | 128 | 332.245 us |
| Longer STS sensitivity | 32 bytes | 256 | 463.527 us |

Air time excludes receiver processing, SPI readout and rearming. Characterize these separately under continuous load. A zero processing gap in the unscheduled simulation is optimistic. No firmware or RF performance measurements were made by this analysis.

## What the model means

Each scenario covers 120 s with seed 20261220. The main rows give every tag an independent random phase across its period and independently jitter each report by ±45 ms. Times are quantized to the existing 32,768 Hz tag clock. The coincident rows align nominal phases and use 0–20 ms initial motion delays, then ±45 ms jitter. They model a crowd starting together. Phase-relative jitter does not spread that crowd across the full 2.5 s period. Startup clustering persists in the model because oscillator drift is omitted. Deployment should explicitly allocate or randomize full-period phases.

Every pair of overlapping packets loses both packets. Capture, different preamble codes, channel rejection and partial-packet recovery get no capacity credit. All four receivers hear the same interfering population. Collision losses are therefore correlated. Perfect isolation between five separate 1,000-tag zones gives the same per-zone result as one 1,000-tag zone. Directional antennas alone do not establish that isolation. Survey side lobes, back lobes, corridors, people, reflections and zone boundaries.

For positioning eligibility, four R3 receivers listen for each blink and a separate transmitter emits the timing marks. Each clean reception then suffers an independent 5% link erasure, an explicit sensitivity assumption. At least three receivers must receive the blink and both adjacent 10 Hz reference marks. All four R3 receivers can lose their sync mark through RF overlap or link erasure. All tag frames overlapping a reference transmission are discarded. The future sync frame uses the same 32-byte STS profile. The bench comparison uses a 12-byte STS-off beacon.

Eligible fixes are an input availability count. The model assumes useful noncollinear geometry and performs no position solve. Real success further needs calibrated antenna delay, accepted STS and PDoA quality, adequate signal, NLOS rejection, clock correction and solver residuals. One board yields an angular observation after calibration. It does not establish a unique 2D position from a transmit-only blink. For TDoA, use at least three synchronized, geometrically useful receivers for a height-constrained solution and add redundancy. Two channel-specific boards colocated at one site count as one geometric site for a tag that transmits on one channel.

The independent-Poisson approximation in load-sensitivity.csv is exp(−2λT). Its diversity column assumes perfect synchronization and adds independent link erasures. It is an optimistic bound under the stated common collision model. It must not replace the simulated eligible-fix column. Results may be worse with hidden interferers or receiver dead time and better with capture. No confidence interval or guaranteed service level is inferred from one seed.

## Capacity decisions

At 1,000 moving tags and 0.4 Hz, the future profile offers about 400 packets/s and 13.29% aggregate tag airtime. The model gives 77.15% overlap-free blinks and 40.63% eligible synchronized fixes, or 0.163 per tag per second. All 5,000 audible at one receiver gives 2,000 packets/s, 66.45% offered airtime, 27.54% overlap-free and 1.53% eligible fixes. Offered airtime sums packets, including overlapping transmissions, and can exceed 100%.

The 10 Hz STS128 references add 0.332% airtime, making total offered airtime 13.623% in the simulated 1,000-tag case and 66.782% in the simulated 5,000-tag case. The scenario CSV includes separate tag, reference and combined airtime. Its collision and synchronization results already include those reference transmissions. The Poisson sensitivity survival column describes tag interference alone and assumes perfect synchronization in its ideal diversity column.

For future provisioned tags, place one independent channel-5 R3 and one independent channel-9 R3 at every needed geometric site. Assign a tag to exactly one channel group with a stable identity and managed handover. With 500 tags per channel in the crowded zone, the random-access model improves to 87.96% overlap-free and 62.83% eligible fixes. Channel splitting by itself still misses many planned updates. Channel filtering and co-site desensitization need hardware tests. Each R3 retains one QM33120W receiver. The tags retain their radio hardware.

For dependable crowded-zone service, develop a coordinated schedule and protect the reference interval. The sensitivity study here reserves 1 ms every 100 ms for sync and allows 198 slots of 500 us in the remaining 99 ms. That is 1,980 packets/s per channel. A 1,000-tag zone at 0.4 Hz uses 20.2% of that budget. All 5,000 audible requires 2,000 packets/s and exceeds the single-channel budget. Two assigned groups of 2,500 use 1,000 packets/s per channel and 50.5% of each channel budget. Five isolated zones also fit individually. These are deterministic airtime budgets with no retry or admission overhead beyond the stated sync reserve.

The 500 us slot leaves 167.755 us after a STS128 packet. An illustrative 100 us receiver processing allowance leaves 67.755 us for clock uncertainty and propagation. Two opposite ±20 ppm tag clocks accumulate 4 us relative error in 100 ms and 100 us in 2.5 s. A tag therefore needs a bounded synchronization age, guard calculation, delayed transmit support and loss-of-sync suppression before this slot can be accepted. STS256 leaves only 36.473 us and fails that 100 us processing allowance. Increase the slot or revise the profile after measurement.

Removing all packet overlaps still leaves the assumed link erasures. With 5% independent erasure on a blink and each reference mark, each R3 listener has 0.95³ usable probability. Requiring three of four gives 89.99% eligible fixes, or 0.360 per tag per second at the planned 0.4 Hz. This calculation assumes perfect protected slots and excludes geometry failure. Additional receivers, selective retries or stronger links may be needed for a stricter service target, with their resulting airtime and energy costs.

The selected [R3 example schedule](../host/proposed-5000.csv) is more conservative than the 500 µs sensitivity case. It uses 100 possible starts per 100 ms, per channel, at 950 µs intervals beginning 2 ms after the reference. The last starts at 96.05 ms. The accompanying [clock and receiver budget](../host/README.md) uses a 300 µs processing assumption and ±100 µs total error at each slot. The [scheduled diversity sensitivity](scheduled-diversity.csv) calculates the probability of three or more valid branches among 3–8 receivers. The assumed errors are independent only after eliminating collisions. Common blockage, missed reference transmissions and processing losses can make these estimates optimistic.

The tag firmware needs schedule reception or another validated timing source, slot and channel provisioning, a scalable identity field, coordinated roaming, admission control, STS provisioning and resynchronization. Use established vendor STS security and counter handling. Add sync listening to the battery budget. No static shared security setting is approved by this model. Changing anchors alone cannot install any of these tag behaviors.

Anchor clock synchronization for TDoA is separate from tag scheduling. Preserve hardware receive and transmit timestamps, reference identity, sequence and synchronization validity in UDP records. Bracket or otherwise estimate clock offset and rate with calibrated propagation. A 1 ns differential timing error corresponds to about 0.300 m of range-difference error before geometry. Ordinary Ethernet receive time supplies transport timing only. The R3 carrier does not add a precision clock input. Reserved over-air references need a deployment-wide plan for master visibility and overlapping cells.

## UDP and acceptance measurements

The current [R3 core](../firmware/include/r3_rx.h) has exactly 1,024 queue entries and 40-byte serialized records. Record storage is 40,960 bytes on the tested host ABI and the complete context is 41,024 bytes including metadata. Verify sizeof on ESP32 before memory allocation. The transport budget reserves ten reference records/s in addition to the offered tag records. At 400 tags/s plus ten references, the queue covers 2.498 s of a complete network stall. At 2,000 plus ten it covers 0.509 s. These are upper bounds from an initially empty queue. A finite queue covers no sustained overload. Use monotonic sequence numbers, drop counters, high-water marks and explicit sync-valid flags. UDP loss must remain visible to the backend. It cannot repair a missed radio blink.

Each UDP datagram carries a 32-byte application header and up to 29 records, for a maximum UDP payload of 1,192 bytes. Allowing 66 bytes of Ethernet/IPv4/UDP wire overhead including preamble and interpacket gap gives an ideal fully batched lower rate of 0.142 Mb/s at 410 records/s and 0.698 Mb/s at 2,010/s. Sending every record separately gives 0.453 and 2.219 Mb/s respectively. The sender flush interval and burst distribution determine the actual batching. Four sites multiply backend ingress by four. These rates exclude diagnostics, broadcast traffic and retransmission policy. The ESP32 CPU, SPI latency and queue service remain unmeasured. Benchmark ISR-to-rearm gaps, long stalls and sustained end-to-end record delivery before treating Ethernet bandwidth as available capacity.

Acceptance needs at least the five isolated zones, one 1,000-person zone, simultaneous motion, zone crossover and all-5,000-audible overload cases. Record per-tag offered and decoded sequences, per-anchor RX errors, valid reference brackets, queue drops, valid positions and their age. Compare position error against surveyed points under crowd body blocking and NLOS. Demonstrate clock holdover, loss of master, channel handover and network recovery. Agree the required fraction of fresh accurate positions before claiming support for a population. The current model establishes bottlenecks and a future schedule budget only.
