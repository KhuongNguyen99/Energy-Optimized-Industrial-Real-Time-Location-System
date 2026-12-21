# R4 QM33120W receive binding

R4 carries forward the R3 software behavior and interfaces unchanged. The 3_ symbols, R3_ configuration keys and R3RX packet signature remain the compatibility contract; this revision does not change pin assignments, receive timing, or the proposed load schedule.

This original adapter connects the Qorvo driver API to the R3 receive queue. It has passed native mock tests against the locally installed Qorvo headers. The ESP-IDF port passed an Xtensa object build using IDF 5.5.4 headers. The final target link and hardware test are pending. It requires a licensed driver with QM33120W support and its platform support routines. No vendor code or vendor headers are included here.

The default profile matches the unchanged current `tdoa/radio.c` settings. Channel 5, preamble 128, PAC8, code 9, SFD type 1, 6.8 Mbps, standard PHR, SFD timeout 129, STS off and PDoA mode 0. It accepts the existing U2 reference and two-tag formats through `r3_ingest_bench`. Current tags therefore supply timestamps and motion. Their phase-valid and STS-valid flags stay clear. A prospective U3 parser supports expanded source IDs when explicitly enabled. No current tag is changed or assumed to transmit U3.

## Prospective U3 wire contract

Set `options.enable_u3=true` to also dispatch U3 frames to `r3_ingest_u3`. The default is false. The application body is exactly 30 bytes. The standard PHY PSDU is 32 bytes including the radio-generated two-byte FCS. The parser receives only the 30 application bytes. Multi-byte integers are little endian on air.

| Offset | Bytes | Value |
| --- | --- | --- |
| 0 | 1 | Marker `0xc5` |
| 1 | 1 | Low eight bits of sequence |
| 2 | 1 | Network marker `0xb7` |
| 3 | 1 | Kind 0 reference or 1 tag |
| 4 | 4 | Independent 32-bit source sequence |
| 8 | 2 | ASCII `U3` |
| 10 | 4 | Nonzero 32-bit source ID |
| 14 | 1 | Flags, bit 0 motion present, all other bits zero |
| 15 | 1 | Reserved zero |
| 16 | 6 | Motion bytes, all zero when motion-present is clear |
| 22 | 8 | Reserved zero |

References require flags and motion bytes to be zero. Reference source IDs use the same nonzero numeric range and are distinguished by kind. The receive record's existing `tag_id` field carries the source ID for both kinds. Reference records set `REFERENCE` and copy their sequence into `reference_sequence`. Tag records preserve their independent sequence and leave reference association unset. U3 records never set `BENCH` or `REFERENCE_VALID`.

Unknown kinds, reserved flags, nonzero reserved bytes, zero source IDs, inconsistent low sequence byte, unexpected length and motion bytes without the presence flag are rejected. Motion bytes retain the existing six-byte sensor payload meaning. This format specifies no authentication, source reboot epoch, collision avoidance, slot allocation or clock fitting. Deployment needs those protocol decisions separately.

## Receive behavior

- Read all five timestamp bytes before rearming. The exported value is the raw 40-bit hardware timestamp. Timestamp wrap remains explicit in the host data.
- Pass the frame without its two FCS bytes to the receive core. The core extracts source ID, sequence and motion, and emits reference frames separately.
- Keep reference-valid clear. A tag counter and a reference counter are independent. The host must pair physical reference observations and establish an actual clock model. Ethernet arrival time never substitutes for a UWB timestamp.
- Require CRC-good and completed CIA status, reject CIA errors, STS warning/error and receive overrun, and reject lengths outside the standard PHY bound before copying.
- For an explicitly configured STS mode, require the driver quality result, the configured minimum quality and clean first-STS status. The caller supplies prepare_session(channel, first) to configure and maintain matching STS state through the vendor API immediately before each arm. A missing provider or a false return blocks STS reception. No key, IV or protocol is invented by this adapter.
- For PDoA mode 3, also require valid second-STS status. For PDoA modes 1 and 3, apply the vendor header's inter-sequence timing bound to an explicitly sign-extended 41-bit result. Export phase as signed radians multiplied by 2048. A phase gate failure retains a good timestamp with phase-valid clear. Phase is not a calibrated bearing.
- Use one receive buffer with manual rearm after the vendor ISR returns. Rearm after malformed packets, receive errors and timeouts. SPI failure, rearm failure or persistent IRQ beyond the configured budget stops reception. Reopen and reinitialize explicitly after diagnosing the fault.
- Count rejected packets, quality failures, errors, overruns and budget exhaustion. The queue core counts overflow. Read radio counters from the radio owner task or arrange synchronization before taking a snapshot.

The single-buffer implementation has a blind interval while reading and rearming. Queue depth and Ethernet throughput alone do not establish 1,000-tag RF capacity. Measure that interval, loss, interrupt load and packet latency before a fleet deployment. Double-buffer operation and scheduled channel reuse are separate future work.

## ESP32 port

The intended target is ESP-IDF 5.3.x through 5.5.x on the Olimex ESP32-POE-ISO WROOM host. Pin assignments match R2 and R3.

