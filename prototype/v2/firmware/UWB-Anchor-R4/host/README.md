# R4 receiver tools and example admission plan

R4 carries forward the R3 software behavior and interfaces unchanged. The 3_ symbols, R3_ configuration keys and R3RX packet signature remain the compatibility contract; this revision does not change pin assignments, receive timing, or the proposed load schedule.

Run the commands from the R4 firmware directory (the parent of this host folder) with Python 3.10 or newer. The host collector stores validated packets as two-byte big-endian lengths followed by the original UDP payloads. Start a short local capture with the first command. Set --bind to the receiving computer's LAN address for actual tests. Use a new filename each time.

```sh
python host/collector.py run.bin --bind 127.0.0.1 --port 4242 --seconds 60
python host/brackets.py run.bin --master 0 > timed.jsonl
python host/slot_plan.py
bash host/test_all.sh
```

Use a managed test LAN. R3RX is a binary data format without network authentication. Observe site policies for access and retention. The collector does not deduplicate the raw capture. Sequence gaps include possible reordering. The stream contains the cumulative sender drop and error counters. No UDP retransmission or live position solver is supplied.

For legacy U2, master 0 means the single reference source. A U3 master has its own nonzero source ID. Use one timing master per channel and clock domain and filter the capture to that domain. Brackets use consecutive 10 Hz reference observations on the same anchor, boot session, channel and format. They reject intervals outside 99–101 ms, late packets, missing boundaries, ambiguous datagram gaps and oversized brackets. Discard data across master restarts. The output is the tag's fractional position in its local reference interval scaled to nominal nanoseconds. Before computing positions, correct for differential propagation from the reference to the surveyed receivers, clock scale, antenna delays and geometry. Never group by tag sequence alone. Match channel, master domain, reference interval, tag ID and independent tag sequence. A raw phase sample also needs calibration for its radio and antenna orientation.

## Example future operating plan

The [5,000-row CSV](proposed-5000.csv) is a planning fixture. Running the generator never writes a device. A future fleet needs compatible 32-bit U3 identity, STS session support, synchronized transmit timing and channel provisioning. The existing U2 two-tag firmware does not implement those functions. No R4 changes are included.

- Use one globally consistent 2.5 s cycle per channel, divided into 25 intervals of 100 ms. The timing master supplies a shared epoch. Epoch 0 must have a coordinated phase across resets. Reserve the start of each interval for sync. A moving tag transmits once per cycle. A stationary tag may skip 23 cycles to achieve one report per minute. A waking tag waits for its valid slot. The worst scheduling delay alone can approach 2.5 s.
- Odd and even example IDs alternate between channels 5 and 9. There are 2,500 assignments per channel and 100 per interval. Tags keep assignments across the facility. This avoids assuming perfect RF isolation between crowded areas. Every coverage zone must hear both channels using independent radios. Additional tags need a new admission plan.
- Start times run from 2,000 to 96,050 µs at 950 µs steps. With 332.245 µs on air, at most 300 µs receiver processing and rearm, and ±100 µs combined start-time error per packet, the tightest pair leaves **117.755 µs**. These are qualification assumptions. The same budget fails with STS256. Drift, scheduling jitter, propagation and reacquisition all consume the error allowance. Do not transmit out of slot after sync loss. The radio control and session overhead must be included in measured rearm time.
- At ±20 ppm a 2.5 s holdover consumes 50 µs of the assumed per-tag error budget. A full minute without correction would consume 1,200 µs. The system needs reacquisition or a validated better reference. Any added wakeups and STS airtime must be included in the 12-month battery test.
- The 1,000-tag crowd may be imbalanced across channels. Even all 1,000 on one channel produce 400 blinks/s on average at the planning rate. The global schedule still caps starts to 100 per 100 ms on that channel. The receiver must handle the shortest spacing, not just the average.

## Verification

The C fixture synthesizes U3 application frames using the admission mapping and an independent 40-bit clock per listener. Four receivers on each of two channels provide 20,000 tag observations and 208 reference observations per cycle, including the closing reference. The test exercises the actual U3 parser, C queue and packetizer, checks Python decoding, wraps both the reference sequence and the radio timestamp, and verifies the channel and slot of every observation. It injects clean events. It does not simulate physical receiver losses. The UDP test sends the same fixture over local loopback and checks the capture byte for byte. Run the suite under WSL with GCC and the adjacent Qorvo headers or set R3_QORVO_HEADERS to the corresponding include directory.

