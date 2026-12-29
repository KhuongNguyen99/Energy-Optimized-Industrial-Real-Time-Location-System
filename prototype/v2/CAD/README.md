# v2 mechanical references

[Prototype overview](../README.md) · [Qualification](../docs/Qualification.md)

These are copies of the current mechanical exports for layout and fit checks. The originating projects remain in hardware. Replace the copies after a new export. Dimensions below are in millimetres.

| Model | What it shows |
|---|---|
| [R6 tag board](tag-r6/Tag-envelope.step) | Populated board envelope |
| [Short stack](tag-r6/Tag-short-stack.step) | 30.5 × 36.73 × 20.02, shorter overall length |
| [Slim stack](tag-r6/Tag-slim-stack.step) | 27 × 40.23 × 20.02, narrower overall width |
| [Anchor V2](anchor-v2/Anchor-V2.step) | [DWM3001CDK](anchor-v2/CDK.step) and [Waveshare envelope](anchor-v2/Bridge.step) with a nominal 12.87 mm gap. See [fit checks](../hardware/UWB-Anchor-V2/Verification.md). |
| [R4 anchor assembly](anchor-r4/Anchor-concept.step) | Carrier and approximate module volumes |
| [Host](anchor-r4/M1-concept.step) and [radio](anchor-r4/M2-concept.step) | Individual module reference blocks |
| [Anchor fit template](anchor-r4/Anchor-fit-1to1.pdf) | Print at actual size and verify the scale before checking headers |

Use two separate light paths on the R6 front cover. With the antenna up, measure from the top left of the bare board. The battery LED is at (2.40, 22.00) mm. The RGB LED is at (6.25, 22.00) mm. See the [front preview](../hardware/UWB-Tag-R6/review/Indicators.html).

The [R5 mechanical reference](tag-r5/) matches the earlier quoted revision. The tag studies exclude enclosure walls, lead bends, strain relief and final tolerance. The anchor model simplifies the modules and cabling. The R11 print files belong to the v1 development kits. A printable v2 housing is still pending.

### Source locations

The [Anchor V2 generator](../hardware/UWB-Anchor-V2/design/fit.py) writes its models directly here. The [inventory for V2](../hardware/UWB-Anchor-V2/checks/Anchor-V2.json) records the assembled STEP digest. The [tag exports](../hardware/UWB-Tag-R6/review/), [anchor exports](../hardware/UWB-Anchor-R4/exports/) and [individual module models](../hardware/UWB-Anchor-R4/Assembly/) are authoritative. The [export inventory](exports.csv) gives the source and SHA-256 for each copy.
