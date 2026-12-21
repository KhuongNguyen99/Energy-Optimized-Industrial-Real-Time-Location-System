"""Validate the actual Studio export against R11. Check G-code marking paths on each device."""
from make import *
from scipy.spatial import cKDTree
from collections import defaultdict
from shapely import Polygon, LineString, union_all, linestrings, buffer
from functools import lru_cache
import shutil
parts=lru_cache(None)(parts)
def settings(node):
 return {m.get('key'):m.get('value') for m in node.findall('metadata') if m.get('key')}
def shift(node):
 x=np.fromstring(node.get('transform'),sep=' ')
 assert np.allclose(x[:9],np.eye(3).flatten())
 return x[9:]
def read3mf(path,inputs):
 items=[]
 with zipfile.ZipFile(path) as z:
  assert not z.testzip()
  assert not any(s.endswith('.gcode') for s in z.namelist())
  d=json.loads(z.read('Metadata/project_settings.config'))
  assert d['printer_settings_id']=='Bambu Lab H2D 0.4 nozzle' and d['nozzle_diameter']==['0.4','0.4']
  assert d['filament_colour']==['#FFFFFF','#000000'] and d['filament_map']==['1','2'] and d['filament_map_mode']=='Manual'
  assert d['initial_layer_print_height']==d['layer_height']=='0.15'
  cfg=ET.fromstring(z.read('Metadata/model_settings.config'))
  plc=settings(cfg.find('plate'))
  assert plc['filament_maps']=='1 2' and plc['first_layer_print_sequence']=='2 1'
  root=ET.fromstring(z.read('3D/3dmodel.model'))
  assert root.get('unit')=='millimeter'
  build=root.findall('{*}build/{*}item')
  assert len(build)==len(inputs)
  for j,(item,i) in enumerate(zip(build,inputs)):
   oid=item.get('objectid')
   printpos=shift(item)
   assert np.allclose(printpos,position(j,len(inputs),i),atol=1.e-4,rtol=0)
   model=root.find(f'{{*}}resources/{{*}}object[@id="{oid}"]')
   cc=cfg.find(f'object[@id="{oid}"]')
   assert settings(cc)['name'].startswith(names[i])
   groups=model.findall('{*}components/{*}component')
   assert len(groups)==3
   meshes=[]
   errors=[]
   for k,(ref,target) in enumerate(zip(groups,parts(i))):
    id=ref.get('objectid')
    pm=settings(cc.find(f'part[@id="{id}"]'))
    assert pm['extruder']==['1','2','2'][k]
    rootpart=ET.fromstring(z.read(ref.get('{'+prod+'}path').lstrip('/')))
    node=rootpart.find(f'{{*}}resources/{{*}}object[@id="{id}"]/{{*}}mesh')
    pts=np.asarray([[float(v.get(p)) for p in 'xyz'] for v in node.find('{*}vertices')])+shift(ref)
    tri=np.asarray([[int(f.get(p)) for p in ['v1','v2','v3']] for f in node.find('{*}triangles')])
    mesh=trimesh.Trimesh(pts,tri,process=False)
    assert mesh.is_volume and len(mesh.faces)==len(target.faces)
    err,idx=cKDTree(target.vertices).query(pts)
    assert err.max()<0.0001 and len(np.unique(idx))==len(target.vertices)
    assert set(map(tuple,np.sort(idx[tri],axis=1)))==set(map(tuple,np.sort(target.faces,axis=1)))
    errors.append(round(float(err.max()),8))
    meshes.append(mesh)
   info=dict(name=names[i],mark=labels[i],xy_mm=printpos[:2].round(4).tolist(),max_vertex_change_mm=max(errors),size_mm=meshes[0].extents.round(4).tolist(),inlay_mm3=[round(float(m.volume),5) for m in meshes[1:]])
   items.append((info,meshes))
 return items
def toolpaths(g,items):
 # Collect positive extrusions for each object's black tool. Omit purge and wipe travel.
 chunks=g.split('; CHANGE_LAYER')
 assert len(chunks)==112
 tool=None
 allpaths=defaultdict(list)
 for layer,section in enumerate(chunks[:5]):
  obj=None; w=0.45
  for line in section.splitlines():
   if line.startswith(('T0 ','T1 ')):tool=int(line[1])
   if len(items)==1 and line.startswith('; OBJECT_ID: 1'):obj=0
   if line.startswith('; start printing object,'):obj=int(line.rsplit(' ',1)[-1])-1
   if line.startswith(('; stop printing object,','; FEATURE: Prime tower')):obj=None
   if line.startswith('; LINE_WIDTH:'):w=float(line.split(':')[1])
   if tool!=1 or obj is None:continue
   if not line.startswith(('G0 ','G1 ','G2 ','G3 ')):continue
   move={k:float(s) for k,s in re.findall(r'([XYE])(-?[.\d]+)',line.split(';')[0])}
   if not ('X' in move or 'Y' in move):continue
   pt=np.array([move.get('X',0),move.get('Y',0)])-items[obj][0]['xy_mm']
   if move.get('E',0)>0:
    assert 'X' in move and 'Y' in move and line.startswith('G1 ') and 1<=layer<=3
    allpaths[(obj,layer)].append((last,pt,w))
   last=pt
 return allpaths
