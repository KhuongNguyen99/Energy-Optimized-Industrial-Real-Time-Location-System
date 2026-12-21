"""Validate native projects a second time from an isolated copy of the actual archive."""
from pathlib import Path
import csv,hashlib,json,sys,os,tempfile,subprocess,zipfile
from xml.etree import ElementTree as ET
base=Path(__file__).resolve().parent.parent
rev=base/'Rev-A'
os.environ['KICAD_CONFIG_HOME']=str(base/'source'/'kiconfig')
kc=os.environ['PE_KICAD_CLI']
def run(*args):
    r=subprocess.run([str(i) for i in args],text=True,capture_output=True,errors='replace')
    if r.returncode:raise ValueError(r.stdout+r.stderr)
    return r.stdout
def sha(s):return hashlib.sha256(s).hexdigest()
def mkzip(file):
    with zipfile.ZipFile(file,mode='w',compression=zipfile.ZIP_DEFLATED,compresslevel=8) as z:
        for path in sorted(rev.rglob('*')):
            if path.is_file() and (path.suffix!='.pdf' or path.name=='UWB-Wiring.pdf'):
                z.write(path,'UWB-Wiring-Rev-A/'+path.relative_to(rev).as_posix())
# Explicit target specification from connector drawings and silkscreen.
expect={'Tag-300':['JST2','JST1','H5','H4'],'Anchor-800':['B2','B1','L2','L1'],'Anchor-2200':['B+','B-','OUT+','OUT-']}
def audit(file):
    results={}
    with tempfile.TemporaryDirectory(prefix='kicad-isolated-') as tmp:
        tmp=Path(tmp)
        with zipfile.ZipFile(file) as z:
            assert z.testzip()==None
            assert len(z.namelist())==len(set(z.namelist()))
            z.extractall(tmp)
            print('Matched archive with',len(z.namelist()),'files')
            for item in z.namelist():
                assert z.read(item)==rev.joinpath(*Path(item).parts[1:]).read_bytes()
        dest=tmp/'UWB-Wiring-Rev-A'
        rows=list(csv.DictReader((dest/'Wires.csv').read_text('utf-8-sig').splitlines()))
        assert len(rows)==15
        for code,(p,m,op,om) in expect.items():
            sch=dest/'KiCad'/code/(code+'.kicad_sch')
            erc=tmp/'erc.json'
            net=tmp/'wires.xml'
            run(kc,'sch','erc','--exit-code-violations','--severity-all','--format','json','-o',erc,sch)
            assert json.loads(erc.read_text('utf-8'))['sheets'][0]['violations']==[]
            run(kc,'sch','export','netlist','--format','kicadxml','-o',net,sch)
            nodes={n.get('name'):{t.get('ref')+'.'+t.get('pin') for t in n.findall('node')} for n in ET.parse(net).findall('nets/net')}
            assert len(nodes)==6
            for name,leads in {'/W1':{'BT1.+','A1.'+p},'/W2':{'BT1.-','A1.'+m},'/W3':{'A1.'+op,'SW1.1'},'/W4':{'SW1.2','A2.1'},'/W5':{'A1.'+om,'A2.2'}}.items():
                assert nodes[name]==leads
            assert [node for node in nodes.values() if len(node)==1]==[{'SW1.3'}]
            for state,pin in [('OFF',3),('ON',1)]:
                groups=list(nodes.values())+[{'SW1.2',f'SW1.{pin}'}]
                seen={'A1.'+op}
                while True:
                    prev=seen.copy()
                    for g in groups:
                        if seen&g:seen.update(g)
                    if seen==prev:break
                assert ('A2.1' in seen)==(state=='ON')
                assert not (seen & {'A2.2','SW1.3','A1.'+om})
            t=[r for r in rows if r['Case']==code]
            assert len(t)==5 and t[2]['End']=='SW1 ON / 1' and t[3]['Start']=='SW1 COM / 2' and t[3]['End']=='A2 J1 + / lower' and t[4]['End']=='A2 J1 - / upper'
            rec=next(r for r in json.loads((dest/'checks/summary.json').read_text('utf-8')) if r['schematic'].endswith(code+'.kicad_sch'))
            assert sha(sch.read_bytes())==rec['sha256']
            results[code]='ERC clear. Five wire pairs match. Model closes positive feed only in ON. Unused throw has no external wire.'
            print(code,results[code],flush=True)
    return results
if __name__=='__main__':
    out=base/'UWB-Wiring-Rev-A.zip'
    mkzip(out)
    audit(out)
    print(sha(out.read_bytes()),out.stat().st_size)

