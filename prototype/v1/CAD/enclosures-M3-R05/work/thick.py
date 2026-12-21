from pathlib import Path
import shutil
src=Path('source')
def patch(name,fn):
    p=src/name
    out=Path('work/before-thick')/name
    out.parent.mkdir(exist_ok=True,parents=True)
    if not out.exists():shutil.copy2(p,out)
    p.write_text(fn(out.read_text(encoding='utf-8-sig')),encoding='utf-8')
def routes(s):
    s=s[:s.index('# Deck clamp sections')]+'''# Keep inside surfaces at the original wire datum. Build outwards from the groove.
WALL_HOOK=1.40
OUT=CHAN/2+WALL_HOOK
RELIEF=.64
ROOT_R=.45
FOOT=OUT+ROOT_R
DECK_CROWN=1.950
BASE_CROWN=2.025
BUNDLE_CROWN=2.280
'''+s[s.index('BASE_SEAT='):]
    return s.replace("foot_mm=FOOT-CHAN/2,height_mm=OUT+.375*pitch","wall_mm=WALL_HOOK,foot_mm=FOOT-CHAN/2,height_mm=BUNDLE_CROWN+.375*pitch if pitch else BASE_CROWN").replace("foot_mm=FOOT-CHAN/2,height_mm=OUT)","wall_mm=WALL_HOOK,foot_mm=FOOT-CHAN/2,height_mm=DECK_CROWN)")
def build(s):
    s=s[:s.index('    tip=.26')]+'''    span=item.get('pair',0.)/2
    H=item['height_mm']
    tip=.45 if span else .36 if item['kind']=='base' else .32
    # Match the inner tangent to a larger rolled nose. Keep a level crown and
    # a rounded shoulder over a straight 1.40 mm upright for extra section.
    tx=(intercept+tip*2.25-H)/slope
    tz=H-tip
    shoulder=.90 if not span else 1.15
    outer=OUT-shoulder
    d=math.sqrt(.5)
    sh=(cq.Workplane('XZ',origin=(0,L/2,0)).moveTo(u,-.14).lineTo(u,0)
        .threePointArc((c+ri*math.sqrt(.8),ri*math.sqrt(.2)),(c+.6*ri,.8*ri))
        .lineTo(tx-.6*tip,tz-.8*tip)
        .threePointArc((tx-tip,tz),(tx,H)).lineTo(outer,H)
        .threePointArc((outer+shoulder*d,H-shoulder+shoulder*d),(OUT,H-shoulder))
        .lineTo(OUT,ROOT_R)
        .threePointArc((FOOT-ROOT_R*d,ROOT_R*(1-d)),(FOOT,0))
        .lineTo(FOOT,-.14).close().extrude(L).val())
'''+s[s.index('    # Break axial'):]
    return s.replace("e.Center().z>1.1","e.Center().z>1.18").replace('sh.fillet(.12,edges)','sh.fillet(.14,edges)')
def slc(s):
    return s.replace('height=1.875','height=1.95').replace('widths<2.55+pitch*.5','widths<2.875+pitch*.5')
def guide(s):
    return s[:s.index('             "Lay W1/W2')]+'''             "Angle W1/W2 together at 70 degrees across the widened base C hooks. Use 60 degrees for W3, W4 and W5. "
             "Feed W4/W5 up separate slots. Lower between tips, turn and seat. Never force the jacket. Solder J1 last.",8.15,9.7,color=INK)
'''+s[s.index('    end=para(c,30,end+1,552,\n             "Red:'):]
patch('routes.py',routes)
patch('build.py',build)
patch('slice_check.py',slc)
patch('guide.py',guide)

