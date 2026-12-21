"""Run with Python 3.14, PE_PLUGIN and PE_KICAD_CLI. Output into a new folder."""
from pathlib import Path
from xml.etree import ElementTree as ET
import tempfile,os,sys,re,json,shutil,csv,subprocess,hashlib
from variants import variants,schedule
from sheet import draw,stroke,effect,RED,BLUE
base=Path(__file__).resolve().parent.parent
pe=Path(os.environ['PE_PLUGIN'])/'scripts/circuit.py'
cli=Path(os.environ['PE_KICAD_CLI'])
target=Path(sys.argv[1]).resolve()
target.mkdir(parents=True,exist_ok=False)
work=target/'checks'
work.mkdir()
out=target/'KiCad'
out.mkdir()
os.environ['KICAD_CONFIG_HOME']=str(base/'source'/'kiconfig')
def call(*args):
    r=subprocess.run([str(x) for x in args],text=True,capture_output=True,encoding='utf-8',errors='replace')
    if r.returncode:
        raise RuntimeError(f'{args}: {r.stdout} {r.stderr}')
    return r.stdout.strip()
def write(p,s): p.write_text(s,encoding='utf-8')
def save(p,obj): write(p,json.dumps(obj,indent=2)+'\n')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def dress(src):
    # Change line weight, label size and wire colors. All terminals and endpoints remain as authored.
    lines=[]
    for line in src.splitlines():
        if line.lstrip().startswith('(label "W'):
            code=line.split('"')[1]
            c=RED if code in ('W1','W3','W4') else BLUE
            line=re.sub(r'\(effects .*?\) \(uuid',effect(2.0,c,True,'left bottom')+' (uuid',line)
        if line.lstrip().startswith('(wire '):
            line=line.replace('(stroke (width 0) (type default))',stroke(.57,c))
        lines.append(line)
    return '\n'.join(lines)+'\n'
def export(v):
    code=v['code']
    print('Building',code,flush=True)
    fp=out/code
    proof=work/code
    proof.mkdir()
    plan=proof/'wires.json'
    with tempfile.TemporaryDirectory(prefix='uwb-wire-') as d:
        temp=Path(d)
        start=temp/'start'
        draw(v,start,plan)
        result=json.loads(call(sys.executable,'-B',pe,'wire',start/(code+'.kicad_pro'),plan,temp/'wired','--kicad',cli))
        assert result['status']=='wired'
        keys=('status','kicad_version','verified_pin_sets','schematic_before_sha256','schematic_after_sha256','erc')
        save(proof/'plugin.json',{k:result[k] for k in keys})
        src=temp/'wired/project'
        shutil.copytree(src,fp,ignore=shutil.ignore_patterns('*.kicad_prl','*.lck','*.bak','*.lock'))
    sch=fp/(code+'.kicad_sch')
    write(sch,dress(sch.read_text('utf-8')))
    report=proof/'erc.json'
    call(cli,'sch','erc','--severity-all','--exit-code-violations','--format','json','-o',report,sch)
    nfile=proof/'netlist.xml'
    call(cli,'sch','export','netlist','--format','kicadxml','-o',nfile,sch)
    net=ET.parse(nfile).getroot()
    assert len(net.findall('components/comp'))==4
    nodes={x.get('name'):{(y.get('ref'),y.get('pin')) for y in x.findall('node')} for x in net.findall('nets/net')}
    want={'/'+name:{(a,p),(b,q)} for name,a,p,b,q,*_ in schedule(v)}
    assert {m:n for m,n in nodes.items() if len(n)>1}==want, nodes
    assert {p for n in nodes.values() if len(n)==1 for p in n}=={('SW1','3')}, nodes
    assert all(v['violations']==[] for v in json.loads(report.read_text('utf-8'))['sheets'])
    call(cli,'sch','export','pdf','--exclude-pdf-property-popups','--exclude-drawing-sheet','--no-background-color','-o',proof/'plot.pdf',sch)
    assert len(list(fp.glob('*.kicad_sch')))==1
    local=fp/(code+'.kicad_prl')
    if local.is_file(): local.unlink()
    print('Confirmed',code,nodes,flush=True)
    return {'schematic':sch.relative_to(target).as_posix(),'sha256':sha(sch),
            'KiCad':result['kicad_version'],'erc_findings':0,'matched_two_terminal_nets':len(want),'isolated':'SW1.3'}
save(work/'summary.json',[export(v) for v in variants])
with open(target/'Wires.csv','w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['Case','Units','Wire per unit','Start','End','Purpose','Suggested color','Charger','Battery label'])
    for v in variants:
        for id,a,p,b,q,start,end,purpose,color in schedule(v):
            writer.writerow([v['code'],2,id,a+' '+start,b+' '+end,purpose,color,v['part'],v['model']])

