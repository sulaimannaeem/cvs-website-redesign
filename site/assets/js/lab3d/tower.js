import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { materials } from './materials.js';
import * as F from './models.js';

const { box, cyl, bake } = F;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const HALF = Math.PI / 2;

export const FLOORS = [
  { id: 'b1', code: 'B1', y0: -4.5, y1: 0 },
  { id: 'l0', code: 'L0', y0: 0, y1: 5.5 },
  { id: 'l1', code: 'L1', y0: 5.5, y1: 9.5 },
  { id: 'l2', code: 'L2', y0: 9.5, y1: 13.5 },
  { id: 'l3', code: 'L3', y0: 13.5, y1: 17.5 },
  { id: 'l4', code: 'L4', y0: 17.5, y1: 21.5 },
  { id: 'l5', code: 'L5', y0: 21.5, y1: 25.5 },
  { id: 'l6', code: 'L6', y0: 25.5, y1: 29.5 },
  { id: 'l7', code: 'L7', y0: 29.5, y1: 33.5 },
];
export const ROOF = 33.5;
const FL = Object.fromEntries(FLOORS.map(f => [f.id, f]));
const X0 = -16, X1 = 16, Z0 = -10, Z1 = 10, SLAB = .35;
const SUP = { x: 11.4, z: -7.2, w: 1.2, d: .8 }, SMK = { x: 13.9, z: -7.2, w: .9, d: .7 }, GRS = { x: 12.6, z: -9.2 }, PRS = { x: -14.6, z: -9.4 };

/* ------------------------------------------------------------------ helpers */
function orient(o, dir) {
  if (dir === '+x') o.rotation.y = HALF;
  else if (dir === '-x') o.rotation.y = -HALF;
  else if (dir === '+y') o.rotation.x = -HALF;
  else if (dir === '-y') o.rotation.x = HALF;
  else if (dir === '-z') o.rotation.y = Math.PI;
  return o;
}

function edgesBox(arr, a, b) {
  const [x0, y0, z0] = a, [x1, y1, z1] = b;
  const c = [[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], [x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]];
  for (const [i, j] of [[0, 1], [1, 2], [2, 3], [3, 0], [4, 5], [5, 6], [6, 7], [7, 4], [0, 4], [1, 5], [2, 6], [3, 7]]) arr.push(...c[i], ...c[j]);
}
function line(arr, a, b) { arr.push(...a, ...b); }

function spiralGeo(r, len) {
  const g = new THREE.CylinderGeometry(r, r, len, 28, 1, true), uv = g.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setY(i, uv.getY(i) * len / .15);
  return g;
}

function subtract(iv, [s, e]) {
  const out = [];
  for (const [a, b] of iv) {
    if (e <= a || s >= b) { out.push([a, b]); continue; }
    if (s > a) out.push([a, s]);
    if (e < b) out.push([e, b]);
  }
  return out;
}

/* Orthogonal duct run. Rect cross-section: w horizontal, h vertical (for vertical runs h is depth along z). */
function run(parent, pts, spec, cuts = []) {
  const M = materials();
  const g = new THREE.Group(); parent.add(g);
  const { w = .8, h = .5, round = false, heavy = false, insulated = false, ceil = null } = spec;
  const mat = spec.mat || (round ? M.spiral : heavy ? M.galvHeavy : insulated ? M.paintDark : M.galv);
  const cross = (ax) => ax === 'x' ? [0, h, w] : ax === 'z' ? [w, h, 0] : [w, 0, h];
  const axes = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const a = V(...pts[i]), b = V(...pts[i + 1]), dir = b.clone().sub(a), L = dir.length();
    if (L < 1e-4) continue;
    dir.normalize();
    const ax = Math.abs(dir.x) > .5 ? 'x' : Math.abs(dir.y) > .5 ? 'y' : 'z';
    axes.push(ax);
    let iv = [[0, L]];
    for (const c of cuts) {
      const rel = V(...c.p).sub(a), t = rel.dot(dir), off = rel.clone().sub(dir.clone().multiplyScalar(t)).length();
      if (off < .05 && t > -1e-3 && t < L + 1e-3) iv = subtract(iv, [t - c.len / 2, t + c.len / 2]);
    }
    const [cx, cy, cz] = cross(ax);
    for (const [s, e] of iv) {
      const len = e - s; if (len < .02) continue;
      const mid = a.clone().addScaledVector(dir, (s + e) / 2);
      if (round) {
        const r = w / 2, o = new THREE.Mesh(spiralGeo(r, len), mat); o.position.copy(mid);
        if (ax === 'x') o.rotation.z = HALF; else if (ax === 'z') o.rotation.x = HALF; g.add(o);
        for (let k = 1.5; k < len; k += 3) { const p = a.clone().addScaledVector(dir, s + k); cyl(g, M.galvHeavy, r + .01, .06, ax, p.x, p.y, p.z); }
      } else {
        const sx = cx || len, sy = cy || len, sz = cz || len;
        box(g, mat, sx, sy, sz, mid.x, mid.y, mid.z);
        if (insulated) {
          box(g, M.insulation, sx + (cx ? .16 : 0), sy + (cy ? .16 : 0), sz + (cz ? .16 : 0), mid.x, mid.y, mid.z);
          for (let k = .4; k < len; k += .8) { const p = a.clone().addScaledVector(dir, s + k); box(g, M.foil, cx ? cx + .18 : .03, cy ? cy + .18 : .03, cz ? cz + .18 : .03, p.x, p.y, p.z); }
        } else {
          const step = heavy ? 1 : 1.2, fm = heavy ? M.paintDark : M.galvHeavy, fx = heavy ? .09 : .05;
          for (let k = Math.min(step, len / 2); k < len - .05; k += step) {
            const p = a.clone().addScaledVector(dir, s + k);
            box(g, fm, cx ? cx + fx : .04, cy ? cy + fx : .04, cz ? cz + fx : .04, p.x, p.y, p.z);
          }
        }
      }
      if (ceil != null && ax !== 'y') {
        for (let k = .8; k < len; k += 2.4) {
          const p = a.clone().addScaledVector(dir, s + k), top = p.y + h / 2, rl = ceil - top;
          if (rl <= .02) continue;
          const side = ax === 'x' ? V(0, 0, w / 2 + .06) : V(w / 2 + .06, 0, 0);
          for (const sg of [-1, 1]) cyl(g, M.galvHeavy, .007, rl + h + .06, 'y', p.x + side.x * sg, top + rl / 2 - h / 2 - .03, p.z + side.z * sg);
          box(g, M.galvHeavy, ax === 'x' ? .04 : w + .2, .04, ax === 'x' ? w + .2 : .04, p.x, p.y - h / 2 - .03, p.z);
        }
      }
    }
  }
  for (let i = 1; i < pts.length - 1; i++) {
    const c1 = cross(axes[i - 1] || 'x'), c2 = cross(axes[i] || 'x'), p = pts[i];
    const d = c1.map((v, k) => Math.max(v, c2[k]) || Math.max(c1[k], c2[k]));
    if (round) { const s = new THREE.Mesh(new THREE.SphereGeometry(w / 2, 20, 12), M.galv); s.position.set(...p); g.add(s); }
    else {
      box(g, mat, d[0], d[1], d[2], ...p);
      if (insulated) box(g, M.insulation, d[0] + .16, d[1] + .16, d[2] + .16, ...p);
    }
  }
  return g;
}

