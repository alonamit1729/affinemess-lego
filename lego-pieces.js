/* Geometry of the pieces that aren't plain bricks (Bonsai, 2026-12-30), for the 3D viewer (three r128, a global) and the
   step pictures (three as a module). LEGO_PIECES.geometry(THREE, w, h, shape, H) returns a non-indexed BufferGeometry in
   mm, origin at the bottom centre of the piece's w x h footprint, in three's axes: x = model x, y = up, z = -model y.
   H = height in plates. shape.s: plain (undefined), tile, round, oval, slope, clip, leaves, arm, leaf; shape.d = direction
   (0 = +x, 1 = +y, 2 = -x, 3 = -y); arm and leaf hang on the clip of the 1x1 clip plate whose cell they are given, tilted by
   shape.a degrees (up is positive); leaf: L x W studs, S = -1, 0, 1 sideways offset in half studs. */
(function () {
  const P = 3.2, HALF = Math.PI / 2;
  function geometry(THREE, w, h, shape, H) {
    shape = shape || {}; H = (H || 1) * P;
    const parts = [], add = g => { parts.push(g.index ? g.toNonIndexed() : g); return g; };
    const box = (x0, x1, y0, y1, z0, z1) => { const g = new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0); g.translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); return add(g); };
    const stud = (x, y, z) => { const g = new THREE.CylinderGeometry(2.4, 2.4, 1.7, 14, 1, false); g.translate(x, y + 0.85, -z); return add(g); };
    const prism = (pts, y0, y1) => { const s = new THREE.Shape(pts.map(p => new THREE.Vector2(p[0], p[1]))); const g = new THREE.ExtrudeGeometry(s, { depth: y1 - y0, bevelEnabled: false }); g.rotateX(-HALF); g.translate(0, y0, 0); return add(g); };
    const pill = (L, W) => {   // rounded ends along x
      const r = W / 2, c = L / 2 - r, pts = [];
      for (let i = 0; i <= 16; i++) pts.push([c + r * Math.cos(-HALF + Math.PI * i / 16), r * Math.sin(-HALF + Math.PI * i / 16)]);
      for (let i = c > 0 ? 0 : 1; i < (c > 0 ? 17 : 16); i++) pts.push([-c + r * Math.cos(HALF + Math.PI * i / 16), r * Math.sin(HALF + Math.PI * i / 16)]);
      return pts;
    };
    const X = w * 4 - 0.1, Y = h * 4 - 0.1, s = shape.s;
    let turn = 0, tilt = 0;
    if (!s || s === "tile" || s === "clip") {
      box(-X, X, 0, H, -Y, Y);
      if (s !== "tile") for (let a = 0; a < w; a++) for (let b = 0; b < h; b++) stud((a - (w - 1) / 2) * 8, H, (b - (h - 1) / 2) * 8);
      if (s === "clip") { box(3.9, 6.3, 0.7, 4.1, -1.8, 1.8); box(6.3, 9.2, 0.2, 0.8, -1.8, 1.8); box(6.3, 9.2, 4.0, 4.6, -1.8, 1.8); turn = shape.d; }
    } else if (s === "round") {
      const g = new THREE.CylinderGeometry(3.9, 3.2, H, 20); g.translate(0, H / 2, 0); add(g); stud(0, H, 0);
    } else if (s === "oval") { prism(w >= h ? pill(2 * X, 2 * Y) : pill(2 * Y, 2 * X), 0, H); turn = w >= h ? 0 : 1; }
    else if (s === "slope") {
      const f = new THREE.Shape([[-3.9, 0], [3.9, 0], [3.9, H], [2.9, H], [-3.9, 1.4]].map(p => new THREE.Vector2(p[0], p[1])));
      const g = new THREE.ExtrudeGeometry(f, { depth: 7.8, bevelEnabled: false }); g.translate(0, 0, -3.9); add(g); turn = shape.d;
    } else if (s === "leaves") {   // plant leaves 4x3; stem on this cell, leaf towards -y
      const half = [[.42, .42], [.42, -.45], [1.0, -.42], [1.48, -.85], [1.2, -1.25], [1.48, -1.75], [1.15, -2.3], [.62, -2.35], [.45, -2.95], [0, -3.45]];
      prism(half.concat(half.slice(0, -1).reverse().map(p => [-p[0], p[1]])).reverse().map(p => [p[0] * 8, p[1] * 8]), 0, H);
      [[0, 0], [-1, -1], [1, -1], [-1, -2], [1, -2], [0, -3]].forEach(p => stud(p[0] * 8, H, p[1] * 8)); turn = shape.d;
    } else {   // on the clip: x runs outwards from the bar's axis, y up from it
      if (s === "arm") {
        box(4, 19.9, -2.4, 0.8, -3.9, 3.9); stud(8, 0.8, 0); stud(16, 0.8, 0);
        const g = new THREE.CylinderGeometry(1.6, 1.6, 7.8, 12); g.rotateX(HALF); add(g);
        box(0, 4.2, -1.2, 0.8, -3.9, -2.6); box(0, 4.2, -1.2, 0.8, 2.6, 3.9);
      } else { const g = prism(pill(shape.L * 8 - 0.2, shape.W * 8 - 0.2), 0.8, 4); g.translate(4 + shape.L * 4, 0, -shape.S * 4); }
      tilt = shape.a; turn = shape.d;
    }
    const n = parts.reduce((t, g) => t + g.attributes.position.count, 0), pos = new Float32Array(3 * n), nor = new Float32Array(3 * n);
    let o = 0; parts.forEach(g => { pos.set(g.attributes.position.array, o); nor.set(g.attributes.normal.array, o); o += g.attributes.position.array.length; });
    const out = new THREE.BufferGeometry(); out.setAttribute("position", new THREE.BufferAttribute(pos, 3)); out.setAttribute("normal", new THREE.BufferAttribute(nor, 3));
    if (s === "arm" || s === "leaf") { out.rotateZ(tilt * Math.PI / 180); out.translate(8, 2.4, 0); }
    if (turn) out.rotateY(turn * HALF);
    return out;
  }
  window.LEGO_PIECES = { geometry };
})();
