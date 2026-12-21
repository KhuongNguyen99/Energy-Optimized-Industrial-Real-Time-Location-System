# PCBWay quotation requests

Submitted December 20, 2026, US Central time (December 21 in China). [PCBWay review queue](https://member.pcbway.com/Order/CartList?t=1).

Both requests went to engineering review for pricing only. All four line items showed “Subject to audit” with no payment or production authorization. PCBWay estimated 1–2 days for review. The displayed fabrication lead times exclude assembly and component sourcing.

| Request | Qty | PCB reference | Assembly reference | Bare PCB | Labor | Subtotal |
|---|---:|---|---|---:|---:|---:|
| R4 tag | 10 | W1126002AS5C1 | T-5C2W1126002A | $457.24 | $88.00 | $545.24 |
| R3 anchor carrier | 5 | W1126002AS1Y3 | T-1Y4W1126002A | $90.26 | $29.00 | $119.26 |
| Total USD | | | | $547.50 | $117.00 | $664.50 |

Components remain unpriced. No allowance here for final delivery, taxes, duty, tooling or review adjustments. Turnkey pricing requested with no automatic substitutions, programming or functional test.

## Tag

Four layers, FR-4 TG150, 1.0 mm, 1 oz, green mask and white legend, ENIG, 4/4 mil fabrication category and 0.20 mm minimum drill. Quoted 10 individual mainboards, both sides, 39 fitted parts per board. Included U1 DWM3001C. External battery and PCM, Qi receiver, NFC loop, RT1 flex, wiring and enclosure excluded. Twelve BOM lines require proposed part numbers for approval.

The R4 drawing specifies a flat filled and capped finish for both holes in the U2 charger thermal pad. The two 0.20 mm drill locations at X 8.50 and Y 9.30 / 10.40 mm overlap the solder paste apertures. The separate unsaved calculator reproduced $457.24 and gave $87.47 with only the via-in-pad checkbox cleared. The resulting difference was $369.77. Assembly stayed at $88.00. At five pieces with via-in-pad enabled the calculator gave $455.83 fabrication and $88.00 assembly. No comparison was submitted.

The lower amount is a sensitivity check only. Confirm an acceptable plugged or tented process with engineering and PCBWay or revise and recheck the footprint before changing the build specification. See [PCBWay process](https://www.pcbway.com/helpcenter/ordering_parameter_instruction/Via_in_Pad.html) and [TI BQ25170 package layout, note 5](https://www.ti.com/lit/ds/symlink/bq25170.pdf#page=33).

## Anchor carrier

Four layers, FR-4 TG150, 1.6 mm, 1 oz, green mask and white legend, lead-free HASL, 6/6 mil category and 0.30 mm minimum drill. Five carriers, 13 top-side SMT parts and eight through-hole components each, including six female socket strips. The Olimex host, Qorvo radio board, antenna, mating pins and mounting hardware are excluded.

The RFQ copy adds solder-mask openings to 67 plated through-hole pads on both sides. The original R3 project still needs this correction before manufacture. Confirm socket and module fit before production. See [verification](Anchor-R3/checks/package_check.json).

## Uploaded files and SHA-256 checksums

- [AnchorR3_5_BOM.xlsx](Upload/AnchorR3_5_BOM.xlsx) `0675659083210777994a7597e956dd48437a05b8a3089966c60db98a01752fda`
- [AnchorR3_5_CPL.zip](Upload/AnchorR3_5_CPL.zip) `b66b75b57488dcfe66b904687b9fbef35c7c863646cbcd0e766c169b702da7ec`
- [AnchorR3_5_Gerber.zip](Upload/AnchorR3_5_Gerber.zip) `a2542fa7bd74bbd0a5be19fd95a5c3482a744582d4ee0c55d5149f751f3b8c94`
- [AnchorR3_5_Notes.zip](Upload/AnchorR3_5_Notes.zip) `0a044c52da42758b606c190fb39fc564d59cfe39bdf6ad3cb4ec454834462a23`
- [TagR4_10_BOM.xlsx](Upload/TagR4_10_BOM.xlsx) `cb0153452abfc8175e2758724168210f9c83ef93a6c83f738a0aad1ad2c71174`
- [TagR4_10_CPL.csv](Upload/TagR4_10_CPL.csv) `335cbc90b59ea1362e424573f9cdcc8ece2f787623d5450f5cfc860250350955`
- [TagR4_10_Gerber.zip](Upload/TagR4_10_Gerber.zip) `4656d885e47aafee7a23f32eb33f52eda717b6dad4eea9caaecec228e0410313`
- [TagR4_10_Notes.zip](Upload/TagR4_10_Notes.zip) `3600a091ce8a9fb5ee26e5c9f580820bc9801961cb16ef243552742410f9fffb`
