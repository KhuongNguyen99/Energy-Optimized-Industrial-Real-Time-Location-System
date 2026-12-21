# UWB BLE PC receiver

Python 3.11 on Windows. This listens to `UWB-A1` through `UWB-A4` and prints one JSON event per line. The active two-tag prototype uses **U2/M2 transmit-only tags**: tags send on their own clocks and never receive A1. A1 supplies a beacon every 100 ms to synchronize the anchors. Keep A1 powered for positions. For motion alone, monitor any one Bluetooth connection with `--anchors 4`; motion remains available without synchronization. The program reconnects after a BLE disconnect and also supports legacy U1/M1 firmware in a separate processing stream.

The current **Start anchors.cmd** launcher selects **A1, A3 and A4** (`--anchors 1 3 4`); A2 is unassigned in this prototype. The receiver's standalone default still monitors all four anchor IDs. There are two tag identities, T1 and T2.

Install dependencies when ready:

```powershell
..\..\..\..\..\tools\venv\Scripts\python.exe -m pip install -r requirements.txt
```

To monitor live packets and write optional logs, run one of the following commands.

```powershell
..\..\..\..\..\tools\venv\Scripts\python.exe receiver.py --seconds 30 --log raw.jsonl
..\..\..\..\..\tools\venv\Scripts\python.exe receiver.py --live --log motion.csv
```

## Enable XY tracking

1. Start **Start anchors.cmd** from the parent folder. The monitor can run while you enter the measurements.
2. Edit [geometry.yaml](geometry.yaml). Replace each `null` with a number in **meters**. Use the same origin, X and Y axes and upward Z axis for the entire room. A convenient origin is the floor directly under A1.
3. Enter the measured `[X, Y, Z]` of each UWB antenna and the shared `tag_height_m` of the two worn tags. For example, an antenna at the origin in plan and 2.3 m above the floor would have `xyz_m: [0, 0, 2.3]`. Leave `bias_m` at zero until calibrated. Positive bias compensates for a late arrival at that anchor.
4. Save. The monitor checks for changes once per second. A valid change starts new tracks. Missing or invalid coordinates disable positions and leave the timing and motion streams available. A status line explains the error.

Keep A1 powered and use the updated anchor firmware. The standalone default configuration requires all four anchor coordinates; the current launcher requires only A1/A3/A4. For a three-anchor installation, select A1 and the other two by ID. The selected XY points must span an area. For better coverage place anchors around the tracking area. A valid sample from any three noncollinear configured receivers can give a position, even if the PC misses the A1 notification. A1 must still transmit the UWB synchronization beacons.

Run these examples from this folder. The receiver also accepts a legacy JSON geometry with an explicit `--config` path.

```powershell
..\..\..\..\..\tools\venv\Scripts\python.exe receiver.py --live --seconds 60 --log positions.csv
..\..\..\..\..\tools\venv\Scripts\python.exe receiver.py --config geometry.yaml --anchors 1 3 4 --log positions.jsonl
```

## Position estimates

The PC runs an independent adaptive **extended Kalman filter** for each tag and wire-protocol generation. Its state is X, Y and the two horizontal velocity components. Height is fixed. USB and Bluetooth delivery times do not set the motion interval.

U2 groups require an identical **tag ID, tag sequence and opening master beacon index** across anchors. Anchors send synchronized batches at 1 Hz; the receiver waits 400 ms from the first copy before processing the batch, including M2 arriving later in that window. It orders observations by the master beacon counter and their corrected fraction through that 100 ms bracket. Tag sequence numbers may start anywhere, wrap, skip attempts or restart and are never interpreted as time. Two tags may have the same sequence. Duplicate reports do not update a filter twice; conflicting copies from one anchor are excluded. Each relayed accelerometer reading is used once. Conflicting motion copies give a radio-only update.

