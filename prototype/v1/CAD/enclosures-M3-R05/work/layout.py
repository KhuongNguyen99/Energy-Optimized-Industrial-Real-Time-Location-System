from pathlib import Path
for name in ('build','schedule','original','routes','sections','package','check_hooks'):
 p=Path('source/'+name+'.py')
 p.write_text(p.read_text(encoding='utf-8-sig').replace('R04','R05').replace('r04','r05'),encoding='utf8')
p=Path('source/routes.py')
s=p.read_text(encoding='utf8')
s=s.replace('BASE_WALL=1.10','BASE_SEAT=.96')
s=s[:s.index('    def saddle')]+'''    def lower(ids,x,v,ang,first,side=1,pitch=0.,z=PH_Z,compact=False):
        # Each pair shares an integral rib down to the base floor. Local +v is the direction
        # of root +1 in the projected, clockwise x,v frame.
        A,gap,B=(1.8,2.5,1.8) if compact else (3.,3.,2.5)
        theta=math.radians(ang)
        for p,L,s in ((first,A,side),(first+A+gap,B,-side)):
            t=p+L/2
            keepers.append(dict(wire=ids,x=x+t*math.cos(theta),v=v+t*math.sin(theta),angle=ang,
                length=L,kind='base',width=2*FOOT+pitch,z=z,pair=pitch,root=s,
                pivot=first+A+gap/2,station=t,gap=gap,compact=compact,
                foot_mm=FOOT-CHAN/2,height_mm=OUT+.375*pitch))
'''+s[s.index('    def pair('):]
for a,b in [
 ("saddle('W1/W2',31.625,23,90,6.0,2.0)","lower('W1/W2',31.625,0,90,18.5,pitch=2.)"),
 ("saddle('W3',40.6,30.8,90,6,z=zsw)","lower('W3',40.6,0,90,26.,z=zsw)"),
 ("saddle('W1/W2',6.5,40.83,0,6.,2.)","lower('W1/W2',0,40.83,0,1.8,pitch=2.)"),
 ("saddle('W3',20.,32.45,0,5.0,z=zsw)","lower('W3',0,32.45,0,16.65,z=zsw,compact=True)"),
 ("saddle('W3',40.6,27.1,90,3.6,z=zsw)","lower('W3',40.6,0,90,22.95,z=zsw,compact=True)"),
 ("saddle('W1/W2',43.02,19.4,90,4.5,2.54)","lower('W1/W2',43.02,0,90,16.45,pitch=2.54)"),
 ("saddle('W3',37.93,42.02,90,3.0,z=zsw)","lower('W3',37.93,0,90,38.7,z=zsw,compact=True)")]:
 assert a in s
 s=s.replace(a,b)
p.write_text(s,encoding='utf8')

