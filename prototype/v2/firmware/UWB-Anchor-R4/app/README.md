# R4 receiver application integration

R4 carries forward the R3 software behavior and interfaces unchanged. The 3_ symbols, R3_ configuration keys and R3RX packet signature remain the compatibility contract; this revision does not change pin assignments, receive timing, or the proposed load schedule.

This application connects the existing `radio` and `r3_rx` components. ESP-IDF 5.3.2 is the reference target. Versions 5.3 through 5.5 are allowed with a warning outside the reference version. The installed Arduino ESP32 Xtensa toolchain and IDF 5.5.4 headers compiled all six C sources. A relocatable link passed. The licensed driver and a complete ESP-IDF project build remain necessary for a flashable image. No hardware was flashed.

Supply a licensed QM33120W driver as an external ESP-IDF component. Its component must export the Qorvo headers, implement the actual QM33120W driver and provide the release-specific platform delay and critical-section hooks. Its component name must agree with `R3_QORVO_COMPONENT`. Configuration fails visibly if this external component path or name is omitted. The repository's local DWM3001C headers alone do not provide a working QM33120W target library.

Activate your existing IDF environment and run from this directory with the actual external component path and name substituted.

```sh
idf.py -D R3_QORVO_COMPONENT_DIR=/absolute/path/to/licensed_component \
       -D R3_QORVO_COMPONENT=licensed_component set-target esp32
idf.py menuconfig
idf.py build
```

In the R3 menu assign a unique nonzero anchor ID and the receiver's IPv4 address. Zero ID and empty address block compilation. Uniqueness across the site remains a provisioning responsibility. The destination must be a unicast IPv4 address and the default port is 4242. Assign a measured receive antenna delay when available. Zero retains an explicit uncalibrated warning.

The default profile receives current U2 frames from unchanged tags. Optional U3 acceptance is disabled by default and only enables the radio component's prospective application parser. It does not change existing tag software. No valid phase measurement is implied by either application frame format.

The static receive context is initialized before Ethernet and the sole radio owner task starts. The radio task defaults to 1 MHz SPI, about ten milliseconds between IRQ fallback polls at 1 kHz scheduler ticks and a maximum of 32 vendor ISR service calls per wake. It reports diagnostics every five seconds. A failed open, start, transport, rearm or exhausted IRQ budget stops reception and leaves repeated halted diagnostics. Existing queued records can still drain through Ethernet. The application never silently retries a faulty radio.

The two task priorities are radio 12 and sender 5. Radio counters are read only by their owner task. Queue diagnostics use atomic snapshots. Both counters and log output remain local. A fresh nonzero boot-session value helps the host distinguish restarts and is not an authentication credential. No Wi-Fi startup is performed.

R2 radio GPIO assignments remain SCK14, MOSI13, MISO15, CS5, IRQ32, WAKE4 and open-drain RESET33. The Ethernet component owns WROOM RMII and PHY startup. This application does not override either pin map.

## Optional qualification settings

The R3 menu exposes channel 9 with U3, and an optional SP1 4z SFD, STS128 and PDoA mode 3 profile. Each board listens on only one channel. Matching tag and reference transmissions are essential. Leave these off for the current U2 bench. Enabling directional operation requires the external component to supply bool r3_session_prepare(uint8_t channel, bool first) and a validated nonzero minimum quality threshold. The hook runs in the radio task after PHY configuration before the first arm and again before every rearm. Return false on lost session state. No fallback key or session is included. Configure the installed antenna delay and calibrate the phase-to-bearing curve.

Probe and initialization stay at 1 MHz. The R3 menu permits 2–16 MHz SPI after validation. Use a measured working rate before a crowded-zone trial. The frequency, delay and quality definitions used in the object tests exercise code paths only.

Run bash app/check_objects.sh from the project root in the original WSL setup with the adjacent vendor header tree. It uses the Arduino ESP32 cross-compiler and the bundled IDF headers outside CMake. The test address is reserved for documentation. This check cannot validate IDF component discovery, the final memory map or the external driver.

Target compile and link against the licensed driver, API compatibility, static RAM budget, stack headroom, PHY reset timing, SPI integrity, IRQ recovery, Ethernet reconnection and sustained RF traffic all remain hardware integration checks. No 400 or 2000 blinks per second target performance is asserted by this application. Native functional tests for the receive and radio adapters are documented in their respective directories. The commands above configure and build only.
