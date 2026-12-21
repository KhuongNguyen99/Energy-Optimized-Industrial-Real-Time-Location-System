# R4 receive and Ethernet transport

R4 carries forward the R3 software behavior and interfaces unchanged. The 3_ symbols, R3_ configuration keys and R3RX packet signature remain the compatibility contract; this revision does not change pin assignments, receive timing, or the proposed load schedule.

The portable C11 core stores 1024 receive records and exports bounded binary UDP batches. It has no tag table, identity limit below the 32 bit namespace, heap allocation, radio SPI calls or networking calls in the producer. Current U2 bench frames map T1 and T2 to identities 1 and 2. The full width submit API supports future provisioned identities without claiming that unchanged two-tag firmware already broadcasts 5000 unique IDs.

The ESP-IDF component adds Ethernet startup and a separate sender task for Olimex ESP32-POE-ISO Rev N WROOM. It targets the ESP-IDF 5.3.2 interfaces. The component was source reviewed against that version and cross-compiled using the installed IDF 5.5.4 headers. Execution on hardware is pending. No board was flashed.

## API and concurrency

Include `include/r3_rx.h`. Allocate one static `r3_context_t` and call `r3_init` with the installed anchor ID and a fresh boot session ID before starting tasks. Keep each context alive throughout both tasks. A new session separates restart from 32 bit packet sequence wrap.

- Exactly one producer task calls `r3_submit` or `r3_ingest_bench`.
- Exactly one consumer task calls `r3_build_packet` and resolves every nonzero result once through `r3_note_send`.
- The queue uses 32-bit C11 acquire and release operations. Host tests require lock-free integers. ESP-IDF can implement these atomics in the runtime. Keep all queue operations in task context. Keep radio interrupt handlers focused on notifying the producer task.
- The producer drops the newest record when full and increments `queue_drops`. It never waits for Ethernet. The consumer copies into its own packet before releasing queue slots.
- A built packet is outstanding until `r3_note_send` completes it. Further builds return zero during this state. A failed send drops that batch, increments `network_errors` and adds its record count to `network_records_lost`.
- `r3_counters` gives a race-free diagnostic snapshot with independently sampled fields. Counters wrap modulo 2^32. The raw status field carries the adapter's low 32 status bits.

The independent tag sequence is preserved, including zero and wrap. Per-tag loss and reordering belong to the host. Packet sequences advance on every built packet, including failed sends. A packet sequence wrap has its own counter.

## Radio input

`r3_submit` takes a complete record with a 32 bit source identity and sequence, full 40 bit RX timestamp, channel 5 or 9, flags, status, signed STS quality, signed Q11 PDoA and optional six motion bytes. The caller must set RX validity only after successful frame reception and hardware CRC acceptance. Phase validity requires STS validity. Invalid combinations and out-of-range timestamps are rejected.

`r3_ingest_bench` accepts the current `tdoa/uplink.h` U2 format. Supply the PSDU without FCS and hardware metadata in `r3_record_t`. It validates exact size, marker C5, network B7, the low sequence byte, U2 signature and frame kind.

| Frame | Length | Kind | Output |
| --- | --- | --- | --- |
| Reference | 10 bytes | 0 | Reference flag and source ID 0 |
| T1 | 16 bytes | 2 | Tag ID 1 and six motion bytes |
| T2 | 16 bytes | 3 | Tag ID 2 and six motion bytes |

The sequence is decoded from little endian bytes 4 through 7. Tags have independent transmit counters. References carry a separate beacon sequence. The core leaves reference validity to the adapter and never infers clock synchronization from Ethernet arrival or from equal tag and reference sequences. The parser sets the reference sequence to the received beacon sequence for reference frames. For tags it preserves the adapter value. Historical U1 frames are deliberately rejected because their open and close reference semantics differ.

Current bench radio configuration disables STS and PDoA. Preserve unset STS and phase validity flags for those frames. Raw timestamps alone do not establish synchronized TDoA or calibrated angle. Q11 PDoA represents radians multiplied by 2048 and is meaningful only when the phase flag is set. STS quality is the signed driver quality result and is meaningful only with its validity flag.

## R3RX version 1

UDP multibyte integer fields are big endian. Signed values use two's complement. Reserved bytes are zero. There are 29 records at most, giving a 1192 byte UDP payload. The budget fits a 1500 byte IP path with either IPv4 or IPv6 headers. Lower path MTUs need separate provisioning. One record is sent without waiting to fill a packet when the sender wakes.

| Header offset | Bytes | Meaning |
| --- | --- | --- |
| 0 | 4 | ASCII R3RX |
| 4 | 1 | Version 1 |
| 5 | 1 | Header size 32 |
| 6 | 1 | Record size 40 |
| 7 | 1 | Reserved |
| 8 | 4 | Anchor ID |
| 12 | 4 | Boot session ID |
| 16 | 4 | Packet sequence |
| 20 | 2 | Record count |
| 22 | 2 | Reserved |
| 24 | 4 | Cumulative queue drops |
| 28 | 4 | Cumulative failed packet sends |

