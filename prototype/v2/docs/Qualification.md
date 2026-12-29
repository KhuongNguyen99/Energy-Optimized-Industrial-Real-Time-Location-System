# v2 prototype qualification

[Prototype overview](../README.md) · [CAD](../CAD/README.md) · [Procurement](Procurement.md)

The hardware reviews support quotation. Sign-off for fabrication, powered testing and deployment is still open. Use the detailed records below to track measurements and decisions.

## R6 tag

Use the [R6 test record](../hardware/UWB-Tag-R6/checks/Verification.md) and [indicator tests](../firmware/UWB-Tag-R6/README.md). Check both light paths, battery warnings, charge completion and safe operation with sensor faults. The R5 sensor flex is unchanged. The PCBWay quotation still refers to R5.

1. Match the [PCB BOM](../hardware/UWB-Tag-R6/review/PCB-parts.csv), [external parts](../hardware/UWB-Tag-R6/review/System-parts.csv) and [sensor flex](../hardware/UWB-Tag-R5/RT1-flex/README.md) to the physical samples. Check pouch growth, insulation, wire exits and UWB antenna clearance.
2. Review the [R6 checklist](../hardware/UWB-Tag-R6/checks/Verification.md) before bring-up. The board uses J1 for regulated Qi input, J2 for the protected pack, J3 for the thermistor, J4 for NFC and J5 for SWD. See the [pad orientation and electrical limits](../hardware/UWB-Tag-R6/README.md).
3. The external NFC part is the Molex 1462360151 loop. Measure tuning in the assembled tag and test phone access with charging on and off.
4. Measure whole-pack energy across sleep, motion and radio events before assigning a service interval. Twelve months is a target.

## Anchor V2

Follow the [power, hardware and RF acceptance procedure](../hardware/UWB-Anchor-V2/Verification.md). The [first-cell images](../firmware/UWB-Anchor-V2/README.md) are bench builds. The [EGM disposition](../hardware/UWB-Anchor-V2/checks/egm/consolidated_review_report.md) lists fixes and outstanding measurements.

## R4 directional option

1. Compare real host and radio modules with the [full-scale fit sheet](../CAD/anchor-r4/Anchor-fit-1to1.pdf). Verify sockets, header positions and antenna clearance before fabrication.
2. Follow the [anchor acceptance checklist](../hardware/UWB-Anchor-R4/Verification.md) for PoE load, SPI timing, Ethernet, timestamp integrity, phase and antenna calibration.
3. Run the [offline suite](../firmware/UWB-Anchor-R4/README.md), then validate the complete driver and firmware on hardware. The U2 bench profile carries two tag identities and has STS disabled. Directional mode needs compatible transmissions.
4. The [capacity model](../firmware/UWB-Anchor-R4/analysis/Results.md) treats 5,000 registered tags and 1,000 together as test scenarios. Verify RF coverage, packet loss and location accuracy on site before specifying a fleet.
