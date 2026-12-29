/* The logical raster is fixed. Zoom changes only magnification. */
"use strict";
const Grid = (() => {
  const ppm = 10;
  const pixel = meters => Math.round(meters * ppm);
  const pretty = n => Number(n.toFixed(3));
  const xy = (x, y) => "X " + x.toFixed(1) + "   Y " + y.toFixed(1) + " m";
  function project(x, y, view) {
    return [view.w / 2 + (pixel(x) - view.x) * view.z, view.h / 2 - (pixel(y) - view.y) * view.z];
  }
  function locate(u, v, view) {
    return [(view.x + (u - view.w / 2) / view.z) / ppm,
            (view.y - (v - view.h / 2) / view.z) / ppm];
  }
  function zoom(view, z, u = view.w/2, v = view.h/2) {
    const [x, y] = locate(u, v, view);
    view.z = Math.min(64, Math.max(.03125, z));
    view.x = x * ppm - (u - view.w/2) / view.z;
    view.y = y * ppm + (v - view.h/2) / view.z;
  }
  function fit(view, points, native=false) {
    const xs = points.map(p => pixel(p[0])), ys = points.map(p => pixel(p[1]));
    const left = Math.min(...xs), right = Math.max(...xs), bottom = Math.min(...ys), top = Math.max(...ys);
    view.x = points.length ? (left+right)/2 : 0;
    view.y = points.length ? (top+bottom)/2 : 0;
    view.z = !points.length || native ? 1 : Math.min(64, Math.max(.03125,
      Math.min((view.w - 160) / Math.max(right-left, 10), (view.h - 144) / Math.max(top-bottom, 10))));
  }
  function exportView(view) {
    return {x: Math.round(view.x), y: Math.round(view.y), z:1,
      w: 2*Math.ceil(view.w / view.z / 2)+1, h: 2*Math.ceil(view.h / view.z / 2)+1};
  }
  return {ppm,pixel,pretty,xy,project,locate,zoom,fit,exportView};
})();
if (typeof module !== "undefined") module.exports = Grid;
