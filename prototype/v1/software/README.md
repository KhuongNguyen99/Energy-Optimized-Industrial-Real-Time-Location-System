# UWB Tracker for the DWM3001CDK bench

For a remote read-only map, start **UWB Cloud.cmd** and follow the [live monitor guide](cloud/README.md). You can still run the local tracker alone.

Double-click **UWB Map.cmd** in the project root. The local Python receiver opens [the map](http://127.0.0.1:8765/) in your browser. Keep the console open. Windows handles Bluetooth, so the map requires no browser pairing or cloud service. Close any other instance of the command-line anchor monitor first.

## First use

1. Power A1 through A4. **Live** discovers UWB-A1 through UWB-A4, subscribes to BLE notifications, and retries disconnected anchors. **Connected** means the BLE subscription succeeded. **Synced** means the anchor has recently reported a valid UWB timing bracket. Hover an anchor for its address and discovery signal level.
2. Choose **Anchor setup**. Measure each UWB antenna center in meters. Pick one origin, for example the floor directly below A1. Use positive X to the right, positive Y toward the top of the map and Z vertically up. Enter the shared height of the two tag antennas. Keep biases at zero until measured. Save the layout. A calibration change starts fresh tracks.
3. Power the tags and move them. T1 and T2 broadcast over UWB. A1 must send the timing reference. Three or more synchronized, noncollinear anchors must receive the same transmission to estimate XY. A missing BLE report from one anchor can be tolerated. BLE signal strength does not enter the position estimate.
4. Select **Fit all devices** to frame the measured area. Click T1 or T2 to follow it. Drag to pan and use the wheel or + and − to zoom. The grid ruler and cursor use meters. Live starts at **1×**, where one CSS pixel covers 10 cm in either axis. Zoom changes magnification. The logical raster remains at 10 cm per cell. The displayed grid lines use wider spacing when zoomed out.
5. **Save PNG** exports the visible area at 10 cm per image pixel at any zoom. The filename includes the bottom-left pixel center in meters. X increases right and Y increases up. Orange marks T1, purple marks T2 and squares are anchors. Large exports require zooming in first.

**Demo** disconnects BLE and drives the same U2/M2 parser and filter with generated observations in a separate 24 × 14 m layout. It never saves those coordinates. **Live** clears the demo and resumes scanning. **Disconnect** releases BLE immediately. Exit with Ctrl+C in the console or close the map tabs and wait about 90 seconds for shutdown. All tabs share the same session.

## Reading the map

- Trails show at most 60 accepted estimates per tag. The PC uses the [existing receiver and adaptive filter](../firmware/tdoa/pc/README.md). It withholds ambiguous or inconsistent estimates. Positioning requires a measured [geometry.yaml](../firmware/tdoa/pc/geometry.yaml). Without it the app still displays connection, synchronization and tag activity.
- At rest the tags can sleep about one minute. A hollow marker and **Last known** indicate an older estimate, a rejected update or loss of synchronized coverage. The app stops treating motion fixes as current after 4 s and confirmed stationary fixes after 75 s. The filter starts a new track after long gaps.
- **Uncertainty** shows the model's XY sigma in meters and as a circle around each current estimate. Hover a tag for the fit residual. Grid resolution and modeled uncertainty do not guarantee 10 cm accuracy. Check the measured error at known floor points.
- If no anchors appear, check power and Bluetooth, close other BLE monitors, then choose **Disconnect** and **Scan & connect**. If anchors connect without sync, check A1 and UWB coverage. If only motion appears, review the layout, keep three or more synchronized receivers in range and move a tag.

## Development

Use the project's [Python 3.11 environment](../firmware/README.md#prepare-a-new-copy). For the map alone, only the PC receiver dependencies are needed. From the project root, run the following commands in PowerShell on a fresh copy.

```powershell
py -3.11 -m venv tools/venv
& ./tools/venv/Scripts/python.exe -m pip install -r prototype/v1/firmware/tdoa/pc/requirements.txt
& "./UWB Map.cmd"
```

The app binds only to 127.0.0.1. The command-line options are `--mode live|demo|stop`, `--config <alternate.yaml>`, `--port <number>` and `--no-browser`. The last option keeps the server running until manually stopped. Node is only needed to run the grid tests.

```powershell
& ./tools/venv/Scripts/python.exe -B -m unittest discover -s prototype/v1/software
& ./tools/venv/Scripts/python.exe -B -m unittest discover -s prototype/v1/firmware/tdoa/pc
node prototype/v1/software/test_grid.js
```
