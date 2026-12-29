const assert = require("node:assert/strict");
const grid = require("./grid.js");
const v = {x:0,y:0,w:800,h:600,z:1};
assert.equal(grid.ppm,10);
assert.deepEqual(grid.project(0,0,v),[400,300]);
assert.deepEqual(grid.project(.1,.1,v),[401,299]);
assert.deepEqual(grid.project(-2.4,3.1,v),[376,269]);
assert.deepEqual(grid.locate(376,269,v),[-2.4,3.1]);
for (const zoom of [0.25,1,4,12,64]) {
  const before = grid.locate(123,256,v);
  grid.zoom(v,zoom,123,256);
  grid.locate(123,256,v).forEach((x,i)=>assert.ok(Math.abs(x-before[i])<1e-10));
  const png = grid.exportView(v);
  assert.equal(png.z,1);
  assert.equal(grid.project(1,0,png)[0]-grid.project(0,0,png)[0],10);
  assert.equal(grid.project(0,0,png)[1]-grid.project(0,1,png)[1],10);
  assert.ok(png.w>=v.w/zoom && png.h>=v.h/zoom);
}
grid.fit(v,[[-1,3],[11,13]]);
assert.deepEqual(grid.project(5,8,v),[400,300]);
grid.fit(v,[[-1,3],[11,13]],true);
assert.equal(v.z,1);
console.log("Passed map scale, orientation, zoom, fit and export checks.");
