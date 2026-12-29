# Anchor V2 firmware and test receiver

[Hardware](../../hardware/UWB-Anchor-V2/README.md) · [Wiring](../../hardware/UWB-Anchor-V2/Anchor-V2.pdf) · [Risk and test record](../../hardware/UWB-Anchor-V2/Verification.md) · [Traffic model](analysis/README.md)

Use these files only with the DWM3001CDK and the Waveshare RP2350-POE-ETH-Kit. The radio firmware owns the DW3110 and its timestamps. The RP2350 receives records on GP1 and sends them through the W6300. The collector supplies timing observations for engineering tests. It has no location solver or production user interface.

## 1 · Check the build

The [radio instructions](radio/README.md) specify the SDK, driver, build options and verification. The [bridge instructions](bridge/README.md) pin the Pico SDK, W6300 dependency, compiler and network settings. The local builds already exist. Rebuild from source in a separate copy when a configuration changes. Radio builds replace both role images by default. Save each build with its domain, role, serial and calibration. Rebuild the bridge for each unique endpoint. A copied image with a new filename still has the old IP, MAC and ID.

Run from this directory in Linux or WSL with GCC, Python 3.11+ and Bash. The checks generate files under radio/build/tests and analysis. They use local loopback. No command programs a board.

~~~sh
bash test_all.sh
~~~

The suite checks [image identities and hashes](verify.py), radio vectors and payloads, UART framing, queues, W6300 state transitions with mocked registers, [local UDP and timing](host/test_collector.py) and deterministic RF scenarios. Test the complete dataset before editing the address plan. A new deployment requires matching manifests and a revised test configuration.

## 2 · Identify the first four pairs

| Pair | Radio | Network image | Static IP |
|---|---|---|---|
| 1 | [Reference](radio/build/reference.hex) | [Bridge 1](bridge/build/anchor-1.uf2) | 192.168.42.11 |
| 2 | [Listener](radio/build/listener.hex) | [Bridge 2](bridge/build/anchor-2.uf2) | 192.168.42.12 |
| 3 | [Listener](radio/build/listener.hex) | [Bridge 3](bridge/build/anchor-3.uf2) | 192.168.42.13 |
| 4 | [Listener](radio/build/listener.hex) | [Bridge 4](bridge/build/anchor-4.uf2) | 192.168.42.14 |

Use only an isolated bench network with the collector at 192.168.42.2/24. No gateway. Verify identities against the [address list](host/addresses.csv). Allow UDP 47002 only from the configured test senders. A CRC catches accidental corruption. The test protocol does not authenticate devices or prevent replay.

Follow the [electrical holds](../../hardware/UWB-Anchor-V2/Verification.md) before assembly. For future programming, isolate each board, remove PoE, unplug all harness connections and remove any battery. Identify and back up the intended CDK by J-Link serial, including its existing boot configuration. Exclude T1, T2 and every R6 tag. The standalone HEX begins at flash address zero. Use J-Link on J9 and verify the full programmed image against the matching HEX. Keep any original v1 reference off during the test. For each disconnected bridge, use the Waveshare BOOT/USB procedure and copy only its assigned UF2. Confirm its identity from captured traffic after reset. No hardware has been programmed in this revision.

## 3 · Start the test receiver

After the hardware checks, work from this folder on the collector host. Use Python 3.11 or later. Start with the [bench configuration](host/bench.json). Null survey fields intentionally prevent calculated range differences. Save a copy before editing it.

~~~sh
python -B host/collector.py host/bench.json --bind 192.168.42.2 --span 1 > observations.jsonl 2> health.jsonl
~~~

Each line on standard output describes one tag transmission with at least three observations. Every five seconds the error stream reports counter snapshots and silent senders. Counters reset on restart. A heartbeat alone cannot prove RF operation. Stop with Ctrl+C. Compare capture logs against source sequences. The hold time starts at the first received copy and excludes air and network transit. The optional --span 3 setting is for controlled comparisons only.

Use [plan.py](host/plan.py) to regenerate the two example JSON files and address CSV in a clean copy. The [five-cell example](host/facility-example.json) requires 20 configured pairs in domains 0xB7 to 0xBB. Each cell has one reference. Only the first four bridges and the first domain are built here. For an added receiver use a unique ID and address, then add its entry to the applicable cell. Keep the mobile byte 0xB7 across all areas. Change DOMAIN only for the reference and listeners in the new clock group. The collector keeps groups separate even if several areas observe one blink. A downstream service must select the appropriate group. Identity separation has no effect on airtime. R6 has no fleet transmitter in this package.

## Message reference

The [radio format](radio/README.md) and [bridge format](bridge/README.md) describe the inputs. Integer fields use little-endian encoding. A UDP packet starts with the 32-byte AV2D header and contains 1 to 40 unmodified [records](common/wire.h).

| Record offsets | Meaning |
|---|---|
| 0–3 | ASCII A2, kind, channel |
| 4–15 | Publication serial, source ID, tag sequence or mark index or heartbeat uptime, all 32-bit |
| 16–20 | DW timestamp, low byte first |
| 21–26 | Six raw motion bytes for a tag |
| 27–29 | Radio queue losses modulo 65536 and domain byte |
| 30–31 | CRC-16/CCITT-FALSE of bytes 0–29 |

Kinds 1 and 2 identify U2 and U3 tag records. Kinds 3 and 4 identify received and transmitted reference marks. Kind 5 is a heartbeat. The host groups by domain, protocol, ID and sequence. The lowest synchronized ID is the pivot for that event. Each raw delta is the aligned timestamp minus the pivot timestamp. With all survey fields populated the receiver adds each anchor's distance to its reference, subtracts its residual bias and differences the result against the pivot. See [calibration](../../hardware/UWB-Anchor-V2/Verification.md) before enabling this output.

Missing reference marks expire independently from heartbeat traffic. An obsolete UDP batch is discarded. A detected reboot, stream return after more than a second or conflicting reference clears pending associations. The bridge discards batches while the link is unavailable and counts them. A pending send can take up to 100 ms before its deadline. A packet gap includes any local send losses, so adding both counters can double-count a loss. An unplugged PoE cable can also remove power and reset the counters. Short network interruptions must be tested separately with power maintained.
