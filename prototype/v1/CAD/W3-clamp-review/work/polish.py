from pathlib import Path
p=Path('review-template.html')
s=p.read_text().replace('W3:0xd84236,','W3:0xd84236,section:0xd84236,').replace("emissive:name=='W3'?", "emissive:['section','W3'].includes(name)?")
s=s.replace("m.visible=n==key||(n=='W3'&&showWire)||(mode=='assembly'&&n!='W3'&&(showWire||!['W1','W2'].includes(n)));", """m.visible=n===key;
   if(mode==='assembly')m.visible=n!=='section'&&(showWire||!['W1','W2','W3'].includes(n));
   else if(n==='section')m.visible=showWire;""")
s=s.replace("detail:[-2.22,.68,7.75,14.45]","detail:[-2.22,.68,7.15,15.3]").replace('1.570795,9.8,12.7','1.570795,9.8,13.25').replace("0,9.2,8.65","0,9.2,8.25").replace("Drag either model to rotate both views.","Drag either model to rotate both views.").replace("to see the surrounding parts.","to see the full wire and surrounding parts.").replace("3.00 mm opening","3.00 mm axial gap")
p.write_text(s)
p=Path("review.py");p.write_text(p.read_text().replace("['old','new','rest']","['old','new','rest','section']"))
p=Path('inspect_view.py');p.write_text(p.read_text().replace("!v.meshes.find(m=>m.name==='W3').visible","v.meshes.filter(m=>m.visible).length===1"))

