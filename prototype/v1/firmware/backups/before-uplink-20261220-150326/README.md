# DWM3001CDK prototype

Double-click **Start anchors.cmd** to receive the four anchors over Bluetooth LE. Close the existing monitor before launching another copy. Windows does not need to pair. The tags show ---- when no packet arrived. The number after # is the half-second sample ID. Sync OK indicates that the reference pair passed the duration check. Position accuracy requires separate testing.

| Name | Role | J-Link serial | USB port during setup |
| --- | --- | --- | --- |
| UWB-A1 | UWB time reference and receiver | 760228979 | COM17 |
| UWB-A2 | Unassigned | — | — |
| UWB-A3 | Receiver | 760230830 | COM7 |
| UWB-A4 | Receiver | 760229110 | COM22 |
| T1 | Mobile, 20 ms slot | 760230828 | COM9 |
| T2 | Mobile, 50 ms slot | 760230792 | COM20 |

Identify boards by serial number because COM assignments may change. The former A2 is now T1. Keep the original T1 (760228835) powered off to avoid slot collisions. The updater skips A2 until a replacement is assigned. D9 on an anchor is its heartbeat, D10 shows a BLE connection, D11 shows a valid sync pair and D12 indicates an initialization failure or a trapped error. USB provides power and debugging.

## Low-power mobile tags

**Green D9 flashes for 20 ms after each completed tag broadcast.** The flash confirms transmission only. D10, D11 and D12 stay off on the tags. The development board's power and debugger indicators are independent.

- On startup the tag looks for A1 and sends its first report when synchronized.
- Moving tags transmit twice per second (2 Hz). After five quiet seconds, the tag sends **10 stationary reports at 2 Hz**. The next report is due 60 seconds after the tenth transmission, then once per minute. New motion cancels the count and the next stop gets a fresh ten. A tag that boots at rest sends one initial report.
- Only completed UWB transmissions count. If A1 disappears, the tag keeps its low-power search schedule and resumes the remaining reports after synchronization. Each valid fix can update the PC filter. No acknowledgement is sent, so reception of all ten is not guaranteed.
- Movement can wake the tag early. The 25 Hz LIS2DH12 uses a high-pass interrupt threshold of about 96 mg. Constant velocity or very gentle movement may produce no detectable acceleration.
- Each broadcast includes the latest X, Y and Z in the tag's own axes, moving/stationary status and the largest sampled vector magnitude since the last successful transmission. Gravity is included, so a resting tag typically reads near 1 g. Each axis has a ±2 g range. The monitor flags an incomplete peak if the sample buffer filled. The processor briefly wakes to drain that buffer about every 0.9 seconds during longer sleeps, keeping the UWB radio asleep.
- The DW3110 enters deep sleep between operations, including the gap between reception and transmission. The nRF52833 sleeps in low-power System ON mode with the 32.768 kHz RTC and accelerometer interrupt available. The fast timer and SPI stop between operations. Bluetooth runs on the anchors only.
- Leave A1 powered. A tag without a valid opening frame stays silent and periodically looks for the reference again. A stationary tag may take about a minute to find A1 after a long outage. Without a working motion sensor, firmware defaults to the active reporting rate.
- A missing tag in the monitor is expected during stationary intervals. The 1 Hz anchor reports continue independently. Power draw and battery life need current measurements with the debugger disconnected.

## Radio and positioning

Every second A1 sends UWB frames at 0 and 100 ms on channel 5. Moving tags use slots at 20 and 520 ms for T1 and 50 and 550 ms for T2. Each anchor batches its timestamp and motion notifications once a second, after both slots. The monitor's # number identifies the half-second sample, so two consecutive numbers can appear together. Keep A1 powered with a clear path to the other boards.

Connect one or both tag boards directly through J-Link USB and run **Update T1-T2.cmd**. The updater checks assigned serial numbers, backs up the existing flash and verifies programmed bytes and tag IDs. It skips missing boards and already installed images. The ten-report change uses the existing U1/M1 protocol.

All receiving anchors need the extended tag packet firmware. The original A1 can still supply synchronization. Use **Update A1-A3.cmd** for assigned anchors only. Open **Start anchors.cmd** to see motion reports even without a geometry file.

Enter measured antenna XYZ coordinates and the shared tag height in meters in [geometry.yaml](pc/geometry.yaml). Save the file while **Start anchors.cmd** is running to enable an adaptive extended Kalman filter for each tag. The PC combines UWB timing with motion status, acceleration magnitude and peak acceleration to estimate XY position and speed. Until the coordinates are valid it shows timing and motion reports only. See the [PC instructions](pc/README.md) for setup and logging.

This is an open, unauthenticated bench protocol for two slots. Positioning accuracy still needs testing at surveyed locations.

## Files and rebuilding

- The current tag implementations are tag.c and motion.c. The four anchors use main.c and bluetooth.c. Both builds share radio.c. To rebuild only T1 and T2 run `wsl.exe --exec bash tdoa/build.sh 5 6` from the workspace root.
- The previous firmware and connected board flash reads are in ../backups/before-motion-20261216-230310. The older D11 test in build/tag-sleep-test.csv predates the 2 Hz change.
- The [2 Hz Bluetooth capture](build/ble-2hz.jsonl) records each tag separately through A4, with the other tag serving as a temporary reference in RAM. The moving tests used the sensor self-test in a RAM build. The flashed tag images omit the self-test.
- The original dual-capture and tag-test files below predate the sleep update.

- images contains complete HEX images including S140. Never use numbered application-only HEX files from build on empty boards.
- The original flash and UICR reads are in ../backups. All six boards were blank. J-Link Commander logs in build include Verify successful for each programmed binary.
- build/dual-capture.csv records the two-tag test. A4 restarted with verified receiver firmware as recorded in build/restore-A4.log.
- build/tag-test.jsonl records two separate tag tests using volatile RAM on A3. build/restore-anchor.log verifies A3's persistent firmware. build/final-anchors.jsonl records all three anchors after restart.
- The firmware uses the Qorvo driver from the adjacent DWM3001C-starter-firmware checkout and Nordic nRF5 SDK 17.1.0 with S140 7.2.0. Build tools live in ~/uwb-tools in Ubuntu-22.04 under WSL. Python 3.11 packages are isolated in ../tools/venv.
- From D:\UWB development board in PowerShell, rebuild with the following commands. Packaging checks all six images against their last programmed binaries. The probe script is restricted to the six known serial numbers. Use check for a read-only status check.

```powershell
wsl.exe --exec bash tdoa/build.sh
.\tools\venv\Scripts\python.exe tdoa/probe.py check 1 3
.\tools\venv\Scripts\python.exe tdoa/package_images.py
.\tools\venv\Scripts\python.exe -m unittest discover -s tdoa/pc -v
```

For the PC receiver only, run the following from the same folder. Stop with Ctrl+C.

```powershell
.\tools\venv\Scripts\python.exe tdoa/pc/receiver.py --live
```

