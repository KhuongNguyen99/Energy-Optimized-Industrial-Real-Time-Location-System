from pathlib import Path
from base64 import b64encode
import json
here=Path(__file__).resolve().parent
root=here.parent
model=json.loads((root/'checks/dimensions.json').read_text())
files={k:root/'work'/(k+'.stl') for k in model['choices']}
files.update(test=root/'C-clip-test.stl')
models={k:b64encode(f.read_bytes()).decode() for k,f in files.items()}
template=(here/'review.html').read_text(encoding='utf-8-sig')
out=template.replace('/*__THREE__*/',(here/'viewer-three.min.js').read_text(encoding='utf-8')).replace('__DATA__',json.dumps(model)).replace('__MESHES__',json.dumps(models))
(root/'Review.html').write_text(out,encoding='utf-8')
