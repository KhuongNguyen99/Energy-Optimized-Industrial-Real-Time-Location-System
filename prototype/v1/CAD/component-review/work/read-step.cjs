// Rebuild the offline 3D preview from the downloaded, unmodified STEP files.
// Run from component-review, NODE_PATH pointing at occt-import-js 0.0.23's node_modules.
const fs=require('fs'),occt=require('occt-import-js')()
occt.then(lib=>{
for(let [id,dir,prefix] of [['uwb','qorvo','unofficial_Q'],['blue','adafruit','4410'],['black','adafruit','6091']]){
  let base='inputs/'+dir+'/',filename=fs.readdirSync(base).find(f=>f.startsWith(prefix)&&f.endsWith('.step'));
  const r=lib.ReadStepFile(fs.readFileSync(base+filename),{linearUnit:'millimeter',linearDeflectionType:'absolute_value',linearDeflection:0.03,angularDeflection:0.35});
  if(!r.success) throw Error(filename);
  let shapes=r.meshes.map((m,k)=>{
    let pos=m.attributes.position.array,tri=m.index.array,min=[1e6,1e6,1e6],max=[-1e6,-1e6,-1e6];
    pos.forEach((x,j)=>{min[j%3]=Math.min(min[j%3],x);max[j%3]=Math.max(max[j%3],x)});
    let dims=min.map((x,j)=>max[j]-x);
    let name=m.name, color=m.color
    return {k,name,color,min,max,dims,pos:pos.map(x=>Math.round(x*1000)),tri}
  });
  console.log(id,shapes.length,shapes.reduce((a,m)=>a+m.tri.length/3,0));
  let geom=shapes.map(({pos,tri,...q})=>q)
  fs.writeFileSync('work/'+id+'.json',JSON.stringify(shapes))
  fs.writeFileSync('work/'+id+'-bounds.json',JSON.stringify(geom,null,2))
  geom.forEach(({k,name,color,min,max,dims})=>{if(Math.max(...dims)>4||id=='uwb')console.log(k,name, [min,max,dims].map(a=>a.map(x=>+x.toFixed(3)).join(',')).join('  '))})
}
})