def verify(job):
 folder=here/job
 path=folder/(job+'.3mf')
 items=read3mf(path,jobs[job])
 res=json.loads((folder/'result.json').read_bytes())
 assert res['return_code']==0
 plate=res['sliced_plates'][0]
 assert not plate['warning_message'] and len(plate['objects'])==len(items)
 with zipfile.ZipFile(folder/'sliced.3mf') as z:
  sl=ET.fromstring(z.read('Metadata/slice_info.config')).find('plate')
  p=settings(sl)
  assert p['outside']=='false' and p['filament_maps']=='1 2' and p['support_used']=='false'
  assert [(a.get('id'),a.get('color'),a.get('group_id')) for a in sl.findall('filament')]==[('1','#FFFFFF','0'),('2','#000000','1')]
  assert [(a.get('filament_list'),a.get('layer_ranges')) for a in sl.findall('layer_filament_lists/layer_filament_list')]==[('0 1','0 2'),('0','3 110')]
  g=z.read('Metadata/plate_1.gcode').decode()
  assert '; filament_map = 1,2' in g and '; first_layer_print_sequence = 2,1' in g
  paths=toolpaths(g,items)
 for j,(info,vols) in enumerate(items):
  info['black_layers']=[]
  for layer in [1,2,3]:
   # Project the actual cavity floor triangles at or beyond this layer's center.
   facets=np.vstack([m.triangles for m in vols[1:]])
   floors=facets[(np.ptp(facets[:,:,2],axis=1)<1e-6)&(facets[:,:,2].min(axis=1)>(layer-.5)*.15)]
   footprint=union_all([Polygon(t[:,:2]) for t in floors])
   tracks=paths[(j,layer)]
   assert len(tracks)>0
   endpoints=np.array([[x,y] for x,y,w in tracks])
   lines=linestrings(endpoints)
   printed=union_all(buffer(lines,np.array([w/2 for x,y,w in tracks]),quad_segs=3))
   strokes=list(footprint.geoms)
   pct=[printed.intersection(a).area/a.area for a in strokes]
   assert len(strokes)==len(info['mark'])-1+5-2*(layer==3)
   # Every modeled counter must remain inside a closed loop of positive
   # black extrusion. Ignore pinholes between adjacent toolpaths.
   counters=[Polygon(h) for a in strokes for h in a.interiors]
   loops=[Polygon(h) for a in printed.geoms for h in a.interiors if Polygon(h).area>1.0]
   expected={'Tag-300':(2,2,1),'Anchor-800':(5,5,3),'Anchor-2200':(3,3,2)}[info['name']][layer-1]
   assert len(counters)==expected==len(loops),(info['name'],layer,expected,len(counters),len(loops))
   for hole in counters:
    assert any(loop.contains(hole.centroid) and loop.intersection(hole).area>0.9*hole.area for loop in loops)
   outside=printed.difference(footprint.buffer(.15)).area
   print(info['name'],layer,len(strokes),round(min(pct)*100,1),round(outside,4),flush=True)
   assert min(pct)>.74 and outside<.025
   info['black_layers'].append(dict(layer=layer,distinct_shapes=len(strokes),closed_loops=len(loops),lowest_covered_percent=round(min(pct)*100,1),outside_0_15_mm_margin_mm2=round(outside,5)))
 dest=out if len(items)>1 else out/'Individual'
 dest.mkdir(exist_ok=True)
 final=dest/path.name
 shutil.copyfile(path,final)
 assert path.read_bytes()==final.read_bytes()
 return dict(project=str(final.relative_to(out)),sha256=hashlib.sha256(final.read_bytes()).hexdigest(),estimated_minutes=round(plate['total_predication']/60,1),filament_g=[round(m['total_used_g'],3) for m in plate['filaments']],slice_warning=plate['warning_message'],nozzles_mm=[0.4,0.4],filament_map=[1,2],white_layers=[1,111],black_layers=[1,3],parts=[info for info,_ in items])
if __name__=='__main__':
 result=[verify(job) for job in jobs]
 (here/'verified.json').write_text(json.dumps(result,indent=2))

