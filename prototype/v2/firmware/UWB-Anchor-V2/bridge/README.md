# Anchor V2 Ethernet bridge

RP2350-POE-ETH-Kit firmware for the Waveshare board with the **W6300** controller. This is a standalone Pico SDK C11 target. It consumes the CDK's 32-byte Anchor V2 records from `../common/wire.h` and sends batched IPv4 UDP datagrams to a configured collector. It never transmits on the CDK UART.

## Hardware and verified references

Connect CDK UART TX to **GP1 / UART0 RX**, and connect a common logic ground. Use **1,000,000 baud, 8 data bits, no parity, 1 stop bit**, without flow control. Use a compatible 3.3 V UART signal. GP0 is not muxed to UART, and UART TX is disabled. The board requires the optional PoE module for PoE operation; the `Kit` includes it.

The [official product pinout](https://docs.waveshare.com/RP2350-POE-ETH), [official schematic](https://files.waveshare.com/wiki/RP2350-POE-ETH/RP2350-POE-ETH_Logic.pdf), and [Waveshare C SDK](https://github.com/waveshareteam/RP2350-POE-ETH/tree/2d06df956236cf95ac1413b1afd291016f874be9/examples/C/01-MQTT) agree on these internal connections:

| Function | GPIO |
|---|---:|
| W6300 SPI0 MISO | 16 |
| W6300 CS, active low | 17 |
| W6300 SPI0 SCK | 18 |
| W6300 SPI0 MOSI | 19 |
| W6300 reset, active low | 20 |
| W6300 interrupt (input, polled in this firmware) | 21 |

The official schematic identifies RP2350A and PY25Q128 16 MiB flash. The local board definition uses RP2350 ARM Cortex-M33 and overrides the Pico 2 flash capacity to 16 MiB. The W6300 uses the vendor's four-byte SSPI command framing at a requested 20 MHz (the Pico divider selects a supported rate at or below that request). Neither W5500 framing nor a generic SPI Ethernet library is used.

## Build per anchor

Dependencies, kept outside this firmware directory:

- Raspberry Pi [Pico SDK 2.2.0](https://github.com/raspberrypi/pico-sdk/tree/2.2.0), commit `a1438dff1d38bd9c65dbd693f0e5db4b9ae91779`.
- Waveshare [RP2350-POE-ETH](https://github.com/waveshareteam/RP2350-POE-ETH) commit `2d06df956236cf95ac1413b1afd291016f874be9`. Only its W6300 register driver and chip configuration C files are linked. The upstream repository contains its own notices/licenses.
- Arm GNU bare-metal toolchain, CMake, Ninja, Python 3, a native C/C++ compiler. Verified toolchain: Arm GNU 14.2.Rel1 (14.2.1).
- Pico SDK fetches/builds matching `picotool` to generate UF2. USB stdio is disabled, so TinyUSB is not required for this application.

The four bench images in `build/` use this plan. `manifest.json` records the exact configuration, source hashes, build dependencies and UF2 SHA-256 hashes. These addresses must match the bench network:

| File | Anchor ID | Static IPv4 /24 | MAC |
|---|---:|---|---|
| `build/anchor-1.uf2` | 1 | 192.168.42.11 | 02:41:56:32:00:01 |
| `build/anchor-2.uf2` | 2 | 192.168.42.12 | 02:41:56:32:00:02 |
| `build/anchor-3.uf2` | 3 | 192.168.42.13 | 02:41:56:32:00:03 |
| `build/anchor-4.uf2` | 4 | 192.168.42.14 | 02:41:56:32:00:04 |

All four use collector **192.168.42.2:47002**, subnet **255.255.255.0**, and gateway **0.0.0.0** (disabled). Example Linux/WSL setup and build for anchor 1:

```bash
git clone --branch 2.2.0 --depth 1 https://github.com/raspberrypi/pico-sdk.git "$HOME/uwb-tools/av2bridge/pico-sdk"
git clone https://github.com/waveshareteam/RP2350-POE-ETH.git "$HOME/uwb-tools/av2bridge/waveshare"
git -C "$HOME/uwb-tools/av2bridge/waveshare" checkout 2d06df956236cf95ac1413b1afd291016f874be9
export PICO_SDK_PATH="$HOME/uwb-tools/av2bridge/pico-sdk"
# Put the complete Arm GNU toolchain's bin directory on PATH first.
cmake -S . -B "$HOME/uwb-tools/av2bridge/build-1" -G Ninja \
  -DWAVESHARE_SDK_PATH="$HOME/uwb-tools/av2bridge/waveshare" \
  -DANCHOR_ID=1 -DIPV4=192.168.42.11 \
  -DNETMASK=255.255.255.0 -DGATEWAY=0.0.0.0 \
  -DCOLLECTOR=192.168.42.2 -DUDP_PORT=47002
cmake --build "$HOME/uwb-tools/av2bridge/build-1" -j
```

Run CMake from this `bridge` directory. `ANCHOR_ID`, `IPV4`, and `COLLECTOR` are mandatory; there is no built-in fleet address. Use **a unique ID and static IP for every anchor**. MAC addresses are locally administered unicast addresses `02:41:56:32:<ID high>:<ID low>`, giving each unique ID its own MAC. Reusing an ID also reuses its MAC. The collector should be a reachable unicast IPv4 address; use a valid gateway for a collector outside the local subnet. DHCP and inbound commands are not implemented. Reconfigure into a separate build directory for each anchor. The generated `config.h` is the definitive identity/network configuration for that image.

Outputs are `anchor_v2_bridge.elf`, `.bin`, `.hex`, and `.uf2`. This work builds only; no device is flashed or accessed.

## Data path and loss accounting

The UART interrupt drains the hardware FIFO, checks UART error flags, searches for `A2`, validates each candidate with `av2_valid()`, and enqueues complete records. A rejected 32-byte candidate advances by one byte so synchronization can recover after insertion, deletion, or corruption. A UART framing/parity/break/overrun error resets the partial candidate.

The bounded FIFO holds **1,024 records**. On overflow, the newest complete record is discarded and counted; older records keep their order. Main copies up to **40 records** into a UDP payload once the queue contains 40, or its oldest record has waited **5 ms**. The maximum UDP payload is **1,312 bytes**, below the 1,472-byte IPv4 UDP payload for a 1,500-byte Ethernet MTU. The 5 ms threshold applies when a send slot is available; an in-flight send can delay the next batch by up to the 100 ms software deadline.

Only packet extraction briefly masks interrupts. Every SPI transfer runs with UART reception enabled. The vendor `socket()` and `sendto()` contain blocking command/ARP waits even with the nonblocking flag, so this code uses a polling state machine over the vendor register driver instead. OPEN has a 10 ms deadline; SEND has a 100 ms deadline; a failure initiates a 100 ms reset pulse and 100 ms recovery period. A missing chip is retried after one second. ARP is configured for a 20 ms retry interval and one retry. No wait-for-link loop runs. A down/unavailable network causes completed batches to be counted and discarded, keeping memory use bounded and avoiding an old backlog on reconnection.

Each packet starts with this **32-byte little-endian header**, then `count` unchanged 32-byte records:

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 4 | ASCII `AV2D` |
| 4 | 2 | Anchor ID |
| 6 | 1 | Record count, 1..40 |
| 7 | 1 | Version, 1 |
| 8 | 4 | Fresh random boot session from Pico SDK `get_rand_32()` |
| 12 | 4 | Batch sequence, starting at zero |
| 16 | 4 | Rejected serial frame candidates |
| 20 | 4 | Complete records dropped because bridge FIFO was full |
| 24 | 4 | Records dropped due to network unavailable, SEND failure, or deadline |
| 28 | 4 | UART error events |

Counters and sequence wrap modulo 2^32. The batch sequence advances even when its send fails, so the collector sees gaps. Header counters are a snapshot before that batch is submitted; a failure of that batch is reported in the next successful packet. SENDOK indicates local controller completion, **not collector delivery**. Ordinary UDP packet loss after the controller cannot be included in the local network-loss counter; the collector must use sequence numbers. UART error events cannot identify the exact number of missing bytes. CRC-rejected candidates are not an exact count of lost original records. A fresh random 32-bit session distinguishes most reboot events but is not guaranteed globally collision-free.

At 411 records/s (400 tags + 10 reference records + heartbeat), record bytes occupy 131,520 bit/s on the UART. At the 2,011 records/s stress rate they occupy 643,520 bit/s, below 1 Mbaud. These figures exclude any additional CDK UART traffic; that port must carry only the binary record stream.

## Tests and hardware acceptance

```bash
bash tests/run.sh
```

Host tests exercise the actual C parser/batcher at 411/s and 2,011/s for 60 simulated seconds with serialized UART bytes and a 1 ms simulated outstanding datagram. They check byte-exact ordered output, batching deadlines, bad CRC and inserted/deleted-byte recovery, UART errors, queue overflow, counter fields, and 32-bit clock/index wrap. Network tests use mocked hardware registers to check successful sends, an absent controller, link loss, stuck commands, timeout loss accounting, reset recovery, and timer wrap. These are functional tests, not measured hardware throughput.

Before deployment, bench-test a real board with the intended CDK: verify 1 Mbaud reception, capture UDP on the collector, run 2,011 records/s while observing counter changes, unplug/reconnect Ethernet and power-cycle both boards, and verify unique MAC/IP/ID on multiple anchors. Measure the worst interrupt-masked extraction time and UART overrun count under continuous input. Neither physical UART reception nor W6300 traffic has been verified on hardware by these build/tests.
