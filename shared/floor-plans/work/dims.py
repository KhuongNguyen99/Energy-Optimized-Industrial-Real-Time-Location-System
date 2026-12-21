import json, math
from pathlib import Path
from shapely.geometry import shape,Point,box,LineString
from shapely.ops import transform
from pyproj import Transformer
folder=Path(__file__).resolve().parent
root=folder.parent
tr=Transformer.from_crs("EPSG:4326","+proj=aeqd +lat_0=32.3215631970024 +lon_0=-97.2972790290025 +datum=WGS84 +units=m", always_xy=True)
def items(name):
 return [(transform(tr.transform,shape(x['geometry'])),x['properties']) for x in json.loads((folder/(name+'.geojson')).read_text())['features']]
parcels={pr['GIS'][-5:]:g for g,pr in items('jcad') if pr['GIS'] in ('126.0830.00200','126.0830.00250')}
buildings=sorted([g for g,pr in items('buildings') if parcels['00200'].contains(g.centroid)],key=lambda g:-g.area)
def lengths(g):
 coords=list(g.minimum_rotated_rectangle.exterior.coords)
 return sorted([math.dist(a,b) for a,b in zip(coords,coords[1:3])],reverse=True)

for i,b in enumerate(buildings,1):
 print(i,[round(a,1) for a in lengths(b)],round(b.area),tuple(round(x) for x in b.centroid.coords[0]),[p for p in range(1,i) if buildings[p-1].intersects(b)])
