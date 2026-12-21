from pathlib import Path
p=Path("README.md")
s=p.read_text(encoding='utf-8').replace('R08','R09').replace('r08','r09')
intro=s[s.index('All three cases'):s.index('**R09 changes')].strip()
s="""# DWM3001CDK C2 • R09 M3 enclosures

Use **white lids and black bases** for every enclosure. Print the two Tag-300 decks in **red** and the four anchor decks in **blue**. Use the correct part for each battery size. The STEP and 3MF files carry the colors. The STL files have the same geometry as R08. Existing parts and page 4 wire lengths still fit.

[Filament plan](Filament-plan.png) · [Print instructions](Print/By-color/Print-instructions.txt) · [R08 geometry and STEP color checks](checks/R08-compatible.json)

## Print by color

For two of each model, use the four plates below. Each run needs just one spool. Check the selected filament in your slicer before each run. The previews use representative shades.

| 3MF plate | Contents of one plate | Runs | Finished parts |
|---|---|---:|---:|
| [Black bases](Print/By-color/Black-bases-print-twice.3mf) | One per model | 2 | 6 |
| [White lids](Print/By-color/White-lids-print-twice.3mf) | One per model | 2 | 6 |
| [Blue decks](Print/By-color/Blue-decks-print-once.3mf) | Two Anchor-800 and two Anchor-2200 | 1 | 4 |
| [Red decks](Print/By-color/Red-decks-print-once.3mf) | Two Tag-300 | 1 | 2 |

The three individual case plates further down are another way to print the same parts. Choose one set of plates to avoid making duplicates. Individual STLs are available in each model folder.

## Wire retention

"""+intro+"""

The Tag-300 W3 clamp retains the approved 2.75 mm equal arms, 1.85 mm flush uprights and 3.00 mm gap. Color coding in section drawings distinguishes features. Use the filament plan for spool selection. [R07 and R09 sections](Roof-detail.png) · [Clamp lengths](Clamp-lengths.png) · [Approved STEP check](checks/W3-approval.json)

"""+s[s.index('[Interactive 3D viewer]'):]
s=s.replace('Each plate has three separate parts in millimeters.', 'Each individual case plate below contains one base, deck and lid. Dimensions are in millimeters.')
s=s.replace('The 3MF files contain geometry only.', 'The 3MF files include geometry and display colors. No printer or spool slots are assigned.')
s=s.replace('Page 4 matches R07','Page 4 matches R08').replace('checks/R07-compatible','checks/R08-compatible')
s=s.replace('Nine parts and three 3MF plates passed','Nine parts and seven 3MF plates passed, including color readback')
s=s.replace('13 jobs completed without warnings.', '17 jobs completed without warnings.')
s=s.replace('For the R07 comparison, source/verify_bevels.py, source/verify_w3.py and source/roof_detail.py use the sibling enclosures-M3-R07 folder.', 'Run source/verify_bevels.py and source/verify_w3.py with the sibling enclosures-M3-R08 folder. The historical section comparison in source/roof_detail.py uses enclosures-M3-R07. After building the viewer, run source/filament_plan.py and source/viewer-test/test_viewer.py with Playwright and Chrome.')
s=s.replace('the two-file Tag-300 update','the single-color print pack')
p.write_text(s,encoding='utf-8')
p=Path('work/register.ps1')
s=p.read_text(encoding='utf-8').replace('checks/R07-compatible.json','checks/R08-compatible.json').replace("'README.md','Preview.html'","'README.md','Filament-plan.png','Preview.html'").replace('Tag-300 W3 flush uprights and tapered pedestal | 3.00 mm W1/W2 joint','Black bases, white lids, red tag decks, blue anchor decks | Four single-color 3MF plates, three case plates')
p.write_text(s,encoding='utf-8')
