from pathlib import Path
p=Path('source/slice_check.py');s=p.read_text(encoding='utf8')
s=s.replace('def inspect(paths,center,ang,length,root):','''def bases(paths,origin,hooks):
    return [dict(wire=h['wire'],**inspect(paths,origin+[h['x'],-h['v']],h['angle'],h['length'],h['root'],
                 h['z'],h['height_mm'],h['pair'])) for h in hooks if h['kind']=='base']
def inspect(paths,center,ang,length,root,zero=1.8,height=1.875,pitch=0.):''')
s=s.replace('if z<1.90 or z>3.68:continue','if z-.075 < zero-1e-6 or z-.075>zero+height-.00001:continue')
s=s.replace('widths<2.55','widths<2.55+pitch*.5')
s=s.replace('    # The top apex may fall below one extrusion width, resolve at least 11 layers above the deck.',"""    # The tiny apex may fall below one extrusion width. Check the layers from the root through the curl.
    first=math.ceil((zero+.075-1.e-6)/.15)*.15""").replace('len(spans)>=11','len(spans)>=int(height/.15)-1').replace('(1.95+i*.15)','(first+i*.15)').replace("if i['layer_z']<=2.4","if i['layer_z']<=first+.46")
s=s.replace("    if p.suffix=='.3mf':",'''    if point=='Base':
        info=json.loads((ROOT/'source'/'scene'/p.parent.name/'layout.json').read_text())
        origin=np.array([90-(info['left']+info['right'])/2,90+(info['top']+info['end'])/2])
        res['base_sections']=bases(layers,origin,info['retainers'])
    if p.suffix=='.3mf':''')
s=s.replace("        org=np.array(boxes['Deck']",'''        baseorg=np.array(boxes['Base']['placement']['translation_mm'][:2])+[-info['left'],info['end']]
        res['base_sections']=bases(layers,baseorg,info['retainers'])
        org=np.array(boxes['Deck']''')
s=s.replace("        res['sections']=[inspect(layers,np.array([90+t,106-v])","""        test=json.loads((ROOT/'checks/coupon-layout.json').read_text())
        res['base_sections']=bases(layers,np.array([80,111.5]),test)
        res['sections']=[inspect(layers,np.array([90+t,111.5-v])""")
s=s.replace("for r in res.get('sections',[])","for r in res.get('base_sections',[])")
p.write_text(s,encoding='utf8')

