from pathlib import Path
def update(p,s):Path(p).write_text(s,encoding='utf-8')
p=Path("source/sections.py")
s=p.read_text().replace('layers above shelf','layers above wire center').replace('Turn into the groove at 60° in plan','Start at 60° in plan and turn to seat')
update(p,s)
p=Path('source/package.py')
s=p.read_text()
s=s.replace("    if obj.endswith('Deck.stl') or obj.endswith('.3mf'):\n        assert len(record['sections'])==6", """    coupon=obj=='26AWG-fit.stl'
    if obj.endswith('Base.stl') or obj.endswith('.3mf') or coupon:
        assert len(record['base_sections'])==(8 if coupon else 6 if '800' in obj else 4)
        for g in record['base_sections']:
            assert (g['layer_count']==14 if g['wire']=='W3' else g['layer_count'] in (20,22))
            assert g['min_lower_crossings']>=2 and g['closest_path_to_open_side_mm']<0
    if obj.endswith('Deck.stl') or obj.endswith('.3mf') or coupon:
        assert len(record['sections'])==(4 if coupon else 6)""").replace("g['layer_count']==12 and g['min_lower_crossings']>=2","g['layer_count']==13 and g['min_lower_crossings']>=3")
s=s.replace("    assert all(abs(i['board_plane_gap']-.325)","""    base=hooks['assemblies'][k]['base_hooks']
    assert len(base)==(6 if k=='Anchor-800' else 4)
    assert all(i['deck_plane_gap']>=.375 and min(i['sizes_mm'])>=1.4 for i in base)
    assert all(i['wall_mm']==1.4 for i in read('source/scene/'+k+'/layout.json')['retainers'])
    assert min(v for n,v in wires[k]['clearance_mm'].items() if n.endswith(' / Base'))>=.26
    assert all(abs(i['board_plane_gap']-.250)""")
