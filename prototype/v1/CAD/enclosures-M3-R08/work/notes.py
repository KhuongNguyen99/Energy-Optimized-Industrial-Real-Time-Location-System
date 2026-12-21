from pathlib import Path
def edit(src):
    p=Path(src)
    s=p.read_text(encoding='utf-8-sig').replace('R07','R08').replace('r07','r08').replace('R06','R07')
    if src=='work/register.ps1':
        s=s.replace('Soft bevel B on all 32 hooks','Tag-300 W3 flush uprights and tapered pedestal').replace("$files=@(","$files=@('inputs/Approved-W3.step',").replace("$results=@(","$results=@('checks/W3-approval.json',")
    if src=='README.md':
        a=s.index('**R08 applies')
        b=s.index('[Interactive 3D viewer]')
        s=s[:a]+"""**R08 changes the Tag-300 W3 clamp between the switch and charger.** Its two 2.75 mm hooks meet the tapered support with 1.85 mm thick uprights. The 3.00 mm gap now sits at the center of the original 8.50 mm span. The rounded corners and soft bevel follow the approved sample. [Installed view](Hook-W3.png) · [R07 and R08 sections](Roof-detail.png) · [Clamp lengths](Clamp-lengths.png)

**Updating from R07** — Reprint only the [Tag-300 base](Print/Tag-300/Base.stl) for each tag. Row five of the [optional fit sample](Print/26AWG-fit.stl) also changed. Reuse both anchor cases, all decks and lids, M3 × 20 hardware and page 4 cut lengths. The remaining 30 hooks and all wire routes are unchanged. [File and profile checks](checks/R07-compatible.json) · [Comparison with the approved STEP](checks/W3-approval.json)

"""+s[b:]
        s=s.replace('| Standard single wire |','| Tag-300 W3 on base | 2.75 | 3.0 | 2.75 | **8.5** |\n| Standard deck wire |')
        s=s.replace('W3 is standard on the 300','W3 has equal 2.75 mm arms on the 300').replace('and compact on the 800 and 2200.','and compact arms on the 800 and 2200.')
        s=s.replace('standard W3 and compact W3','Tag-300 W3 and compact W3')
        s=s.replace('Every hook roof now has','Every hook roof has').replace('The shorter single-wire hooks use 0.50 mm and 0.32 mm respectively.', 'Tag-300 W3 uses 0.55 mm and 0.39 mm. The other single-wire hooks use 0.50 mm and 0.32 mm.')
        s=s.replace('No hooks moved.', 'Both battery hook positions are unchanged.')
        s=s.replace('The wire-facing curve, rounded tips and 5 mm gap stay in the same positions.', 'The inner profile and nose radius are unchanged.')
        s=s.replace('Single-wire hooks keep their 1.40 mm uprights. Standard W3 and deck feet measure 1.85 mm.', 'Tag-300 W3 has 1.85 mm uprights flush with both feet and 0.88 mm rounds on the tapered support. The other single-wire uprights remain 1.40 mm thick. Deck feet measure 1.85 mm.')
        s=s.replace('Standard single-wire hooks measure', 'Standard deck hooks measure')
        s=s.replace('| [Soft bevels]', '| [Tag-300 W3](checks/W3-approval.json) | Compare base and fit sample row five with the approved STEP above the floor | No solid volume added or missing in either comparison. Page 4 matches R07 after revision relabeling |\\n| [Soft bevels]'.replace('\\n','\n'))
        s=s.replace('W3 and deck hooks have at least three','Both Tag-300 W3 uprights also have four in the base, 3MF and sample. The other W3 and deck hooks have at least three')
        s=s.replace('source/verify_bevels.py and source/roof_detail.py','source/verify_bevels.py, source/verify_w3.py and source/roof_detail.py')
        s=s.replace('the full bundle and the base/deck STL bundle','the full bundle and the two-file Tag-300 update')
    p.write_text(s,encoding='utf-8')
for filename in ('README.md','checks/plugin/README.md','work/register.ps1'):
    edit(filename)
