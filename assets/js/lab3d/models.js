import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { materials } from './materials.js';

/* All products are modelled with airflow along local +Z, up = +Y, width along X. Units are metres. */

const BOX = new THREE.BoxGeometry(1, 1, 1);
const RBOX = new RoundedBoxGeometry(1, 1, 1, 2, .08);
const CYL = new THREE.CylinderGeometry(1, 1, 1, 36, 1);
const CYL_LO = new THREE.CylinderGeometry(1, 1, 1, 8, 1);
const CYL_OPEN = new THREE.CylinderGeometry(1, 1, 1, 48, 1, true);
const SPHERE = new THREE.SphereGeometry(1, 20, 12);
const HALF = Math.PI / 2;

const M = () => materials();

export function box(p, m, w, h, d, x = 0, y = 0, z = 0) {
  const o = new THREE.Mesh(BOX, m); o.scale.set(w, h, d); o.position.set(x, y, z); p.add(o); return o;
}
function rbox(p, m, w, h, d, x = 0, y = 0, z = 0) {
  const o = new THREE.Mesh(RBOX, m); o.scale.set(w, h, d); o.position.set(x, y, z); p.add(o); return o;
}
export function cyl(p, m, r, len, axis = 'y', x = 0, y = 0, z = 0, geo = CYL) {
  const o = new THREE.Mesh(geo, m); o.scale.set(r, len, r); o.position.set(x, y, z);
  if (axis === 'x') o.rotation.z = HALF; else if (axis === 'z') o.rotation.x = HALF;
  p.add(o); return o;
}
function sphere(p, m, r, x = 0, y = 0, z = 0, sy = 1) {
  const o = new THREE.Mesh(SPHERE, m); o.scale.set(r, r * sy, r); o.position.set(x, y, z); p.add(o); return o;
}
function mesh(p, geo, m, x = 0, y = 0, z = 0) {
  const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); p.add(o); return o;
}
function lathe(pts, seg = 40) {
  return new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r, y)), seg);
}
/* flat annulus (flange) around Y axis */
function ringGeo(rIn, rOut, t, seg = 48) {
  return lathe([[rIn, -t / 2], [rOut, -t / 2], [rOut, t / 2], [rIn, t / 2], [rIn, -t / 2]], seg);
}
function ring(p, m, rIn, rOut, t, axis = 'z', x = 0, y = 0, z = 0) {
  const o = mesh(p, ringGeo(rIn, rOut, t), m, x, y, z);
  if (axis === 'x') o.rotation.z = HALF; else if (axis === 'z') o.rotation.x = HALF;
  return o;
}
function bolts(p, m, r, n, axis, at, size = .008, len = .02) {
  for (let i = 0; i < n; i++) {
    const a = i / n * Math.PI * 2 + Math.PI / n, c = Math.cos(a) * r, s = Math.sin(a) * r;
    if (axis === 'z') cyl(p, m, size, len, 'z', c, s, at, CYL_LO);
    else cyl(p, m, size, len, 'y', c, at, s, CYL_LO);
  }
}
/* rectangular tube along Z: outer w×h, wall t */
function tube(p, m, w, h, l, t = .008, z = 0, mIn) {
  const g = new THREE.Group(); g.position.z = z; p.add(g);
  box(g, m, w, t, l, 0, h / 2 - t / 2, 0); box(g, m, w, t, l, 0, -h / 2 + t / 2, 0);
  box(g, m, t, h - 2 * t, l, w / 2 - t / 2, 0, 0); box(g, m, t, h - 2 * t, l, -w / 2 + t / 2, 0, 0);
  if (mIn) {
    const i = t * 1.2;
    box(g, mIn, w - 2 * i, .002, l * .999, 0, h / 2 - i, 0); box(g, mIn, w - 2 * i, .002, l * .999, 0, -h / 2 + i, 0);
    box(g, mIn, .002, h - 2 * i, l * .999, w / 2 - i, 0, 0); box(g, mIn, .002, h - 2 * i, l * .999, -w / 2 + i, 0, 0);
  }
  return g;
}
/* picture-frame (flange) in XY plane */
function frame(p, m, w, h, f, d, z = 0, y = 0) {
  box(p, m, w + 2 * f, f, d, 0, y + h / 2 + f / 2, z); box(p, m, w + 2 * f, f, d, 0, y - h / 2 - f / 2, z);
  box(p, m, f, h, d, w / 2 + f / 2, y, z); box(p, m, f, h, d, -w / 2 - f / 2, y, z);
}
/* picture-frame in XZ plane (horizontal) */
function frameH(p, m, w, d, f, t, y = 0, x = 0, z = 0) {
  box(p, m, w + 2 * f, t, f, x, y, z + d / 2 + f / 2); box(p, m, w + 2 * f, t, f, x, y, z - d / 2 - f / 2);
  box(p, m, f, t, d, x + w / 2 + f / 2, y, z); box(p, m, f, t, d, x - w / 2 - f / 2, y, z);
}
function openCyl(p, r, len, axis = 'z', x = 0, y = 0, z = 0, mOut = M().galv) {
  cyl(p, mOut, r, len, axis, x, y, z, CYL_OPEN);
  cyl(p, M().inside, r * .992, len * .998, axis, x, y, z, CYL_OPEN);
}
/* closed polygon from a 2D polyline offset by thickness t */
function stripShape(pts, t) {
  const s = new THREE.Shape(), n = pts.length, off = [];
  for (let i = 0; i < n; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)];
    let dx = b[0] - a[0], dy = b[1] - a[1]; const l = Math.hypot(dx, dy) || 1;
    off.push([pts[i][0] - dy / l * t, pts[i][1] + dx / l * t]);
  }
  s.moveTo(...pts[0]); for (let i = 1; i < n; i++) s.lineTo(...pts[i]);
  for (let i = n - 1; i >= 0; i--) s.lineTo(...off[i]);
  s.closePath(); return s;
}
/* extrude a profile drawn in (z, y) along X, centred */
function profileX(shape, width) {
  const g = new THREE.ExtrudeGeometry(shape, { depth: width, bevelEnabled: false, curveSegments: 8 });
  g.rotateY(-HALF); g.translate(width / 2, 0, 0);
  return g;
}
/* extrude a profile drawn in (x, z) along Y, centred */
function profileY(shape, height) {
  const g = new THREE.ExtrudeGeometry(shape, { depth: height, bevelEnabled: false, curveSegments: 8 });
  g.rotateX(HALF); g.translate(0, height / 2, 0);
  return g;
}

/* ------------------------------------------------------------------ controller */
export class Ctl {
  constructor() {
    this.open = 1; this.target = 1; this.rate = 1.2; this.speed = 0; this.speedTarget = 0; this.rot = 0;
    this.hooks = []; this.spinners = []; this.modulate = false; this.phase = Math.random() * 6; this._last = -1;
  }
  set(open, rate) { this.target = open; if (rate) this.rate = rate; }
  update(dt, t) {
    if (this.modulate) this.target = .5 + .38 * Math.sin(t * .5 + this.phase);
    const d = this.target - this.open;
    if (d) this.open += Math.sign(d) * Math.min(Math.abs(d), dt * this.rate);
    if (this.open !== this._last) { for (const h of this.hooks) h(this.open); this._last = this.open; }
    if (this.spinners.length) {
      this.speed += (this.speedTarget - this.speed) * Math.min(1, dt * .9);
      this.rot += this.speed * dt;
      for (const s of this.spinners) s.rotation.z = this.rot;
    }
  }
  get active() { return this.spinners.length > 0 || this.hooks.length > 0; }
}

function dyn(p, x = 0, y = 0, z = 0) {
  const g = new THREE.Group(); g.position.set(x, y, z); g.userData.dyn = true; p.add(g); return g;
}

