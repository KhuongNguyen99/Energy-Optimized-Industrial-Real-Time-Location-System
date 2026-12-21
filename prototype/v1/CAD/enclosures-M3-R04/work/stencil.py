from pathlib import Path
p=Path('source/original.py')
s=p.read_text(encoding='utf-8-sig')
s=s.replace('Recessed single-stroke identifiers. Straight 0.86 mm strokes bridge easily on the downward print face.', 'Recessed stencil identifiers. Ties keep every first-layer island attached to the lid.')
s=s[:s.index('        p=.94')]+'''        X=[start,start+.90,start+3.40,start+4.30]
        Y=[43.50,44.40,46.20,47.10,48.90,49.80]
        # The T's central stem stays a single stroke.
        for i,row in enumerate(font[c]):
            for j,ch in enumerate(row):
                if ch!='1':continue
                left,right=X[j:j+2]
                if c=='T' and i>0:left,right=start+1.70,start+2.60
                blocks.append(box(left,Y[i],z,right,Y[i+1],z+.6))
        start+=5.65
    breaks=[]
    for i,c in enumerate(name.replace(' ','')):
        x=4.+5.65*i+(.90 if i else 0)
        if c in '0A':breaks.append(box(x+1.66,43.40,z-.1,x+2.64,44.55,z+.7))
        if c=='8':
            breaks.extend([box(x+3.28,44.81,z-.1,x+4.40,45.79,z+.7),box(x-.1,47.51,z-.1,x+1.02,48.49,z+.7)])
'''+s[s.index('    # Radio mark'):]
s=s.replace('return [join(blocks[0],blocks[1:])]+marks','return [strip(join(blocks[0],blocks[1:]),breaks)]+marks')
p.write_text(s,encoding='utf8')

