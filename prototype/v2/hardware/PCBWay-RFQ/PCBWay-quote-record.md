# PCBWay · R5 tags and R4 anchor carriers

[PCBWay review queue](https://member.pcbway.com/Order/CartList?t=1) · December 20, 2026, US Central time

**Quote only.** PCBWay showed four lines under review, zero awaiting payment and zero in production. All four R4 attachments were verified on the replacement five-carrier quotation at $70.55 before the previous $129.55 R4 assembly and fabrication entries were removed. The two R5 tag entries remained unchanged. No purchase, payment or manufacturing release was authorized.

| Under review | Quantity | PCB reference | Assembly reference | Bare boards | Assembly labor | Subtotal USD |
|---|---:|---|---|---:|---:|---:|
| R4 anchor carrier | 5 | W1126002AS1Y9 | T-1Y10W1126002A | $41.55 | $29.00 | $70.55 |
| R5 tag mainboard | 10 | W1126002AS1Y5 | T-1Y6W1126002A | $87.47 | $88.00 | $175.47 |
| Combined | | | | $129.02 | $117.00 | $246.02 |

Component pricing is pending for both designs. PCBWay displayed a zero placeholder for components. The R4 calculator showed $28.95 shipping offset by a $28.95 discount. Final shipping, taxes, duties, review adjustments, parts and any additional fees remain open. The displayed 24-hour PCB build time excludes parts sourcing, assembly and delivery.

## R4 anchor quotation

Five single 126 × 112 × 1.6 mm carriers. Two layers, FR-4 TG150, 1 oz copper, 6/6 mil class, 0.30 mm minimum drill, lead-free HASL, green mask, white legend, tented vias. Turnkey top assembly of 13 SMT parts, six Samtec female sockets and two reset switches per carrier. Eleven unique manufacturer part numbers. No automatic substitutions. Excludes plug-in Olimex host boards, QM33120WEVB shields, JL359 antennas, male headers, mounting hardware and enclosures. No firmware loading or functional test.

The [previous R4 quote](PCBWay-quote-record-before-Anchor-R4-reprice.md) had $88.00 assembly labor and $41.55 fabrication. Only the old R4 assembly reference T-1Y8W1126002A and PCB reference W1126002AS1Y7 were removed during this replacement. The new $29.00 assembly estimate saves $59.00 on five carriers. The displayed subtotal is $70.55, or $14.11 per carrier before components. Final pricing is subject to PCBWay review. The submitted R4 files are byte-identical to the previous submission.

The [R3 quote snapshot](PCBWay-quote-record-before-Anchor-R4.md) records the earlier four-layer version. Its retired references are W1126002AS1Y3 and T-1Y4W1126002A.

[Engineering review](../UWB-Anchor-R4/exports/Anchor-R4-review.pdf) · [Physical Engineering](../UWB-Anchor-R4/reports/PE/manifest.json) · [EGM final review](../UWB-Anchor-R4/reports/EGM/coverage.md) · [CAM checks](../UWB-Anchor-R4/reports/CAM.json)

## Exact R4 files submitted

- [R4-BOM.xlsx](Submitted-Anchor-R4/R4-BOM.xlsx) `7df146aba7d2bd2bec53168113f1006d4444e6aff9edf8fa54a7f968bfa0c8e5`
- [R4-Centroids.zip](Submitted-Anchor-R4/R4-Centroids.zip) `0d262da540f14daabc10478bbf98f425d04c78dd7d72654aef8c7a9e709b7665`
- [R4-Gerbers.zip](Submitted-Anchor-R4/R4-Gerbers.zip) `a474dab2a191ffb04cdb7533044081b6da91d0ecf2b3e2f7860e688c5b0b0aae`
- [R4-Notes.zip](Submitted-Anchor-R4/R4-Notes.zip) `e0e6711d5faddc534f6004ee83d00ceea65320e2d12d33a1fe142a056673dbc7`

## R5 tag scope

Ten individual assembled boards. 22.80 × 23.50 × 1.00 mm, four layers, FR-4 TG150, one ounce copper, ENIG, green mask, white silk, 4/4 mil fabrication class and 0.20 mm minimum drill. Normal tented vias. No in-pad holes, resin fill or copper caps. Turnkey, 39 SMT placements including the DWM3001C, six top and 33 bottom. Twelve of 26 BOM lines require exact part proposals for approval. Excludes sensor flex, protected battery, Qi assembly, NFC loop, external wiring and enclosure. No programming or functional testing requested.

[Design verification](../UWB-Tag-R5/checks/Verification.md) · [EGM review](../UWB-Tag-R5/checks/EGM/review.md) · [CAM verification](../UWB-Tag-R5/checks/CAM/R5-final.json)

The previous R4 subtotal was $545.24. The revised estimate reduces this by $369.77, or 67.8%. Legacy numbers W1126002AS5C1 and T-5C2W1126002A are retired. The [R4 snapshot](PCBWay-quote-record-R4.md) is historical.

## Exact R5 files submitted

Use this snapshot for supplier comparisons. Re-exporting from CAD changes timestamps. The listed files carry the same SHA-256 digests as the EGM-reviewed package in UWB-Tag-R5/RFQ. Generic staging files in Upload may have a different timestamp or note file name.

- [TagR5_10_BOM.xlsx](Submitted-R5/TagR5_10_BOM.xlsx) `dc6919784137590c7f1fa373bf4e7c1e010ebda53ed6104f367536f4cda3d2b6`
- [TagR5_10_CPL.csv](Submitted-R5/TagR5_10_CPL.csv) `cb02003b8129b31fcd800c60469edd30493f5849a72b837c4c5ddd0c3bca6f8a`
- [TagR5_10_Gerber.zip](Submitted-R5/TagR5_10_Gerber.zip) `b52eac6c57c47178fb36a436a44c5e3f23632b17c0b2a426830519234b0d549d`
- [TagR5_10_Notes.zip](Submitted-R5/TagR5_10_Notes.zip) `2113269d1355535d7d607eaffd98bc7b0744c94a3634b79571d289a13417e2aa`