/* ------------------------------------------------------------------ bake: merge static meshes per material */
const _m = new THREE.Matrix4();
function prep(geo, matrix) {
  let g = geo.index ? geo.toNonIndexed() : geo.clone();
  for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k);
  if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
  if (!g.attributes.normal) g.computeVertexNormals();
  g.morphAttributes = {};
  g.applyMatrix4(matrix);
  return g;
}
export function bake(root) {
  root.updateMatrixWorld(true);
  const run = (node) => {
    const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
    const buckets = new Map(), dead = [], dyns = [];
    const walk = (n) => {
      for (const c of n.children) {
        if (c.userData.dyn) { dyns.push(c); continue; }
        if (c.isMesh && !c.isInstancedMesh && !c.userData.keep) {
          _m.multiplyMatrices(inv, c.matrixWorld);
          if (!buckets.has(c.material)) buckets.set(c.material, []);
          buckets.get(c.material).push(prep(c.geometry, _m));
          dead.push(c);
        }
        walk(c);
      }
    };
    walk(node);
    for (const c of dead) { c.removeFromParent(); }
    for (const [mat, geos] of buckets) {
      const g = mergeGeometries(geos, false); geos.forEach(x => x.dispose());
      const o = new THREE.Mesh(g, mat); o.userData.baked = true; node.add(o);
    }
    dyns.forEach(run);
  };
  run(root);
  return root;
}

/* ------------------------------------------------------------------ dampers */
function bladeGeo(kind, chord, width) {
  if (kind === 'flat') return new THREE.BoxGeometry(width, chord, .012);
  const pts = [], n = 16;
  if (kind === '3v') {
    for (let i = 0; i <= 12; i++) {
      const y = -chord / 2 + chord * i / 12, z = [0, .014, 0, -.014][i % 4];
      pts.push([z, y]);
    }
    return profileX(stripShape(pts, .003), width);
  }
  const s = new THREE.Shape();
  for (let i = 0; i <= n; i++) { const t = i / n, y = -chord / 2 + chord * t; s[i ? 'lineTo' : 'moveTo'](.024 * Math.pow(Math.sin(Math.PI * t), .7) * (1 - .3 * t), y); }
  for (let i = n; i >= 0; i--) { const t = i / n, y = -chord / 2 + chord * t; s.lineTo(-.006 * Math.sin(Math.PI * t), y); }
  return profileX(s, width);
}

function actuator(p, x, y, z, rotY = 0) {
  const g = new THREE.Group(); g.position.set(x, y, z); g.rotation.y = rotY; p.add(g);
  rbox(g, M().actuator, .085, .22, .13, 0, 0, 0);
  box(g, M().accent, .087, .03, .06, 0, .07, .02);
  box(g, M().label, .087, .05, .07, 0, -.04, .01);
  cyl(g, M().actuator, .018, .05, 'x', -.06, -.06, 0);
  cyl(g, M().rubber, .006, .08, 'y', .02, -.15, -.04);
  box(g, M().galv, .01, .26, .18, -.048, 0, 0);
  return g;
}

function fusibleLink(p, x, y, z) {
  box(p, M().brass, .03, .012, .004, x, y, z);
  box(p, M().galv, .004, .05, .004, x - .018, y + .02, z); box(p, M().galv, .004, .05, .004, x + .018, y + .02, z);
}

function retainingAngles(p, w, h, z, f = .05) {
  frame(p, M().galvHeavy, w, h, f, .004, z);
  frame(p, M().galvHeavy, w, h, .006, f * .8, z + (z > 0 ? -f * .4 : f * .4));
}

/* Multi-blade damper in a sleeve. */
export function bladeDamper(o = {}) {
  const { w = .6, h = .6, blade = 'flat', sleeve = .45, act = true, heat = false, fusible = false, opposed = true,
    oow = false, angles = true, spring = false, frameDepth = .2, actOn = 'x' } = o;
  const g = new THREE.Group(), ctl = new Ctl();
  const f = .05, W = w + 2 * f, H = h + 2 * f, L = oow ? sleeve + .35 : sleeve;
  const zD = oow ? -L / 2 + .16 : 0;
  tube(g, M().galv, W + .016, H + .016, L, .008, 0, M().inside);
  frame(g, M().galv, W + .016, H + .016, .025, .03, L / 2 - .015);
  frame(g, M().galv, W + .016, H + .016, .025, .03, -L / 2 + .015);
  frame(g, M().galvHeavy, w, h, f, frameDepth, zD);
  const n = o.n || Math.max(2, Math.round(h / .15)), pitch = h / n;
  const geo = bladeGeo(blade, pitch * 1.08, w - .008);
  for (let i = 0; i < n; i++) {
    const y = -h / 2 + pitch * (i + .5), b = dyn(g, 0, y, zD);
    mesh(b, geo, blade === 'flat' ? M().galv : M().galvHeavy);
    cyl(b, M().alu, .007, w + .14, 'x');
    if (blade !== 'flat') box(b, M().rubber, w - .02, .008, .006, 0, pitch * .54, 0);
    const s = opposed && i % 2 ? -1 : 1;
    ctl.hooks.push((v) => { b.rotation.x = s * v * HALF * .96; });
  }
  if (act) {
    const ax = actOn === 'x' ? W / 2 + .07 : 0;
    actuator(g, ax, -h / 2 + pitch * .5, zD + (actOn === 'x' ? 0 : 0));
    cyl(g, M().galv, .012, .08, 'x', W / 2 + .03, -h / 2 + pitch * .5, zD);
  }
  if (heat) {
    cyl(g, M().actuator, .02, .09, 'z', -w / 2 + .1, h / 2 - .03, zD + .08);
    box(g, M().brass, .025, .012, .02, -w / 2 + .1, h / 2 - .03, zD + .135);
    cyl(g, M().rubber, .006, .3, 'x', -w / 2 + .1 + .15, h / 2 + f + .02, zD + .08);
  }
  if (fusible) fusibleLink(g, 0, h / 2 - .03, zD + .12);
  if (spring) {
    const sp = new THREE.TorusGeometry(.03, .004, 6, 24, Math.PI * 5);
    const o2 = mesh(g, sp, M().paintDark, -W / 2 - .03, -h / 2 + pitch * .5, zD); o2.rotation.y = HALF;
  }
  if (angles && !oow) { retainingAngles(g, W + .016, H + .016, .11); retainingAngles(g, W + .016, H + .016, -.11); }
  if (oow) {
    retainingAngles(g, W + .016, H + .016, L / 2 - .12);
    const dz = zD + .02;
    box(g, M().galvHeavy, .006, h * .7, .2, -(W + .016) / 2 - .004, 0, dz);
    rbox(g, M().actuator, .02, .04, .03, -(W + .016) / 2 - .014, h * .2, dz + .06);
    rbox(g, M().actuator, .02, .04, .03, -(W + .016) / 2 - .014, -h * .2, dz + .06);
  }
  g.userData.ctl = ctl; g.userData.size = Math.max(W, H, L);
  return g;
}

/* Curtain-type fire damper (Type B: blade pack out of the air stream). */
export function curtainDamper(o = {}) {
  const { w = .6, h = .5, sleeve = .4, dynamic = false, angles = true } = o;
  const g = new THREE.Group(), ctl = new Ctl();
  const f = .04, pack = .11, W = w + 2 * f, H = h + pack + 2 * f;
  const cy = pack / 2;
  tube(g, M().galv, W + .016, H + .016, sleeve, .008, 0, M().inside);
  g.children[g.children.length - 1].position.y = cy;
  frame(g, M().galv, W + .016, H + .016, .025, .03, sleeve / 2 - .015, cy);
  frame(g, M().galv, W + .016, H + .016, .025, .03, -sleeve / 2 + .015, cy);
  frame(g, M().galvHeavy, w, h + pack, f, .12, 0, cy);
  box(g, M().galvHeavy, w, .012, .12, 0, h / 2, 0);
  const n = 9, pitch = h / n, top = h / 2 + pack - .01;
  const bg = new THREE.BoxGeometry(w - .01, pitch * 1.08, .006, 1, 1, 1);
  for (let i = 0; i < n; i++) {
    const b = dyn(g, 0, 0, (i % 2 ? .006 : -.006));
    mesh(b, bg, M().galv);
    box(b, M().galvHeavy, w - .01, .006, .012, 0, -pitch * .5, 0);
    const yOpen = top - pitch * .5 - i * (pack - pitch - .01) / n, yShut = h / 2 - pitch * (i + .5);
    ctl.hooks.push((v) => { b.position.y = yShut + (yOpen - yShut) * v; });
  }
  fusibleLink(g, 0, h / 2 - .02, .03);
  if (dynamic) {
    for (const s of [-1, 1]) {
      cyl(g, M().paintDark, .028, .03, 'z', s * (w / 2 - .05), h / 2 + pack - .035, .045);
      box(g, M().alu, .012, h * .9, .002, s * (w / 2 - .05), .0, .062);
      box(g, M().galvHeavy, .05, .03, .03, s * (w / 2 - .04), -h / 2 + .02, .04);
    }
  }
  if (angles) { retainingAngles(g, W + .016, H + .016, .1); retainingAngles(g, W + .016, H + .016, -.1); }
  g.userData.ctl = ctl; ctl.rate = 1.6; g.userData.size = Math.max(W, H, sleeve);
  return g;
}

