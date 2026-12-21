from pathlib import Path
p=Path('source/slice_check.py')
s=p.read_text(encoding='utf-8-sig')
s=s.replace("    if point=='26AWG-fit':",'''    if p.suffix=='.3mf':
        # Ensure the sliced plate actually places all three parts in their assigned rectangles.
        kit=p.stem
        boxes=json.loads((ROOT/'source'/'plate-check.json').read_text())['variants'][kit]['parts']
        xy=np.asarray([v for layer in layers.values() for v in layer]).reshape(-1,2,2)
        counts={}
        for name,box in boxes.items():
            low,high=np.array(box['placement']['bounds_mm'])[:,:2]
            use=((xy>=low-.001)&(xy<=high+.001)).all(axis=(1,2))
            assert use.sum()>500
            counts[name]=int(use.sum())
        assert sum(counts.values())==len(xy),counts
        res['extrusions_in_each_footprint']=counts
        info=json.loads((ROOT/'source'/'scene'/kit/'layout.json').read_text())
        org=np.array(boxes['Deck']['placement']['translation_mm'][:2])+[-info['left'],info['end']]
        res['sections']=[inspect(layers,org+[r['x'],-r['v']],r['angle'],r['length'],r['root']) for r in info['retainers'] if r['kind']=='deck']
    if point=='26AWG-fit':''')
s=s.replace("assert len(results)==13","assert len(results)==13 and all(not v['warnings'] for v in results.values())")
p.write_text(s,encoding='utf8')

