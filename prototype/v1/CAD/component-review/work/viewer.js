// CPU orthographic preview with a depth buffer. No browser libraries or network access required.
function viewer(k,canvas){
 const meshes=MESH[k], center={uwb:[3.72,9.11,4.51],blue:[9.525,-10.87,3.185],black:[15.875,13.2,3.185]}[k];
 let ax=.68,az=.52,zoom=1,scheduled=false;
 const ctx=canvas.getContext('2d'), rgb=(hex)=>[0,2,4].map(i=>parseInt(hex.substring(i,i+2),16));
 function tint(i){
 if(k==='uwb')return ['c5d7d8','f0cf83','93aab7','29444d','c69b50','c69b50','98b2ba','d6a750','6b8693','6b8693','92a7b5','92a7b5','2b4450','2b4450'][i]||'f4b434';
 if(i===0)return k==='blue'?'2374b5':'314651';
 if(k==='blue'?[10].includes(i):[33,38].includes(i))return 'e8d9b5';
 if(k==='blue'?i===15:i===41)return '95acb8';
 return ['496672','d6b771','98aeb5','4d666f'][i%4]
 }
 const objects=meshes.map(([points,index],i)=>{
 let out=new Float32Array(points.length),pos=new Float32Array(points.length);
 for(let j=0;j<points.length;j+=3){let a=points[j]/1000,b=points[j+1]/1000;
 pos[j]=(k==='blue'?b:a)-center[0];pos[j+1]=(k==='blue'?-a:b)-center[1];pos[j+2]=points[j+2]/1000-center[2]}
 return {pos,out,index,color:rgb(tint(i))}
 });
 function repaint(){
 scheduled=false;if(!canvas.isConnected)return;
 const scale=Math.min(1.65,devicePixelRatio*1.25),w=canvas.width=Math.round(canvas.clientWidth*scale),h=canvas.height=Math.round(canvas.clientHeight*scale);
 if(w*h===0)return;
 let {cos,sin}=Math,ca=cos(ax),sa=sin(ax),cb=cos(az),sb=sin(az),size=Math.min(w,h)*.90*zoom/({uwb:74,blue:30,black:40}[k]);
 let frame=ctx.createImageData(w,h),pixels=frame.data,zbuf=new Float32Array(w*h);zbuf.fill(-Infinity);
 for(const {pos,out,index,color} of objects){
 for(let j=0;j<pos.length;j+=3){
 let u=pos[j]*cb+pos[j+1]*sb,v=pos[j+1]*cb-pos[j]*sb;
 out[j]=w/2+u*size;out[j+1]=h*.465-(v*ca+pos[j+2]*sa)*size;out[j+2]=(pos[j+2]*ca-v*sa)*size
 }
 for(let j=0;j<index.length;j+=3){
 let a=index[j]*3,b=index[j+1]*3,c=index[j+2]*3;
 let x=out[a],y=out[a+1],z=out[a+2],bx=out[b]-x,by=out[b+1]-y,bz=out[b+2]-z,cx=out[c]-x,cy=out[c+1]-y,cz=out[c+2]-z;
 let det=bx*cy-by*cx;if(Math.abs(det)<.0001)continue;
 let nx=by*cz-cy*bz,ny=bz*cx-bx*cz,nz=det;
 let light=Math.min(1.16,.53+.57*Math.max(0,Math.sign(det)*(-.34*nx-.49*ny+.80*nz)/Math.sqrt(nx*nx+ny*ny+nz*nz))+.07*Math.abs(nz)/Math.sqrt(nx*nx+ny*ny+nz*nz));
 let x1=Math.max(0,Math.ceil(Math.min(x,x+bx,x+cx))),x2=Math.min(w-1,Math.floor(Math.max(x,x+bx,x+cx))),y1=Math.max(0,Math.ceil(Math.min(y,y+by,y+cy))),y2=Math.min(h-1,Math.floor(Math.max(y,y+by,y+cy)));
 for(let py=y1;py<=y2;py++){let u=py-y;for(let px=x1;px<=x2;px++){
 let t=((px-x)*cy-u*cx)/det,r=(u*bx-(px-x)*by)/det;
 if(t<-.00001||r<-.00001||t+r>1.00001)continue;
 let at=py*w+px,d=z+t*bz+r*cz;if(d<=zbuf[at])continue;zbuf[at]=d;
 let bi=at*4;pixels[bi]=color[0]*light;pixels[bi+1]=color[1]*light;pixels[bi+2]=color[2]*light;pixels[bi+3]=255;
 }}
 }}
 ctx.putImageData(frame,0,0)
 }
 function show(){if(!scheduled){scheduled=true;requestAnimationFrame(repaint)}}
 let drag;
 canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,ax,az]};
 canvas.onpointermove=e=>{if(drag){az=drag[3]+(e.clientX-drag[0])*.012; ax=drag[2]+(e.clientY-drag[1])*.012;show()}};
 canvas.onlostpointercapture=()=>drag=null;
 canvas.onkeydown=e=>{if(!e.key.startsWith('Arrow'))return;e.preventDefault();ax+=e.key==='ArrowDown'?.18:e.key==='ArrowUp'?-.18:0;az+=e.key==='ArrowRight'?.18:e.key==='ArrowLeft'?-.18:0;show()};
 $('resetView').onclick=()=>{ax=.68;az=.52;zoom=1;show()};$('flat').onclick=()=>{ax=0;az=0;zoom=1;show()};
 $('minus').onclick=()=>{zoom=Math.max(.55,zoom/1.25);show()};$('plus').onclick=()=>{zoom=Math.min(3,zoom*1.25);show()};
 const ro=new ResizeObserver(show);ro.observe(canvas);show();return ()=>ro.disconnect();
}