export function roundDamper(o = {}) {
  const { d = .4, len = .4, act = true, manual = false, seal = true, heat = false, angles = false } = o;
  const g = new THREE.Group(), ctl = new Ctl(), r = d / 2;
  openCyl(g, r, len);
  for (const z of [-len / 2 + .03, len / 2 - .03]) mesh(g, new THREE.TorusGeometry(r, .006, 6, 48), M().galv, 0, 0, z);
  const b = dyn(g);
  cyl(b, M().galvHeavy, r - .006, .01, 'z');
  if (seal) mesh(b, new THREE.TorusGeometry(r - .006, .006, 6, 48), M().rubber);
  cyl(b, M().alu, .009, d + .12, 'x');
  cyl(g, M().galv, .02, .02, 'x', r + .01, 0, 0); cyl(g, M().galv, .02, .02, 'x', -r - .01, 0, 0);
  if (act) actuator(g, r + .1, 0, 0);
  if (manual) {
    mesh(g, new THREE.CylinderGeometry(.07, .07, .006, 24, 1, false, -.6, 1.2).rotateZ(HALF), M().galvHeavy, r + .045, 0, 0);
    box(b, M().paintDark, .012, .12, .02, r + .055, .05, 0);
    box(b, M().accent, .014, .03, .024, r + .055, .11, 0);
  }
  if (heat) { cyl(g, M().actuator, .018, .08, 'y', -r * .4, r + .03, .08); box(g, M().brass, .02, .02, .02, -r * .4, r + .08, .08); }
  if (angles) for (const z of [-.1, .1]) ring(g, M().galvHeavy, r + .005, r + .07, .004, 'z', 0, 0, z);
  ctl.hooks.push((v) => { b.rotation.x = v * HALF * .97; });
  g.userData.ctl = ctl; g.userData.size = Math.max(d, len) + .2;
  return g;
}

/* Gravity backdraft / pressure relief damper. */
export function gravityDamper(o = {}) {
  const { w = .6, h = .6, relief = false } = o;
  const g = new THREE.Group(), ctl = new Ctl();
  const f = .05;
  frame(g, M().alu, w, h, f, .1);
  box(g, M().aluDark, w + 2 * f, h + 2 * f, .004, 0, 0, -.052);
  const n = Math.max(3, Math.round(h / .12)), pitch = h / n;
  for (let i = 0; i < n; i++) {
    const yTop = h / 2 - pitch * i, b = dyn(g, 0, yTop, .02);
    box(b, M().alu, w - .01, pitch * 1.04, .004, 0, -pitch * .52, 0);
    box(b, M().rubber, w - .01, .01, .006, 0, -pitch * 1.03, -.004);
    cyl(g, M().alu, .006, w + .02, 'x', 0, yTop, .02);
    if (relief) {
      box(b, M().paintDark, .01, .01, .16, w / 2 + f + .012, -.004, .08);
      cyl(b, M().paintDark, .022, .018, 'x', w / 2 + f + .02, -.004, .15);
      cyl(g, M().alu, .006, .05, 'x', w / 2 + f + .01, yTop, .02);
    }
    ctl.hooks.push((v) => { b.rotation.x = -v * 1.15; });
  }
  if (relief) {
    box(g, M().label, .004, .06, .1, w / 2 + f + .002, -h / 2 + .06, 0);
    box(g, M().accent, .005, .012, .1, w / 2 + f + .003, -h / 2 + .095, 0);
  }
  g.userData.ctl = ctl; ctl.rate = 2.2; g.userData.size = Math.max(w, h) + .1;
  return g;
}

/* Ceiling radiation damper with diffuser. Airflow is down (-Y). */
export function ceilingDamper(o = {}) {
  const { d = .3, boot = true, s = .45 } = o;
  const g = new THREE.Group(), ctl = new Ctl(), r = d / 2;
  const yc = boot ? .06 : 0;
  openCyl(g, r, .09, 'y', 0, yc, 0);
  ring(g, M().galvHeavy, r, r + .007, .008, 'y', 0, yc - .025, 0);
  ring(g, M().galvHeavy, r - .012, r, .005, 'y', 0, yc - .004, 0);
  const sh = new THREE.Shape(); sh.absarc(0, 0, r - .006, 0, Math.PI, false); sh.closePath();
  const bg = new THREE.ExtrudeGeometry(sh, { depth: .004, bevelEnabled: false, curveSegments: 24 });
  bg.translate(0, 0, -.002); bg.rotateX(-HALF);
  for (const sgn of [1, -1]) {
    const b = dyn(g, 0, yc, 0);
    const m1 = mesh(b, bg, M().galvHeavy), m2 = mesh(b, bg, M().wool, 0, .006, 0);
    m2.scale.set(.86, 2, .86);
    if (sgn < 0) { m1.rotation.y = Math.PI; m2.rotation.y = Math.PI; }
    ctl.hooks.push((v) => { b.rotation.x = sgn * v * 1.45; });
  }
  cyl(g, M().alu, .004, d, 'x', 0, yc, 0);
  for (const sx of [-1, 1]) { const t = mesh(g, new THREE.TorusGeometry(.011, .0025, 6, 18), M().alu, sx * (r - .035), yc, 0); t.rotation.y = HALF; }
  const link = dyn(g, 0, yc + r * .88, 0);
  fusibleLink(link, 0, 0, 0);
  ctl.hooks.push((v) => { link.visible = v > .6; });
  if (boot) {
    const dif = -.15;
    tube(g, M().galv, s, s, .13, .006, 0, M().inside).rotation.x = HALF;
    g.children[g.children.length - 1].position.y = -.075;
    box(g, M().galv, s, .006, s, 0, -.008, 0);
    frameH(g, M().paintLight, s, s, .09, .012, dif);
    for (let i = 1; i <= 3; i++) { const a = s - i * .1; frameH(g, M().paintLight, a, a, .014, .03, dif - .012); }
    box(g, M().paintLight, .1, .012, .1, 0, dif - .02, 0);
  }
  g.userData.ctl = ctl; ctl.rate = 1.5; g.userData.size = boot ? s + .2 : d + .05;
  return g;
}

/* Corridor damper: ceiling-mounted, airflow vertical, with grille below. */
export function corridorDamper(o = {}) {
  const { w = .6, h = .3 } = o;
  const g = new THREE.Group();
  const d = bladeDamper({ w, h, blade: 'flat', sleeve: .35, angles: false, act: true });
  d.rotation.x = HALF; g.add(d);
  const gy = -.2;
  box(g, M().paintLight, w + .2, .015, h + .2, 0, gy, 0);
  for (let i = 0; i < 9; i++) box(g, M().paintDark, w, .02, .01, 0, gy - .005, -h / 2 + h * i / 8);
  g.children[0].position.y = 0;
  g.userData.ctl = d.userData.ctl; g.userData.size = w + .3;
  return g;
}

