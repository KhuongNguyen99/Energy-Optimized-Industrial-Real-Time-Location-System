from PIL import Image,ImageOps
from pathlib import Path
p=Path('component-review/inputs/photos');o=Path('enclosures-M3-R03/work/terminals')
im=ImageOps.exif_transpose(Image.open(p/'codex-clipboard-4c3d8b94-096c-4039-ae47-0e2288ce774e.jpg'));im.crop((1450,2270,1710,2570)).resize((650,750)).save(o/'j1_back.png')
im=ImageOps.exif_transpose(Image.open(p/'20261217_175300.jpg'));print(im.size);im.crop((1560,1680,1830,1900)).resize((1080,880)).save(o/'j1_front.png')
im=ImageOps.exif_transpose(Image.open(p/'codex-clipboard-6eb366c5-898a-4b09-ae46-672f377e77f4.jpg'));im.crop((890,1670,1530,2520)).save(o/'v1008.png')