| Record offset | Bytes | Meaning |
| --- | --- | --- |
| 0 | 4 | Tag or reference source ID |
| 4 | 4 | Independent source sequence |
| 8 | 5 | Raw full 40 bit RX timestamp |
| 13 | 1 | UWB channel |
| 14 | 2 | Flags |
| 16 | 4 | Raw low hardware status |
| 20 | 2 | Signed STS quality |
| 22 | 2 | Signed Q11 PDoA |
| 24 | 4 | Reference sequence |
| 28 | 6 | Original motion byte blob |
| 34 | 6 | Reserved |

Flag bits 0 through 6 respectively mean RX valid, reference frame, reference association valid, STS valid, phase valid, motion bytes present and current bench format. All higher bits are reserved. Motion bytes retain the original ordering of signed x, y, z, motion flags and a little endian 16 bit peak in mg. Motion presence does not imply valid individual sensors. Respect the original motion flags.

`tests/golden.hex` contains a 72 byte reference packet checked byte for byte by the C test. Its anchor is 0x01020304 and session is 0x11223344. The record has tag 0x89abcdef, sequence 0x10203040, timestamp 0xabcdef0123, channel 9, flags 0x003d, status 0x55667788, STS quality -2, PDoA -4096, reference 0x87654321 and motion bytes 010203073412.

## Build and run

Run from WSL with an existing GCC installation. Scripts use a temporary directory for binaries and remove it on exit. They leave no build artifacts in the project.

```sh
sh '/mnt/d/UWB development board/prototype/v2/firmware/UWB-Anchor-R4/firmware/tests/run.sh'
```

The first build uses C11, optimization and warnings as errors. The second uses AddressSanitizer and UndefinedBehaviorSanitizer. Tests cover U2 frames, invalid lengths and metadata, serialization, all 1024 queue slots, overflow recovery, delayed sender, network errors, wrap and concurrent ordering.

Generate a binary test stream for a host decoder with the following command. Each UDP payload is preceded by a two byte big endian length. The generator produces 173 packets carrying 5000 identities once each. Source sequences are 0x10000 through 0x11387 and timestamps cross the 40 bit wrap. Redirect stdout only when a fixture file is wanted.

```sh
sh '/mnt/d/UWB development board/prototype/v2/firmware/UWB-Anchor-R4/firmware/tests/generate_stream.sh'
```

For an existing ESP-IDF 5.3.2 application, add the absolute `firmware/espidf/r3_rx` directory to `EXTRA_COMPONENT_DIRS` before including ESP-IDF's project CMake file. Require component `r3_rx` from the application's main component. Build with `idf.py set-target esp32` and `idf.py build`. No target firmware build has been verified here.

Initialize a static receiver and call `r3_ethernet_start(&receiver, destination_ipv4, port)` once before creating the radio task. The function owns the default event loop and netif initialization. An application that already owns those services must adapt that startup ownership. Use a fresh session value on boot. Link the separate `radio` binding and its vendor driver according to its own instructions.

Ethernet uses LAN87xx PHY address 0, MDC GPIO23, MDIO GPIO18, inverted RMII clock output GPIO17 and PHY power GPIO12. GPIO12 stays low until the MAC clock initialization callback releases it. The component starts DHCP and waits for an address before consuming records. It closes and recreates the UDP socket on link loss or send error. A 20 ms send timeout bounds a blocked send. A wake is ten milliseconds plus one scheduler tick, with at most eight batches per wake. These are configured scheduling limits and have not been measured on the target.

The radio R2 map remains SCK14, MOSI13, MISO15, CS5, IRQ32, WAKE4 and open-drain RESET33. This component does not configure those pins. Keep Wi-Fi disabled with the WROOM internal RMII clock configuration.

## Results and limits

See `tests/RESULTS.md` for the executed host checks. The queue capacity corresponds arithmetically to about 2.50 seconds at 400 blinks plus 10 references per second, or 0.51 seconds at 2000 blinks plus 10 references per second when initially empty. Sender scheduling, processing, RF collision probability and actual SPI service time can reduce available margin.

Neither logical-rate tests nor the concurrent host test establish RF reception capacity or ESP32 throughput. GPIO waveforms, interrupt latency, radio overrun behavior, Ethernet reconnects, RAM headroom, long runs, phase calibration and multi-anchor clock fitting still require hardware and system testing. UDP delivery after successful `sendto` remains unacknowledged. Loss at the switch or receiver is visible through packet sequence gaps when later packets arrive. No heartbeat is emitted when the queue is empty. The component provides no radio synchronization transmitter or over-air identity provisioning.

Hardware and API references were checked against [Olimex WROOM Ethernet configuration](https://github.com/OLIMEX/ESP32-POE/blob/master/SOFTWARE/ESPHOME/esp32-poe-iso.yaml), [ESP-IDF 5.3.2 MAC configuration](https://github.com/espressif/esp-idf/blob/v5.3.2/components/esp_eth/include/esp_eth_mac_esp.h), [PHY interface](https://github.com/espressif/esp-idf/blob/v5.3.2/components/esp_eth/include/esp_eth_phy.h) and [driver initialization](https://github.com/espressif/esp-idf/blob/v5.3.2/components/esp_eth/src/esp_eth.c).