The master counter is unwrapped independently of tag sequences. Valid heartbeat quorums keep that timeline alive while tags sleep. A backwards jump over two seconds needs at least three anchors in two separately received batches before resetting tracks. Nearby late observations are rejected per tag; geometry changes reset both protocol streams. The wire has no boot/session identifier, so a sufficiently old replay can be indistinguishable from a master reboot. A short reboot can initially look like late data; fixes resume when the timeline catches up. BLE delivery later than the settlement window is logged but cannot revise a previously consumed fix.

Legacy U1/M1 uses its existing 300 ms collection window and doubled-epoch half-second slot timing, independently of U2/M2.

- The first reliable position comes from a nonlinear least-squares fit. After a gap over three seconds, including the minute-long stationary interval, the filter starts again on the next reliable fix. It never projects the previous walking speed through sleep.
- Updates use the clock-corrected range differences directly. The model accounts for shared-reference covariance. For U2, each anchor's actual `dt_ticks / sync_ticks` sets the opening/closing-beacon noise weights; legacy U1 retains its slot extrapolation model. The default range and sync noise scales are 0.20 m and 0.04 m. They are estimates for testing.
- Motion status, the magnitude of XYZ and the interval peak adjust the expected acceleration. A stationary flag, XYZ near 1 g and a complete, quiet peak support a soft zero-velocity update. The tag can rotate, so the program does not integrate tag axes as room directions. Missing, invalid or conflicting sensor data gives a UWB-only update.
- Physically implausible differences, ambiguous initial fixes and large innovations produce a status event instead of a position. When all four anchors agree on a sudden turn, a moving tag can change direction quickly. Multipath can still produce plausible but wrong fixes. Verify accuracy at surveyed locations.

CSV and JSONL logs include `raw`, `motion`, `status` and `position` events. Each position gives `x_m`, `y_m`, `height_m`, `vx_m_s`, `vy_m_s`, `speed_m_s`, `anchors_used`, `mode`, `initialized`, `maneuver` and filter name. Velocity starts at zero on initialization and the monitor displays “acquiring” until a subsequent update. `sigma_xy_m` is the square root of the summed XY variances in the model. `rms_m` measures the fit to the range differences. Neither is a measured position error.

The `protocol` field distinguishes U1/U2 raw and position events and M1/M2 motion events. U2 adds `tag_sequence`, `opening_beacon_index`, `sync_valid`, `radio_ok`, and reconstructed `dt_ticks`; position events include `sample_time_s`, a relative radio time that resets with the master timeline. For compatibility, U2/M2 `epoch` repeats the tag sequence and is **not** a time. M2 motion is logged immediately even without a corresponding synchronized U2 or geometry. Raw and motion logs retain each anchor's reception; position deduplication does not remove this diagnostic evidence. Live U2 heartbeats display the anchor, synchronization state and beacon index without a tag-missing indication.

## Wire protocol

### Active U2/M2 transmit-only tags

U2 is exactly 20 bytes, little endian `<2sBBIIII>`:

| Field | Meaning |
| --- | --- |
| magic | `U2` |
| anchor | 1 through 4 |
| flags | `0x01` valid bracket, `0x02` T1, `0x04` T2, `0x08` radio initialized, `0x10` delta high bit |
| tag_sequence | Independent random-start uint32 attempt counter for that tag |
| opening_beacon_index | A1 counter of the opening beacon; wraps at uint32 |
| span_low | Low 32 bits of closing minus opening reception ticks |
| dt_low | Low 32 bits of tag reception minus opening reception ticks |

Exactly one tag flag is set for a tag observation. Neither tag flag means heartbeat: sequence and delta must be zero. Valid brackets contain **consecutive** master beacons 100 ms apart. Reconstruct `span = 2^32 + span_low` and `dt = dt_low + (2^32 if flags & 0x10 else 0)`. The PC accepts spans within 100 ms ±1 ms and requires `0 <= dt < span`. Only firmware can establish beacon consecutiveness; the packet carries the opening index, not the closing index. There is no second-half encoding in U2.

