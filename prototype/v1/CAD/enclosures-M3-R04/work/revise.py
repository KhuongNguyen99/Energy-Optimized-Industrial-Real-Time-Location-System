from pathlib import Path
def change(file,items):
 p=Path('source/'+file+'.py')
 t=p.read_text(encoding='utf-8-sig')
 for a,b in items:
  assert a in t,a
  t=t.replace(a,b)
 p.write_text(t,encoding='utf-8')
change('schedule',[('R03-M3','R04-M3')])
change('routes',[('BRIDGE=2.83\nTOP=3.63','''# Deck clamp sections, measured relative to the wire centerline and deck face.
WALL_HOOK=.85
OUT=CHAN/2+WALL_HOOK
RELIEF=.64
ROOT_R=.8
FOOT=(OUT**2+2*OUT*ROOT_R)**.5
BASE_WALL=1.10'''),
('CHAN+pair+1.8','CHAN+pair+2*BASE_WALL'),('''    def strap(w,x,v,ang,l=3):
        keepers.append(dict(wire=w,x=x,v=v,angle=ang,length=l,kind='deck',width=CHAN+1.90,z=D))''','''    def pair(w,x,v,ang,first,side=1,compact=False):
        """Start station in local X. Root +1 anchors on the positive transverse v side."""
        A,gap,B=(1.8,2.5,1.8) if compact else (3.,3.,2.5)
        theta=math.radians(ang)
        for p,L,s in ((first,A,side),(first+A+gap,B,-side)):
            t=p+L/2
            keepers.append(dict(wire=w,x=x+t*math.cos(theta),v=v+t*math.sin(theta),angle=ang,
                length=L,kind='deck',width=2*FOOT,z=D,root=s,pivot=first+A+gap/2,
                station=t,gap=gap,compact=compact,foot_mm=FOOT-CHAN/2,height_mm=OUT))'''),
('''    for x in (15.3,30.0):strap('W4',x,19.5,0,3.2)
    for y in (24.6,37.5):strap('W4',5.65,y,90,3.2)''','''    pair('W4',0,19.5,0,18.)
    pair('W4',5.65,0,90,29.8)'''),
('''    if cap=='2200':
        for xx in (19,35):strap('W5',xx,JM,0,3.2)
    else:
        strap('W5',(x+JX)*.5,(y+JM)*.5,an,2.7 if cap=='800' else 3.25)''','''    pair('W5',JX,JM,an,{'2200':14.,'800':1.55,'300':2.1}[cap],-1,cap=='800')''')])
# Keep every threaded interface, boss land, case boundary and board datum unchanged.
change('original',[('UWB C2 / R02 M3','UWB C2 / R04 M3'),('def base(k):','''def boss_foot(k,x,v,z,up):
    # 0.8 mm long radial flare in the first 1.0 mm of each printed upright.
    # Trim to the existing side wall, leaving the outside profile unchanged.
    a,b=(z-.10,z+1.) if up else (z-1.,z+.10)
    r,R=BOSS_R-.05,BOSS_R+.9
    shape=taper(x,v,a,R if up else r,r if up else R,b-a)
    return shape.intersect(profile(k,a-.1,b-a+.2,''))
def base(k):'''),('    holes=[cyl(x,v,-.1,THRU_R,D+.2)','    add += [boss_foot(k,x,v,FLOOR,True) for x,v in k.screws]\n    holes=[cyl(x,v,-.1,THRU_R,D+.2)'),('    # The enlarged screws','    add += [boss_foot(k,x,v,roof,False) for x,v in k.screws]\n    # The enlarged screws')])
change('package',[('r03','r04'),('R03','R04'),("if p.parts[0]=='work'","if 'work' in p.parts")])

