from PIL import Image,ImageOps
from pathlib import Path
root=Path('component-review/inputs/photos');out=Path('enclosures-M3-R03/work/terminals')
for name in ['codex-clipboard-4c3d8b94-096c-4039-ae47-0e2288ce774e.jpg','codex-clipboard-887fb1b8-c688-452f-8a98-3757bdc02348.jpg','codex-clipboard-6eb366c5-898a-4b09-ae46-672f377e77f4.jpg']:
 im=ImageOps.exif_transpose(Image.open(root/name)); print(name,im.size)
 im.thumbnail((800,1300));im.save(out/(name[:-4]+'_preview.png'))