s=s.replace("dest=root/'UWB-Cases-R05-Wired.zip'", """assert len(hooks['base'])==4 and len(read('checks/coupon-layout.json'))==8
assert all(f['upward_lift_obstructions']==2 and min(i['conservative_gap_mm'] for i in f['stages'])>.04 for f in hooks['base'])
dest=root/'UWB-Cases-R05-Wired.zip'""")
s+="""
# Flat part names keep the three sizes distinct in a slicer's file picker.
updates={f'{k}-{part}.stl':root/'Print'/k/(part+'.stl') for k in checks for part in ['Base','Deck']}
updates['26AWG-fit.stl']=root/'Print'/'26AWG-fit.stl'
dest=root/'R05-Bases-Decks.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for name,f in updates.items():z.write(f,arcname=name)
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None and set(z.namelist())==set(updates)
    for name,path in updates.items():assert path.read_bytes()==z.read(name)
    print(dest,len(updates),'STLs verified')
"""
update(p,s)
p=Path('work/register.ps1')
update(p,p.read_text(encoding='utf-8-sig').replace("uwb-cases-r04","uwb-cases-r05").replace("R04 M3 |","R05 M3 | 1.40 mm clamp walls |").replace("'Hook-detail.png',","'Hook-detail.png','Base-sections.png','Hook-deck.png','Hook-W3.png','checks/coupon-layout.json',"))
p=Path('README.md')
s=Path('../enclosures-M3-R04/README.md').read_text(encoding='utf-8-sig')
s=s[:s.index('Each deck')].replace('R04','R05')+'''All three cases use alternating C-clamps on the **base and deck**. W1 and W2 pass under one wide pair of hooks. W3 has a separate pair, with a second pair at the bend in the 800. Two deck pairs follow W4 to J1 positive and one guides W5 to J1 negative. Adjacent hooks open on opposite sides. Each hook is integral to its printed part.

**Updating from R04** — Replace the base and deck for the thicker hooks. The existing lid, M3 × 20 bolts, nuts, enclosure size and page 4 wire lengths carry over.

[Interactive 3D viewer](Preview.html) · [Battery hooks](Hook-detail.png) · [W3 hooks](Hook-W3.png) · [Deck hooks](Hook-deck.png) · [Wire guide](Wire-guide.pdf) · [Hardware and materials](Parts.csv)

'''+s[s.index('## First print'):]
s=s.replace('It includes standard and compact C-clamps and both sizes of lower clip.', 'On the 20 × 52 mm sample, start at the shallow end. The six rows are standard deck, compact deck, 2.00 mm battery pitch, 2.54 mm battery pitch, standard W3 and compact W3.')
s=s.replace('Lay a short section of loose, unpowered wire about 60° across the gap between hooks, following their open sides. Turn the wire parallel and settle it in the groove. Check both rows.', 'Use loose, unpowered wire. Viewed from above, angle a short section across the gap between the open sides. Start about 60° from the groove for a single wire or 70° for two parallel wires. Lower between the tips and turn parallel to seat. Check all six rows.')
s=s.replace('choose **W4 C-hooks** or **W5 C-hooks**. Toggle the wire or step through the W4 pairs.', 'choose **W1/W2 C-hooks**, **W3 C-hooks**, **W4 C-hooks** or **W5 C-hooks**. Toggle the wires or step through multiple pairs.')
s=s[:s.index('![Sections through')]+'''[Sections through the battery hooks](Base-sections.png) · [Sections through the deck hooks](Hook-sections.png)

- The nominal upright wall increased from 0.85 to **1.40 mm**. The outside of each arm has a rounded shoulder and a flat crown. The inside follows the original wire channel with a 0.75 rise per mm of run, advancing 0.20 mm per layer. Rounded ends and side entry let the wire turn into place without bending the hooks apart.
- The foot measures 1.85 mm across, with a 0.45 mm radius at the root. Compact W3 feet measure 1.60 mm with a 0.20 mm radius to keep the existing 0.45 mm pack allowance per side. The 2200 rear battery hook joins the outer switch fence. Flared shelves support the hooks down to the base floor.
- Each wide pair has a 5 mm gap between the 3.0 and 2.5 mm arms. The two leads keep their connector pitch of 2.00 mm for the 300 and 800, or 2.54 mm for the 2200. The crown sits 3.03 or 3.2325 mm above the wire centerline. W3 hooks rise 2.025 mm and clear the underside of the deck by 0.375 mm.
- Standard single-wire hooks measure 3.0 and 2.5 mm along the wire with a 3.0 mm gap. Compact pairs have 1.8 mm arms with a 2.5 mm gap. The 800 and 2200 use compact W3 pairs. Only the 800 uses a compact W5 pair. The deck hooks rise 1.95 mm above the deck, leaving 0.25 mm to the board. Grooves are 2.05 mm wide and 0.94 mm deep except for the 1.05 mm deep W5 groove in the 800. A 0.64 mm recess on each open side gives the jacket room to turn.
- The M3 bosses retain their tapered roots. The three locator posts flare into the deck. The stencil lettering keeps small letter centers attached to the first layer. See [Prusa’s guidance on orientation, overhangs and extrusion width](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135).

'''+s[s.index('## Wire lengths'):]
s=s.replace('the R04 guide','the R05 guide').replace('Put W1/W2 under the retaining lips one at a time. Seat W3 in the open cradle or cradles.', 'Angle W1/W2 together across the 5 mm opening, lower them, then rotate into the channel. Fit W3 the same way through its own staggered pair or pairs. Keep slack at both ends. If a terminated lead cannot turn freely, stop and adjust component placement before fastening anything.')
s=s.replace('| R04 result |','| R05 result |').replace('minimum W4/W5 gap','minimum W1–W5 gap').replace('Smallest 0.240 mm, all three cases','Smallest 0.240 mm at deck and 0.260 mm at base in all three cases')
s=s.replace('All 18 verified. 0.325 mm clearance to the board plane. Both test pairs obstruct straight upward removal','14 base hooks and 18 deck hooks. All six sample rows permit the local turn and obstruct a straight lift at both hooks')
s=s.replace('All 18 hooks have 12 layers above the deck. Each of the first four layers has at least two extrusion crossings at midspan','13 layers for deck hooks, 14 for W3, 20 or 22 for W1/W2 above the wire center. At least three extrusion crossings through each of the four lower deck hook layers and at least two on the base')
s=s.replace('uwb-cases-r04','uwb-cases-r05').replace('the archived R04','the archived R05')
s=s.replace('a 5 mm section of loose wire at the crossover of each sample.', 'short straight pieces of 1.40 mm diameter loose wire, 5 mm on the deck and 7 mm on the base. Both battery wires turn together in the sample. The sample checks local entry geometry only.')
s=s.replace('The plugin’s unmodified assembly fit worker ran directly on Windows in an isolated environment.', 'The plugin’s unmodified assembly fit worker ran directly on Windows in an isolated environment. The worker warned that a temporary compound preview could lack color. The geometric fit checks and the supplied colored assembly are separate.')
update(p,s)

