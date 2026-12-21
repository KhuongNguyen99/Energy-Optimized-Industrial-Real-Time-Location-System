# UWB power wiring | Rev A

Use **UWB-Wiring.pdf** at the bench. Pages 1–3 cover the three M3 cases, two builds of each. Page 4 shows the actual boards and switch. **Wires.csv** gives the five connections per unit. A lead supplied with a pack counts as part of the harness. Each unit has its own single cell, charger, switch and radio.

**Before connecting a battery**, verify its plug polarity, protection, 4.2 V charge limit and allowed charge current for the exact pack. A capacity marking alone does not establish a safe charging current. Check the switch's DC contact rating against the radio's peak draw. If any check fails or a rating is unknown, keep the pack disconnected. The design has been checked in KiCad. The hardware has not been powered or tested.

## Pick the matching case

| KiCad project | Battery label | Charger A1 | Feed W3 / return W5 | Charge setting to verify |
|---|---|---|---|---|
| [Tag-300](KiCad/Tag-300/Tag-300.kicad_pro) | HXJNLDC 602025, 300 mAh | Blue Adafruit 4410 | BAT / GND pads | 100 mA, leave 500 mA bridge open |
| [Anchor-800](KiCad/Anchor-800/Anchor-800.kicad_pro) | Liter Energy 802535, 800 mAh | Two-socket Adafruit 6091 | LOAD + / LOAD − | 250 mA proposed, requires setting change |
| [Anchor-2200](KiCad/Anchor-2200/Anchor-2200.kicad_pro) | KBT 103450PL, 2200 mAh | Small black V1008 | OUT+ / OUT− | 1 A marked, pack approval still needed |

### Connections shared by all three

