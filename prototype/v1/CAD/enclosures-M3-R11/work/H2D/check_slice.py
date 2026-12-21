from profiles import *
from zipfile import ZipFile,ZIP_DEFLATED
import re
def test(id,changes,source='R11-H2D-Three-lids/project.3mf',plates=None):
 d=Path('test'+str(id))
 d.mkdir(exist_ok=True)
 with ZipFile(source) as z,ZipFile(d/'temp.3mf','w',ZIP_DEFLATED) as save:
  for n in z.namelist():
   s=z.read(n)
   if n=='Metadata/project_settings.config':
    j=json.loads(s)
    j.update(changes)
    s=json.dumps(j,indent=2)
   if n=='Metadata/model_settings.config' and plates:s=plates(s.decode())
   save.writestr(n,s)
 return run(['--debug','4','--arrange','0','--slice','1','--export-3mf','slice.3mf','temp.3mf'],d)
if __name__=='__main__':
 test(1,dict(curr_bed_type='Textured PEI Plate'),'profiles/template.3mf')
 test(2,dict(enable_prime_tower='0',filament_nozzle_map=['1','2'],filament_volume_map=['0','0'],extruder_nozzle_count=['1','1']))
 test(3,dict(filament_nozzle_map=['1','2'],filament_volume_map=['0','0'],extruder_nozzle_count=['1','1'],filament_map_2=['1','2']))
