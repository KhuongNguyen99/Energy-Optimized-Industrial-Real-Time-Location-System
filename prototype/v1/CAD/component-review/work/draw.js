const teal='#00685f', ink='#203a42', grey='#5f777b', gold='#e6b35c', amber='#a35117', navy='#184962';
const g=(x,y,s,v)=>'<g transform="translate('+x+' '+y+') scale('+s+')">'+v+'</g>',
R=(x,y,w,h,fill='none',stroke=ink,sw=.18,r=0,d='')=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" rx="${r}" stroke-dasharray="${d||'none'}"/>`,
L=(x,y,a,b,c=grey,w=1,d='')=>`<line x1="${x}" y1="${y}" x2="${a}" y2="${b}" stroke="${c}" stroke-width="${w}" stroke-dasharray="${d||'none'}"/>`,
C=(x,y,r,f='white',c=ink,w=.16)=>`<circle cx="${x}" cy="${y}" r="${r}" stroke="${c}" fill="${f}" stroke-width="${w}"/>`,
T=(x,y,v,size=13,c=ink,anchor='middle',weight=600,style='')=>`<text x="${x}" y="${y}" font-family="Segoe UI, Arial, sans-serif" fill="${c}" font-size="${size}" text-anchor="${anchor}" font-weight="${weight}" ${style}>${v}</text>`,
V=(w,h,v,attr='')=>`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" ${attr}>${v}</svg>`;
const seq=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join(''),meshLine=(x,y,X,Y)=>L(x,y,X,Y,'#819797',.9), arrow=(x,y,rot)=>`<path d="M0 0L8 -3V3Z" transform="translate(${x} ${y}) rotate(${rot})" fill="${teal}"/>`;
function hd(a,b,y,ref,t){return meshLine(a,ref,a,y+Math.sign(y-ref)*6)+meshLine(b,ref,b,y+Math.sign(y-ref)*6)+L(a,y,b,y,teal,1.2)+arrow(a,y,0)+arrow(b,y,180)+T((a+b)/2,y-7,t,16,teal)}
function vd(a,b,x,ref,t){return meshLine(ref,a,x+Math.sign(x-ref)*6,a)+meshLine(ref,b,x+Math.sign(x-ref)*6,b)+L(x,a,x,b,teal,1.2)+arrow(x,a,90)+arrow(x,b,270)+T(x-7,(a+b)/2,t,16,teal,'middle',600,`transform="rotate(-90 ${x-7} ${(a+b)/2})"`)}
function call(x,y,a,b,t,side='start',c=ink){return L(x,y,a,b,c,1)+C(x,y,2.5,c,c,0)+T(a+(side==='start'?5:-5),b+4,t,13,c,side)}
function holes(p,paper=false){return p.holes.map(([x,y])=>C(x,y,p.d/2,'white',paper?'#243c47':ink,.17)+L(x-p.d*.76,y,x+p.d*.76,y,grey,.08)+L(x,y-p.d*.76,x,y+p.d*.76,grey,.08)).join('')}
function board(k,print=false){
 let p=info[k],w=p.w,h=p.l,mini=k==='mini',q=k==='uwb',blue=k==='blue',color=q?'#fcfdfd':blue?'#235e94':'#223541',v='';
 v+=R(0,0,w,h,print?'white':color,ink,print?.21:.22,p.r||0,mini?'.8 .35':'');
 if(q){
 v+=R(4,-8.91,19.15,27.25,print?'white':'#e2ecec',grey,.19,0,'.65 .4')+R(5.23,1.21,16.69,15.9,print?'white':'#dfE7ea',grey,.16,.45);
 v+=R(8.4,-7.77,13.8,6.7,print?'white':'#f7d387','#ac711c',.17,2.6)+T(15.3,-3.65,'UWB',1.72,'#704007');
 v+=T(13.56,8.4,'Qorvo',2.85,ink)+T(13.56,11.1,'DWM3001C',1.62,grey);
 for(let i=0;i<2;i++){
 let y=3.48+i*6.7;
 v+=R(27.8,y-3,6.44,6,print?'white':'#a3b1b4',grey,.17,.45,'.46 .28')+C(31.02,y,1.75,print?'white':'#344c55')+T(26.9,y+.56,'SW'+(i+1),1.44,ink,'end');
 let u=30.18+i*10.82;
 v+=R(-2.49,u-4,7.5,8,print?'white':'#d4e0e4',grey,.17,.31,'.61 .36')+L(-1.9,u-3.5,-1.9,u+3.5,grey,.22)+T(1.52,u+0.5,i?'J9':'J20',1.55,ink);
 }
 v+=R(6.75,25.5,2.65,5.3,print?'white':ink,ink,.15,.25)+T(8.1,28.65,'J2',1.4,print?ink:'white')
 v+=R(11.5,47.55,5.1,5.1,print?'white':'#fff7d9',grey,.15,.4,'.4 .3')+T(14.05,50.75,'J12',1.35,ink);
 if(!print){
 v+=seq(2,i=>seq(13,j=>C(38.2+i*2.54,12.32+j*2.54,.63,'#f5f9fa','#668189',.16)))
 v+=seq(4,i=>seq(4,j=>C(11.4+2.54*i,21.5+2.54*j,.59,'#eaf1f2',grey,.14)));
 v+=R(27.9,14.5,6.25,12.65,'#eff5f4',grey,.15,.65)+seq(6,i=>R(28.8,15.5+1.86*i,1.9,1,'#e5b153','#94702d',.1,.19)+T(31.25,16.57+1.86*i,'D'+[20,10,9,12,11,8][i],1.05,ink,'start',500))
 v+=R(25.4,42.1,7.4,7.4,'#425963',ink,.2,.42)+T(29.1,46.38,'MCU',1.55,'white')+seq(4,i=>C(23+3.9*i,31.5,1.1,'#d5dedf',grey,.12));
 v+=T(21.2,38.2,'DWM3001CDK',2.35,ink)+T(21.2,40.6,'REV  C2',1.42,grey);
 }
 }else{
 let x=w/2,usbW=mini?8.6:8.94;
 v+=R(x-usbW/2,-p.usb,usbW,mini?7:7.35,print?'white':'#dbe5e9',grey,.15,.33,mini?'.52 .31':'')+L(x-usbW*.43,.1-p.usb/2,x+usbW*.43,.1-p.usb/2,grey,.16)+T(x,2.9,'USB-C',1.32,ink);
 if(!mini){
 for(let a of blue?[9.525]:[11.43,20.32]){
 let y=blue?14.804:17.217;
 v+=R(a-4,y,8,7.5,print?'white':'#fcf3db','#967b44',.15,.27)+R(a-3,y+5.87,6,1.28,'white',grey,.12,.12)+T(a,y+4.12,blue?'JST-PH':a<15?'BATT':'LOAD',1.38,ink)
 }
 if(!print){
 let lx=blue?16.51:29.21;
 v+=seq(blue?5:6,i=>C(lx,(blue?6.35:6.35)+i*2.54,.57,'#102733',gold,.3))
 let leds=blue?[[2.35,14.478],[2.35,17.145]]:[[7.493,2.667],[23.495,2.54],[20.733,9.763]];
 for(let [a,b] of leds)v+=R(a-1,b-.5,2,1,'#ffe09b','#dab76d',.1,.1)
 v+=T(blue?x:x-1.1,blue?9.7:10.2,blue?'Micro-Lipo':'bq25185',blue?1.72:1.98,'white')+T(x,blue?11.8:13.1,blue?'#4410':'#6091',1.25,'#bfdbf2');
 }
 }else{
 v+=seq(2,i=>C(i?w-.75:.75,2.8,.47,'white',gold,.15))
 v+=seq(4,i=>{let a=[.86,3.25,w-3.25,w-.86][i];return R(a-.68,h-1.71,1.36,1.36,'white',gold,.15,.09)+C(a,h-1.03,.41,'white',grey,.11)})
 if(!print)v+=R(4,7.1,5.26,4.5,'#142128','#8b9da3',.12,.2)+T(6.63,9.9,'IC',1.3,'#d5e1e5')+T(w/2,14.23,'V1008',1.46,'white')+seq(2,i=>R(10.2,8.6+1.65*i,1.8,.9,'#f3d18c','#daa940',.12,.1));
 }
 }
 if(p.holes)v+=holes(p,print)
 return v
}
function switchProfile(print=false){
 let c=print?'white':'#34464d', v=R(0,4,8.8,3.5,print?'white':'#d4dfe0',ink,.055,.1)+R(2.65,0,1.5,4,c,ink,.05,.07)+R(4.65,0,1.5,4,'none',grey,.05,.07,'.19 .13');
 return v+R(1.39,6.95,6.02,.55,print?'white':'#b47d43',ink,.04)+seq(3,i=>R(1.65+i*2.5,7.5,.5,3,print?'white':'#e0b271',ink,.05,.06));
}
function cell(p,print=false){
 let w=p.w,l=p.l, v=R(0,0,w,l,print?'white':'#f4e4b3','#795719',.18,.58)+R(.9,3.5,w-1.8,l-4.5,print?'white':'#f9faf9','#9e8051',.13,1.2)+R(.65,.45,w-1.3,2.65,print?'white':'#ebbd5f','#ac7829',.14,.35);
 v+=T(w/2,l*.47,p.part.split(' ')[1],w*.128,ink)+T(w/2,l*.575,p.nav,w*.093,grey)+T(w/2,l*.695,'3.7 V',w*.082,grey);
 return v
}
function draw(k){
 let p=info[k],w=p.w,h=p.l,v='';
 if(k==='uwb'){
 let s=6.02,x=139,y=99,X=x+w*s,Y=y+h*s;
 v+=R(x-6*s,y-8.91*s,39.15*s,8.91*s,'url(#hatch)','#c99348',.9,3,'4 3')+T(x+13.5*s,29,'Keep metal 10 mm away on each side',14,amber)
 v+=g(x,y,s,board(k))+hd(x,X,489,Y+4,'43.00')+hd(x+s*3.775,X-s*3.775,455,Y-9,'35.45')+vd(y,Y,486,X+5,'54.00')+vd(y+3.9*s,Y-3.9*s,441,X-9,'46.20');
 v+=call(x-9,y+30.18*s,76,y+30.18*s,'nRF','end')+call(x-9,y+41*s,76,y+41*s,'J-Link','end')+call(x+s*3.775,Y-3.9*s,95,400,'3 × Ø3','end')+call(x+4*s,y-4.5*s,91,72,'≈8–9','end',amber)
 }else if(k==='sw'){
 let s=29,x=141,y=98,X=x+8.8*s,Y=y+10.5*s;
 v+=g(x,y,s,switchProfile())+hd(x,X,49,y+4*s,'8.8 body')+vd(y,y+4*s,446,x+6.15*s,'4.0 ?')+vd(y+4*s,y+7.5*s,446,X,'3.5')+vd(y+7.5*s,Y,446,x+7.15*s,'3.0')+hd(x+1.9*s,x+6.9*s,Y+38,Y,'5.0')
 v+=call(x+3.4*s,y+1.9*s,144,151,'1.5 square','end')+T(270,487,'Front view   /   Depth 3.9   /   Pin pitch 2.5',15,ink)
 v+=hd(x+3.4*s,x+5.4*s,87,y,'2.0')
 }else if(k.startsWith('p')){
 let s=317/h,x=227-w*s/2,y=100,X=x+w*s,Y=y+h*s,z=X+48;
 v+=g(x,y,s,cell(p))+hd(x,X,467,Y,p.w+' wide')+vd(y,Y,x-35,x,p.l+' long')+R(z,y,p.t*s,h*s,'#f3dfad','#73551c',1.3,5)+R(z+2,y+3,p.t*s-4,19,'#ebbd5f','#ad832b',.9,3)+hd(z,z+p.t*s,467,Y,p.t+' thick');
 v+='<path d="M'+(x+14)+' 99q0 -44 50 -44h51" stroke="#bd4a36" fill="none" stroke-width="4"/><path d="M'+(x+23)+' 99q0 -36 42 -36h50" stroke="#263943" fill="none" stroke-width="4"/>'+T(x+131,64,'lead exit',14,ink,'start')+T(z+p.t*s/2,82,'Side',14,grey)
 }else{
 let mini=k==='mini',s=k==='black'?11.3:322/h,x=(532-s*w)/2,y=99,X=x+w*s,Y=y+h*s;
 v+=g(x,y,s,board(k))+hd(x,X,481,Y+2,(mini?'≈':'')+w.toFixed(mini?1:2))+vd(y,Y,X+78,X+4,(mini?'≈':'')+h.toFixed(mini?1:2))
 if(!mini){v+=hd(x+s*2.54,X-s*2.54,54,y+s*.8,k==='blue'?'13.97':'26.67')+vd(y+2.54*s,Y-2.54*s,X+36,X-8,k==='blue'?'17.78':'20.32')+call(x+2.54*s,Y-2.54*s,x-12,Y-4,'4 × Ø2.5','end')}
 else v+=call(x+3*s,y-.25*s,x-20,y-20,'USB-C','end')+call(x+2*s,Y-1*s,x-23,Y-37,'Pads','end')+T(270,45,'Photo estimate',15,amber)
 }
 return V(550,510,'<defs><pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><rect width="8" height="8" fill="#fff3da"/><path d="M0 0V8" stroke="#e3bc7a" stroke-width="2.2"/></pattern></defs>'+v,'role="img" aria-label="'+p.title+' dimensioned reference in millimeters"')
}
function thumbnail(k){
 let p=info[k], v='', s=Math.min(31/p.w,32/(p.l+(k==='uwb'?9:1.5)));
 if(k==='sw')v=g(4,3,3.2,switchProfile());
 else v=g(18-p.w*s/2,20-p.l*s/2+(k==='uwb'?2.8:1),s,k.startsWith('p')?cell(p):board(k));
 return V(36,40,v,'aria-hidden="true"')
}
function sheet(){
 let v=T(1,7,'UWB  /  Physical size check',5.9,ink,'start',700)+T(181,7,'01     •     mm',3.5,grey,'end')+L(1,11,181,11,ink,.25)
 v+=T(1,17,'Print at 100% or actual size. Disable “Fit to page” and verify both calibration bars with a ruler.',3.22,ink,'start',500)+T(1,22,'Compare the actual parts with these reference outlines. No fit allowance or form corrections are included.',3.05,grey,'start',500);
 v+=T(1,32,'01   /   Boards',4.2,ink,'start')+T(181,32,'Component side up',3,grey,'end');
 for(let [k,x,y,txt] of [['uwb',6,49,'CDK C2'],['blue',70,49,'#4410'],['black',108,49,'#6091'],['mini',157,49,'V1008 ≈']]){
 let p=info[k];v+=g(x,y,1,board(k,true));let cy=k==='uwb'?110:82;
 v+=T(x+p.w/2,cy,txt,3.45,ink)+T(x+p.w/2,cy+5,p.w+' × '+p.l,3.02,grey)
 }
 v+=T(68,97,'SS-12D00 · candidate',3.45,ink,'start')+g(70,103,1,switchProfile(true))+g(87,106,1,R(0,0,8.8,3.9,'white',ink,.16)+R(2.65,1.2,1.5,1.5,'white',ink,.13))+T(102,107,'Front and top',3.1,ink,'start')+T(102,112,'8.8 × 3.9 body · 4 stem assumed',2.9,grey,'start',500);
 v+=L(1,121,181,121,grey,.2)+T(1,129,'02   /   Battery packs',4.2,ink,'start')+T(181,129,'Listed sizes · no leads',3,grey,'end');
 for(let [k,x] of [['p300',5],['p800',56],['p2200',114]]){
 let p=info[k];v+=g(x,138,1,cell(p,true))+R(x+p.w+4,138,p.t,p.l,'white',ink,.18,.55)+T(x,195,p.nav,3.5,ink,'start')+T(x,200,p.w+' × '+p.l+' × '+p.t,3,grey,'start')
 }
 v+=L(1,205,181,205,ink,.2)+T(1,212,'03   /   Scale check',4.1,ink,'start');
 v+=L(2,221,102,221,ink,.3)+seq(11,i=>L(2+10*i,221,2+10*i,i%5?218.8:217.5,ink,.26)+T(2+10*i,225.3,i*10,2.6,ink));
 v+=L(176,139,176,189,ink,.3)+seq(6,i=>L(173,139+10*i,176,139+10*i,ink,.3))+T(180,164,'50 mm',3,ink,'middle',600,'transform="rotate(-90 180 164)"');
 v+=T(111,221,'100 mm horizontal',3.15,ink,'start')+T(111,225.5,'50 mm vertical at right',3.05,grey,'start',500)+T(1,235,'Reference only. The CDK overhangs, V1008 and switch are provisional. Check the taped pack dimensions.',3.04,ink,'start',500)+T(1,240,'Use the three CDK holes and the four holes on each Adafruit board to compare alignment. Do not drill from this sheet.',2.88,grey,'start',500)
 return V(182,244,v)
}
