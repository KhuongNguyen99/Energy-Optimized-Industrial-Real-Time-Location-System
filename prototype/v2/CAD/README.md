# v2 mechanical references

[Prototype overview](../README.md) · [Qualification](../docs/Qualification.md)

These are copies of the current mechanical exports for layout and fit checks. The originating projects remain in hardware. Replace the copies after a new export. Dimensions below are in millimetres.

| Model | What it shows |
|---|---|
| [R5 tag board](tag-r5/Tag-envelope.step) | Populated board envelope |
| [Short stack](tag-r5/Tag-short-stack.step) | 30.5 × 36.73 × 20.02, shorter overall length |
| [Slim stack](tag-r5/Tag-slim-stack.step) | 27 × 40.23 × 20.02, narrower overall width |
| [R4 anchor assembly](anchor-r4/Anchor-concept.step) | Carrier and approximate module volumes |
| [Host](anchor-r4/M1-concept.step) and [radio](anchor-r4/M2-concept.step) | Individual module reference blocks |
| [Anchor fit template](anchor-r4/Anchor-fit-1to1.pdf) | Print at actual size and verify the scale before checking headers |

The tag studies exclude enclosure walls, lead bends, strain relief and final tolerance. The anchor model simplifies the modules and cabling. The R11 print files belong to the v1 development kits. A printable v2 housing is still pending.

### Source locations

The [tag exports](../hardware/UWB-Tag-R5/review/), [anchor exports](../hardware/UWB-Anchor-R4/exports/) and [individual module models](../hardware/UWB-Anchor-R4/Assembly/) are authoritative. The [export inventory](exports.csv) gives the source and SHA-256 for each copy.
