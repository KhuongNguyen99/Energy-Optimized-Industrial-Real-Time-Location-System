# Anchor V2: DWM3001CDK radio firmware

This is the real nRF52833/DW3110 half of Anchor V2. It compiles and links against the local Nordic SDK and Qorvo driver, produces standalone ARM ELF/HEX/BIN images, and does not use BLE or a SoftDevice. The default build is channel 5, domain `0xb7`, compatible with the existing v1 T1/T2 tag PHY and U2 reference beacon. Existing tag firmware is untouched. No device was flashed or RF throughput measured during implementation.

## Images and connection

| Image | Behavior |
|---|---|
| `build/reference.hex` | Sends a 10-byte U2 beacon every 100 ms of DW system time, reports the actual hardware TX timestamp, listens between transmissions. |
| `build/listener.hex` | Receives U2 references, existing T1/T2 packets, and the proposed U3 wide-ID packets. No RF transmissions. |

Both images send fixed 32-byte records on **nRF P0.27, CDK J10.19**, to the RP2350 GP1 bridge RX, at **1,000,000 baud, 8N1**. Connect the common signal ground. UART RX, RTS and CTS are disconnected; there is no command/configuration input. Use the CDK's logic-voltage UART connection, not an RS-232 voltage interface. The UART carries binary records only.

Flash begins at `0x00000000`, RAM at `0x20000000`; this is **not** an application to append to v1's SoftDevice. Any later deployment must use the correct standalone image and verify the intended CDK target. There is deliberately no flashing command or automatic programming step here.

## Rebuild and verify

From Windows PowerShell with the existing local WSL toolchain:

```powershell
wsl -d Ubuntu-22.04 -- bash -lc 'cd "/mnt/d/UWB development board/prototype/v2/firmware/UWB-Anchor-V2/radio" && bash build.sh && bash tests/run.sh && python3 tests/verify_images.py'
```

From a Linux shell in this directory:

```bash
bash build.sh                         # reference and listener
bash build.sh listener               # one role
DOMAIN=0xb8 bash build.sh             # deployment domain, both roles
RX_ANT_DELAY=16385 TX_ANT_DELAY=16385 bash build.sh
bash tests/run.sh
python3 tests/verify_images.py
```

Defaults are `~/uwb-tools/usr/bin/arm-none-eabi-gcc` (10.3.1), `~/uwb-tools/nRF5_SDK_17.1.0_ddde560`, and the existing `prototype/v1/firmware/DWM3001C-starter-firmware/Shared/dwt_uwb_driver` archive `libdwt_uwb_driver-m4-hfp-6.0.7.a`. Override `TOOLS_ROOT`, `SDK_ROOT`, or `DRIVER_ROOT` to relocate them. The script reads those inputs without modifying v1. SDK/driver licenses remain applicable; they are not copied into this directory.

All new sources compile with `-Wall -Wextra -Werror`. Outputs include `.elf` with debug symbols, `.map`, `.hex`, `.bin`, and `.manifest.txt` with configuration, compiler version and input/output hashes. Rebuilding replaces outputs for the selected role; retain the manifests with deployed binaries. The image verification script checks the ARM ELF header, reset/stack/UART vectors, Intel HEX checksums, flash bounds, and byte parity with the binary. `build/` is generated and ignored.

## RF format and timing

The PHY matches v1: channel 5, preamble length 128, PAC8, TX/RX preamble codes 9, SFD selector 1, 6.8 Mbit/s, standard PHR mode/rate, SFD timeout 129, STS off, PDOA off. RF settings and nominal antenna delays are inherited from v1. Antenna delays are **not a per-board calibration result**; calibrate before making accuracy claims.

All payload sizes below exclude the 2-byte FCS. Hardware must report CRC-good; firmware validates marker, domain, signature, exact length, kind and low sequence-byte consistency.

| Bytes | Meaning |
|---|---|
| 0 | `0xc5` marker |
| 1 | Low byte of the 32-bit sequence |
| 2 | Deployment domain, default `0xb7` |
| 3 | UWB kind: 0 reference, 2 T1, 3 T2, 4 future wide-ID tag |
| 4–7 | Little-endian sequence; reference index or independent tag TX sequence |
| 8–9 | `U2` for existing formats, `U3` for wide-ID tag |

U2 reference ends at byte 9 (10 bytes). U2 T1/T2 append six motion bytes at 10–15 (16 bytes) and map to source IDs 1/2. The proposed U3 packet has a little-endian 32-bit source ID at 10–13, valid only for IDs 1–5000, then six unchanged motion bytes at 14–19 (20 bytes). **U3 is receive support for a future tag format, not an implemented change to the current tags.** U2/U3 source namespaces can overlap: assign wide-ID tags without colliding with existing T1/T2 identities in a deployment.

Set `DOMAIN` to the clock byte of the local reference. All receivers accept the same mobile byte `0xb7` for U2 and U3, independent of the local clock domain. Each UART record carries the receiving domain so that the collector never combines clocks across areas. The unchanged T1/T2 images continue to send `0xb7`. Use exactly one transmitting reference per domain. A reference receiving another reference's same-domain beacon reports it as `REF_RX`; it does not fabricate a `REF_TX` or use its timestamp as a local transmission.

RX records use `dwt_readrxtimestamp`, TX records use `dwt_readtxtimestamp` after `TXFRS`. These are adjusted **40-bit DW hardware timestamps**, zero-extended and serialized as five bytes; neither is the MCU time or a planned TX time. The DW counter wraps after about 17.2 s. Downstream processing must unwrap it and must not compare independent tag sequences with beacon indices.

