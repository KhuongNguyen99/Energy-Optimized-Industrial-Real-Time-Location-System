# v1 CAD and printing

[Prototype overview](../README.md) · [Assembly guide](../docs/Build.md)

For the **Anchor-2200**, use the [R12 charger-retaining base](enclosures-M3-R12/README.md) with the R11 keeper, deck and lid. [Print the replacement base](enclosures-M3-R12/Print/Anchor-2200-R12-Base.3mf) or [try the fit sample](enclosures-M3-R12/Print/Anchor-2200-R12-Fit-Sample.stl). The older multi-base plates and viewers still show the R11 charger pocket.

Use **[enclosures-M3-R11](enclosures-M3-R11/README.md)** for the remaining parts. Open the [R11 interactive preview](enclosures-M3-R11/Preview.html) or the [standalone viewer](UWB-R11-Share/UWB-Enclosures-R11.html).

| Task | Files |
|---|---|
| Inspect the mechanical parts | [STEP models](enclosures-M3-R11/CAD/) · [parts list](enclosures-M3-R11/Parts.csv) |
| Print bases and decks | [Device folders](enclosures-M3-R11/Print/) |
| Print two-color lids on the H2D | [3MF projects](enclosures-M3-R11/Print/H2D/) · [print instructions](enclosures-M3-R11/Print/H2D/Print%20instructions.txt) |
| Set black lettering and symbols manually | [Separate STLs](enclosures-M3-R11/Print/H2D-STL/) · [Bambu Studio steps](enclosures-M3-R11/Print/H2D-STL/Bambu%20Studio.txt) |
| Inspect a manual plate | [Deck and keeper 3MF](Deck-Keeper-H2D-manual.3mf). The exact source revision is unconfirmed. |
| Rebuild or review a fit | [Generator sources](enclosures-M3-R11/source/) · [checks](enclosures-M3-R11/checks/) · [component inputs](component-review/inputs/) |

## Revision history

[enclosures](enclosures/) is R01 and [enclosures-M3](enclosures-M3/) is R02. The R03–R10 directories carry earlier designs. The R09–R11 share directories contain standalone HTML exports. The C-clip, C-clamp and W3 directories contain fit studies. The generators read previous revisions and the component models by sibling folder name, so these directories stay together. The original release packages remain inside each revision.

Use each revision's own source and instructions. Old generated reports and embedded Python environments may record the previous absolute path. Recreate an embedded environment from the corresponding requirements if you need to regenerate those outputs.
