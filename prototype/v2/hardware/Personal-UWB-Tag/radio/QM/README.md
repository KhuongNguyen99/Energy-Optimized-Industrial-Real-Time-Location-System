# ISP3080-UX verified carrier footprint

Use `PersonalRadioQM.pretty/ISP3080_UX_Verified.kicad_mod`. It targets the **ISP3080-UX with Qorvo QM33110, nRF52833 and LIS2DE12**, not DW3110/DWM3001C. `ISP3080_UX_pin_map.csv` provides all 157 numbered lands and signal names. The source version is ISP3080C, matching the current manufacturer datasheet R7. All 157 pad positions, dimensions and rotations were checked against the manufacturer's Altium library after a 180-degree rotation; the result is in `ISP3080_UX_verification.json`.

## Integration essentials

| Function | Module pads | Integration |
|---|---|---|
| Supply | 60 VDD | 2.4-3.6 V operating; 3.3 V regulated carrier supply. Fully charged Li-ion cannot connect directly. |
| Debug | 62 SWDIO,64 SWDCLK,66 nRESET | Provide GND and VDD target reference at debug connector. |
| External sensor/NFC I2C | Suggested79 P0.26 SDA,77 P0.27 SCL | Nordic software pin assignment, separate from internal accelerometer bus. External pull-ups and addresses must suit devices. |
| Battery ADC | 80 P0.02/AIN0 | Divider and input limits must be designed for powered/off states. |
| Green LED | 78 P0.04/AIN2 | Available GPIO; active-low carrier LED retains the MCU pin identity used by current D9 firmware. Electrical/firmware rework remains necessary for this module. |
| Native NFC | 56 P0.09/NFC1,57 P0.10/NFC2 | Accessible NFC-A tag antenna inputs; MCU needs supply. External dynamic NFC IC is appropriate for battery-off reading. |
| USB | 72 VBUS,68 D+,70 D- | USB VBUS is separate from VDD; may be unused for SWD-only carrier. |
| Mechanical lands | 121-157 | Must be isolated unconnected solder lands; never GND. |
| Reserved | 18 DW_RF2 | Leave electrically unconnected. |

**Four host PCB copper connections are mandatory** for normal operation with the integrated antennas and crystal:

- Pad24 UWB_ANT to pad26 DW_RF1.
- Pad44 BLE_ANT to pad46 BLE_OUT.
- Pad30 DW_XTI to pad32 XTAL_XTI, with the shortest possible trace.
- Pad34 DW_XTO to pad36 XTAL_XTO.

The RF links require the manufacturer's reference layout and appropriate controlled-impedance treatment; merely naming nets does not implement them. Pads30/32 and their link must have no copper beneath them on internal layers. The footprint includes an internal-layer rule area with a conservative 0.25 mm margin around the input pads/bridge; that margin is a design choice, not a published dimension. The opposite external bottom-layer ground is permitted by the manufacturer. See datasheet R7 pp20-21.

Internal radio control connections are MCU P0.29 WAKEUP, P0.23 RSTn, P0.19 SCK, P0.16 MOSI, P0.13 MISO, P0.20 CSn, P1.01 IRQ. Internal accelerometer connections are P1.07 SCL, P1.02 SDA (manufacturer asks for internal pull-ups), P0.24 INT1, P1.04 INT2 and P1.06 enable. P1.06 must be driven high to enable LIS2DE12. These differ from DWM3001C and require a firmware port; retaining low-power behavior is a separate validation task.

## Mechanical placement

- Front-mounted footprint; XY origin at 12 x 12 mm body center. Body is X/Y +/-6 mm, nominal height1.5 mm. Antenna faces **negative Y**. This is a 180-degree rotation of the manufacturer CAD and datasheet top-view figure; pad1 is now(+5.3,+5.3).
- Manufacturer antenna keepout is minimum22 mm wide, covering the5 mm antenna region and extending to the host PCB edge. Put the host edge between localY=-6 and-7 mm (0-1 mm beyond antenna end). The footprint rule area covers X=-11..11,Y=-7..-1 mm.
- No metal, traces or components on any PCB layer in this region, except the isolated mechanical LGA pads. All-layer keepout prohibits tracks/vias/pours/other footprints. `pads allowed` is necessary to retain the required isolated mechanical lands; manually check no other pads are placed there. Avoid batteries/metal hardware immediately above/below the antenna region too.
- All139 small pads are0.3 x0.5 mm and18 large pads0.8 x0.8 mm, as stated in the drawing and verified against source CAD. The center array is twelve separate ground lands, not a guessed exposed paddle.
- Copper and solder-mask openings are1:1 per manufacturer section4.2. Paste is also1:1 as a **provisional assembly default**, pending stencil/process review. Courtyard adds0.25 mm as a design assembly margin.

## Primary sources and evidence

All links were accessed2026-12-20. Downloaded documents remain in this directory for local reference.

1. [Manufacturer product page](https://insightsip.com/uwb-and-aoa-bluetooth-modules/isp3080-ux/) confirms the silicon, sensors and integrated antennas.
2. [Manufacturer datasheet](https://www.insightsip.com/fichiers_insightsip/pdf/ble/ISP3080/isp_uwb_DS3080.pdf), local `isp_uwb_DS3080.pdf`, **R7 dated2025-07-15**. Pins pp13-17; geometryp18; SMT/antenna keepoutp19; crystal layoutpp20-21; internal connectionspp11-12. Earlier R0/R1 pad layouts differ; do not use those.
3. [Manufacturer Altium library](https://www.insightsip.com/fichiers_insightsip/pdf/ble/ISP3080/ISP3080_UX_Altium_Library.zip), local archive and `source-library/ISP3080C.PcbLib` plus `.SchLib`. Exact pad geometry was loaded by KiCad10.0.9's Altium plugin. The generated footprint uses those factual coordinates and fresh annotations. No redistribution license is claimed for vendor archive/docs; retain ownership notices and confirm rights before publishing them.
4. [Manufacturer tag reference schematic](https://www.insightsip.com/fichiers_insightsip/pdf/ble/ISP3080/ISP3080_UX_TG_Schematic.pdf), local same filename. Its signal names independently agree with the module pin table.
5. [Manufacturer development-kit note](https://www.insightsip.com/fichiers_insightsip/pdf/ble/ISP3080/isp_uwb_AN240101.pdf), downloadedR3,31pages. Distinguishes module hardware and development-board functions.

`build_isp3080.py` regenerates the footprint/CSV and checks them against the source library. Run with the installed KiCad bundled Python. No fabrication, soldering, RF range, regulatory integration or product battery-life verification has occurred. This is a feasibility-ready footprint; final routing, stackup, firmware and assembly validation remain necessary.