/* ------------------------------------------------------------------ VAV */
export function vavBox(o = {}) {
  const { bypass = false, w = .5, h = .32, l = .75, d = .25 } = o;
  const g = new THREE.Group(), ctl = new Ctl();
  tube(g, M().galv, w, h, l, .008, 0, M().inside);
  box(g, M().galv, w, h, .006, 0, 0, -l / 2 + .003);
  frame(g, M().galv, w - .016, h - .016, .02, .03, l / 2 - .015);
  box(g, M().inside, w - .02, h - .02, .004, 0, 0, l / 2 - .3);
  const zc = -l / 2 - .11;
  openCyl(g, d / 2, .22, 'z', 0, 0, zc);
  mesh(g, new THREE.TorusGeometry(d / 2, .005, 6, 40), M().galv, 0, 0, zc - .08);
  cyl(g, M().alu, .005, d * .96, 'x', 0, 0, zc - .06); cyl(g, M().alu, .005, d * .96, 'y', 0, 0, zc - .06);
  cyl(g, M().alu, .016, .02, 'z', 0, 0, zc - .06);
  const b = dyn(g, 0, 0, zc + .04);
  cyl(b, M().galvHeavy, d / 2 - .006, .008, 'z');
  cyl(b, M().alu, .007, d + .05, 'x');
  ctl.hooks.push((v) => { b.rotation.x = v * HALF * .95; });
  // controller + actuator
  const cx = w / 2 + .07;
  rbox(g, M().actuator, .1, .16, .2, cx, 0, -l / 2 + .14);
  box(g, M().accent, .102, .02, .08, cx, .05, -l / 2 + .18);
  rbox(g, M().paintLight, .07, .14, .16, cx, 0, -l / 2 + .38);
  box(g, M().label, .072, .04, .1, cx, .03, -l / 2 + .38);
  cyl(g, M().alu, .007, cx - d / 2, 'x', d / 2 + (cx - d / 2) / 2, 0, zc + .04);
  const tubeTo = (m, dy) => {
    const c = new THREE.CatmullRomCurve3([new THREE.Vector3(0, d / 2 + .01, zc - .06), new THREE.Vector3(0, d / 2 + .06 + dy, zc - .03),
      new THREE.Vector3(cx * .6, h / 2 + .03 + dy, -l / 2 + .05), new THREE.Vector3(cx, .08 + dy * .3, -l / 2 + .1)]);
    mesh(g, new THREE.TubeGeometry(c, 24, .004, 5), m);
  };
  tubeTo(M().tubeBlue, 0); tubeTo(M().tubeRed, .015);
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) box(g, M().galvHeavy, .04, .004, .05, sx * (w / 2 + .02), h / 2 + .002, sz * (l / 2 - .06));
  box(g, M().label, .004, .08, .16, -w / 2 - .002, 0, .05);
  if (bypass) {
    tube(g, M().galv, .3, .14, .12, .006, 0, M().inside).rotation.x = HALF;
    g.children[g.children.length - 1].position.set(0, -h / 2 - .06, .1);
    const bb = dyn(g, -w / 2 - .01, -h / 2 + .06, .1);
    box(bb, M().paintDark, .01, .1, .012, 0, -.04, 0);
    ctl.hooks.push((v) => { bb.rotation.x = (1 - v) * 1.1; });
  }
  ctl.modulate = true; ctl.rate = .6;
  g.userData.ctl = ctl; g.userData.size = l + .3;
  return g;
}

/* ------------------------------------------------------------------ fans */
function fanBlade(r0, r1, chord, tw0, tw1, thick = .008) {
  const span = r1 - r0, g = new THREE.BoxGeometry(chord, span, thick, 6, 10, 1);
  const p = g.attributes.position, v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    const t = (v.y + span / 2) / span, a = tw0 + (tw1 - tw0) * t, ch = 1 - .3 * t;
    const x = v.x * ch, z = v.z + .12 * chord * ch * (1 - Math.pow(2 * v.x / chord, 2));
    const c = Math.cos(a), s = Math.sin(a);
    p.setXYZ(i, x * c + z * s, v.y + (r0 + r1) / 2, -x * s + z * c);
  }
  g.computeVertexNormals();
  return g;
}

function axialImpeller(p, r, n = 9, hubR = r * .38, mat = M().aluMatte) {
  const imp = dyn(p);
  cyl(imp, M().aluDark, hubR, .14, 'z');
  sphere(imp, M().aluDark, hubR, 0, 0, -.07, 1).scale.z = .6 * hubR;
  const bg = fanBlade(hubR * .95, r * .97, r * .62, .95, .45);
  for (let i = 0; i < n; i++) { const b = mesh(imp, bg, mat); b.rotation.z = i / n * Math.PI * 2; }
  return imp;
}

export function axialFan(o = {}) {
  const { d = .8, len = .75, feet = true, smoke = false, atex = false, bell = false, motorCol = M().motor } = o;
  const g = new THREE.Group(), ctl = new Ctl(), r = d / 2;
  openCyl(g, r + .008, len);
  for (const z of [-len / 2, len / 2]) {
    ring(g, smoke ? M().paintDark : M().galvHeavy, r + .006, r + (smoke ? .085 : .06), smoke ? .016 : .012, 'z', 0, 0, z);
    bolts(g, smoke ? M().galvHeavy : M().paintDark, r + (smoke ? .05 : .035), 16, 'z', z, .006, .026);
  }
  const mr = r * .3, ml = len * .55;
  cyl(g, motorCol, mr, ml, 'z', 0, 0, .06);
  for (let i = 0; i < 14; i++) { const a = i / 14 * Math.PI * 2; box(g, motorCol, .012, .025, ml * .9, Math.cos(a) * mr, Math.sin(a) * mr, .06).rotation.z = a + HALF; }
  sphere(g, motorCol, mr * .98, 0, 0, .06 + ml / 2).scale.z = .35 * mr;
  for (let i = 0; i < 4; i++) {
    const a = i / 4 * Math.PI * 2 + Math.PI / 4, rr = (mr + r) / 2;
    const s = box(g, M().galvHeavy, r - mr + .01, .012, ml * .6, Math.cos(a) * rr, Math.sin(a) * rr, .1); s.rotation.z = a;
  }
  rbox(g, M().paintDark, .14, .1, .16, 0, r + .06, .05);
  cyl(g, M().rubber, .015, .08, 'z', 0, r + .06, .16);
  if (smoke) box(g, M().label, .16, .004, .1, 0, r + .113, -.12).rotation.z = 0;
  if (atex) {
    ring(g, M().brass, r - .004, r + .002, len * .3, 'z', 0, 0, -.12);
    box(g, M().accent, .12, .1, .004, r * .55, r * .72, len / 2 + .008).material = new THREE.MeshStandardMaterial({ color: 0xf3c316, roughness: .5 });
  }
  const imp = axialImpeller(g, r, smoke ? 12 : 9, r * (smoke ? .3 : .38), atex ? M().aluDark : M().aluMatte);
  imp.position.z = -len * .22;
  ctl.spinners.push(imp);
  if (bell) {
    const b = mesh(g, lathe([[r + .005, 0], [r + .02, -.05], [r + .07, -.1], [r + .14, -.12]], 48).rotateX(-HALF), M().galv, 0, 0, -len / 2);
    b.material = M().galvIn;
  }
  if (feet) for (const z of [-len / 2 + .1, len / 2 - .1]) {
    box(g, M().galvHeavy, d * .9, .012, .08, 0, -r - .09, z);
    box(g, M().galvHeavy, .012, .1, .08, -d * .3, -r - .04, z); box(g, M().galvHeavy, .012, .1, .08, d * .3, -r - .04, z);
  }
  g.userData.ctl = ctl; g.userData.size = Math.max(d + .15, len);
  return g;
}

/* Roof-mounted smoke exhaust fan: vertical axial on a curb, upblast. */
export function roofSmokeFan(o = {}) {
  const { d = .9 } = o;
  const g = new THREE.Group();
  const f = axialFan({ d, len: .8, feet: false, smoke: true, motorCol: M().motor });
  f.rotation.x = -HALF; f.position.y = .9; g.add(f);
  box(g, M().galvHeavy, d + .3, .4, d + .3, 0, .2, 0);
  box(g, M().galv, d + .36, .025, d + .36, 0, .41, 0);
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) box(g, M().paintDark, .05, .07, .05, sx * (d / 2 - .02), .46, sz * (d / 2 - .02));
  const top = .9 + .4 + .005;
  const mesh2 = new THREE.Mesh(new THREE.CircleGeometry(d / 2 + .01, 40).rotateX(-HALF), M().mesh);
  mesh2.position.y = top; g.add(mesh2);
  g.userData.ctl = f.userData.ctl; g.userData.size = 1.6;
  return g;
}

