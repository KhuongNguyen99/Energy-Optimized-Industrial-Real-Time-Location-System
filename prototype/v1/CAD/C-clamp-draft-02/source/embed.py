from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parent
def run():
    s=(here/'template.html').read_text(encoding='utf-8-sig').replace('/*THREE_SOURCE*/',(here/'viewer-three.min.js').read_text(encoding='utf-8-sig'))
    s=s.replace('/*CAD_DATA*/',(root/'work/content.json').read_text())
    (root/'Review.html').write_text(s,encoding='utf-8')
if __name__=='__main__':run()
