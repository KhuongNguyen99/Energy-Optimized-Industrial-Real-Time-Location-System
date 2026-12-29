# v2 parts and quotations

[Prototype overview](../README.md) · [Hardware and BOMs](../hardware/README.md) · [Local Excel calculator](../hardware/PCBWay-RFQ/outputs/01a29542-561f-7b81-ae94-ada5aca92095/PCBWay-UWB-Quote.xlsx)

**Anchor V2** uses two purchased boards and a harness. See the [bill of materials](../hardware/UWB-Anchor-V2/BOM.csv). Confirm the exact PoE module output before procurement for a fleet. The R4 carrier quotation and directional parts below remain historical.

**Revision scope.** R6 has a different board, parts list and placement file. The R5 price below does not cover [R6](../hardware/UWB-Tag-R6/README.md).

The [PCBWay record](../hardware/PCBWay-RFQ/PCBWay-quote-record.md) captures the December 20, 2026 estimate for fabrication and assembly labor. Prices below are historical. Use the workbook for updated components, separate hardware, freight, duties, taxes and discounts.

| Item | Quantity | Recorded USD | Submitted files |
|---|---:|---:|---|
| R5 tag mainboard | 10 | $175.47 | [Tag snapshot](../hardware/PCBWay-RFQ/Submitted-R5/) |
| R4 anchor carrier | 5 | $70.55 | [Carrier snapshot](../hardware/PCBWay-RFQ/Submitted-Anchor-R4/) |
| **Fabrication and assembly labor** | | **$246.02** | |

- Use the submitted snapshots to match a quote. Keep the original BOM, placement files, layer files and notes together. The staging folder and older records represent other points in the quote process.
- The tag's [external parts](../hardware/UWB-Tag-R5/review/System-parts.csv) include a protected pack, Qi receiver, NFC loop and sensor assembly. Check those costs separately.
- The anchor quote covers custom carriers. The [assembly BOM](../hardware/UWB-Anchor-R4/Assembly-BOM.csv) identifies separate modules. The R4 drawing references the QM33120WEVB and JL359 from the WDK1 kit. The workbook also lists a WDK2 kit and four DWM3001CDK boards as separate purchases. Confirm the actual kit contents and mechanical fit before substituting parts or assigning them to carriers.

No purchasing or manufacturing approval is recorded here.