export function centrifugalFan(o = {}) {
  const { r = .38, wid = .46 } = o;
  const g = new THREE.Group(), ctl = new Ctl();
  const R0 = r * 1.12, k = .5, hOut = R0 * 1.8;
  const outline = [];
  for (let i = 0; i <= 64; i++) { const t = i / 64 * Math.PI * 2, R = R0 * (1 + k * t / (Math.PI * 2)); outline.push([R * Math.cos(t), R * Math.sin(t)]); }
  const Rmax = R0 * (1 + k);
  const sh = new THREE.Shape();
  sh.moveTo(R0, hOut); sh.lineTo(R0, 0); outline.forEach(([x, y]) => sh.lineTo(x, y)); sh.lineTo(Rmax, hOut); sh.closePath();
  const hole = new THREE.Path(); hole.absarc(0, 0, r * .72, 0, Math.PI * 2, true);
  const front = sh.clone(); front.holes = [hole];
  const plateF = new THREE.ShapeGeometry(front, 32), plateB = new THREE.ShapeGeometry(sh, 32);
  const housing = M().galvIn;
  mesh(g, plateF, housing, 0, 0, wid / 2); mesh(g, plateB, housing, 0, 0, -wid / 2);
  // scroll wrap ribbon
  const pts = [[R0, hOut], [R0, 0], ...outline, [Rmax, hOut]], pos = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const [a, b] = [pts[i], pts[i + 1]];
    pos.push(a[0], a[1], -wid / 2, b[0], b[1], -wid / 2, b[0], b[1], wid / 2, a[0], a[1], -wid / 2, b[0], b[1], wid / 2, a[0], a[1], wid / 2);
  }
  const rg = new THREE.BufferGeometry(); rg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); rg.computeVertexNormals();
  mesh(g, rg, housing);
  // edge flanges / lock seams
  const seam = (z) => { for (let i = 0; i < pts.length - 1; i++) { const [a, b] = [pts[i], pts[i + 1]], L = Math.hypot(b[0] - a[0], b[1] - a[1]); const s = box(g, M().galvHeavy, L + .004, .022, .022, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z); s.rotation.z = Math.atan2(b[1] - a[1], b[0] - a[0]); } };
  seam(wid / 2); seam(-wid / 2);
  frameH(g, M().galvHeavy, Rmax - R0, wid, .04, .02, hOut, (R0 + Rmax) / 2);
  // inlet bellmouth
  mesh(g, lathe([[r * .72, 0], [r * .74, .03], [r * .82, .07], [r * .95, .085]], 48).rotateX(HALF), M().galv, 0, 0, wid / 2);
  mesh(g, lathe([[r * .72, 0], [r * .7, -.08]], 48).rotateX(HALF), M().galvIn, 0, 0, wid / 2);
  // impeller: backward curved
  const imp = dyn(g);
  cyl(imp, M().paintDark, r, .01, 'z', 0, 0, -wid / 2 + .05);
  mesh(imp, lathe([[r, 0], [r * .8, .05], [r * .66, .07]], 48).rotateX(HALF), M().paint, 0, 0, wid / 2 - .1);
  cyl(imp, M().paintDark, r * .18, .1, 'z', 0, 0, -wid / 2 + .1);
  const nb = 12, span = wid - .16;
  for (let i = 0; i < nb; i++) {
    const bg = new THREE.BoxGeometry(r * .55, span, .007, 6, 1, 1), p = bg.attributes.position, v = new THREE.Vector3();
    for (let j = 0; j < p.count; j++) { v.fromBufferAttribute(p, j); const t = v.x / (r * .55) + .5; p.setXYZ(j, v.x + r * .72, v.z + .05 * Math.sin(Math.PI * t) - .03 * t, v.y); }
    bg.computeVertexNormals();
    const b = mesh(imp, bg, M().paint, 0, 0, -wid / 2 + .05 + span / 2);
    b.rotation.z = i / nb * Math.PI * 2;
  }
  ctl.spinners.push(imp);
  // motor + pedestal
  cyl(g, M().motor, r * .42, .42, 'z', 0, 0, -wid / 2 - .25);
  for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2; box(g, M().motor, .012, .02, .38, Math.cos(a) * r * .42, Math.sin(a) * r * .42, -wid / 2 - .25).rotation.z = a + HALF; }
  rbox(g, M().paintDark, .14, .1, .14, 0, r * .42 + .05, -wid / 2 - .2);
  box(g, M().paintDark, r * .7, .35, .02, 0, -R0 * .9, -wid / 2 - .06);
  const bottom = R0 * (1 + k * .75), baseY = -bottom - .06;
  for (const s of [-1, 1]) box(g, M().paintDark, Rmax * 2.1, .08, .06, -.05, baseY, s * (wid / 2 + .15));
  for (const x of [-Rmax * .7, Rmax * .7]) box(g, M().paintDark, .06, .08, wid + .36, x, baseY, -.1);
  const ph = -r * .42 - baseY;
  box(g, M().paintDark, .3, ph, .3, 0, baseY + ph / 2, -wid / 2 - .25);
  for (const s of [-1, 1]) box(g, M().galvHeavy, .05, bottom * .6, .05, s * R0 * .55, baseY + bottom * .3, wid / 2 - .02);
  g.userData.ctl = ctl; g.userData.size = hOut + Rmax;
  return g;
}

export function jetFan(o = {}) {
  const { d = .4, len = 1.4, tunnel = false } = o;
  const g = new THREE.Group(), r = d / 2, sil = len * .32;
  const f = axialFan({ d, len: len - 2 * sil, feet: false, smoke: true });
  g.add(f);
  for (const s of [-1, 1]) {
    const z = s * (len / 2 - sil / 2);
    openCyl(g, r + .03, sil, 'z', 0, 0, z, M().galv);
    cyl(g, M().perforated, r * .98, sil * .98, 'z', 0, 0, z, CYL_OPEN).material = M().perforated;
    ring(g, M().galvHeavy, r + .02, r + .06, .014, 'z', 0, 0, s * (len / 2 - sil));
    const gz = s * len / 2;
    ring(g, M().galvHeavy, r - .01, r + .035, .016, 'z', 0, 0, gz);
    for (let i = 1; i <= 3; i++) mesh(g, new THREE.TorusGeometry(r * i / 3.5, .003, 4, 40), M().paintDark, 0, 0, gz);
    for (let i = 0; i < 6; i++) { const b = box(g, M().paintDark, .004, d, .004, 0, 0, gz); b.rotation.z = i / 6 * Math.PI; }
  }
  const rail = tunnel ? .6 : .35;
  for (const z of [-len * .3, len * .3]) {
    mesh(g, new THREE.TorusGeometry(r + .04, .012, 6, 40, Math.PI), M().galvHeavy, 0, 0, z);
    box(g, M().galvHeavy, d + .2, .02, .08, 0, r + .06, z);
  }
  box(g, M().galvHeavy, .08, .02, len * .8, -d * .35, r + .08, 0); box(g, M().galvHeavy, .08, .02, len * .8, d * .35, r + .08, 0);
  if (tunnel) for (const z of [-len * .3, len * .3]) box(g, M().paintDark, .05, .4, .05, 0, r + .3, z);
  if (!tunnel) { const df = box(g, M().galv, d * .9, .01, .2, 0, -r * .2, len / 2 + .1); df.rotation.x = -.4; }
  g.userData.ctl = f.userData.ctl; g.userData.size = len + .3; void rail;
  return g;
}

