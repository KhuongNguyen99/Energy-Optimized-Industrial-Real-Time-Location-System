"""Measurements of photo features in the EXIF-upright 2252 x 4000 frame.
All coordinates are picks, not surveyed points. This checks scale only. Rerun from component-review.
"""
import cv2 as cv, numpy as np, math, json
def rectify(source,dest):
    H=cv.getPerspectiveTransform(np.float32(source),np.float32(dest))
    return lambda points:cv.perspectiveTransform(np.float64([points]),H)[0]
def length(p,q):return float(np.linalg.norm(np.subtract(p,q)))
def box(pts,unit=(1,1)):
    xy=np.array(pts)*unit
    return np.mean([length(xy[0],xy[1]),length(xy[2],xy[3])]),np.mean([length(xy[1],xy[2]),length(xy[3],xy[0])])
def rectangle(w,h):return [(0,0),(w,0),(w,h),(0,h)]
output={}
def note(k,val):
    print(k,np.round(val,3));output[k]=np.round(val,4).tolist()
# Photo 1, back side. Main board only. Mirror X to show the installed component side.
back=rectify([(414,886),(1907,883),(1941,2750),(447,2779)],[(43,0),(0,0),(0,54),(43,54)])
note('1. Bores from edges, front XY',back([(545,1018),(567,2647),(1812,2620)]))
note('1. Antenna rear top corners',back([(1755,600),(1105,599)]))
note('1. J20 and J9 through-tabs, Y means',back([(1880,1800),(1885,2053),(1888,2177),(1893,2425)])[:,1].reshape(2,2).mean(axis=1))
note('1. J2 pins XY',back([(1653,1811),(1654,1902)]))
note('1. J10 reconstructed pitch 12 intervals',length(*back([(580,1320),(596,2399)]))/12)
note('1. main length independent pitch check 12 x 2.54',length([414,886],[447,2779])*12*2.54/length([580,1320],[596,2399]))
# Photo 9. Local scales from adjacent 3-hole pattern, always using centers over 35.45 and 46.20.
# Picks in three annotated browser views are converted back to original pixels by uniform display scale.
# Positions below are in these view pixels; 3 origins and scales are listed explicitly for audit.
for key,scale,origin,UR,LL,LR,cell in [
 ('300',1.28,(1200,500),(947,189),(558,635),(952,635),[(279,132),(478,162),(424,409),(223,381)]),
 ('800',1.15,(1100,1230),(958,220),(634,690),(1006,669),[(272,133),(516,131),(521,482),(269,487)]),
 ('2200',1.1,(1100,2260),(1055,204),(700,699),(1089,708),[(292,102),(641,131),(638,695),(276,672)])]:
    units=35.45/length(LL,LR),46.2/length(UR,LR)
    note('9. '+key+' cell W,L in mm',box(cell,units))
    if key=='2200':
        note('9. V1008 W,L in mm',box([(89,166),(228,152),(247,332),(106,347)],units))
        note('9. V1008 board incl USB length',length([161*units[0],159*units[1]],[179*units[0],360*units[1]]))
        note('9. Switch long side',[length([201*units[0],479*units[1]],[255*units[0],553*units[1]])])
    if key=='800':
        note('9. 800 nearby charger pitch X,Y for comparison',box([(260,523),(529,509),(545,706),(270,722)],units))
        note('9. Second switch long side',86*units[0])
    if key=='300':
        note('9. 300 nearby charger pitch X,Y for comparison',box([(284,525),(433,510),(444,687),(292,698)],units))
        note('9. Third switch long side',length([166*units[0],518*units[1]],[240*units[0],560*units[1]]))
# Photo 4, chip pin pitch assumption (SO-8, 1.27). Independent scale sanity check only.
u=3*1.27/np.mean([length([197,635],[197,828]),length([480,648],[480,837])])
note('4. V1008 W,L from assumed IC pitch in 1.2x view',box([(73,208),(758,210),(752,1097),(84,1072)],(u,u)))
# Photo 8, nearby Micro-Lipo mounting-hole centers across 13.97 mm, same frame as switch.
switchu=13.97/length([316,1042],[628,1092])
note('8. switch long side, pitch, exposed stem approx in 0.72x view',np.array([length([217,1806],[353,1687]), length([166,1690],[249,1629])/2,length([310,1805],[345,1848])])*switchu)
json.dump(output,open('work/photo-checks.json','w'),indent=2)

