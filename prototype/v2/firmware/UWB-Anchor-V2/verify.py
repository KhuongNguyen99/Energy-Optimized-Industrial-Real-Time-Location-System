"""Check build provenance, image contents, firmware pins and example network plan."""
import hashlib, json, struct, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

bridge=HERE/'bridge'
manifest=json.loads((bridge/'build/manifest.json').read_text())
for name,expected in manifest['source_sha256'].items():
    assert digest(bridge/name)==expected,name
bench=json.loads((HERE/'host/bench.json').read_text())
plan=bench['cells'][0]
assert plan['reference']==1 and plan['domain']==183 and plan['channel']==5
assert len(manifest['images'])==len(plan['anchors'])==4
for item,config in zip(manifest['images'],plan['anchors']):
    p=bridge/'build'/item['file']
    assert item['anchor_id']==config['id'] and item['ipv4']==config['ip']
    assert item['collector']==bench['collector'] and item['udp_port']==47002
    assert item['mac']=='02:41:56:32:00:%02x'%config['id']
    assert digest(p)==item['sha256']
    data=p.read_bytes()
    assert len(data)==item['bytes'] and len(data)%512==0
    payload=b''
    for block in range(len(data)//512):
        raw=data[block*512:][:512]
        first,second,flags,address,n,index,total,family=struct.unpack_from('<8I',raw)
        assert (first,second)==(0x0A324655,0x9E5D5157) and raw[-4:]==bytes.fromhex('30 6f b1 0a')
        assert flags&0x2000 and family==0xe48bff59 and n<=476 and index==block and total*512==len(data)
        payload+=raw[32:32+n]
    for ip in (item['ipv4'],item['collector']):
        assert bytes(map(int,ip.split('.'))) in payload
    assert bytes.fromhex(item['mac'].replace(':','')) in payload
    print(p.name,item['ipv4'],item['mac'],'UF2 and source pass')
radio=HERE/'radio'
for role in ['reference','listener']:
    lines=(radio/'build'/f'{role}.manifest.txt').read_text().splitlines()
    assert 'domain=0xb7' in lines and 'role='+role in lines
    for line in lines:
        if '  ' not in line: continue
        expected,name=line.split('  ',1)
        if len(expected)!=64 or name.startswith('/') or name.startswith('../../'): continue
        if not (radio/name).exists() and name.endswith(('.elf','.map')): continue
        assert digest(radio/name)==expected,name
    print(role,'radio source and local hashes pass')
assert 'PSEL.TXD=27;' in (radio/'uart.c').read_text()
assert 'gpio_set_function(1, GPIO_FUNC_UART)' in (bridge/'main.c').read_text()
print('Final data pins P0.27 and GP1 pass')
