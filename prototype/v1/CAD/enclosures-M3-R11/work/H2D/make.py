"""R11 H2D print add-on. Rebuild from the original three print-oriented lid STLs.
Run profiles.py first with installed Bambu Studio. No live printer calls.
"""
from pathlib import Path
import json, uuid, hashlib, sys, zipfile, re
import xml.etree.ElementTree as ET
import trimesh, numpy as np, manifold3d as man
from profiles import run
here=Path(__file__).resolve().parent
project=here.parents[1]
out=project/'Print'/'H2D'
names=['Tag-300','Anchor-800','Anchor-2200']
labels=['T 300','A 800','A 2200']
jobs={'R11-H2D-Three-lids':[0,1,2], 'R11-H2D-Six-lids':[0,1,2]*2} | {'R11-H2D-'+n:[i] for i,n in enumerate(names)}
matrix='1 0 0 0 1 0 0 0 1 '
ns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
prod='http://schemas.microsoft.com/3dmanufacturing/production/2015/06'
header='<?xml version="1.0" encoding="UTF-8"?>\n'
tag=f'<model unit="millimeter" xml:lang="en-US" xmlns="{ns}" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="{prod}" requiredextensions="p">\n'
def uid(*keys):return str(uuid.uuid5(uuid.NAMESPACE_URL,'uwb/r11/h2d/'+('/'.join(map(str,keys)))))
def mon(mesh):
 s=man.Manifold(man.Mesh(np.array(mesh.vertices,dtype=np.float32),np.array(mesh.faces,dtype=np.uint32)))
 assert s.status()==man.Error.NoError and mesh.is_volume and not s.is_empty()
 return s
