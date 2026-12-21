"""Create a local review of the W3 pair using the R07 CAD scene and concept meshes."""
import json,base64,sys
from pathlib import Path
home=Path(__file__).resolve().parent
src=home.parent/'enclosures-M3-R07/source'
sys.path.insert(0,str(src))
from viewer import stl_vertices
paths={n:src/'scene/Tag-300'/(n+'.stl') for n in ['W3','W1','W2','Switch','Charger','Ports','Plugs','Stem','Battery']}
paths.update({n:home/'work'/(n+'.stl') for n in ['old','new','rest','section']})
payload={n:base64.b64encode(stl_vertices(p)).decode('ascii') for n,p in paths.items()}
html=(home/'review-template.html').read_text(encoding='utf8')
html=html.replace('THREE_SCRIPT',(src/'viewer-three.min.js').read_text(encoding='utf8')).replace('LICENSE_TEXT',(src/'viewer-three.LICENSE.txt').read_text(encoding='utf8')).replace('CAD_PAYLOAD',json.dumps(payload))
(home/'Compare.html').write_text(html,encoding='utf8')

