import json,subprocess,os,sys
from pathlib import Path
root=Path('C:/Program Files/Bambu Studio')
profiles=root/'resources/profiles/BBL'
printer='Bambu Lab H2D 0.4 nozzle'
material='Generic PLA @BBL H2D'
process='0.16mm Standard @BBL H2D'
def parse(p):
 return json.loads(p.read_bytes())
def flatten(kind,name):
 d=parse(next((profiles/kind).rglob(name+'.json')))
 if 'inherits' in d:
  d=flatten(kind,d.pop('inherits')) | d
 return d
def run(bsargs,folder):
 folder=Path(folder).resolve();folder.mkdir(exist_ok=True)
 args=[str(root/'bambu-studio.exe'),*bsargs]
 print(args,flush=True)
 p=subprocess.run(args,cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=0x8000000,timeout=240)
 (folder/'log.txt').write_bytes(p.stdout)
 print(p.returncode,p.stdout[-1200:],flush=True)
 if (folder/'result.json').exists():print((folder/'result.json').read_text()[:1600])
 return p.returncode
def build():
 for kind,name,fn in [('machine',printer,'printer'),('process',process,'process'),('filament',material,'filament')]:
  d=flatten(kind,name)
  if kind=='machine':
   for t in sorted((profiles/kind).glob(printer+' template *.json')):
    d.update({k:v for k,v in parse(t).items() if k.endswith('gcode')})
   d['printer_settings_id']=printer
  if kind=='process':
   d['print_settings_id']=process
   d.update(layer_height='0.15',initial_layer_print_height='0.15',wall_loops='4',sparse_infill_density='25%',top_shell_layers='6',bottom_shell_layers='6',line_width='0.45',initial_layer_line_width='0.45',enable_support='0',brim_type='no_brim')
  if kind=='filament':
   d['filament_settings_id']=[material]
   d['filament_colour']=['#FFFFFF']
   Path('black.json').write_text(json.dumps(d|{'filament_colour':['#000000']},indent=2))
  Path(fn+'.json').write_text(json.dumps(d,indent=2))
if __name__=='__main__':
 build()
 run(['--load-settings','../printer.json;../process.json','--load-filaments','../filament.json;../black.json','--export-3mf','template.3mf','../../../Print/Tag-300/Lid.stl'],'profiles')