def mesh_from_tri(t):
 return trimesh.Trimesh(t.reshape(-1,3),np.arange(t.size//3).reshape(-1,3))
def complete_names(i,volumes):
 # The single-color STL keeps stencil ties. Only exchange the material
 # in those ties for the H2D project, preserving the original recess depths.
 lid,wireless,letters=volumes
 glyphs=sorted(letters.split(),key=lambda m:m.bounds[0,0])
 inserts=[]
 for ch,src in zip(labels[i].replace(' ',''),glyphs,strict=True):
  x,y,z=map(np.unique,src.vertices.T)
  strips=[]
  if ch in '0A': strips=[(x[2],x[3],y[0],y[1])]
  if ch=='8': strips=[(x[2],x[3],y[2],y[3]),(x[0],x[1],y[6],y[7])]
  for a,b,c,d in strips:
   assert sorted(np.round([b-a,d-c],4))==[.9,.98]
   inserts.append(man.Manifold.cube((b-a,d-c,z[-1])).translate((a,c,0)))
 assert len(inserts)==[2,5,3][i]
 ties=man.Manifold.batch_boolean(inserts,man.OpType.Add)
 base,black=mon(lid),mon(letters)
 assert (ties-base).volume()<1e-7 and abs((ties^black).volume())<1e-7
 def mesh(s):
  m=s.to_mesh()
  return trimesh.Trimesh(m.vert_properties[:,:3],m.tri_verts,process=False)
 shell=mesh(base-ties)
 ink=mesh(black+ties)
 assert shell.is_volume and ink.is_volume and len(ink.split())==len(glyphs)
 assert np.array_equal(shell.bounds,lid.bounds) and np.array_equal(ink.bounds,letters.bounds)
 assert abs((mon(shell)^mon(ink)).volume())<1e-6
 assert abs(lid.volume+letters.volume-shell.volume-ink.volume)<1e-5
 assert all(s.euler_number==2-2*({'A':1,'0':1,'8':2}.get(ch,0)) for ch,s in zip(labels[i].replace(' ',''),sorted(ink.split(),key=lambda m:m.bounds[0,0]),strict=True))
 return [shell,wireless,ink]

def parts(i):
 p=project/'Print'/names[i]/'Lid.stl'
 lid=trimesh.load(p)
 lid.vertices[np.abs(lid.vertices)<1e-7]=0
 t=lid.triangles
 z=t[:,:,2]
 roof=np.isclose(z.max(axis=1),.3)|np.isclose(z.max(axis=1),.45)
 result=[lid]
 combined=np.zeros(len(t),bool)
 lidshell=mon(lid)
 caps=[]
 for symbol in [True,False]:
  mask=roof & (t[:,:,0].min(axis=1)>12)&(t[:,:,0].max(axis=1)<42)&(t[:,:,1].min(axis=1)>(15 if symbol else 55))&(t[:,:,1].max(axis=1)<(29 if symbol else 62))
  combined|=mask
  pocket=t[mask]
  # Duplicate only the actual recessed walls and floors, with opposite winding.
  # Close the exposed side at the original build plane using projected floor triangles.
  cap=pocket[pocket[:,:,2].min(axis=1)>.25].copy()
  assert (np.ptp(cap[:,:,2],axis=1)<1e-6).all()
  cap[:,:,2]=0
  caps.append(cap)
  part=mesh_from_tri(np.vstack([pocket[:,::-1],cap]))
  assert len(part.split(only_watertight=True))==(5 if symbol else len(labels[i])-1)
  fill=mon(part)
  assert abs((fill ^ lidshell).volume()) < 1e-6
  result.append(part)
 assert np.array_equal(roof & (np.ptp(z,axis=1)<1e-6),combined & (np.ptp(z,axis=1)<1e-6))
 closed=mesh_from_tri(np.vstack([t[~combined],*caps]))
 assert len(mon(closed).decompose())==1
 assert np.allclose(lid.bounds,closed.bounds)
 assert abs(closed.volume-sum(s.volume for s in result))<1e-5
 return complete_names(i,result)
def meta(obj,k,v):
 ET.SubElement(obj,'metadata',key=k,value=str(v))
def xmlmesh(mesh,oid):
 lines=[f'<object id="{oid}" p:UUID="{uid(oid,"volume")}" type="model"><mesh><vertices>']
 lines.extend('<vertex x="%.10g" y="%.10g" z="%.10g"/>'%tuple(v) for v in mesh.vertices)
 lines.append('</vertices><triangles>')
 lines.extend('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(f) for f in mesh.faces)
 lines.append('</triangles></mesh></object>')
 return '\n'.join(lines)
def position(j,count,i):
 xc=175 if count==1 else (102,175,248)[j%3]
 yc=148 if count<=3 else (104,197)[j//3]
 return (xc-31.35,yc-[74.8,82.7,79.2][i]/2,0)
def generate(job):
 work=here/job
 work.mkdir(exist_ok=True)
 inputs=jobs[job]
 with zipfile.ZipFile(here/'profiles/template.3mf') as template:
  settings=json.loads(template.read('Metadata/project_settings.config'))
  initial={n:template.read(n) for n in ['[Content_Types].xml','Metadata/slice_info.config']}
  initial['_rels/.rels']=re.sub('<Relationship Target="/Metadata/.*?/>','',template.read('_rels/.rels').decode())
 settings.update(curr_bed_type='Textured PEI Plate',filament_colour=['#FFFFFF','#000000'],
   filament_map=['1','2'],filament_map_mode='Manual',first_layer_print_sequence=['2','1'],
   extruder_nozzle_count=['1','1'],extruder_nozzle_volume_type=['Standard','Standard'],extruder_nozzle_diameter=['0.4','0.4'],
   filament_map_2=['0','1'],filament_nozzle_map=['0','1'],filament_volume_map=['0','0'],
   extruder_nozzle_stats=['',''],extruder_nozzle_slot=['0','0'],
   wipe_tower_x=['143'],wipe_tower_y=['259' if len(inputs)>3 else '215'],
   outer_wall_line_width='0.45',internal_solid_infill_line_width='0.45',top_surface_line_width='0.45',
   initial_layer_infill_line_width='0.45',wall_generator='arachne',initial_layer_speed=['25']*7,
   initial_layer_infill_speed=['55']*7)
 # Register the process overrides so the desktop importer keeps them.
 custom=['layer_height','initial_layer_print_height','line_width','initial_layer_line_width','outer_wall_line_width','internal_solid_infill_line_width','top_surface_line_width','initial_layer_infill_line_width','wall_loops','top_shell_layers','bottom_shell_layers','brim_type','sparse_infill_density','wall_generator','initial_layer_speed','initial_layer_infill_speed']
 settings['different_settings_to_system']=[';'.join(custom),'','','']
 initial['Metadata/project_settings.config']=json.dumps(settings,indent=2)
 cfg=ET.Element('config')
 main=[header,tag,'<metadata name="Application">BambuStudio-'+settings['version']+'</metadata>', '<metadata name="BambuStudio:3mfVersion">1</metadata>',f'<metadata name="Title">{job}</metadata>','<resources>']
 rel=[header,'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
 build=[f'<build p:UUID="{uid("build")}">']
 allparts={i:parts(i) for i in set(inputs)}
 for j,i in enumerate(inputs):
  volumes=allparts[i]
  oid=(j+1)*4
  label=names[i]+('  '+str(j//3+1) if len(inputs)>3 else '')
  item=ET.SubElement(cfg,'object',id=str(oid))
  meta(item,'name',label+' lid')
  meta(item,'extruder',1)
  ET.SubElement(item,'metadata',face_count=str(sum(len(p.faces) for p in volumes)))
  relpath=f'3D/Objects/object_{j+1}.model'
  rel.append(f'<Relationship Target="/{relpath}" Id="rel-{j+1}" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>')
  group=[header,tag,'<metadata name="BambuStudio:3mfVersion">1</metadata>','<resources>']
  main.append(f'<object id="{oid}" p:UUID="{uid(oid,"object")}" type="model"><components>')
  for k,(mesh,partname,fil) in enumerate(zip(volumes,['White lid','Black wireless symbol','Black name '+labels[i]],[1,2,2])):
   mid=oid-3+k
   group.append(xmlmesh(mesh,mid))
   main.append(f'<component p:path="/{relpath}" objectid="{mid}" p:UUID="{uid(mid,"component")}" transform="{matrix}0 0 0"/>')
   part=ET.SubElement(item,'part',id=str(mid),subtype='normal_part',uuid=uid(mid,'part'))
   meta(part,'name',partname)
   meta(part,'matrix','1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1')
   meta(part,'extruder',fil)
   ET.SubElement(part,'mesh_stat',face_count=str(len(mesh.faces)),edges_fixed='0',degenerate_facets='0',facets_removed='0',facets_reversed='0',backwards_edges='0')
  main.append('</components></object>')
  initial[relpath]='\n'.join(group+['</resources><build/></model>'])
  xyz=' '.join(map(str,position(j,len(inputs),i)))
  build.append(f'<item objectid="{oid}" p:UUID="{uid(oid,"item")}" transform="{matrix}{xyz}" printable="1"/>')
 plate=ET.SubElement(cfg,'plate')
 for key,val in [('plater_id',1),('plater_name','R11  |  White lids + black markings'),('locked','false'),('first_layer_print_sequence','2 1'),('filament_map_mode','Manual'),('filament_maps','1 2')]:meta(plate,key,val)
 for j in range(len(inputs)):
  instance=ET.SubElement(plate,'model_instance')
  meta(instance,'object_id',4*(j+1));meta(instance,'instance_id',0);meta(instance,'identify_id',j+1)
 ET.SubElement(cfg,'assemble')
 initial['Metadata/model_settings.config']=header+ET.tostring(cfg,encoding='unicode')
 initial['3D/3dmodel.model']='\n'.join(main+['</resources>']+build+['</build></model>'])
 initial['3D/_rels/3dmodel.model.rels']='\n'.join(rel+['</Relationships>'])
 with zipfile.ZipFile(work/'input.3mf','w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
  for path,blob in initial.items():z.writestr(path,blob)
 return work
if __name__=='__main__':
 for job in sys.argv[1:] or list(jobs):
  folder=generate(job)
  assert run(['--arrange','0','--export-3mf','project.3mf','input.3mf'],folder)==0
  # Retain Studio's build-plate thumbnails, and give the plate a clear name.
  with zipfile.ZipFile(folder/'project.3mf') as z,zipfile.ZipFile(folder/(job+'.3mf'),'w',zipfile.ZIP_DEFLATED,compresslevel=6) as dst:
   for fn in z.namelist():
    b=z.read(fn)
    if fn=='Metadata/model_settings.config':
     b=b.replace(b'key="plater_name" value=""',b'key="plater_name" value="R11 - White lids with closed black lettering"')
     b=b.replace(b'value="input.3mf"',b'value="'+job.encode()+b'.3mf"')
    dst.writestr(fn,b)
  assert run(['--arrange','0','--slice','1','--export-3mf','sliced.3mf',job+'.3mf'],folder)==0

