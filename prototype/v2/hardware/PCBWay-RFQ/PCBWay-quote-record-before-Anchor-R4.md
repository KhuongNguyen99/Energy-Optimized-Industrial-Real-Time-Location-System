# PCBWay · R5 tags and R3 anchor carriers

[PCBWay review queue](https://member.pcbway.com/Order/CartList?t=1) · December 20, 2026 in US Central time, December 21 at PCBWay.

**Quote only.** PCBWay displayed four lines under review, zero awaiting payment and zero in production. R5 replaces the two retired R4 tag lines. After the R5 files appeared under review, the R4 assembly and fabrication requests were removed individually. Both R3 anchor entries were preserved.

| Active request | Quantity | PCB reference | Assembly reference | Printed boards | Assembly labor | Subtotal USD |
|---|---:|---|---|---:|---:|---:|
| R5 tag mainboard | 10 | W1126002AS1Y5 | T-1Y6W1126002A | $87.47 | $88.00 | $175.47 |
| R3 anchor carrier | 5 | W1126002AS1Y3 | T-1Y4W1126002A | $90.26 | $29.00 | $119.26 |
| Combined | | | | $177.73 | $117.00 | $294.73 |

Component costs remain pending. The components field displayed zero until supplier review. The R5 calculator displayed a $28.95 shipment estimate and matching discount. Final shipping, taxes, duties, tooling, component allowances and any review adjustments remain open. PCBWay displayed an indicative 1–2 day review and 4–5 day PCB fabrication time for R5. Those durations exclude delivery and parts sourcing.

## R5 tag scope

Ten individual assembled boards. 22.80 × 23.50 × 1.00 mm, four layers, FR-4 TG150, one ounce copper, ENIG, green mask, white silk, 4/4 mil fabrication class and 0.20 mm minimum drill. Normal tented vias. No in-pad holes, resin fill or copper caps. Turnkey, 39 SMT placements including the DWM3001C, six top and 33 bottom. Twelve of 26 BOM lines require exact part proposals for approval. Excludes sensor flex, protected battery, Qi assembly, NFC loop, external wiring and enclosure. No programming or functional testing requested.

[Design verification](../UWB-Tag-R5/checks/Verification.md) · [EGM review](../UWB-Tag-R5/checks/EGM/review.md) · [CAM verification](../UWB-Tag-R5/checks/CAM/R5-final.json)

The previous R4 subtotal was $545.24. The revised estimate reduces this by $369.77, or 67.8%. Legacy numbers W1126002AS5C1 and T-5C2W1126002A are retired. The [R4 snapshot](PCBWay-quote-record-R4.md) is historical. The R3 quote still excludes plug-in radio, antenna and host boards and uses the socket-carrier RFQ mask correction.

## Exact R5 files submitted

Use this snapshot for supplier comparisons. Re-exporting from CAD changes timestamps. The listed files carry the same SHA-256 digests as the EGM-reviewed package in UWB-Tag-R5/RFQ. Generic staging files in Upload may have a different timestamp or note file name.

- [TagR5_10_BOM.xlsx](Submitted-R5/TagR5_10_BOM.xlsx) `dc6919784137590c7f1fa373bf4e7c1e010ebda53ed6104f367536f4cda3d2b6`
- [TagR5_10_CPL.csv](Submitted-R5/TagR5_10_CPL.csv) `cb02003b8129b31fcd800c60469edd30493f5849a72b837c4c5ddd0c3bca6f8a`
- [TagR5_10_Gerber.zip](Submitted-R5/TagR5_10_Gerber.zip) `b52eac6c57c47178fb36a436a44c5e3f23632b17c0b2a426830519234b0d549d`
- [TagR5_10_Notes.zip](Submitted-R5/TagR5_10_Notes.zip) `2113269d1355535d7d607eaffd98bc7b0744c94a3634b79571d289a13417e2aa`
