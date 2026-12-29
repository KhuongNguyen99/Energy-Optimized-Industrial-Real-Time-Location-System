"""Generate bench and five-domain examples offline."""
import csv
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent


def site(count):
    cells=[]
    for n in range(count):
        ids=range(4*n+1,4*n+5)
        nodes=[dict(id=i,ip=f"192.168.42.{i+10}",xyz_m=None,bias_m=None) for i in ids]
        cells.append(dict(domain=0xb7+n,reference=ids.start,channel=5,anchors=nodes))
    return dict(collector='192.168.42.2',cells=cells)


if __name__=='__main__':
    for n,name in [(1,'bench'),(5,'facility-example')]:
        cfg=site(n)
        (ROOT/(name+'.json')).write_text(json.dumps(cfg,indent=2)+'\n')
    with (ROOT/'addresses.csv').open('w',newline='') as stream:
        out=csv.writer(stream)
        out.writerow(['Anchor','Domain','CDK role','Bridge IPv4 /24','Bridge MAC','Collector','UDP port'])
        for c in cfg['cells']:
            for a in c['anchors']:
                i=a['id']
                out.writerow([i,hex(c['domain']),'reference' if i==c['reference'] else 'listener',
                              a['ip'],f'02:41:56:32:00:{i:02x}',cfg['collector'],47002])
