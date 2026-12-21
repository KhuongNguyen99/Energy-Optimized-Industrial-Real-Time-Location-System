# DWM3001CDK transmit-only uplink TDoA

T1 and T2 wake on their own clocks, send one UWB packet and put the DW3110 into deep sleep. They operate with all anchors switched off. A1 supplies the common time reference for positioning. A1, A3 and A4 timestamp the same packets and forward one batch per second over Bluetooth LE. The PC matches those timestamps and computes the position.

## Install and run

1. Connect each assigned board using its J-Link USB data port. One at a time is fine. A power meter may interrupt USB data. Run **Update Uplink.cmd** from this folder whenever different boards are connected. The updater checks serial numbers, saves existing flash under `../backups`, skips matching firmware, and verifies the bytes and role after programming. Missing boards are skipped.
2. Install version 2 on **both tags and every participating anchor**, including A1. Version 1 and version 2 UWB frames are incompatible. The PC can still decode legacy BLE reports separately.
3. Power A1, A3 and A4. Run **Start anchors.cmd** to monitor those three receivers. Windows pairing is unnecessary. Close any other instance of the monitor first. A motion event on the PC confirms that an anchor received the tag's transmission.
4. To enable XY positions, enter the measured A1, A3 and A4 antenna coordinates and worn tag height in meters in [pc/geometry.yaml](pc/geometry.yaml). Use a common origin and noncollinear XY locations. Saving valid coordinates activates the adaptive extended Kalman filter. With blank coordinates the PC still shows motion and radio data.

| Board | Role | J-Link serial |
| --- | --- | --- |
| A1 | Time reference and receiver | 760228979 |
| A2 | Unassigned | — |
| A3 | Receiver | 760230830 |
| A4 | Receiver | 760229110 |
| T1 | Mobile tag 1, formerly A2 | 760230828 |
| T2 | Mobile tag 2 | 760230792 |

The original T1 (760228835) remains outside the updater. Keep it powered off. The A2 image is available for a future assignment. After assigning and measuring another A2, pass `--anchors 1 2 3 4` to the PC receiver to use all four.

## Power and timing

- One initial report at rest. A motion interrupt wakes the tag early. The active rate is 2 Hz on average. Each target varies up to 45 ms around the nominal schedule to break repeated collisions with other tags and reference beacons.
- Five quiet seconds mark a stop. The next ten completed stationary transmissions use the active rate. Then the tag reports once per minute. New motion cancels the count. An idle TX failure retries after about two seconds. A completed broadcast counts even if an anchor misses it. There are no acknowledgments.
- Each packet carries a tag ID, an independent 32-bit transmission sequence, signed XYZ acceleration, peak magnitude including gravity and motion flags. The LIS2DH12 samples at 25 Hz. The nRF52833 wakes briefly about every 0.9 seconds during long sleeps to drain the FIFO. The radio stays asleep for these reads. With a failed sensor the tag continues 2 Hz positioning transmissions and marks sensor data unavailable.
- Green D9 stays off on both tags, including during transmissions. The debugger and D20 have separate hardware power. Measure whole-board energy at the battery input to assess runtime. An instantaneous USB display reading cannot establish sleep current or energy per report.

## Clock and receiver behavior

A1 emits a reference mark every 100 ms on channel 5. Each anchor measures a blink relative to the preceding mark and the next mark in its own 40-bit hardware clock. A1 uses actual TX timestamps. Other anchors use RX timestamps. The PC corrects for clock rate, reference propagation and configured anchor bias. At least three synchronized receivers must hear the same blink. Without A1 the remaining anchors still forward motion, with invalid timing excluded from XY calculations.

The PC matches tag ID, transmit sequence and opening mark. BLE arrival time never sets the position time. Anchor D9 is a heartbeat, D10 indicates BLE, D11 indicates a valid clock bracket and D12 indicates an initialization failure or trapped error. See [the PC guide](pc/README.md) for the U2 and M2 field layouts.

This bench protocol supports T1 and T2, with room for ten received blinks per anchor batch. It is unauthenticated. A tag can transmit while A1 sends a reference or another tag transmits. Those blinks may be lost. Check reception and accuracy on site before deployment.

## Verification

With A1 off, move a tag and check that its green D9 stays off while a powered A3 or A4 reports motion and unavailable sync. Turn on A1 and verify sync, then check both tag IDs. After setting a tag down, check five quiet seconds, ten stationary reports at the active rate and the next report about a minute later. For accuracy testing, compare PC fixes against known points after entering geometry.

From the v1 firmware folder (the parent of this tdoa directory) in PowerShell, use the installed ARM toolchain in WSL and the local Python environment.

```powershell
wsl.exe --exec bash tdoa/build.sh
..\..\..\tools\venv\Scripts\python.exe tdoa/package_images.py --build-only
..\..\..\tools\venv\Scripts\python.exe tdoa/update_anchors.py --all
..\..\..\tools\venv\Scripts\python.exe tdoa/tests/check_uplink.py
..\..\..\tools\venv\Scripts\python.exe -m unittest discover -s tdoa/pc -v
..\..\..\tools\venv\Scripts\python.exe tdoa/pc/receiver.py --live --anchors 1 3 4
```

The command above for `update_anchors.py --all` checks files and lists boards. Add `--program` to install. Complete Intel HEX files in `images` include Nordic S140. Numbered HEX files in `build` contain only the application. The previous source and images are in [the pre-uplink backup](../backups/before-uplink-20261220-150326). Historic captures and the old RAM reference tests under `build` describe earlier slotted firmware.
