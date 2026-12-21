from pathlib import Path
p=Path('source/guide.py')
s=p.read_text(encoding='utf-8-sig')
a=s.index('    occupied=[]')
b=s.index('        box(c,lx-11',a)
s=s[:a]+'''    # Leader end picks are snapped to actual centerline samples.
    leaders={
        "Tag-300":dict(W1=(33,0,29,8),W2=(19,14,25,10),W3=(45,39,40.6,37),
                       W4=(38,11,42,19.5),W5=(14,52,24.64,46.43)),
        "Anchor-800":dict(W1=(8,34,3,39.83),W2=(3,48,3.5,41.83),
                         W3=(29,24,29,32.45),W4=(36,11,42,19.5),W5=(16,59,19,50.72)),
        "Anchor-2200":dict(W2=(19,7,36,7.6),W1=(19,15,38,10.14),W4=(19,23,41.5,19.5),
                          W3=(19,37,37.93,35),W5=(22,49,49.48,44.6))}[d["name"]]
    if upper:
        end={"Tag-300":(22,45.8),"Anchor-800":(16.6,49.4),"Anchor-2200":(28,43.6)}[d["name"]]
        leaders=dict(W4=(23,27,23,19.5),W5=(27,36,*end))
        write(c,px(8),py(52),"J1",7,True,INK)
        write(c,px(11),py(41.7),"-",8.7,True,INK,"center")
        write(c,px(11),py(49.7),"+",7.7,True,INK,"center")
    for key,piece in labels:
        u,v,au,av=leaders[key]
        lx,ly=px(u),py(v)
        anchor=min(piece,key=lambda p:math.hypot(p[1]-av,p[0]-au))
        ax,ay=px(anchor[0]),py(anchor[1])
        line(c,lx,ly,ax,ay,COLORS[key],.7)
        c.setFillColor(hx(COLORS[key]))
        c.circle(ax,PAGE_H-ay,1.6,stroke=0,fill=1)
'''+s[b:]
s=s.replace('px(right-8), py(15.1)+1, "SW1", 7.7, True, MUTED, "right"', 'px(48.7), py(13.5), "SW1", 6.5, True, MUTED, "center"')
s=s.replace('px(40.7),py(28),5.4*MM','px(39.02),py(28),8*MM').replace('px(46.7),py(34)+2,"PLUG",5.5,True,"#594B3B"','px(43.02),py(34)+2,"PLUG",5.2,True,"#594B3B","center"')
s=s.replace('    for sx, sv in d.get("screws", []):','''    if not upper and d["name"]=="Tag-300":
        box(c,px(28.62),py(34.296),6.01*MM,3.594*MM,"#E9E1D5",.45*MM,"#A69783")
    if not upper and d["name"]=="Anchor-800":
        for vv in (37.83,46.72):
            box(c,px(21.98),py(vv),3.59*MM,6*MM,"#E9E1D5",.45*MM,"#A69783")
    for sx, sv in d.get("screws", []):''')
s=s.replace('write(c, x+13, y+height-10, "Visible: " + ", ".join(seen) if seen else "No wire at this level", 7.9, color=MUTED)','')
s=s.replace("Verify J1 + / J1 - and SW1 end 1 / middle against the charger and switch markings before power.","Use red for W1, W3 and W4. Use black for W2 and W5. Verify polarity and switch continuity with power disconnected.")
s=s.replace('Seat W1/W2 singly between base lips. Deck closes W3 groove. Thread W4/W5 through bridges, then up to J1.', 'Tuck W1/W2 under the lips one at a time. Seat W3 in the base. Feed W4/W5 under deck bridges before soldering J1.')
p.write_text(s,encoding='utf-8')