The reference schedules hardware delayed TX at 24,960,000 high-word ticks per beacon (100 ms). It keeps receiving until approximately 600 us before the target. TX is nonblocking and uses `DWT_RESPONSE_EXPECTED` with zero RX-after-TX delay, so hardware returns to RX after TX. A failed/late TX does not produce a timestamp; the reference index advances so the loss is visible. Reference timing uses the DW clock; the 1-second heartbeat uses the nRF timer.

## Receive path, buffering and recovery

SPI uses SPIM2 EasyDMA, 4 MHz during initialization and 8 MHz in normal operation. RAM staging supports driver buffers in flash; CS remains asserted across any transfers split at 256 bytes. Driver calls run only in main context. SPI transactions have a 2 ms deadline; a transport failure invalidates the radio and triggers reinitialization.

The RX path uses one DW receive buffer: read length, actual timestamp and at most 20 payload bytes, clear RX status, then **rearm before parsing or publishing**. This keeps the vulnerable interval short and avoids mismatching timestamps with overwritten frames. CRC/PHY/CIA errors and overrun events force TRX off before rearming. A 50,000-unit RX frame-wait timeout (about 51.3 ms) gives routine rearming in silence. Initialization failures retry after one second. A 4-second hardware watchdog resets an anchor if the main loop or a binary-driver call stops making progress; it pauses under a debugger halt.

UARTE0 EasyDMA drains a 256-record (8192-byte) ring in contiguous batches of at most 16 records. ENDTX is the only consumer; an in-flight batch cannot be overwritten. The producer never waits for the UART. Eight ring slots are reserved for reference/heartbeat records; tags are dropped before exhausting that reserve. A completely full ring can still drop a control record. Overload drops the new record, never partially writes a record or overwrites queued data.

Every publish attempt consumes a 32-bit serial, including attempts discarded by the ring. Each accepted record contains cumulative queue losses modulo 65536; a discarded serial becomes a visible gap in later accepted records. These counters measure **UART queue losses only**, not RF collisions, invalid packets, missed reference TX, or disconnected-wire losses. Serial zero identifies the first publication attempt after boot; application state is not persistent across reset.

The wire encoding is owned by [`../common/wire.h`](../common/wire.h): kind 1 U2 tag, 2 U3 tag, 3 reference RX, 4 reference TX, 5 heartbeat. Non-tag source IDs are zero; the heartbeat sequence is uptime in seconds, timestamp zero, and motion bytes zero. No ranging, clock fitting or location solving runs on this radio MCU.

## Capacity evidence and remaining bench checks

At 400 tag reports/s + 10 references/s + 1 heartbeat/s, the UART carries 411 × 32 × 10 = **131,520 bit/s**, 13.152% of 1 Mbaud. The ideal serial ceiling is 3125 records/s before inter-batch gaps. The ring holds about 0.60 s of tag traffic at 400/s if serial service stops; reserve slots protect control traffic during that burst.

Native tests compile the production parser and queue code with AddressSanitizer and UndefinedBehaviorSanitizer. They cover U2 compatibility, every U3 ID 1–5000 and out-of-range IDs, exact lengths, wrong domain/signature/sequence, randomized malformed frames, DMA ownership, ring/serial/drop wrap, timestamp byte preservation and the reference time arithmetic. A discrete-event model uses 320 us per record plus 10 us DMA restart overhead:

| Model input | Duration | Records attempted | Sent | Queue loss | Peak occupancy | Control loss |
|---|---:|---:|---:|---:|---:|---:|
| 400 tags/s + 10 refs/s + heartbeat | 60 s | 24,659 | 24,659 | 0 | 3 | 0 |
| 3000 tags/s + 10 refs/s + heartbeat | 10 s | 30,109 | 30,109 | 0 | 5 | 0 |
| 5000 tags/s + 10 refs/s + heartbeat | 10 s | 50,109 | 31,423 | 18,686 | 250 | 0 |

The heartbeat count excludes a record exactly at the simulation endpoint. These are software/serial capacity results, **not measured over-the-air acceptance**. Single-buffer RX has a blind interval, reference TX has an intentional listen gap, and unscheduled simultaneous tag transmissions can collide. Queue capacity does not remove those RF limits. No claim of lossless 400/s reception is made without a dense RF bench run.

Inspect `av2_diag` through the ELF symbols for radio initialization stage/device ID, received/invalid/error/timeout counts, missed TX, SPI timeouts, queue loss/high-water, current radio-ready state and maximum RX service/loop microseconds. UART counters refresh at the heartbeat. `max_loop_us` includes initialization; `max_rx_service_us` measures terminal-status handling through rearm and is an upper bound on that software part of the blind interval. The wire heartbeat alone is not proof that RF initialization succeeded.

Before deployment: verify the UART pin/voltage and 1 Mbaud stream with a logic analyzer; prove reference TX and listener RX stamps on the same actual beacon; verify T1/T2 motion unchanged; run 400 unique tag blinks/s plus references with controlled spacing and then realistic collision patterns; confirm `max_rx_service_us`, reception loss and UART serial gaps separately; inject wrong-domain frames/CRC errors and remove/reconnect RF hardware to exercise recovery. These hardware checks remain pending. Antenna calibration and crowded-channel RF measurements are required separately from these build/test results.