When synchronization is absent, U2 clears `0x01` and carries zero span and delta. These receptions and heartbeats remain visible but cannot produce positions. Heartbeats may also report an uninitialized radio. Valid timing and tag receptions require `0x08`.

For each receiver, the PC scales the full delta by nominal 100 ms ticks divided by the measured span, adds the A1-to-anchor propagation distance and subtracts `bias_m` before forming range differences. Time differences between fixes use the unwrapped beacon index plus this corrected within-bracket fraction. They never use BLE arrival time, tag parity or sequence differences.

M2 retains M1's 20-byte `<2sBBIbbbBHbbbBH>` layout below, with magic `M2`, a **single-tag mask** (1 or 2), and the tag sequence in the epoch field. It can arrive before or after U2 and without valid synchronization. It is matched only to the same tag and sequence; if that pair refers to multiple pending radio times, motion is withheld from fusion. Anchors can relay roughly six observations per tag in a synchronized 1 Hz batch. Moving and stationary transmission cadence does not change the matching or filter time model.

### Legacy U1/M1

The TDoA notification is exactly 20 bytes, little endian `<2sBBIIII>`: `U1`, anchor ID, flags, epoch, sync interval low 32 bits, T1 delta ticks, T2 delta ticks. The A1 sync pair remains at 1 Hz. The transmitted epoch is `(2 * sync_epoch + half) & 0xFFFFFFFF`: even for the first half of the second, odd for the second. `U1` and `M1` use the same epoch so reports from each half stay separate. Flags bit 0 means valid sync pair, bit 1 T1 received, bit 2 T2 received, bit 3 radio initialized, and bit 4 (`0x10`) marks second-half tick encoding. The sync interval is reconstructed as low32 + 2^32. For a second-half `U1` report, each **present** tag tick field is an unsigned 32-bit residual above 31,948,800,000 nominal ticks (500 ms); the PC restores that nominal amount before logging or clock correction. T1 and T2 frames occur around 520 and 550 ms, so the T2 residual normally exceeds 2^31. An absent tag's tick field is left alone. First-half tick fields retain their original meaning. The PC then scales each full tag delta to the nominal 100 ms sync period, adds A1 to anchor sync propagation distance, and subtracts the configured per anchor bias before forming range differences. This assumes the anchors share the transmitted epoch and the sync pair spans exactly one 32 bit wrap. Ambiguous initial solutions are withheld.

The companion motion notification is also exactly 20 bytes, little endian `<2sBBIbbbBHbbbBH>`: `M1`, anchor ID (1–4), present mask, the same doubled epoch, then T1 and T2 records in that order. Each tag record contains signed 8-bit X/Y/Z acceleration, an 8-bit flags field, and a 16-bit peak vector magnitude in mg **including gravity**. Only records selected by the mask (1=T1, 2=T2, 3=both) produce `motion` events. Each axis count represents 16 mg and is reported in g. Flags bit 0 means moving, bit 1 means sensor data valid, bit 2 means peak valid, and bit 3 means the peak window is incomplete. If sensor data is invalid, `motion` and all axes are unavailable (`null` in JSON and blank in CSV); a valid peak can still be shown. If the peak is invalid, `peak_g` and `peak_incomplete` are unavailable. In `--live` mode, each motion event shows anchor, epoch, tag, XYZ and peak in g, and moving/stationary/unavailable state. Moving tags send frames at 2 Hz (every 500 ms); stationary tags send about every 60 seconds. Anchors may batch the first- and second-half `U1` and `M1` notifications once per second when second-half tag frames exist, so notification arrival time is not the tag frame time.

Run synthetic checks without BLE hardware:

```powershell
..\..\..\..\..\tools\venv\Scripts\python.exe -m unittest discover -v
..\..\..\..\..\tools\venv\Scripts\python.exe benchmark_fusion.py
```
