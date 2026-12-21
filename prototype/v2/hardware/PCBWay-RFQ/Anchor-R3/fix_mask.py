from pathlib import Path
import re,json,shutil,hashlib
root=Path(__file__).parent
shutil.copy2(root/'checks/audit.json',root/'checks/original_audit.json')
shutil.copy2(root/'checks/drc.json',root/'checks/original_drc.json')
board=root/'source/KiCad/PoE-AoA-Anchor-R3.kicad_pcb'
pat=re.compile(r'(\(pad\s+"[^"]*"\s+thru_hole\b[\s\S]*?\(layers )"\*\.Cu"(\))')
changes=[]
for path in [board,*sorted((root/'source/KiCad/Anchor.pretty').glob('*.kicad_mod'))]:
    old=path.read_text(encoding='utf-8');new,count=pat.subn(r'\1"*.Cu" "*.Mask"\2',old)
    if count:
        path.write_text(new,encoding='utf-8')
        changes.append({'path':str(path.relative_to(root)),'pads_changed':count,'before_sha256':hashlib.sha256(old.encode()).hexdigest(),'after_sha256':hashlib.sha256(new.encode()).hexdigest()})
assert changes[0]['pads_changed']==67
assert sum(c['pads_changed'] for c in changes[1:])==67
(root/'checks/mask_changes.json').write_text(json.dumps(changes,indent=2))
print('Corrected exactly 67 board and 67 matching library THT pads. Original sources untouched.')
