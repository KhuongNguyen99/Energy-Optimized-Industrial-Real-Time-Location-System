# UWB BLE PC receiver

Python 3.11 on Windows. This listens to `UWB-A1` through `UWB-A4` and prints one JSON event per line. Keep A1 powered for UWB synchronization. For motion data alone, you can monitor a single Bluetooth connection with `--anchors 4`. To compute positions, select A1 and at least two other anchors. Each matching epoch has one raw TDoA report per anchor and up to two positions, one per tag. Motion reports from either tag arrive on the same BLE characteristic. The program reconnects after a BLE disconnect.

Install dependencies when ready:

```powershell
..\..\tools\venv\Scripts\python.exe -m pip install -r requirements.txt
```

To monitor live packets and write optional logs, run one of the following commands.

```powershell
..\..\tools\venv\Scripts\python.exe receiver.py --seconds 30 --log raw.jsonl
..\..\tools\venv\Scripts\python.exe receiver.py --live --log motion.csv
```

## Enable XY tracking

1. Start **Start anchors.cmd** from the parent folder. The monitor can run while you enter the measurements.
2. Edit [geometry.yaml](geometry.yaml). Replace each `null` with a number in **meters**. Use the same origin, X and Y axes and upward Z axis for the entire room. A convenient origin is the floor directly under A1.
3. Enter the measured `[X, Y, Z]` of each UWB antenna and the shared `tag_height_m` of the two worn tags. For example, an antenna at the origin in plan and 2.3 m above the floor would have `xyz_m: [0, 0, 2.3]`. Leave `bias_m` at zero until calibrated. Positive bias compensates for a late arrival at that anchor.
4. Save. The monitor checks for changes once per second. A valid change starts new tracks. Missing or invalid coordinates disable positions and leave the timing and motion streams available. A status line explains the error.

Keep A1 powered and use the updated anchor firmware. The default configuration requires all four anchor coordinates. For a three-anchor installation, select A1 and the other two by ID. The selected XY points must span an area. For better coverage place anchors around the tracking area. A valid sample from any three noncollinear configured receivers can give a position, even if the PC misses the A1 notification. A1 must still send the UWB sync pair.

Run these examples from this folder. The receiver also accepts a legacy JSON geometry with an explicit `--config` path.

```powershell
..\..\tools\venv\Scripts\python.exe receiver.py --live --seconds 60 --log positions.csv
..\..\tools\venv\Scripts\python.exe receiver.py --config geometry.yaml --anchors 1 2 3 --log positions.jsonl
```

## Position estimates

The PC runs an independent adaptive **extended Kalman filter** for each tag. Its state is X, Y and the two horizontal velocity components. Height is fixed. USB and Bluetooth delivery times do not set the motion interval. The receiver groups reports for 300 ms, orders the two half-second slots by sample ID and uses each accelerometer reading once, even if four anchors relay it.

- The first reliable position comes from a nonlinear least-squares fit. After a gap over three seconds, including the minute-long stationary interval, the filter starts again on the next reliable fix. It never projects the previous walking speed through sleep.
- Updates use the clock-corrected range differences directly. The model accounts for shared-reference covariance and extra timing uncertainty in the second slot. The default range and sync noise scales are 0.20 m and 0.04 m. They are estimates for testing.
- Motion status, the magnitude of XYZ and the interval peak adjust the expected acceleration. A stationary flag, XYZ near 1 g and a complete, quiet peak support a soft zero-velocity update. The tag can rotate, so the program does not integrate tag axes as room directions. Missing, invalid or conflicting sensor data gives a UWB-only update.
- Physically implausible differences, ambiguous initial fixes and large innovations produce a status event instead of a position. When all four anchors agree on a sudden turn, a moving tag can change direction quickly. Multipath can still produce plausible but wrong fixes. Verify accuracy at surveyed locations.

CSV and JSONL logs include `raw`, `motion`, `status` and `position` events. Each position gives `x_m`, `y_m`, `height_m`, `vx_m_s`, `vy_m_s`, `speed_m_s`, `anchors_used`, `mode`, `initialized`, `maneuver` and filter name. Velocity starts at zero on initialization and the monitor displays “acquiring” until a subsequent update. `sigma_xy_m` is the square root of the summed XY variances in the model. `rms_m` measures the fit to the range differences. Neither is a measured position error.

## Wire protocol

The TDoA notification is exactly 20 bytes, little endian `<2sBBIIII>`: `U1`, anchor ID, flags, epoch, sync interval low 32 bits, T1 delta ticks, T2 delta ticks. The A1 sync pair remains at 1 Hz. The transmitted epoch is `(2 * sync_epoch + half) & 0xFFFFFFFF`: even for the first half of the second, odd for the second. `U1` and `M1` use the same epoch so reports from each half stay separate. Flags bit 0 means valid sync pair, bit 1 T1 received, bit 2 T2 received, bit 3 radio initialized, and bit 4 (`0x10`) marks second-half tick encoding. The sync interval is reconstructed as low32 + 2^32. For a second-half `U1` report, each **present** tag tick field is an unsigned 32-bit residual above 31,948,800,000 nominal ticks (500 ms); the PC restores that nominal amount before logging or clock correction. T1 and T2 frames occur around 520 and 550 ms, so the T2 residual normally exceeds 2^31. An absent tag's tick field is left alone. First-half tick fields retain their original meaning. The PC then scales each full tag delta to the nominal 100 ms sync period, adds A1 to anchor sync propagation distance, and subtracts the configured per anchor bias before forming range differences. This assumes the anchors share the transmitted epoch and the sync pair spans exactly one 32 bit wrap. Ambiguous initial solutions are withheld.

The companion motion notification is also exactly 20 bytes, little endian `<2sBBIbbbBHbbbBH>`: `M1`, anchor ID (1–4), present mask, the same doubled epoch, then T1 and T2 records in that order. Each tag record contains signed 8-bit X/Y/Z acceleration, an 8-bit flags field, and a 16-bit peak vector magnitude in mg **including gravity**. Only records selected by the mask (1=T1, 2=T2, 3=both) produce `motion` events. Each axis count represents 16 mg and is reported in g. Flags bit 0 means moving, bit 1 means sensor data valid, bit 2 means peak valid, and bit 3 means the peak window is incomplete. If sensor data is invalid, `motion` and all axes are unavailable (`null` in JSON and blank in CSV); a valid peak can still be shown. If the peak is invalid, `peak_g` and `peak_incomplete` are unavailable. In `--live` mode, each motion event shows anchor, epoch, tag, XYZ and peak in g, and moving/stationary/unavailable state. Moving tags send frames at 2 Hz (every 500 ms); stationary tags send about every 60 seconds. Anchors may batch the first- and second-half `U1` and `M1` notifications once per second when second-half tag frames exist, so notification arrival time is not the tag frame time.

Run synthetic checks without BLE hardware:

```powershell
..\..\tools\venv\Scripts\python.exe -m unittest discover -v
..\..\tools\venv\Scripts\python.exe benchmark_fusion.py
```
