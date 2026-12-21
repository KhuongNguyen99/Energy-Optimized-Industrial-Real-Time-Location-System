# DWM3001CDK mechanical source findings

Retrieved 2026-12-17. Research scope: original Qorvo DWM3001CDK_C2 development board, reportedly marked 298340 20210430; component/front view, antenna up. No case or manufacturing model was created.

## Original Qorvo manufacturing CAD

No publicly downloadable original Qorvo board STEP, PCB design, Gerber/drill package, or signed dimensioned mechanical drawing was located. The live product page links a product brief, Quick Start Guide and software SDK. This is a search result, not a claim that Qorvo cannot supply such files privately.

- Official product page: https://www.qorvo.com/products/ek/DWM3001CDK
- Board STEP request (still no answer in retrieved thread): https://forum.qorvo.com/t/dwm3001cdk-c2-file-step-3d/27133
- SnapMagic result has no available footprint/3D preview and is not useful as original CAD: https://www.snapeda.com/parts/DWM3001CDK/Qorvo/view-part/

## Dimensioned PCB-layout screenshot

- Thread: https://forum.qorvo.com/t/what-is-the-preferred-orientation-of-the-dwm3001cdk/13835
- Direct PNG: https://forum.qorvo.com/uploads/default/original/2X/0/02e4d3f007d823987e6205f2e0e216d22150fd3a.png
- Local file: `forum_dimensioned_board_2023-05-17.png`
- Posted by **leapslabs**, 17 May 2023. This is a forum CAD-layout screenshot, not a controlled Qorvo mechanical drawing. The post states the holes are 3 mm. The screenshot does not state C2 / 298340 / 20210430 or tolerances.

Visible dimensions, mm: main PCB rectangle **43 x 54**, right-hole column separation **46.2**, bottom-hole horizontal separation **35.45**, top-hole center **3.9 below top** and **3.775 from right**. From these labels, derived front-view hole centers from main PCB upper-left are:

| Feature | x | y | diameter |
|---|---:|---:|---:|
| upper right hole | 39.225 | 3.9 | 3 |
| lower right hole | 39.225 | 50.1 | 3 |
| lower left hole | 3.775 | 50.1 | 3 |

The 43 x 54 rectangle excludes the protruding antenna end of the DWM3001C module and USB overhangs.

## Downloadable community STEP, explicitly approximate

- Discussion and author qualification: https://forum.qorvo.com/t/step-file-cad-data-of-dwm3001cdk/22870
- Download: https://housedillon.com/files/Qorvo%20DWM3001CDK_C2%20v1.step
- Local file: `unofficial_Qorvo_DWM3001CDK_C2_v1.step`
- Author **hpux735**, posted 15 July 2025; STEP timestamp `2025-07-15T10:11:24-07:00`, Autodesk Translation Framework v14.10.0.0, millimetres. Product title `Qorvo DWM3001CDK_C2 v1`.
- The author disclaims accuracy and says the buttons are imperfect and USB ports about 0.2 mm off. This is a simplified measured model made for an enclosure, not original Qorvo design data.
- The file contains 20 named bodies. No named PCB reference designators or manufacturing layers. It omits most small components, the battery connector, pin/header drill arrays, and underside geometry beyond two header-pin tails. No guarantee of clearances for J7/J19/J10 or different assembly options.

Extracted model values below deliberately retain some differences from the forum drawing. These are *model dimensions*, not verified actual-board measurements. Coordinates use main PCB upper-left, x right, y down. z=0 is main PCB underside and +z points out of the component side.

| Model feature | Position/envelope, mm |
|---|---|
| main PCB | x 0..43.13; y 0..54; z 0..1.68 |
| upper-right hole | center (39.248, 3.863), diameter 3 |
| lower-right hole | center (39.248, 50.170), diameter 3 |
| lower-left hole | center (3.843, 50.170), diameter 3 |
| module substrate | x 4.00..23.15; y -8.91..18.34; z 1.68..2.53 |
| module shield | x 5.23..21.92; y 1.21..17.11; z 2.53..4.83 |
| upper micro USB (J20) | x -2.488..5.014; y 26.101..34.779; z 1.68..4.68 |
| lower micro USB (J9) | x -2.488..5.014; y 37.015..45.811; z 1.68..4.68 |
| upper button actuator | center (31.022, 3.483), diameter 3.5, z 5.48..8.98 |
| lower button actuator | center (31.022, 10.183), diameter 3.5, z 5.48..8.98 |
| J2 two pins | x center 8.158; y centers 26.866 / 29.406; z -1.32..10.34 |

`inspect_step.py` traverses original STEP solid/face/edge references and extracts actual vertices and cylindrical surface axes. `unofficial_step_geometry.json` contains original coordinates; `unofficial_step_geometry_front_coordinates.json` contains normalized coordinates. Vertex-only ranges must not be mistaken for full curved-surface bounding boxes; use cylinder centers/radii for holes and button caps. `unofficial_step_body_map.png` plots those ranges to check orientation/identification.

## Qorvo Quick Start Guide Rev B, May 2022

- Original authored document mirrored at https://resources.ampheo.com/static/datasheets/qorvo-us-inc/dwm3001cdk.pdf
- Local file: `DWM3001CDK_QSG_RevB_May2022.pdf`; rendered overview: `QSG_RevB_page2.png`.
- Page 2 identifies the upper USB as nRF52833, lower USB as J-Link, battery connector as JST SR, two buttons, LEDs, J-Link 6-pin needle socket, Raspberry Pi interface, and module-current measurement points.
- Page 3 explicitly maps J20 to nRF52833 USB and J9 to J-Link USB; both power the board. It says the board does not include a battery charger.
- Page 6 maps SW1 to module RESETn and SW2 to BT_WAKE_UP. It does not establish precise button coordinates.
- No dimensioned mechanical drawing in this guide.

## Remaining verification required for enclosure-fit use

Confirm the user's C2 board matches the layout; verify main PCB size, bore diameter/coordinates, module overhang, USB mating openings and inserted cable plug envelope, button center/height, J2 jumper height, underside protrusions, battery connector, and chosen header installation. The available sources support a review model but do not certify an exact manufacturable fit.