/* ------------------------------------------------------------------ build */
export function buildTower({ mobile }) {
  const M = materials();
  const root = new THREE.Group();
  const shell = new THREE.Group(); root.add(shell);
  const kit = new THREE.Group(); root.add(kit);
  const E = { edge: [], faint: [], fire: [] };
  const products = [];
  const paths = { supply: [], fresh: [], exhaust: [], smoke: [], press: [] };
  const inst = { desk: [], chair: [], table: [], diffuser: [], grille: [], column: [], bed: [], counter: [] };
  const labels = [];

  const put = (slug, obj, pos, dir, extra = {}) => {
    orient(obj, dir); obj.position.copy(pos);
    obj.userData.slug = slug; bake(obj); root.add(obj);
    const rec = { slug, obj, floor: extra.floor, hero: extra.hero !== false, role: extra.role || null, fireFloor: extra.fireFloor || false };
    products.push(rec);
    return rec;
  };
  const tag = (slug, grp, floor, anchor, hero = true) => {
    grp.userData.slug = slug;
    products.push({ slug, obj: grp, floor, hero, anchor: anchor ? V(...anchor) : null });
  };

  /* --- shell: slabs, columns, glass, edges */
  const slabYs = [-4.5, ...FLOORS.slice(1).map(f => f.y0), ROOF];
  for (const y of slabYs) {
    const top = y, isB = y < 0;
    const zFront = isB ? Z1 : Z1;
    const s = new THREE.Mesh(new THREE.BoxGeometry(X1 - X0, SLAB, zFront - Z0), [M.slabEdge, M.slabEdge, M.slab, M.slabEdge, M.slabEdge, M.slabEdge]);
    s.position.set((X0 + X1) / 2, top - SLAB / 2, (Z0 + zFront) / 2); s.userData.keep = true; shell.add(s);
    edgesBox(y === ROOF || y === 0 ? E.edge : E.edge, [X0, top - SLAB, Z0], [X1, top, zFront]);
  }
  // ground plane around building
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(240, 240), new THREE.MeshStandardMaterial({ color: 0x05080c, roughness: 1, metalness: 0 }));
  ground.rotation.x = -HALF; ground.position.y = -.02; root.add(ground);
  const grid = new THREE.GridHelper(240, 120, 0x1d2c44, 0x0e1622); grid.position.y = 0; grid.material.transparent = true; grid.material.opacity = .55; root.add(grid);
  // basement retaining walls
  for (const [a, b] of [[[X0 - .3, -4.5, Z0 - .3], [X0, 0, Z1]], [[X1, -4.5, Z0 - .3], [X1 + .3, 0, Z1]], [[X0, -4.5, Z0 - .3], [X1, 0, Z0]]]) {
    box(shell, M.concrete, b[0] - a[0], b[1] - a[1], b[2] - a[2], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2);
    edgesBox(E.faint, a, b);
  }
  // columns
  for (const f of FLOORS) for (const x of [-8, 0, 8]) for (const z of [Z0 + .3, 0, Z1 - .3]) inst.column.push([x, (f.y0 + f.y1 - SLAB) / 2, z, f.y1 - f.y0 - SLAB]);
  for (const f of FLOORS) for (const x of [X0 + .3, X1 - .3]) for (const z of [Z0 + .3, Z1 - .3]) inst.column.push([x, (f.y0 + f.y1 - SLAB) / 2, z, f.y1 - f.y0 - SLAB]);
  // glass envelope (back + sides), mullions
  const gl = (w, h, x, y, z, ry) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), M.glass); m.position.set(x, y, z); m.rotation.y = ry; shell.add(m); };
  gl(X1 - X0, ROOF, 0, ROOF / 2, Z0, 0);
  gl(Z1 - Z0, ROOF, X0, ROOF / 2, 0, HALF); gl(Z1 - Z0, ROOF, X1, ROOF / 2, 0, HALF);
  for (let x = X0; x <= X1 + .01; x += 2) line(E.faint, [x, 0, Z0], [x, ROOF, Z0]);
  for (let z = Z0; z <= Z1 + .01; z += 2) { line(E.faint, [X0, 0, z], [X0, ROOF, z]); line(E.faint, [X1, 0, z], [X1, ROOF, z]); }
  for (const x of [X0, X1]) line(E.edge, [x, -4.5, Z1], [x, ROOF + 1.1, Z1]);
  // parapet
  for (const [a, b] of [[[X0, ROOF, Z0], [X1, ROOF + 1.1, Z0 + .2]], [[X0, ROOF, Z0], [X0 + .2, ROOF + 1.1, Z1]], [[X1 - .2, ROOF, Z0], [X1, ROOF + 1.1, Z1]], [[X0, ROOF, Z1 - .2], [X1, ROOF + 1.1, Z1]]]) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(b[0] - a[0], b[1] - a[1], b[2] - a[2]), M.glass); m.position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2); shell.add(m);
    edgesBox(E.faint, a, b);
  }

  /* --- cores: service shaft + stair */
  const fwall = (a, b, set = E.fire) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(Math.max(.12, b[0] - a[0]), b[1] - a[1], Math.max(.12, b[2] - a[2])), M.fireWall);
    m.position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2); shell.add(m); edgesBox(set, a, b);
  };
  const pwall = (a, b) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(Math.max(.08, b[0] - a[0]), b[1] - a[1], Math.max(.08, b[2] - a[2])), M.partition);
    m.position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2); shell.add(m); edgesBox(E.faint, a, b);
  };
  for (const f of FLOORS.slice(1)) {
    const yb = f.y0, yt = f.y1 - SLAB;
    fwall([10, yb, Z0], [10.12, yt, -4]); fwall([10, yb, -4.12], [X1, yt, -4]);
    fwall([-11.12, yb, Z0], [-11, yt, -3]); fwall([X0, yb, -3.12], [-11, yt, -3]);
    // stairs
    const h = (f.y1 - f.y0) / 2, run2 = 4.4;
    const flight = (x, ya, za, zb) => {
      const L = Math.hypot(h, zb - za), s = box(kit, M.concrete, 1.5, .18, L, x, ya + h / 2, (za + zb) / 2);
      const ang = Math.atan2(h, Math.abs(zb - za));
      s.rotation.x = zb > za ? -ang : ang;
      edgesBox(E.faint, [x - .75, ya, Math.min(za, zb)], [x + .75, ya + h, Math.max(za, zb)]);
    };
    flight(-15.1, f.y0, -8.4, -8.4 + run2); flight(-12.3, f.y0 + h, -8.4 + run2, -8.4);
    box(kit, M.concrete, 4.9, .18, 1.1, -13.55, f.y0 + h, -3.6);
  }
  // stair head + plant room on roof
  fwall([-11.12, ROOF, Z0], [-11, ROOF + 3.8, -3]); fwall([X0, ROOF, -3.12], [-11, ROOF + 3.8, -3]);
  box(shell, M.slabEdge, 5, .25, 7, -13.5, ROOF + 3.9, -6.5); edgesBox(E.edge, [X0, ROOF + 3.78, Z0], [-11, ROOF + 4.03, -3]);
  pwall([-4, ROOF, -2.06], [9.5, ROOF + 5, -2]); pwall([-4.06, ROOF, Z0], [-4, ROOF + 5, -2]); pwall([9.5, ROOF, Z0], [9.56, ROOF + 5, -2]);
  edgesBox(E.edge, [-4, ROOF, Z0], [9.5, ROOF + 5, -2]);
  for (let x = -4; x <= 9.5; x += 1.5) line(E.faint, [x, ROOF + 5, Z0], [x, ROOF + 5, -2]);

  /* --- floor labels */
  const NAMES = { b1: 'Basement plant', l0: 'Lobby', l1: 'Restaurant & kitchen', l2: 'Offices', l3: 'Offices', l4: 'Offices · fire compartment', l5: 'Hotel corridor', l6: 'Offices', l7: 'Offices' };
  for (const f of FLOORS) labels.push({ code: f.code, key: f.id, name: NAMES[f.id], pos: V(X1 + .4, f.y0 + .5, Z0) });
  labels.push({ code: 'R', key: 'roof', name: 'Roof & plant room', pos: V(X1 + .4, ROOF + .5, Z0) });

  /* --- risers */
  const riser = new THREE.Group(); root.add(riser);
  run(riser, [[SUP.x, 35.4, SUP.z], [SUP.x, 4.4, SUP.z]], { w: SUP.w, h: SUP.d });
  tag('rectangular-ductwork', riser, 'l7', null, false);
  const smk = new THREE.Group(); root.add(smk);
  run(smk, [[SMK.x, 8.6, SMK.z], [SMK.x, ROOF + .45, SMK.z]], { w: SMK.w, h: SMK.d, heavy: true });
  run(smk, [[SMK.x, ROOF - .7, SMK.z + .35], [SMK.x, ROOF - .7, -4.6], [SMK.x, ROOF + .45, -4.6]], { w: SMK.w, h: .6, heavy: true });
  tag('non-coated-fire-rated-ductwork', smk, 'l4', null, false);
  const grs = new THREE.Group(); root.add(grs);
  run(grs, [[6, 7.75, -9.2], [6, 8.85, -9.2], [GRS.x, 8.85, -9.2], [GRS.x, ROOF + .8, -9.2], [GRS.x, ROOF + .8, -1.38]], { w: .45, h: .45, insulated: true });
  tag('kitchen-exhaust-grease-duct-insulation', grs, 'l1', [9, 8.85, -9.2]);
  const prs = new THREE.Group(); root.add(prs);
  run(prs, [[PRS.x, 34.3, -1.6], [PRS.x, 34.3, PRS.z], [PRS.x, 1.2, PRS.z]], { w: .7, h: .5 }, [{ p: [PRS.x, 34.3, -1.95], len: .14 }]);
  for (const f of FLOORS.slice(1)) inst.grille.push([PRS.x, f.y0 + 2.2, PRS.z + .27, 0, .5, .3]);

  /* --- supply mains per floor */
  const yd = (f, h = .45) => f.y1 - SLAB - .1 - h / 2;
  const ceilY = (f) => f.y1 - SLAB - 1.0;
  const supplyPath = (f, pts) => paths.supply.push([V(-2.4, 35.0, SUP.z), V(4.6, 35.0, SUP.z), V(SUP.x, 35.0, SUP.z), V(SUP.x, yd(f), SUP.z), ...pts.map(p => V(...p))]);

  const branch = (f, bx, { vav = 'pi', hero = false, zEnd = 3.2, diffs = [-1.4, 1.0, 3.0], ceilingDamperAt = null, roundDamper = false, roundDoor = false } = {}) => {
    const y = yd(f), zv = -3.6, collar = zv - .375 - .22;
    const g = new THREE.Group(); root.add(g);
    const cuts = roundDamper ? [{ p: [bx, y, -5.6], len: .42 }] : [];
    run(g, [[bx, y, SUP.z + .5], [bx, y, collar]], { w: .35, round: true, ceil: f.y1 - SLAB }, cuts);
    if (roundDamper) put('round-dampers', F.roundDamper({ d: .35, act: false, manual: true, seal: false, len: .4 }), V(bx, y, -5.6), '+z', { floor: f.id });
    if (roundDoor) put('round-access-doors', F.accessDoor({ shape: 'round' }), V(bx, y + .175, -5.0), '+z', { floor: f.id });
    if (roundDamper) tag('spiral-round-seamed-ductwork', g, f.id, [bx, y, -4.6]);
    const slug = vav === 'bypass' ? 'bypass-vav-cav-boxes' : 'pressure-independent-vav-cav-boxes';
    put(slug, F.vavBox({ bypass: vav === 'bypass' }), V(bx, y, zv), '+z', { floor: f.id, hero, role: 'vav' });
    const dg = new THREE.Group(); root.add(dg);
    run(dg, [[bx, y, zv + .375], [bx, y, zEnd]], { w: .45, h: .28, ceil: f.y1 - SLAB });
    for (const z of diffs) {
      if (ceilingDamperAt !== null && Math.abs(z - ceilingDamperAt) < .01) {
        put('ceiling-dampers', F.ceilingDamper(), V(bx, ceilY(f) + .17, z), '+z', { floor: f.id, role: 'ceiling', hero, fireFloor: true });
      } else inst.diffuser.push([bx, ceilY(f), z]);
      cyl(dg, M.galv, .12, y - .14 - ceilY(f), 'y', bx, (y - .14 + ceilY(f)) / 2, z);
      supplyPath(f, [[bx, y, SUP.z], [bx, y, z], [bx, ceilY(f) - .9, z]]);
    }
  };

  const typical = (f, damperSlug = 'combination-fire-smoke-dampers', hero = false, opts = {}) => {
    const y = yd(f), g = new THREE.Group(); root.add(g);
    const cuts = [{ p: [10, y, SUP.z], len: .5 }, ...(opts.cuts || [])];
    run(g, [[SUP.x - SUP.w / 2, y, SUP.z], [-10, y, SUP.z]], { w: 1.0, h: .45, ceil: f.y1 - SLAB }, cuts);
    const mk = { 'combination-fire-smoke-dampers': () => F.bladeDamper({ w: .9, h: .35, blade: 'flat', heat: true, sleeve: .45 }),
      'airfoil-blade-combination-fire-smoke-dampers': () => F.bladeDamper({ w: .9, h: .35, blade: 'airfoil', heat: true }),
      'dynamic-fire-dampers': () => F.curtainDamper({ w: .9, h: .33, dynamic: true }),
      'multi-blade-fire-dampers': () => F.bladeDamper({ w: .9, h: .35, blade: 'airfoil', act: false, fusible: true, spring: true }) }[damperSlug];
    put(damperSlug, mk(), V(10.06, y, SUP.z), '-x', { floor: f.id, hero, role: damperSlug.includes('combination') ? 'combo' : 'fire' });
    return g;
  };

  /* --- L0 lobby */
  {
    const f = FL.l0, y = yd(f);
    typical(f, 'dynamic-fire-dampers', true);
    for (const bx of [4, -4]) {
      const g = new THREE.Group(); root.add(g);
      run(g, [[bx, y, SUP.z + .5], [bx, y, 4]], { w: .5, h: .3, ceil: f.y1 - SLAB });
      for (const z of [-3, 0, 3]) { inst.diffuser.push([bx, ceilY(f) + .4, z]); supplyPath(f, [[bx, y, SUP.z], [bx, y, z], [bx, ceilY(f) - 1.4, z]]); }
    }
    box(kit, M.furniture, 4, 1.1, 1, 0, .55, 3.5); edgesBox(E.faint, [-2, 0, 3], [2, 1.1, 4]);
    for (const x of [-9, -6]) { box(kit, M.furniture, 2.2, .45, .9, x, .22, 6); }
    pwall([-10, 0, Z1 - .05], [10, 3.2, Z1]);
  }

  /* --- L1 restaurant & kitchen */
  {
    const f = FL.l1, y = yd(f);
    typical(f, 'combination-fire-smoke-dampers', true, { cuts: [{ p: [2, y, SUP.z], len: .46 }] });
    put('fire-dampers', F.curtainDamper({ w: .9, h: .33 }), V(2, y, SUP.z), '-x', { floor: f.id, role: 'fire' });
    fwall([1.94, f.y0, Z0], [2.06, f.y1 - SLAB, 6]);
    // round branch through kitchen wall
    const g = new THREE.Group(); root.add(g);
    run(g, [[6, y, SUP.z + .5], [6, y, -2.5], [-9, y, -2.5]], { w: .4, round: true, ceil: f.y1 - SLAB }, [{ p: [2, y, -2.5], len: .46 }]);
    put('true-round-combination-fire-smoke-dampers', F.roundDamper({ d: .4, heat: true, angles: true, len: .42 }), V(2, y, -2.5), '-x', { floor: f.id, role: 'combo' });
    for (const x of [-1.5, -4.5, -7.5]) { inst.diffuser.push([x, ceilY(f), -2.5]); cyl(g, M.galv, .12, y - .2 - ceilY(f), 'y', x, (y - .2 + ceilY(f)) / 2, -2.5); supplyPath(f, [[6, y, SUP.z], [6, y, -2.5], [x, y, -2.5], [x, ceilY(f) - .9, -2.5]]); }
    // smoke extract (round) with true-round smoke damper
    const sg = new THREE.Group(); root.add(sg);
    run(sg, [[SMK.x, y + .05, SMK.z + .35], [SMK.x, y + .05, 2]], { w: .45, round: true, ceil: f.y1 - SLAB }, [{ p: [SMK.x, y + .05, -4], len: .44 }]);
    put('true-round-smoke-dampers', F.roundDamper({ d: .45, len: .42 }), V(SMK.x, y + .05, -4), '+z', { floor: f.id, role: 'smokeOther' });
    inst.grille.push([SMK.x, y - .28, 1.6, HALF, .5, .3]);
    // kitchen: hood + counters
    box(kit, M.aluDark, 2.6, .7, 1.2, 6, 7.4, -9.3); box(kit, M.aluDark, 1.0, .5, .6, 6, 7.95, -9.25);
    edgesBox(E.faint, [4.7, 7.05, -9.9], [7.3, 7.75, -8.7]);
    for (const x of [4, 7]) inst.counter.push([x, .45 + f.y0, -6.6]);
    inst.counter.push([6, .45 + f.y0, -9.3]);
    put('fire-rated-access-doors', F.accessDoor({ fire: true, w: .35, h: .3 }), V(8.0, 8.85 + .225 + .08, -9.2), '+z', { floor: f.id });
    for (const x of [-10, -7, -4, -1]) for (const z of [2, 5.5]) inst.table.push([x, f.y0, z]);
    paths.exhaust.push([V(6, 7.3, -9.3), V(6, 8.85, -9.2), V(GRS.x, 8.85, -9.2), V(GRS.x, ROOF + .8, -9.2), V(GRS.x, ROOF + .8, -1.1), V(GRS.x - .55, ROOF + 1.5, -1.0), V(GRS.x - .55, ROOF + 6, -1.0)]);
  }

  /* --- L2, L3, L6 typical offices */
  for (const id of ['l2', 'l3', 'l6']) {
    const f = FL[id];
    typical(f, 'combination-fire-smoke-dampers', false);
    branch(f, 5, {}); branch(f, -4, {});
    for (const x of [-9, -6, -3, 0, 3, 6]) for (const z of [1.5, 4.5]) inst.desk.push([x, f.y0, z]);
  }

  /* --- L4 fire floor */
  const fire = {};
  {
    const f = FL.l4, y = yd(f, .5), g = new THREE.Group(); root.add(g);
    run(g, [[SUP.x - SUP.w / 2, y, SUP.z], [-10, y, SUP.z]], { w: 1.2, h: .5, ceil: f.y1 - SLAB }, [{ p: [10, y, SUP.z], len: .5 }, { p: [7, y, SUP.z], len: .32 }, { p: [-2, y, SUP.z], len: .44 }]);
    tag('rectangular-ductwork', g, f.id, [3, y, SUP.z]);
    put('multi-blade-fire-dampers', F.bladeDamper({ w: 1.1, h: .4, blade: 'airfoil', act: false, fusible: true, spring: true }), V(10.06, y, SUP.z), '-x', { floor: f.id, role: 'fire', fireFloor: true });
    put('square-rectangular-access-doors', F.accessDoor({ w: .4, h: .3 }), V(8.9, y, SUP.z + .6), '+x', { floor: f.id }).obj.rotation.set(HALF, 0, 0);
    put('rectangular-dampers', F.bladeDamper({ w: 1.1, h: .4, blade: 'airfoil', angles: false, sleeve: .3 }), V(7, y, SUP.z), '-x', { floor: f.id, role: 'control' });
    put('static-fire-dampers', F.curtainDamper({ w: 1.1, h: .36 }), V(-2, y, SUP.z), '-x', { floor: f.id, role: 'fire', fireFloor: true });
    fwall([-2.06, f.y0, Z0], [-1.94, f.y1 - SLAB, 6]);
    branch(f, 4, { hero: true, diffs: [-1.6, .8], zEnd: 1.0, ceilingDamperAt: .8 });
    branch(f, -6, { diffs: [-1.6, .8], zEnd: 1.0, ceilingDamperAt: -1.6 });
    // smoke extract — non-coated fire-rated ductwork crosses the compartment wall without a damper
    const ys = f.y1 - SLAB - .25, sg = new THREE.Group(); root.add(sg);
    run(sg, [[SMK.x, ys, SMK.z + .35], [SMK.x, ys, 2.4], [-10, ys, 2.4]], { w: .6, h: .3, heavy: true, ceil: f.y1 - SLAB }, [{ p: [SMK.x, ys, -4], len: .48 }]);
    tag('non-coated-fire-rated-ductwork', sg, f.id, [-2, ys, 2.4]);
    put('airfoil-blade-smoke-dampers', F.bladeDamper({ w: .55, h: .3, blade: 'airfoil', n: 2 }), V(SMK.x, ys, -4), '+z', { floor: f.id, role: 'smokeFire' });
    const grilles = [-8.5, -5, 3, 8].map(x => { inst.grille.push([x, ys - .2, 2.4, HALF, .5, .25]); return V(x, ys - .25, 2.4); });
    for (const x of [-9, -6, -3, 1, 4, 7]) for (const z of [-1, 4.5]) inst.desk.push([x, f.y0, z]);
    Object.assign(fire, { floor: f.id, pos: V(-7.5, f.y0 + .05, 4.8), ceil: f.y1 - SLAB, grilles: grilles.slice(0, 2), y0: f.y0 });
    for (const gp of grilles.slice(0, 2)) paths.smoke.push([gp.clone().setY(gp.y - .4), V(gp.x, ys, 2.4), V(SMK.x, ys, 2.4), V(SMK.x, ys, SMK.z), V(SMK.x, ROOF - .7, SMK.z), V(SMK.x, ROOF + 1.4, SMK.z), V(SMK.x, ROOF + 7, SMK.z)]);
    paths.smoke.push([V(-5, ys - .6, 2.4), V(-5, ys, 2.4), V(SMK.x, ys, 2.4), V(SMK.x, ys, SMK.z), V(SMK.x, ROOF - .7, SMK.z), V(SMK.x, ROOF - .7, -4.6), V(SMK.x, ROOF + 1.4, -4.6), V(SMK.x, ROOF + 7, -4.6)]);
  }

  /* --- L5 hotel corridor (corridor smoke management) */
  {
    const f = FL.l5, y = f.y1 - SLAB - .55, ys = f.y1 - SLAB - .22, zc = .3;
    const g = new THREE.Group(); root.add(g);
    run(g, [[SUP.x, y, SUP.z + SUP.d / 2], [SUP.x, y, zc], [-10, y, zc]], { w: .8, h: .4, ceil: f.y1 - SLAB }, [{ p: [SUP.x, y, -4], len: .5 }]);
    put('3v-blade-combination-fire-smoke-dampers', F.bladeDamper({ w: .7, h: .3, blade: '3v', heat: true }), V(SUP.x, y, -4.06), '+z', { floor: f.id, role: 'combo' });
    for (const [x, hero] of [[4, true], [-5, false]]) {
      put('corridor-dampers', F.corridorDamper({ w: .5, h: .3 }), V(x, y - .45, zc), '+z', { floor: f.id, hero, role: 'corridor' });
      supplyPath(f, [[SUP.x, y, zc], [x, y, zc], [x, ceilY(f) - .8, zc]]);
    }
    const b1 = new THREE.Group(); root.add(b1);
    run(b1, [[7, y, zc + .4], [7, y, 5]], { w: .45, h: .28, ceil: f.y1 - SLAB }, [{ p: [7, y, 1.45], len: .82 }]);
    put('out-of-wall-front-access-combination-fire-smoke-dampers', F.bladeDamper({ w: .4, h: .25, blade: '3v', heat: true, oow: true }), V(7, y, 1.45), '+z', { floor: f.id, role: 'combo' });
    inst.diffuser.push([7, ceilY(f), 4.2]); supplyPath(f, [[SUP.x, y, zc], [7, y, zc], [7, y, 4.2], [7, ceilY(f) - .8, 4.2]]);
    const b2 = new THREE.Group(); root.add(b2);
    run(b2, [[-2, y, zc - .4], [-2, y, -5]], { w: .45, h: .28, ceil: f.y1 - SLAB }, [{ p: [-2, y, -1.45], len: .48 }]);
    put('3v-blade-smoke-dampers', F.bladeDamper({ w: .4, h: .25, blade: '3v', n: 2 }), V(-2, y, -1.45), '-z', { floor: f.id, role: 'combo' });
    inst.diffuser.push([-2, ceilY(f), -4.2]); supplyPath(f, [[SUP.x, y, zc], [-2, y, zc], [-2, y, -4.2], [-2, ceilY(f) - .8, -4.2]]);
    // corridor smoke extract
    const sg = new THREE.Group(); root.add(sg);
    run(sg, [[SMK.x, ys, SMK.z + .35], [SMK.x, ys, -1.0], [-10, ys, -1.0]], { w: .6, h: .26, heavy: true, ceil: f.y1 - SLAB }, [{ p: [SMK.x, ys, -4], len: .82 }, { p: [1.5, ys, -1.0], len: .48 }, { p: [-7, ys, -1.0], len: .82 }]);
    put('out-of-wall-front-access-smoke-dampers', F.bladeDamper({ w: .55, h: .22, blade: '3v', oow: true, n: 2 }), V(SMK.x, ys, -4), '+z', { floor: f.id, role: 'smokeOther' });
    put('smoke-dampers', F.bladeDamper({ w: .55, h: .22, blade: 'flat', n: 2 }), V(1.5, ys, -1.0), '-x', { floor: f.id, role: 'smokeOther' });
    put('out-of-wall-and-front-access-dampers', F.bladeDamper({ w: .55, h: .22, blade: 'airfoil', heat: true, oow: true, n: 2 }), V(-7, ys, -1.0), '-x', { floor: f.id, role: 'smokeOther' });
    // corridor walls + rooms
    fwall([-10, f.y0, 1.38], [10, f.y1 - SLAB, 1.5]); fwall([-10, f.y0, -1.5], [10, f.y1 - SLAB, -1.38]);
    for (const x of [-10, -6, -2, 2, 6]) { pwall([x, f.y0, 1.5], [x + .06, f.y1 - SLAB, Z1]); if (x > -10) pwall([x, f.y0, -4], [x + .06, f.y1 - SLAB, -1.5]); }
    for (const x of [-8, -4, 0, 4, 8]) inst.bed.push([x, f.y0, 6.5]);
    for (const x of [-4, 0, 4]) inst.bed.push([x, f.y0, -3.4]);
  }

  /* --- L7 offices: spiral branches, bypass VAV */
  {
    const f = FL.l7, y = yd(f);
    const g = typical(f, 'airfoil-blade-combination-fire-smoke-dampers', true);
    tag('rectangular-ductwork', g, f.id, [3, y, SUP.z], false);
    branch(f, 6, { vav: 'bypass', hero: true, roundDoor: true });
    branch(f, -1, { roundDamper: true });
    branch(f, -8, {});
    for (const x of [-9, -6, -3, 0, 3, 6]) for (const z of [1.5, 4.5]) inst.desk.push([x, f.y0, z]);
  }

  /* --- B1 plant */
  for (const x of [-6, -2]) { cyl(kit, M.paintLight, 1.2, 3.2, 'y', x, -2.9, -6.5); edgesBox(E.faint, [x - 1.2, -4.5, -7.7], [x + 1.2, -1.3, -5.3]); }
  for (const x of [2, 4, 6]) { box(kit, M.paint, 1, .8, .6, x, -4.1, -7); cyl(kit, M.motor, .25, .5, 'x', x - .6, -4.1, -7); }

  /* --- roof plant */
  {
    const y0 = ROOF;
    const unit = F.ahu({ l: 7, w: 2.2, h: 2.1 }); unit.position.set(1, y0, SUP.z); bake(unit); root.add(unit);
    const sil = F.rectSilencer({ w: 1.4, h: .9, l: 1.2 });
    put('rectangular-silencer', sil, V(5.15, 35.0, SUP.z), '+x', { floor: 'roof' });
    const g = new THREE.Group(); root.add(g);
    run(g, [[5.75, 35.0, SUP.z], [SUP.x + .6, 35.0, SUP.z]], { w: 1.2, h: .8 });
    // louvers on the plant room façade
    const L = [['fixed-louvers', 'fixed', -2.6], ['acoustical-louvers', 'acoustical', .1], ['sand-trap-louvers', 'sand-trap', 2.8], ['wind-driven-rain-louvers', 'rain', 5.5]];
    for (const [slug, type, x] of L) {
      put(slug, F.louver({ type, w: 2.3, h: 2.2 }), V(x, y0 + 2.4, -2.03 - (type === 'acoustical' || type === 'sand-trap' ? .1 : 0)), '+z', { floor: 'roof' });
      paths.fresh.push([V(x, y0 + 2.6, 2.5), V(x, y0 + 2.6, -2.5), V(-3.2, 35, SUP.z), V(-2.4, 35, SUP.z)]);
    }
    put('adjustable-louvers', F.louver({ type: 'adjustable', w: 2.2, h: 2.0 }), V(-4.03, y0 + 2.4, -4.4), '-x', { floor: 'roof', role: 'louver' });
    put('combination-louvers', F.louver({ type: 'combination', w: 2.2, h: 2.0 }), V(-4.13, y0 + 2.4, -7.6), '-x', { floor: 'roof', role: 'louver' });
    for (const z of [-4.4, -7.6]) paths.fresh.push([V(-8.5, y0 + 2.6, z), V(-3.4, y0 + 2.6, z), V(-3.0, 35, SUP.z), V(-2.4, 35, SUP.z)]);
    // smoke exhaust fans
    put('smoke-fans', F.roofSmokeFan({ d: .9 }), V(SMK.x, ROOF + .02, SMK.z), '+z', { floor: 'roof', role: 'smokeFan' });
    put('smoke-fans', F.roofSmokeFan({ d: .9 }), V(SMK.x, ROOF + .02, -4.6), '+z', { floor: 'roof', hero: false, role: 'smokeFan' });
    // kitchen exhaust centrifugal fan
    put('centrifugal-fans', F.centrifugalFan({ r: .38, wid: .46 }), V(GRS.x, ROOF + .8, -1.0), '-z', { floor: 'roof', role: 'kitchenFan' });
    // stair pressurisation: round silencer -> axial fan -> backdraft damper -> shaft
    put('round-silencer', F.roundSilencer({ d: .8, l: 1.4 }), V(PRS.x, 34.3, 2.2), '-z', { floor: 'roof' });
    put('axial-fans', F.axialFan({ d: .8, len: .7 }), V(PRS.x, 34.3, .95), '-z', { floor: 'roof', role: 'pressFan' });
    const tr = new THREE.Group(); root.add(tr);
    run(tr, [[PRS.x, 34.3, .6], [PRS.x, 34.3, -1.6]], { w: .7, h: .5, mat: M.galv }, [{ p: [PRS.x, 34.3, .35], len: .02 }]);
    put('backdraft-dampers', F.gravityDamper({ w: .7, h: .5 }), V(PRS.x, 34.3, -1.95), '-z', { floor: 'roof', role: 'backdraft' });
    put('pressure-relief-dampers', F.gravityDamper({ w: .9, h: .7, relief: true }), V(-13.4, ROOF + 2.4, -2.98), '+z', { floor: 'roof', role: 'relief' });
    for (const f of FLOORS.slice(1)) paths.press.push([V(PRS.x, 34.3, 4.5), V(PRS.x, 34.3, PRS.z), V(PRS.x, f.y0 + 2.2, PRS.z), V(PRS.x, f.y0 + 2.2, -8.4), V(-13.6, f.y0 + 1.4, -6)]);
    paths.press.push([V(-13.4, ROOF + 1.2, -6), V(-13.4, ROOF + 2.4, -3.6), V(-13.4, ROOF + 2.4, 1.5)]);
  }

  /* --- instanced furnishings */
  const instance = (geo, mat, list, fn) => {
    if (!list.length) return;
    const im = new THREE.InstancedMesh(geo, mat, list.length), m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(1, 1, 1), p = new THREE.Vector3();
    list.forEach((a, i) => { fn(a, p, q, s); m.compose(p, q, s); im.setMatrixAt(i, m); });
    im.userData.keep = true; root.add(im); return im;
  };
  const merge = (parts) => mergeGeometries(parts.map(([w, h, d, x, y, z]) => new THREE.BoxGeometry(w, h, d).translate(x, y, z)));
  const desk = merge([[1.6, .04, .8, 0, .74, 0], [.04, .72, .76, -.76, .36, 0], [.04, .72, .76, .76, .36, 0], [.5, .45, .02, 0, 1.0, -.3], [.5, .05, .5, 0, .46, .7], [.05, .44, .05, 0, .22, .7]]);
  instance(desk, M.furniture, inst.desk, (a, p) => p.set(a[0], a[1], a[2]));
  const table = mergeGeometries([new THREE.CylinderGeometry(.5, .5, .04, 20).translate(0, .74, 0), new THREE.CylinderGeometry(.05, .05, .72, 8).translate(0, .36, 0), new THREE.BoxGeometry(.45, .05, .45).translate(.8, .46, 0), new THREE.BoxGeometry(.45, .05, .45).translate(-.8, .46, 0)]);
  instance(table, M.furniture, inst.table, (a, p) => p.set(a[0], a[1], a[2]));
  const bed = merge([[1.6, .45, 2.0, 0, .22, 0], [1.6, .9, .08, 0, .45, -1.0]]);
  instance(bed, M.furniture, inst.bed, (a, p) => p.set(a[0], a[1], a[2]));
  instance(new THREE.BoxGeometry(2.2, .9, .7), M.aluDark, inst.counter, (a, p) => p.set(a[0], a[1], a[2]));
  const dif = mergeGeometries([new THREE.BoxGeometry(.6, .03, .6), new THREE.BoxGeometry(.42, .04, .42).translate(0, -.02, 0), new THREE.BoxGeometry(.24, .05, .24).translate(0, -.03, 0)]);
  instance(dif, M.paintLight, inst.diffuser, (a, p) => p.set(a[0], a[1], a[2]));
  const grille = new THREE.BoxGeometry(1, 1, .04);
  instance(grille, M.aluDark, inst.grille, (a, p, q, s) => { p.set(a[0], a[1], a[2]); q.setFromEuler(new THREE.Euler(a[3], 0, 0)); s.set(a[4], a[5], 1); });
  instance(new THREE.BoxGeometry(.6, 1, .6), M.concrete, inst.column, (a, p, q, s) => { p.set(a[0], a[1], a[2]); s.set(1, a[3], 1); q.identity(); });

  bake(shell); bake(kit);
  for (const g of root.children) if (g.isGroup && !g.userData.slug && g.children.some(c => c.isMesh && !c.userData.baked)) bake(g);
  for (const p of products) if (!p.obj.children.some(c => c.userData.baked) && p.obj.isGroup) bake(p.obj);

  const lineMat = { edge: M.edge, faint: M.edgeFaint, fire: M.edgeFire };
  for (const k of Object.keys(E)) {
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(E[k], 3));
    root.add(new THREE.LineSegments(geo, lineMat[k]));
  }

  for (const p of products) {
    const b = new THREE.Box3().setFromObject(p.obj);
    p.box = b;
    if (!p.anchor) p.anchor = b.getCenter(new THREE.Vector3());
    p.radius = Math.max(.35, b.getSize(new THREE.Vector3()).length() / 2);
    p.ctl = p.obj.userData.ctl || null;
  }
  // duct runs: use the bounding box around the anchor for framing
  for (const p of products) if (!p.obj.userData.ctl && p.obj.children.length && !p.obj.userData.size) p.radius = 1.4;

  return { root, products, paths, labels, fire, bounds: { min: V(X0, -4.5, Z0), max: V(X1, ROOF + 5, Z1) }, floors: FLOORS };
}
