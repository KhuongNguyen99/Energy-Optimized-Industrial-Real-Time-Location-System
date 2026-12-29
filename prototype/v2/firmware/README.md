# v2 embedded firmware

[Prototype overview](../README.md) · [R4 receiver](UWB-Anchor-R4/README.md) · [Qualification](../docs/Qualification.md)

## Anchor V2

Use the [radio, PoE bridge and receiver guide](UWB-Anchor-V2/README.md) for the first four pairs. Check the [capacity model](UWB-Anchor-V2/analysis/Results.md) separately from the logic tests. Power and on-air qualification remain open.

## Anchor R4 · directional option

Open the [ESP-IDF project](UWB-Anchor-R4/app/README.md) for integration. The receiver, radio adapter, embedded application, host test utilities and capacity model share a project directory. The R3 names in the source and packet fields preserve the protocol used by the R4 electronics.

A complete target build needs the licensed QM33120W driver and its platform hooks. The DWM3001C driver headers support offline interface testing. There is no validated, flash-ready directional firmware in this project.

## Tag R6

The [indicator component](UWB-Tag-R6/README.md) controls the battery and RGB lights. Its tests cover a charging cycle, sensor faults, battery warnings and independent RGB states. Integrate the driver with the tag clock, ADC and GPIO events before hardware validation.

The [v1 uplink source](../../v1/firmware/tdoa/README.md) documents the two-tag bench protocol. It is a reference for the new tag port. Do not install the development kit images on the custom tag. Review the [pin map](../hardware/UWB-Tag-R6/design/DWM3001C_pin_map.csv) and [board notes](../hardware/UWB-Tag-R6/README.md) before implementing the custom peripherals, power states and provisioning.

Product software has its own [TODO](../software/TODO.md). The receiver utilities here are engineering tools.
