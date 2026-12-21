from pathlib import Path
p=Path('source/package.py')
s=p.read_text(encoding='utf-8-sig')
s=s.replace('for k in checks:',"""inspected=read('checks/plugin/verified/report.json')
assert inspected['status']=='pass' and len(inspected['inputs'])==7
sha=lambda path:hashlib.sha256((root/path).read_bytes()).hexdigest()
for item in inspected['inputs']:
    name=Path(item['path'].replace(chr(92),'/')).name
    assert sha('CAD/'+name)==sha('checks/plugin/verified/inputs/'+name)==item['sha256']
hooks=read('checks/hook-check.json')
assert hooks['draft_sha256']==sha('inputs/Alternating-hooks-test.step')
assert hooks['sample_sha256']==sha('CAD/26AWG-fit.step')
sliced=read('checks/slice-check.json')['files']
assert len(sliced)==13
for obj,record in sliced.items():
    assert sha('Print/'+obj)==record['input_sha256'] and record['warnings']==[]
    if obj.endswith('Deck.stl') or obj.endswith('.3mf'):
        assert len(record['sections'])==6
        assert all(g['layer_count']==12 and g['min_lower_crossings']>=2 and g['closest_path_to_open_side_mm']<0 for g in record['sections'])
for k in checks:
    assert hooks['assemblies'][k]['step_sha256']==sha('CAD/'+k+'.step')
    assert len(hooks['assemblies'][k]['hooks'])==6
    assert all(abs(i['board_plane_gap']-.325)<1e-5 for i in hooks['assemblies'][k]['hooks'])
    assert min(v for n,v in wires[k]['clearance_mm'].items() if n.split(' / ')[1] in ('Base','Deck','Lid'))>=.24
    assert read('source/scene/'+k+'/layout.json')['revision']=='R04-M3'""")
s=s.replace("    for f in sorted(root.rglob('*')):", """    def files(folder):
        for item in sorted(folder.iterdir()):
            if item.name in ('work','__pycache__'):continue
            if item.is_dir():yield from files(item)
            else:yield item
    for f in files(root):""")
p.write_text(s,encoding='utf8')

