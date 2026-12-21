from pathlib import Path
import re
p=Path('source/package.py').resolve()
s=p.read_text().replace("links=read('inputs/records/uwb-cases-r05.json')","links={}")
exec(compile(s[:s.index('dest=root')],str(p),'exec'),{'__file__':str(p)})
for path in re.findall(r'\]\((.*?)\)',Path('README.md').read_text(encoding='utf-8')):
    if not path.startswith('https://'):assert Path(path).exists(),path
print('Preflight OK')
