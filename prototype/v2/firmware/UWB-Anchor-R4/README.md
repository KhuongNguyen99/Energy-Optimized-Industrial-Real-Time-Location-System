# R4 receiver firmware

[Hardware and model assumptions](../../hardware/UWB-Anchor-R4/README.md) · [Firmware status](../README.md)

| Area | Entry point |
|---|---|
| ESP-IDF application | [Configuration, driver and build](app/README.md) |
| Receive queue and Ethernet | [API and transport](firmware/README.md) |
| Radio | [QM33120W adapter](radio/README.md) |
| Bench host | [Collector and offline tests](host/README.md) |
| Capacity | [Assumptions](analysis/README.md) · [Published scenarios](analysis/Results.md) |

On a new clone, follow the [driver setup instructions](../../../v1/firmware/README.md#prepare-a-new-copy) first. Both prototypes use the same [vendor headers](https://github.com/Uberi/DWM3001C-starter-firmware/tree/02c341b4f58dd8410239b5278b40aece675a3650/Shared/dwt_uwb_driver/Inc).

From this directory in WSL, run `bash host/test_all.sh`. This exercises the portable C code, radio interface, Python decoder, loopback and capacity tests.

Use the [hardware verification record](../../hardware/UWB-Anchor-R4/Verification.md) for physical checks. The [full local check script](../../hardware/UWB-Anchor-R4/reports/software/run-local-checks.sh) also regenerates model results and the slot plan and expects the ESP32 cross-toolchain.
