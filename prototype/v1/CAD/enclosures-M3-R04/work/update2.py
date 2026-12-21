from pathlib import Path
def replace(name,changes):
 p=Path('source/'+name+'.py')
 s=p.read_text(encoding='utf-8-sig')
 for a,b in changes:
  assert a in s,a
  s=s.replace(a,b)
 p.write_text(s,encoding='utf8')
replace('routes',[("        keepers.append(dict(wire=ids","        wall=1.0 if k.cap=='2200' and ids=='W3' else BASE_WALL\n        keepers.append(dict(wire=ids"),("CHAN+pair+2*BASE_WALL,3),pair=pair","CHAN+pair+2*wall,3),wall=wall,pair=pair"),("'800':1.55","'800':1.80")])
replace('build',[('hl=h+BASE_WALL',"hl=h+item.get('wall',BASE_WALL)"),('    neg=pose(box(-2.15 if k.cap=="800" else -3.14,-1.36,a-.15,1.40,1.36,H,.56),x,v,angle)',"""    # A radiused throat clears the 800's return bend while leaving both roots intact.
    neg=pose(box(-2.25,-1.11,a-.15,1.40,1.11,H,1.09) if k.cap=='800'
             else box(-3.14,-1.36,a-.15,1.40,1.36,H,.56),x,v,angle)""")])
replace('original',[("add += [post.fuse(taper(x,v,k.board+1.26,1.13,.86,.26))]","add += [post.fuse(taper(x,v,k.board+1.26,1.13,.86,.26)),taper(x,v,b-.1,3.36,2.57,.93)]")])