/* ------------------------------------------------------------------ louvers */
export function louver(o = {}) {
  const { type = 'fixed', w = 1.2, h = 1, mesh: bird = true } = o;
  const g = new THREE.Group(), ctl = new Ctl();
  const deep = { fixed: .1, acoustical: .3, 'sand-trap': .28, rain: .15, adjustable: .1, combination: .26 }[type];
  const f = .05;
  frame(g, M().aluMatte, w, h, f, deep);
  const bm = M().aluMatte;
  if (type === 'fixed' || type === 'combination') {
    const z0 = type === 'combination' ? deep / 2 - .06 : 0, pitch = .09;
    const pts = [[-.05, .045], [.04, -.035], [.05, -.035], [.05, -.02]];
    const geo = profileX(stripShape(pts, .003), w);
    for (let y = -h / 2 + .05; y < h / 2 - .02; y += pitch) mesh(g, geo, bm, 0, y, z0);
    if (type === 'combination') {
      const n = Math.round(h / .14), p = h / n, bgeo = bladeGeo('airfoil', p * 1.05, w - .01);
      for (let i = 0; i < n; i++) {
        const b = dyn(g, 0, -h / 2 + p * (i + .5), -deep / 2 + .06);
        mesh(b, bgeo, M().aluDark); cyl(b, M().alu, .006, w + .06, 'x');
        ctl.hooks.push((v) => { b.rotation.x = v * HALF * .95; });
      }
      box(g, M().aluMatte, w, .012, .012, 0, 0, -deep / 2 + .1);
      actuator(g, w / 2 + f + .06, -h / 2 + p * .5, -deep / 2 + .06);
    }
  } else if (type === 'acoustical') {
    const pitch = .16, sh = new THREE.Shape();
    const c = .3;
    for (let i = 0; i <= 12; i++) { const t = i / 12; sh[i ? 'lineTo' : 'moveTo'](-c / 2 + c * t, .035 * Math.sin(Math.PI * t)); }
    for (let i = 12; i >= 0; i--) { const t = i / 12; sh.lineTo(-c / 2 + c * t, -.012 * Math.sin(Math.PI * t)); }
    const geo = profileX(sh, w); geo.rotateX(.55);
    const geoP = profileX(stripShape([[-c / 2, -.003], [c / 2, -.003]], .004), w); geoP.rotateX(.55);
    for (let y = -h / 2 + .08; y < h / 2 - .04; y += pitch) { mesh(g, geo, bm, 0, y, 0); mesh(g, geoP, M().perforated, 0, y - .012, 0); }
  } else if (type === 'sand-trap') {
    const pitch = .1, wch = .08, fl = .03;
    const u = [[-wch / 2, fl], [-wch / 2, 0], [wch / 2, 0], [wch / 2, fl]];
    const geoA = profileY(stripShape(u, .003), h), geoB = profileY(stripShape(u.map(([x, z]) => [x, -z]), .003), h);
    for (let x = -w / 2 + .06; x < w / 2 - .03; x += pitch) {
      mesh(g, geoA, bm, x, 0, deep / 2 - .06);
      if (x + pitch / 2 < w / 2 - .03) mesh(g, geoB, bm, x + pitch / 2, 0, -deep / 2 + .07);
    }
    box(g, M().aluDark, w, .03, deep, 0, -h / 2 + .015, 0);
  } else if (type === 'rain') {
    const pitch = .05, pts = [[0, deep / 2 - .005], [.008, deep / 2 - .02], [.008, deep / 2 - .03], [-.004, deep / 2 - .03], [-.01, 0], [.01, -deep / 2 + .02], [.002, -deep / 2 + .005]];
    const geo = profileY(stripShape(pts, .0025), h);
    for (let x = -w / 2 + .03; x < w / 2 - .02; x += pitch) mesh(g, geo, bm, x, 0, 0);
  } else if (type === 'adjustable') {
    const n = Math.round(h / .12), p = h / n, geo = bladeGeo('airfoil', p * 1.1, w - .01);
    for (let i = 0; i < n; i++) {
      const b = dyn(g, 0, -h / 2 + p * (i + .5), 0);
      mesh(b, geo, bm); cyl(b, M().alu, .006, w + .06, 'x');
      box(b, M().aluDark, .008, .05, .01, w / 2 + f + .01, -.025, 0);
      ctl.hooks.push((v) => { b.rotation.x = .25 + v * 1.0; });
    }
    const bar = dyn(g, w / 2 + f + .016, 0, 0);
    box(bar, M().aluDark, .006, h * .95, .012);
    ctl.hooks.push((v) => { bar.position.z = Math.sin(.25 + v) * .025 - .01; bar.position.y = -Math.cos(.25 + v) * .025 + .01; });
    actuator(g, w / 2 + f + .07, -h / 2 + p * .5, .0);
  }
  if (bird) { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), M().mesh); m.position.z = -deep / 2 + .004; g.add(m); }
  if (type === 'adjustable' || type === 'combination') { ctl.rate = .8; g.userData.ctl = ctl; }
  g.userData.size = Math.max(w, h) + .2;
  return g;
}

/* ------------------------------------------------------------------ attenuators */
export function rectSilencer(o = {}) {
  const { w = .9, h = .6, l = 1.2, n = 3 } = o;
  const g = new THREE.Group();
  tube(g, M().galv, w, h, l, .01, 0, M().inside);
  frame(g, M().galvHeavy, w, h, .03, .035, l / 2 - .018); frame(g, M().galvHeavy, w, h, .03, .035, -l / 2 + .018);
  const pw = w / (n * 2), gap = (w - n * pw) / n;
  for (let i = 0; i < n; i++) {
    const x = -w / 2 + gap / 2 + pw / 2 + i * (pw + gap);
    box(g, M().perforated, pw, h - .02, l - pw, x, 0, 0);
    cyl(g, M().galv, pw / 2, h - .02, 'y', x, 0, -l / 2 + pw / 2).scale.z = pw / 2;
    const tail = mesh(g, new THREE.CylinderGeometry(1, 1, 1, 3), M().galv, x, 0, l / 2 - pw / 2); tail.scale.set(pw / 2, h - .02, pw / 2); tail.rotation.y = HALF;
  }
  box(g, M().label, .004, .12, .25, w / 2 + .003, 0, 0); box(g, M().accent, .005, .02, .25, w / 2 + .004, .05, 0);
  g.userData.size = Math.max(w, h, l);
  return g;
}

export function roundSilencer(o = {}) {
  const { d = .5, l = 1.2 } = o;
  const g = new THREE.Group(), r = d / 2, R = r * 1.55, body = l - .5;
  openCyl(g, R, body, 'z');
  for (const s of [-1, 1]) {
    const cone = lathe([[R, 0], [r, .14]], 48); cone.rotateX(s * HALF);
    mesh(g, cone, M().galv, 0, 0, s * body / 2);
    const conI = cone.clone(); mesh(g, conI, M().inside, 0, 0, s * body / 2).scale.setScalar(.995);
    openCyl(g, r, .11, 'z', 0, 0, s * (body / 2 + .19));
    mesh(g, new THREE.TorusGeometry(r, .006, 6, 40), M().galv, 0, 0, s * (body / 2 + .2));
    ring(g, M().galvHeavy, R - .002, R + .015, .02, 'z', 0, 0, s * body / 2);
  }
  const pod = lathe([[0, -body / 2 - .12], [r * .45, -body / 2 + .02], [r * .62, -body / 2 + .18], [r * .62, body / 2 - .18], [r * .45, body / 2 - .02], [0, body / 2 + .12]], 40);
  pod.rotateX(HALF); mesh(g, pod, M().perforated);
  for (let i = 0; i < 4; i++) { const b = box(g, M().galvHeavy, .01, R - r * .62, .05, 0, 0, 0); const a = i / 4 * Math.PI * 2; b.position.set(Math.cos(a) * (R + r * .62) / 2, Math.sin(a) * (R + r * .62) / 2, 0); b.rotation.z = a + HALF; }
  box(g, M().label, .2, .004, .14, 0, R + .002, 0);
  g.userData.size = Math.max(l, R * 2);
  return g;
}

