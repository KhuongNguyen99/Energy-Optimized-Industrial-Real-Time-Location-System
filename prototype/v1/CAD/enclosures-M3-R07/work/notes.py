from pathlib import Path
def read(p):return Path(p).read_text(encoding='utf-8-sig')
def write(p,s):Path(p).write_bytes(s.encode('utf-8'))
s=read("README.md").replace('R06','R07').replace('r06','r07')
s=s[:s.index('**Updating from')] + """**R07 applies the approved soft bevel to all 32 hooks.** The Tag-300 and Anchor-2200 each have ten hooks. The Anchor-800 has twelve. The six-row wire sample uses the same profiles. [Roof sections with R06 outlines](Roof-detail.png) · [Clamp lengths](Clamp-lengths.png)

**Updating from R06** — Reprint the base and deck of each case. Reuse the lid, M3 × 20 hardware and page 4 cut lengths. The wire routes, hook locations, gaps, tip openings and wire-facing curves stay the same. [File and profile checks](checks/R06-compatible.json)

""" + s[s.index('[Interactive 3D viewer]'):]
s=s.replace('## First print',"""## Clamp lengths

Measure **along the wire** from the outside end of the first hook to the far end of the second. The gap is the clear space between their facing ends. The dimensions exclude the flared support at floor level. All dimensions are in mm.

| Use | First hook | Gap | Second hook | Total |
|---|---:|---:|---:|---:|
| Battery W1/W2 on all bases | 3.0 | 5.0 | 2.5 | **10.5** |
| Standard single wire | 3.0 | 3.0 | 2.5 | **8.5** |
| Compact single wire | 1.8 | 2.5 | 1.8 | **6.1** |

W4 always uses standard pairs. W3 is standard on the 300 and compact on the 800 and 2200. W5 is standard on the 300 and 2200 and compact on the 800. For W1/W2, the 3.00 mm **joint thickness** is measured across the wire path, perpendicular to the lengths in the table.

## First print""")
s=s[:s.index('- Both hooks that retain')] + """- Every hook roof now has a continuous bevel between two tangent rounds. The two-wire profile uses radii of 0.72 mm at the crown and 0.48 mm at the upright. The shorter single-wire hooks use 0.50 mm and 0.32 mm respectively. The bevel is on the outer surface.
- Both battery hooks meet their support across **3.00 mm**. The full width continues at least 0.50 mm above wire center. The rear hook on the 2200 remains integral with the switch fence. Its outer bevel is partly hidden by the fence. No hooks moved.
""" + s[s.index('- The wire-facing curve'):]
s=s.replace('| [Housing and mounting fit]',"""| [Soft bevels](checks/R06-compatible.json) | Sampled STL outline within 0.01 mm of the nominal roof curve | 32 installed hooks and 12 sample hooks passed. Maximum sampled deviation below 0.001 mm. This checks file geometry only |
| [Housing and mounting fit]""")
s=s.replace('The optional source/root_detail.py comparison uses the sibling enclosures-M3-R05 folder.', 'Run source/clamp_lengths.py to redraw the length diagram. For the R06 comparison, source/verify_bevels.py and source/roof_detail.py use the sibling enclosures-M3-R06 folder.')
s=s.replace('The supplied source/package.py checks the archived R07 revision against its original record.', 'Run source/package.py on an intact copy to check the original R07 record and regenerate the full bundle and the base/deck STL bundle. Rebuilding the STEP files may change timestamps and hashes.')
write('README.md',s)
p='checks/plugin/README.md'
write(p,read(p).replace('R06','R07'))
p='source/package.py'
s=read(p).replace("for f,checksum in read('checks/R05-compatible.json')['unchanged_sha256'].items():assert sha(f)==checksum","""bevels=read('checks/R06-compatible.json')
for group in ('unchanged_sha256','updated_sha256'):
    for f,checksum in bevels[group].items():assert sha(f)==checksum
assert {k:len(v) for k,v in bevels['sections'].items()}=={'Tag-300':10,'Anchor-800':12,'Anchor-2200':10,'coupon':12}
assert all(max(entry['max_profile_deviation_mm'])<.01 for rows in bevels['sections'].values() for entry in rows)""")
s=s.replace("for part in ['Base']}","for part in ['Base','Deck']}").replace("R07-Bases.zip","R07-Bases-Decks.zip")
s=s.replace("for name,f in updates.items():z.write(f,arcname=name)","assert len(updates)==7\n    for name,f in updates.items():z.write(f,arcname=name)")
write(p,s)
p='work/register.ps1'
s=read(p).replace('r06','r07').replace('R06 M3 |','R07 M3 | Soft bevel B on all 32 hooks |').replace('R05-compatible','R06-compatible').replace("'Root-detail.png'","'Roof-detail.png','Clamp-lengths.png'")
s=s.replace("'Electrical/Wires.csv'","'Electrical/Wires.csv','checks/plugin/README.md','checks/plugin/windows-worker-requirements.txt','Electrical/UWB-Wiring.pdf','Electrical/bq25185-250mA.pdf'")
write(p,s)

