# DWM3001CDK battery-input findings

Checked 2026-12-18 for the user's C2 board marked 298340 / 20210430. This is source research and schematic interpretation, not a powered hardware verification.

## Board evidence

Qorvo Quick Start Guide Rev B, May 2022, page 3 distinguishes **J12, Battery - JST SR connector** from **J1, Battery - Loose Wires**. The board has no charger. Page 7 schematic shows pin 1 of both connectors on `V_LiPo_BAT`, pin 2 on GND. Do not confuse J2 (module-current jumper) with the battery connection. Keep the existing J2 jumper fitted for normal operation.

- Qorvo-authored PDF distributor mirror: https://www.mouser.com/datasheet/2/412/Qovro_7_7_2022_DWM3001CDK_Quick_Start_Guide-2998998.pdf
- Existing local PDF: `component-review/inputs/qorvo/DWM3001CDK_QSG_RevB_May2022.pdf`
- Rendered page 7: `QSG-p7.png` in this directory.

Visually inspected schematic: `V_LiPo_BAT` -> Q1 AO3407A -> `VBAT` -> U3 XC9258A33CMR-G -> 3V3. The bypass R22 is DNF. Each USB input and Raspberry Pi power input has an individual Schottky diode into the `5V` net, then U2 MAX40203 into `VBAT`; `5V` also drives Q1's gate. This supports USB/battery source isolation, rather than direct parallel wiring. The drawing is not stamped specifically C2/298340/20210430.

User images `component-review/work/uwb-photo0.png` and `uwb-photo1.png` show the front connector area and exact rear board marking. Front, antenna up: the two J1 wire pads are immediately left of the white battery socket; the lower pad has the visible '+' marking. Verify continuity to ground and J12 before first power. Wire colours alone are not a polarity specification.

## Voltage conclusion

The named U3 regulator has a **2.5-5.5 V operating input range** and is a 3.3 V buck variant. Its input maximum is not the bare DWM3001C module's supply maximum. A **4.5 V bq25185 LOAD output is within U3's operating range**, by schematic/component inference. A 1S LiPo's normal 4.2 V full charge is also within that range. Do not describe 5.5 V as a Qorvo-guaranteed battery-port limit: no such board-level specification or exact-revision BOM was found. Low input will not maintain 3.3 V because this is a buck, not a boost regulator. Do not rely on its UVLO as a suitable LiPo cutoff.

- Primary Torex data sheet, features p1, ordering p3, ratings p5: https://product.torexsemi.com/files/status/xc9257.pdf
- Primary ideal diode data sheet, reverse blocking p12: https://www.analog.com/media/en/technical-documentation/data-sheets/max40203.pdf

The observed input-selection circuit supports keeping a normal 1S source connected while using CDK USB. No powered coexistence/backfeed test was performed. A switch in the battery/load positive lead does not turn the CDK off while CDK USB supplies it. Do not put a 4.5 V charger LOAD on the LiPo battery terminal; route it only to the CDK supply input.

## Connector mate

JST's official SR/SZ catalog specifies 1.0 mm pitch and names compatible SH crimp connectors. Candidate two-circuit wire mates are the SR IDC `02SR-3S`, or SH housing `SHR-02V-S` / `SHR-02V-S-B` with `SSH-003T-P0.2-H` contacts. Prefer a correctly assembled, polarity-checked pigtail. These are not the Adafruit 2.0 mm JST-PH battery/load plugs. Confirm the installed header and insertion direction before ordering.

- Primary SR product/cross-compatibility page: https://www.jst-mfg.com/product/index.php?lang=2&series=244
- Primary SR catalog: https://www.jst-mfg.com/product/pdf/eng/eSR_SZ.pdf
- Primary SH catalog: https://www.jst-mfg.com/product/pdf/eng/eSH.pdf

## Current documentation limits

Current Qorvo page offers an Aug2024 QSG and SDK 1.1.1. Direct QSG retrieval received HTTP 429; SDK link reached a product-status notice, so no SDK schematic was obtained. In June2026, a Qorvo forum answer states complete schematics require NDA. The older public QSG page is adequate to interpret this power circuit but does not certify the exact installed component revision.

- https://www.qorvo.com/products/ek/DWM3001CDK
- https://forum.qorvo.com/t/dwm3001cdk-schematic/11844
- Jumper corroboration (forum, not controlled design document): https://forum.qorvo.com/t/raspberry-and-j-link-on-dwm3001cdk/12259