/* ------------------------------------------------------------------ access doors */
export function accessDoor(o = {}) {
  const { shape = 'rect', fire = false, w = .45, h = .3, onDuct = false } = o;
  const g = new THREE.Group(), ctl = new Ctl();
  let host = g;
  if (onDuct) {
    if (shape === 'round') { openCyl(g, .3, 1, 'x', 0, -.3, 0); host = new THREE.Group(); host.position.y = 0; g.add(host); }
    else { tube(g, fire ? M().galvHeavy : M().galv, 1, .6, .7, .01, 0, M().inside).rotation.y = HALF; g.children[g.children.length - 1].position.y = -.3;
}
  }
  const t = fire ? .05 : .025;
  if (shape === 'round') {
    const R = .17;
    cyl(host, M().rubber, R + .015, .008, 'y', 0, .002, 0);
    const lid = dyn(host, 0, .004, 0);
    cyl(lid, M().galvHeavy, R, .012, 'y', 0, .006, 0);
    cyl(lid, M().galv, R * .7, .02, 'y', 0, .016, 0);
    for (const s of [-1, 1]) { cyl(lid, M().actuator, .02, .03, 'y', s * R * .45, .04, 0); box(lid, M().actuator, .012, .014, .07, s * R * .45, .055, 0); }
    ctl.hooks.push((v) => { lid.position.y = .004 + (1 - v) * .12; lid.rotation.z = (1 - v) * .5; });
  } else {
    const fy = fire && onDuct ? .045 : 0;
    frameH(host, M().rubber, w, h, .02, .01, fy + .004);
    const hinge = dyn(host, -w / 2 - .02, fy + .01, 0);
    const cx = w / 2 + .02;
    rbox(hinge, fire ? M().red : M().galv, w, t, h, cx, t / 2, 0);
    if (!fire) box(hinge, M().galv, w * .8, .006, h * .7, cx, t + .003, 0);
    for (const s of [-1, 1]) cyl(hinge, M().alu, .006, .03, 'y', cx + s * w * .18, t + .015, 0);
    cyl(hinge, M().alu, .007, w * .42, 'x', cx, t + .03, 0);
    const nuts = fire ? [[-.4, -.4], [.4, -.4], [-.4, .4], [.4, .4], [.44, 0], [-.44, 0]] : [[.4, -.38], [.4, .38]];
    for (const [nx, nz] of nuts) {
      const px = cx + nx * w, pz = nz * h;
      cyl(hinge, M().alu, .009, .022, 'y', px, t + .011, pz);
      box(hinge, M().alu, .042, .016, .004, px, t + .028, pz);
    }
    for (const s of [-1, 1]) cyl(host, M().paintDark, .01, .06, 'z', -w / 2 - .02, fy + .02, s * h * .3);
    ctl.hooks.push((v) => { hinge.rotation.z = (1 - v) * 1.6; });
  }
  ctl.open = 1; ctl.target = 1;
  g.userData.ctl = ctl; g.userData.size = onDuct ? 1.1 : w + .2;
  return g;
}

/* ------------------------------------------------------------------ ductwork showcase models */
export function rectDuctModel(o = {}) {
  const { w = .8, h = .5, heavy = false } = o;
  const g = new THREE.Group(), m = heavy ? M().galvHeavy : M().galv;
  for (const [z, l] of [[-.6, 1.2], [.6, 1.2]]) {
    tube(g, m, w, h, l, .01, z, M().inside);
    for (const s of [-1, 1]) {
      frame(g, heavy ? M().paintDark : M().galvHeavy, w, h, heavy ? .045 : .03, heavy ? .045 : .03, z + s * (l / 2 - .02));
      for (const [cx, cy] of [[-1, -1], [-1, 1], [1, -1], [1, 1]]) box(g, M().galvHeavy, .05, .05, .035, cx * (w / 2 + .02), cy * (h / 2 + .02), z + s * (l / 2 - .02));
    }
    if (!heavy) for (const s of [-1, 1]) { const x = box(g, m, Math.hypot(w, l) * .98, .002, .004, 0, h / 2 + .001, z); x.rotation.y = s * Math.atan2(l, w); }
    if (heavy) for (const s of [-.3, .3]) frame(g, M().paintDark, w, h, .035, .035, z + s * l);
  }
  for (const x of [-w / 2 - .08, w / 2 + .08]) cyl(g, M().galvHeavy, .006, .9, 'y', x, h / 2 + .4, -.6);
  box(g, M().galvHeavy, w + .26, .04, .04, 0, -h / 2 - .022, -.6);
  for (const x of [-w / 2 - .08, w / 2 + .08]) cyl(g, M().galvHeavy, .006, .05, 'y', x, -h / 2 - .04, -.6);
  if (heavy) {
    const sw = (w + .9 - w) / 2, sh = (h + .9 - h) / 2;
    box(g, M().concrete, w + .9, sh, .2, 0, h / 2 + .03 + sh / 2, .22); box(g, M().concrete, w + .9, sh, .2, 0, -h / 2 - .03 - sh / 2, .22);
    box(g, M().concrete, sw - .03, h + .06, .2, w / 2 + .03 + (sw - .03) / 2, 0, .22); box(g, M().concrete, sw - .03, h + .06, .2, -w / 2 - .03 - (sw - .03) / 2, 0, .22);
    frame(g, M().wool, w, h, .03, .2, .22);
  }
  g.userData.size = 2.4;
  return g;
}

export function spiralDuctModel(o = {}) {
  const { d = .45 } = o;
  const g = new THREE.Group(), r = d / 2;
  const sp = (len) => { const geo = new THREE.CylinderGeometry(r, r, len, 48, 1, true); const uv = geo.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setY(i, uv.getY(i) * len / .15); return geo; };
  const a = mesh(g, sp(1.4), M().spiral, 0, 0, -.4); a.rotation.x = HALF;
  cyl(g, M().inside, r * .99, 1.4, 'z', 0, 0, -.4, CYL_OPEN);
  cyl(g, M().galv, r + .008, .1, 'z', 0, 0, .3, CYL_OPEN);
  mesh(g, new THREE.TorusGeometry(r + .008, .006, 6, 48), M().galvHeavy, 0, 0, .25);
  mesh(g, new THREE.TorusGeometry(r + .008, .006, 6, 48), M().galvHeavy, 0, 0, .35);
  const R = d * 1.5, gores = 5;
  for (let i = 0; i < gores; i++) {
    const a0 = (i + .5) / gores * HALF, gl = R * HALF / gores * 1.08;
    const c = cyl(g, M().galv, r, gl, 'y', 0, 0, 0, CYL_OPEN);
    c.position.set(0, R - Math.cos(a0) * R, .35 + Math.sin(a0) * R); c.rotation.set(HALF - a0, 0, 0);
    const ci = cyl(g, M().inside, r * .99, gl, 'y', 0, 0, 0, CYL_OPEN); ci.position.copy(c.position); ci.rotation.copy(c.rotation);
    if (i) { const a1 = i / gores * HALF; const t = mesh(g, new THREE.TorusGeometry(r, .004, 4, 48), M().galvHeavy, 0, R - Math.cos(a1) * R, .35 + Math.sin(a1) * R); t.rotation.x = -a1; }
  }
  for (const z of [-.7, .0]) { mesh(g, new THREE.TorusGeometry(r + .02, .008, 6, 48, Math.PI), M().galvHeavy, 0, 0, z).rotation.z = 0; cyl(g, M().galvHeavy, .006, .6, 'y', 0, r + .32, z); }
  g.userData.size = 2.4;
  return g;
}

export function greaseDuctModel() {
  const g = new THREE.Group(), w = .5, h = .4;
  tube(g, M().paintDark, w, h, 1.8, .006, 0, M().inside);
  for (const z of [-.9, .9]) frame(g, M().paintDark, w, h, .03, .03, z);
  const layer = (t, z0, z1) => { tube(g, M().insulation, w + 2 * t, h + 2 * t, z1 - z0, t, (z0 + z1) / 2); };
  layer(.04, -.45, .9); layer(.08, -.1, .9);
  for (const z of [-.05, .25, .55, .82]) tube(g, M().foil, w + .17, h + .17, .02, .004, z);
  for (const z of [-.4, -.2]) tube(g, M().foil, w + .09, h + .09, .015, .004, z);
  box(g, M().foil, w + .17, .002, .06, 0, h / 2 + .084, .4);
  g.userData.size = 2;
  return g;
}

