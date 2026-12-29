# R6 indicator component

`indicator.c` is a portable, nonblocking state machine. `indicator_nrf52833.c` is the GPIO and TS sample helper for the R6 DWM3001C's nRF52833. This is a component for the future tag application, not a flashable tag image.

| Package | Behavior |
|---|---|
| D1, charger | Red only after `/PG` and `STAT` have been low for 1.5 s, with qualified pack voltage, pack evidence and a fresh in-window TS sample. Green after confirmed red in the same charger session, then stable `STAT` high for 1.5 s and cell voltage from 4.10 to 4.25 V. A full pack can also qualify on docking as described below. |
| D1, low battery | On battery with a valid rested reading below 3.50 V, red pulses for 20 ms every 10 s. A reading at or above 3.60 V clears the warning. Radio activity and invalid measurements suppress the LED without restarting the 10 s pulse clock. |
| D2, user RGB | Mirrors the application's R/G/B request independently of D1. Defaults off. The application owns any animation and current budget. |

The [BQ25170 data sheet, section 7.3.3](https://www.ti.com/lit/ds/symlink/bq25170.pdf#page=17) says `STAT` high can mean complete, sleep or disabled charging. Faults blink it at 1 Hz. `/PG` low proves acceptable input, not a cell. The module checks for stable signals and blanks D1 on status changes. Capture both edges of each input to avoid missed fault pulses. A 1 Hz fault cycle cannot pass the 1.5 s status stability check. A fault beginning while `STAT` is already high cannot be identified until its first edge; a previously shown green can remain until that edge. A pack can already be full when you put the tag on the dock. For this case, the driver requires a rested reading of 4.15 to 4.25 V before docking or explicit pack confirmation at docked boot. It requires five seconds of good power and continuous high STAT, then another valid TS and pack measurement. A charging indication or a detected sensor fault cancels this shortcut. A docked boot with no pack evidence leaves D1 off. Test fault states on a populated board before release.

## Pack and TS evidence

The logic assumes a soldered pack in a closed housing. There is no separate battery-present contact. `pack_evidence` is earned after 1.5 s of valid, rested voltage while `/PG` is high and the MCU is operating from the battery. It persists across docking. If the tag boots on a dock, commissioning may send a **one-shot** `confirmed_fitted_pack` event after a person or production fixture has confirmed the sealed pack is fitted; this is not a permanent true flag. An invalid pack-voltage reading or `pack_service_reset` clears the evidence. It must be earned again on battery or explicitly reconfirmed after service. The claim relies on the fixed-pack construction and a calibrated, switched battery measurement. Charger OUT voltage by itself is not pack proof. The tag application supplies voltage measurements and service events from its existing battery monitor and lifecycle; the component does not assume an additional sensor.

R6 observes the charger TS node through R19 = 4.7 MΩ to P0.05/AIN3, R20 = 910 kΩ to ground and C14 = 4.7 nF to ground. The ADC input is high impedance with **no pull and no output drive**. The ~762 kΩ divider source impedance is below Nordic's 800 kΩ SAADC limit at 40 µs acquisition. Configure SAADC AIN3 single-ended, internal 0.6 V reference, gain 1, 12 bits, 40 µs acquisition and offset calibration. `indicator_nrf52833_store_ts_sample()` converts the raw signed sample to millivolts at the ADC node and stores its timestamp. The accepted ADC-side range is 18–215 mV, sampled at least 100 ms after the latest change to either charger pin. Start one asynchronous SAADC measurement when `request_ts_sample` is true and call `indicator_update()` with the result. Start only one conversion at a time. After a failed conversion, retry on a timed delay. Keep each sample timestamp until a new conversion succeeds. The component requests a refresh at 55 s. It rejects samples older than 60 s. A STAT edge invalidates the previous sample. Read the battery voltage again when you take a new TS sample. Out-of-window TS blanks D1 and erases completion evidence. A missing ADC result also blanks D1, while retaining charge history for up to 5 s so a brief failed conversion during completed charging can recover to green without a new cycle.

This TS window detects obvious short/open or disabled conditions; it does not directly measure cell temperature or prove the charger has reached termination. Confirm the range, TS duty cycle, divider loading, SAADC settling, input leakage and temperature behavior on the built charger. The TS branch is a high impedance observation only and must not override the BQ25170's safety control.

## Integration

1. Call `indicator_nrf52833_init()` before enabling the application. It latches active-low LED sinks high before making them outputs. `/PG` and `STAT` use the board's external 10 kΩ pull-ups. P0.05/AIN3 has no pull and is never driven.
2. Call `indicator_init()` once. Zero-initialize `indicator_input_t` and fill a coherent sample. `indicator_nrf52833_read_board_input()` fills the digital charger pins. Provide the calibrated pack voltage from the existing switched monitor. Mark `battery_resting` true only for a settled battery-only measurement suitable for low-battery and pack-evidence decisions. Pass a TS sample and timestamp from the configured SAADC when docked.
3. Call `indicator_update()` on startup, charger GPIO edges, battery samples, SAADC completion, service/commissioning events and D2 RGB changes. Apply the result using `indicator_nrf52833_apply()`.
4. Arm a **one-shot low-power timer** for nonzero `next_delay_ms`; zero means no timer is required. Wake on charger GPIO edges and application events. There is no continuous polling while operating on a healthy battery. The 32-bit `now_ms` clock may wrap. Deliver GPIO events promptly so the stability timing represents actual pin levels.

Default routing, overridable by the `IND_*_PIN` macros in `indicator_nrf52833.h`: D1 red P0.12, green P0.04; D2 red P0.11, green P1.08, blue P0.13; `/PG` P0.06, `STAT` P0.14, TS sense P0.05/AIN3. See the [R6 hardware interface](../../hardware/UWB-Tag-R6/README.md). The adapter does not configure GPIOTE, RTC, SAADC, the battery monitor switch or thermistor. Confirm reset LED states, sink currents, edge wake and timer accuracy on hardware.

## Tests and target compile

Run `bash tests/check.sh` from this folder in WSL. Set `NRF_SDK_ROOT` and `ARM_GCC` to use another SDK directory and compiler executable. For host tests only, use `bash tests/check.sh --host-only`.

To run the host tests separately with GCC, use the commands below.

```sh
gcc -std=c11 -Wall -Wextra -Werror -pedantic -I. indicator.c tests/test_indicator.c -o /tmp/test_indicator
/tmp/test_indicator
gcc -std=c11 -Wall -Wextra -Werror -pedantic -I. -Itests/mock indicator_nrf52833.c tests/test_nrf52833.c -o /tmp/test_nrf52833
/tmp/test_nrf52833
```

With the SDK and ARM compiler staged under `~/uwb-tools` in WSL, the adapter can also be compiled against Nordic's **real** nRF52833 header and bitfields:

```sh
$HOME/uwb-tools/usr/bin/arm-none-eabi-gcc -std=c11 -Wall -Wextra -Werror -mcpu=cortex-m4 -mthumb -DNRF52833_XXAA -I. -I$HOME/uwb-tools/nRF5_SDK_17.1.0_ddde560/modules/nrfx/mdk -I$HOME/uwb-tools/nRF5_SDK_17.1.0_ddde560/components/toolchain/cmsis/include -c indicator_nrf52833.c -o /tmp/indicator_nrf52833.o
```

`nrf.h` is required here: the direct `nrf52833.h` header omits the GPIO bitfields. The mock tests check GPIO and ADC conversion behavior. The ARM command checks source compatibility; no flashed-board behavior is claimed.
