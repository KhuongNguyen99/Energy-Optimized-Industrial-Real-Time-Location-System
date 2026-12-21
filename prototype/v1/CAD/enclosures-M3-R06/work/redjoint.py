from pathlib import Path
src=Path('source')
def change(name,*pairs):
    p=src/name
    s=p.read_bytes().replace(b'\r\r\n',b'\r\n').decode('utf-8-sig').replace('\r\n','\n')
    for x,y in pairs:
        assert x in s,(name,x)
        s=s.replace(x,y)
    p.write_bytes(s.encode('utf-8'))
for f in src.glob('*.py'):
    if f.name!='root_detail.py':change(f.name)
change('routes.py',('BUNDLE_CROWN=2.280','BUNDLE_CROWN=2.280\nBUNDLE_FOOT=3.00 # actual wire-to-outer-wall section at the top of the support'),
        ('foot=OUT+.20 if compact else FOOT','foot=CHAN/2+BUNDLE_FOOT if pitch else OUT+.20 if compact else FOOT'))
change('build.py',('''        .lineTo(OUT,fillet)
        .threePointArc((foot-fillet*d,fillet*(1-d)),(foot,0))
        .lineTo(foot,-.14).close().extrude(L).val())''','''        )
    if span:
        # Full-width root through the wire datum. Two tangent arcs join a
        # sloped web to the unchanged shoulder, clear of the switch body.
        top,low,r=1.80,.50,.32
        dx,dz=foot-OUT,top-low
        angle=math.atan2(dx-2*r,dz)+math.asin(2*r/math.hypot(dx-2*r,dz))
        def offset(a):return r*(1-math.cos(a)),r*math.sin(a)
        x,y=offset(angle); a,b=offset(angle/2)
        sh=(sh.lineTo(OUT,top)
            .threePointArc((OUT+a,top-b),(OUT+x,top-y))
            .lineTo(foot-x,low+y)
            .threePointArc((foot-a,low+b),(foot,low)))
    else:
        sh=(sh.lineTo(OUT,fillet)
            .threePointArc((foot-fillet*d,fillet*(1-d)),(foot,0)))
    sh=sh.lineTo(foot,-.14).close().extrude(L).val()'''),
('0,20,52,DECK','0,20,57,DECK'),("('300','W1/W2',19.),('2200','W1/W2',28.5),('300','W3',37.5),('800','W3',46.5)","('300','W1/W2',20.5),('2200','W1/W2',32.5),('300','W3',42.5),('800','W3',51.5)"),('19.,51.,FLOOR','19.,56.,FLOOR'))
change('slice_check.py',('widths<2.875+pitch*.5','widths<(4.025 if pitch else 2.875)+pitch*.5'),('116.0','118.5'))