/* ------------------------------------------------------------------ heavy / infrastructure dampers */
export function industrialDamper(o = {}) {
  const { d = .7 } = o;
  const g = new THREE.Group(), ctl = new Ctl(), r = d / 2;
  openCyl(g, r, .5, 'z', 0, 0, 0, M().paint);
  for (const z of [-.25, .25]) { ring(g, M().paint, r, r + .1, .025, 'z', 0, 0, z); bolts(g, M().galvHeavy, r + .065, 16, 'z', z, .012, .05); }
  const b = dyn(g);
  cyl(b, M().paintDark, r - .008, .02, 'z');
  for (const y of [-r * .4, 0, r * .4]) box(b, M().paintDark, d * .92 * Math.cos(Math.asin(y / r)), .02, .04, 0, y, .02);
  cyl(b, M().galvHeavy, .022, d + .3, 'x');
  for (const s of [-1, 1]) { rbox(g, M().paint, .08, .12, .12, s * (r + .06), 0, 0); }
  rbox(g, M().paintDark, .25, .3, .22, r + .3, 0, 0);
  mesh(g, new THREE.TorusGeometry(.1, .01, 8, 32), M().red, r + .44, 0, 0).rotation.y = HALF;
  ctl.hooks.push((v) => { b.rotation.x = v * HALF * .96; });
  g.userData.ctl = ctl; g.userData.size = d + .6;
  return g;
}

export function tunnelDamper(o = {}) {
  const { w = 1.6, h = 1.2 } = o;
  const g = new THREE.Group(), ctl = new Ctl();
  const f = .12;
  frame(g, M().paint, w, h, f, .35);
  frame(g, M().paintDark, w, h, .02, .36);
  const n = 5, p = h / n, geo = bladeGeo('airfoil', p * 1.05, w - .02);
  const arms = [];
  for (let i = 0; i < n; i++) {
    const b = dyn(g, 0, -h / 2 + p * (i + .5), 0);
    mesh(b, geo, M().galvHeavy); cyl(b, M().galvHeavy, .015, w + .4, 'x');
    box(b, M().paintDark, .02, .14, .03, w / 2 + f + .1, .06, 0);
    arms.push(b);
    ctl.hooks.push((v) => { b.rotation.x = v * HALF * .95; });
  }
  const bar = dyn(g, w / 2 + f + .12, 0, 0);
  box(bar, M().paintDark, .02, h * .9, .03);
  ctl.hooks.push((v) => { bar.position.z = Math.sin(v * HALF * .95) * .12; bar.position.y = Math.cos(v * HALF * .95) * .12 - .12 + .06; });
  rbox(g, M().paintDark, .3, .4, .3, w / 2 + f + .3, -h / 2 + p * .5, -.1);
  box(g, M().accent, .302, .05, .2, w / 2 + f + .3, -h / 2 + p * .5 + .12, -.1);
  g.userData.ctl = ctl; ctl.rate = .5; g.userData.size = w + .7;
  return g;
}

/* ------------------------------------------------------------------ plant (scenery) */
export function ahu(o = {}) {
  const { l = 6, w = 2.2, h = 2.1 } = o;
  const g = new THREE.Group();
  const secs = [1.2, .8, 1.4, 1.0, 1.6];
  let x = -l / 2;
  const sum = secs.reduce((a, b) => a + b, 0);
  for (const s0 of secs) {
    const s = s0 / sum * l;
    box(g, M().ahu, s - .02, h, w, x + s / 2, h / 2 + .15, 0);
    box(g, M().paintDark, .02, h, w + .01, x + s, h / 2 + .15, 0);
    box(g, M().paintDark, s * .7, h * .75, .01, x + s / 2, h / 2 + .15, w / 2 + .005).material = M().paintLight;
    for (const y of [.5, .5 + h * .5]) box(g, M().actuator, .03, .1, .03, x + s * .8, y, w / 2 + .02);
    x += s;
  }
  box(g, M().paintDark, l, .15, w, 0, .075, 0);
  g.userData.size = l;
  return g;
}

/* ------------------------------------------------------------------ catalogue: slug -> showcase model */
function facing(m) {
  const g = new THREE.Group(); m.rotation.x = HALF; g.add(m);
  g.userData.ctl = m.userData.ctl; g.userData.size = m.userData.size;
  return g;
}

export const SHOWCASE = {
  'rectangular-ductwork': () => rectDuctModel(),
  'spiral-round-seamed-ductwork': () => spiralDuctModel(),
  'non-coated-fire-rated-ductwork': () => rectDuctModel({ heavy: true }),
  'kitchen-exhaust-grease-duct-insulation': () => greaseDuctModel(),
  'axial-fans': () => axialFan({ d: .8, len: .7, bell: true }),
  'smoke-fans': () => axialFan({ d: .85, len: .8, smoke: true }),
  'centrifugal-fans': () => centrifugalFan(),
  'car-park-jet-fans': () => jetFan({ d: .4, len: 1.3 }),
  'tunnel-ventilation-fans': () => jetFan({ d: .8, len: 3, tunnel: true }),
  'atex-ex': () => axialFan({ d: .7, len: .6, atex: true }),
  'fire-dampers': () => curtainDamper({ w: .6, h: .5 }),
  'dynamic-fire-dampers': () => curtainDamper({ w: .6, h: .5, dynamic: true }),
  'static-fire-dampers': () => curtainDamper({ w: .6, h: .5 }),
  'multi-blade-fire-dampers': () => bladeDamper({ w: .9, h: .75, blade: 'airfoil', act: false, fusible: true, spring: true }),
  'smoke-dampers': () => bladeDamper({ w: .6, h: .6, blade: 'flat' }),
  '3v-blade-smoke-dampers': () => bladeDamper({ w: .6, h: .6, blade: '3v' }),
  'airfoil-blade-smoke-dampers': () => bladeDamper({ w: .6, h: .6, blade: 'airfoil' }),
  'out-of-wall-front-access-smoke-dampers': () => bladeDamper({ w: .55, h: .45, blade: '3v', oow: true }),
  'true-round-smoke-dampers': () => roundDamper({ d: .4 }),
  'combination-fire-smoke-dampers': () => bladeDamper({ w: .6, h: .6, blade: 'flat', heat: true }),
  '3v-blade-combination-fire-smoke-dampers': () => bladeDamper({ w: .6, h: .6, blade: '3v', heat: true }),
  'airfoil-blade-combination-fire-smoke-dampers': () => bladeDamper({ w: .6, h: .6, blade: 'airfoil', heat: true }),
  'out-of-wall-front-access-combination-fire-smoke-dampers': () => bladeDamper({ w: .55, h: .45, blade: '3v', heat: true, oow: true }),
  'true-round-combination-fire-smoke-dampers': () => roundDamper({ d: .4, heat: true, angles: true }),
  'corridor-dampers': () => corridorDamper(),
  'ceiling-dampers': () => ceilingDamper({ boot: false }),
  'out-of-wall-and-front-access-dampers': () => bladeDamper({ w: .55, h: .45, blade: 'airfoil', heat: true, oow: true }),
  'rectangular-dampers': () => bladeDamper({ w: .7, h: .6, blade: 'airfoil', angles: false, sleeve: .3 }),
  'round-dampers': () => roundDamper({ d: .35, act: false, manual: true, seal: false }),
  'backdraft-dampers': () => gravityDamper({ w: .6, h: .6 }),
  'pressure-relief-dampers': () => gravityDamper({ w: .6, h: .6, relief: true }),
  'industrial-dampers': () => industrialDamper(),
  'tunnel-dampers': () => tunnelDamper(),
  'rectangular-silencer': () => rectSilencer(),
  'round-silencer': () => roundSilencer(),
  'sand-trap-louvers': () => louver({ type: 'sand-trap' }),
  'fixed-louvers': () => louver({ type: 'fixed' }),
  'acoustical-louvers': () => louver({ type: 'acoustical' }),
  'adjustable-louvers': () => louver({ type: 'adjustable' }),
  'combination-louvers': () => louver({ type: 'combination' }),
  'wind-driven-rain-louvers': () => louver({ type: 'rain' }),
  'pressure-independent-vav-cav-boxes': () => vavBox(),
  'bypass-vav-cav-boxes': () => vavBox({ bypass: true }),
  'square-rectangular-access-doors': () => facing(accessDoor({ onDuct: true })),
  'round-access-doors': () => facing(accessDoor({ shape: 'round', onDuct: true })),
  'fire-rated-access-doors': () => facing(accessDoor({ fire: true, onDuct: true })),
};

/* What the close-up viewer animates. */
export const DEMO = {
  fan: ['axial-fans', 'smoke-fans', 'centrifugal-fans', 'car-park-jet-fans', 'tunnel-ventilation-fans', 'atex-ex'],
  door: ['square-rectangular-access-doors', 'round-access-doors', 'fire-rated-access-doors'],
};