| Signal | GPIO |
| --- | --- |
| SCK | 14 |
| MOSI | 13 |
| MISO | 15 |
| CS | 5 |
| IRQ | 32 |
| WAKE | 4 |
| RESET | 33 |

SPI2 uses mode 0 and manual CS held across one complete header and data transaction. DMA buffers are internal static storage. The maximum transfer is bounded. The GPIO ISR only notifies the radio task. That task runs the Qorvo ISR, SPI reads and the producer callback. A periodic wait timeout recovers a missed edge. The driver and the queue producer must have exactly one task owner. The notification slot belongs to this radio task.

Reset uses open drain and no internal pull-up. Writing its released value leaves the pin high impedance. WAKE idles low. CS idles high. Check boot strapping, external biases, R42 and empty SD/UEXT sockets as described in the R2 hardware instructions.

Open with 1,000,000 Hz and `scope_verified=false`. Probe and initialization stay at 1 MHz, including vendor speed callbacks. A frequency above 1 MHz requires an explicit true scope gate and cannot exceed 16 MHz. This software flag records the caller's decision. It does not validate the electrical waveform.

## Integration

Add this `radio` directory and `firmware/espidf/r3_rx` to the application's `EXTRA_COMPONENT_DIRS`. Add the licensed QM33120W driver component separately and set `R3_QORVO_COMPONENT` to its component name. That component must export `deca_device_api.h` and `deca_interface.h` and supply the appropriate delay and locking hooks required by its selected release. Do not copy the local vendor tree into an exported R3 package. Verify ABI and device support when selecting the library.

Initialize a static `r3_context_t` with a unique anchor and session ID before starting the Ethernet consumer and radio task. The receive context is large and belongs in static memory. Typical radio task body follows. Application error handling must report a failed open or service to its supervisor.

```c
static r3_qm_t radio;
static void receive_task(void *argument)
{
    r3_context_t *output = argument;
    if (r3_esp_radio_open(1000000, false) != ESP_OK) {
        vTaskDelete(NULL);
        return;
    }
    r3_qm_options_t options = r3_qm_bench_options();
    /* Set options.rx_antenna_delay from measured board calibration. */
    if (r3_esp_radio_start(&radio, output, &options)) {
        while (radio.running) {
            r3_esp_radio_wait(pdMS_TO_TICKS(10) + 1);
            if (!r3_qm_service(&radio, 32)) break;
        }
    }
    r3_esp_radio_close(&radio);
    vTaskDelete(NULL);
}
```

Include `r3_esp_radio.h` and `freertos/task.h`. A zero antenna-delay default carries no timing calibration claim. Configure matching STS state only for a separately compatible transmitter. The unchanged tags require the default STS-off profile.

## Verification

Native tests use the real local API declarations and mocked hardware functions. They cover all 40 timestamp bits, timestamp and sequence wrap, source extraction, separate reference records, oversized and short lengths, invalid status, malformed payloads, queue overflow, transport failure, timeout, overrun, rearm failure, bounded stuck IRQ, STS gates and positive and negative phase timing bounds. U3 checks cover default rejection, explicit opt-in acceptance, maximum source and sequence values, reference packets, malformed lengths, invalid flags and reserved bytes. They test adapter behavior. They do not execute Qorvo's actual ISR implementation or validate RF behavior.

From the workspace in Linux or WSL, compile in a temporary directory. The following uses the existing vendor headers without copying them.

```sh
build=$(mktemp -d /tmp/r3-radio.XXXXXX)
cc -std=c11 -Wall -Wextra -Werror -pedantic -g \
  -fsanitize=address,undefined \
  -I prototype/v1/firmware/DWM3001C-starter-firmware/Shared/dwt_uwb_driver/Inc \
  -I prototype/v2/firmware/UWB-Anchor-R4/radio/include -I prototype/v2/firmware/UWB-Anchor-R4/firmware/include \
  prototype/v2/firmware/UWB-Anchor-R4/radio/src/r3_qm33120.c \
  prototype/v2/firmware/UWB-Anchor-R4/radio/src/r3_u3.c \
  prototype/v2/firmware/UWB-Anchor-R4/firmware/src/r3_rx.c \
  prototype/v2/firmware/UWB-Anchor-R4/radio/tests/test_qm33120.c -o "$build/test"
"$build/test"
```

Before hardware acceptance, compile and link the selected licensed driver, verify its delay and critical-section hooks, check ID `0xDECA0314`, scope SPI at 1 MHz, exercise forced receive errors and stuck IRQ, measure reset and power sequencing, compare captured raw frames to the current tags, verify all timestamp bits through wrap, calibrate antenna delay and phase with the installed antenna, and run sustained RF plus Ethernet loss tests. STS configuration and phase quality gates still require hardware verification.

## Sources

The local Qorvo `deca_device_api.h` and `deca_interface.h` declarations define the callback structure, five-byte timestamp APIs, quality results, signed phase units and timing limit. [Qorvo's QM33120W product page](https://www.qorvo.com/products/p/QM33120W) describes the dual antenna ports and supported positioning methods. [Espressif's ESP-IDF 5.4.3 SPI master documentation](https://docs.espressif.com/projects/esp-idf/en/v5.4.3/esp32/api-reference/peripherals/spi_master.html) documents task ownership, bus acquisition, DMA requirements and polling transactions.