1. Unplug every USB lead and disconnect the pack. Use the loose three-lug slide switch as SW1. The pushbuttons on the white board are unrelated. Test continuity on the loose switch. The common lug (2) connects to one end in each position. Mark the end closed to common in the desired ON position as 1. Insulate unused end 3. These numbers identify functions in this drawing.
2. Connect **W3** from the charger's positive feed to SW1 end 1. **W4** goes from SW1 common 2 to the radio's **J1 +**. **W5** runs from the charger return directly to **J1 −**. The switch breaks only the positive feed. With the harness disconnected from power, check W3 to W4 for continuity in ON and an open circuit in OFF.
3. Face the component side of the radio toward you, antenna up and USB ports on the left. J1 is the vertical pair beside the white J12 socket. Pin 1 is the lower square pad marked +. Pin 2 is the upper round ground pad. Verify against the printed signs and continuity to board ground. Leave J12 empty and keep J2 fitted. Use only this one battery input. Never feed raw USB 5 V to J1 or the module supply pins. [Qorvo guide, pages 3 and 7](https://resources.ampheo.com/static/datasheets/qorvo-us-inc/dwm3001cdk.pdf#page=3)
4. Route W4 and W5 through the lower deck opening before soldering. Provide strain relief and check underside clearance. Keep joints insulated and clear of the pouch, M3 hardware and antenna. Use a matching insulated receptacle or adapter for W1 and W2. Keep the pack intact. Check the loose pack in DC volts at a safe breakout with insulated probes. Never use continuity or current mode across a cell. Match the measured positive to W1 and the negative to W2. Verify there is no wiring short before mating the plug.
5. First check the radio feed with the CDK disconnected and the charger USB unplugged, after qualifying the pack. Verify W4 is positive relative to W5 in ON and within the board's supported single-cell range. Disconnect the pack again before making permanent connections. OFF leaves W4 floating. Do not rely on a zero volt reading to prove isolation.

## Charger details

**Tag-300.** The [4410](https://www.adafruit.com/product/4410) has one battery socket. BAT and GND on the header are already connected to that socket. No extra jumper is needed. A system load can disturb charge termination. Leave the other three header pins empty. Confirm the pictured small plug fits before use. Adafruit specifies its own packs. The photographed third-party pack and any adapter still need independent compatibility checks. [Board copper](https://github.com/adafruit/Adafruit-MicroLipo-PCB/blob/master/Adafruit%20USB%20C%20microlipo%20charger.brd)

**Anchor-800.** The pack goes to BATT. Take both radio leads from LOAD. The [Adafruit pinout guide](https://learn.adafruit.com/adafruit-bq25185-usb-dc-solar-lithium-ion-polymer-charger/pinouts) lists 500 mA by default and notes a silkscreen correction. The pictured Rev B says 1 A max. Verify the actual setting on each unit. A [retail listing for the 802535](https://www.empik.com/akumulator-li-poly-800mah-3-7v-jst-802535-inny-producent%2Cp1608341834%2Celektronika-p) gives 400 mA maximum, so do not assume 500 mA is suitable. Confirm the exact pack allows at least 250 mA. To select 250 mA on the matching 6091, remove all power, open the front IS solder link by cutting its connecting trace and bridge only the rear 250 mA current selector. Leave the 1 A and 3.65 V selectors open and VS unchanged. Have the setting verified before charging. [Adafruit board design](https://github.com/adafruit/Adafruit-bq25185-Charger-Breakout-PCB)

**Anchor-2200.** Use a matching battery receptacle on B+ and B−. With USB-C at the top, the two lower left contacts read OUT− then B−. Keep these separate. Confirm the two right contacts against the supplier pinout and verify continuity between them with no USB or pack connected. Only when confirmed as a shared positive pair can one take W1 and the other W3. [Comparable module](https://www.tinkertailor.ca/products/lithium-battery-charging-board) specifications do not establish the exact board revision. [KBT's 2200 mAh listing](https://www.kbtbattery.com/product/3-7v-2200mah-103450pl-li-polymer-battery-pack-with-protected-2-54-jst-connector/) gives a 4.2 V maximum and a discharge rating. It does not establish an allowed 1 A charge rate. If 1 A is unconfirmed, use a charger with a documented compatible current instead.

## Operating modes for this build

| Mode | SW1 | Charger USB-C | CDK USB ports |
|---|---|---|---|
| Run | ON | Unplugged | Both unplugged |
| Charge | OFF | 5 V input after the checks above | Both unplugged |
| Program or debug | OFF, pack disconnected | Unplugged | Required CDK port only |
| Service | OFF, pack disconnected | Unplugged | Both unplugged |

Use this sequence manually. There is no automatic interlock. The [CDK](https://www.qorvo.com/products/ek/DWM3001CDK) can run from either of its own USB ports even when SW1 is off. Those ports do not charge the pack. The 6091 has a power path but its USB-powered LOAD can reach 4.5 V. An explicit 4.5 V approval at the exact C2 battery port was not established. This design therefore keeps the radio off during charging on every variant.

Use protected packs, inspect them before use, and supervise charging at room temperature on a nonflammable surface. Stop if the pack becomes abnormally hot, swells or shows damage. See [pack protection](https://learn.adafruit.com/li-ion-and-lipoly-batteries/protection-circuitry) and [Health Canada charging guidance](https://www.canada.ca/en/health-canada/services/household-products/battery-safety/lithium-ion.html).

## Editing and validation

Extract the whole ZIP before opening a project in KiCad 10. Keep the local symbol library, table and drawing sheet beside the schematic. Each project stands alone. Component labels and terminal numbers refer to external connections. Each numbered wire is a physical harness segment. Copper inside the modules, USB cables and cell protection electronics are outside this model. The connector pins are passive. Each project includes editable symbols and wires. After editing a connection, update the separate text table and repeat the checks.

The Physical Engineering plugin drew the five nets for each unit. KiCad 10.0.9 exported and checked the final schematics after wire styling. The checks folder contains the exported XML netlists, ERC results, wire plans and verification summaries. The plugin record identifies the earlier wire geometry before styling. The final schematic hashes are in checks/summary.json. ERC covers schematic connectivity. It cannot establish actual plug orientation, charge settings, switch duty, installed protection, temperature rise or mechanical fit.
