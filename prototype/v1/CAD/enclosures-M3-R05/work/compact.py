from pathlib import Path
def change(path,repl):
    p=Path('source')/path
    s=p.read_text()
    for a,b in repl.items():
        assert a in s,a
        s=s.replace(a,b)
    p.write_text(s)
change('routes.py',{
"        A,gap,B=(1.8,2.5,1.8) if compact else (3.,5. if pitch else 3.,2.5)":"        # Keep the full 1.4 mm upright beside the pack. Use a smaller outside toe on compact pedestals.\n        foot=OUT+.20 if compact else FOOT\n        A,gap,B=(1.8,2.5,1.8) if compact else (3.,5. if pitch else 3.,2.5)",
"width=2*FOOT+pitch":"width=2*foot+pitch","foot_mm=FOOT-CHAN/2,height_mm=BUNDLE_CROWN":"foot_mm=foot-CHAN/2,height_mm=BUNDLE_CROWN"})
change('build.py',{
'    H=item[\'height_mm\']':"    H=item['height_mm']\n    foot=u+item['foot_mm']\n    fillet=foot-OUT",
'.lineTo(OUT,ROOT_R)':'.lineTo(OUT,fillet)',
'.threePointArc((FOOT-ROOT_R*d,ROOT_R*(1-d)),(FOOT,0))':'.threePointArc((foot-fillet*d,fillet*(1-d)),(foot,0))',
'.lineTo(FOOT,-.14)':'.lineTo(foot,-.14)',
'h=p+CHAN/2; w=p+FOOT':"h=p+CHAN/2; w=h+i['foot_mm']",
"0,20,43,DECK":"0,20,52,DECK",
"('300','W3',37.5)]":"('300','W3',37.5),('800','W3',46.5)]",
"if i['wire']==name:":"if i['wire']==name and not (key=='800' and i['angle']==90):",
"1.55,19.,42.,FLOOR":"1.55,19.,51.,FLOOR"})
change('slice_check.py',{'111.5':'116.0'})
change('check_hooks.py',{
"nominal=found[0]['sizes_mm']":"""# Analytic inner arc and outside fillet at the three probe levels.
                fillet=i['foot_mm']-1.4
                nominal=[2.425+fillet-math.sqrt(max(0.,fillet**2-max(0.,fillet-h)**2))-
                         (.125+math.sqrt(.90**2-h**2)) for h in heights]
                assert min(sizes)>1.39 and abs(i['wall_mm']-1.40)<.0001""",
'base_motion(37.5,0.,9.80)]':'base_motion(37.5,0.,9.80),base_motion(46.5,0.,10.40)]'})

