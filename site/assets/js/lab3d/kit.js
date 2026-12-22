import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { materials } from './materials.js';
import { box, cyl, bake } from './models.js';

export const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const HALF = Math.PI / 2;

export function orient(o, dir) {
  if (dir === '+x') o.rotation.y = HALF;
  else if (dir === '-x') o.rotation.y = -HALF;
  else if (dir === '+y') o.rotation.x = -HALF;
  else if (dir === '-y') o.rotation.x = HALF;
  else if (dir === '-z') o.rotation.y = Math.PI;
  return o;
}

export function edgesBox(arr, a, b) {
  const [x0, y0, z0] = a, [x1, y1, z1] = b;
  const c = [[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], [x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]];
  for (const [i, j] of [[0, 1], [1, 2], [2, 3], [3, 0], [4, 5], [5, 6], [6, 7], [7, 4], [0, 4], [1, 5], [2, 6], [3, 7]]) arr.push(...c[i], ...c[j]);
}
export function line(arr, a, b) { arr.push(...a, ...b); }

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
export function run(parent, pts, spec, cuts = []) {
  const M = materials();
  pts = pts.filter((p, i) => i === 0 || Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1], p[2] - pts[i - 1][2]) > 1e-4);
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
    if (axes[i - 1] === axes[i]) continue;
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

/* Resting state per scenario role: { open, speed, mod }. */
export function applyStates(withCtl, map) {
  for (const p of withCtl) {
    const c = p.ctl, s = map[p.role] || map.default || {};
    c.modulate = false; c.rate = 1.2;
    if (s.mod) { c.modulate = true; c.rate = .6; } else c.set(s.open ?? 1);
    if (c.spinners.length) c.speedTarget = s.speed ?? 0;
  }
}

const mergeBoxes = (parts) => mergeGeometries(parts.map(([w, h, d, x, y, z]) => new THREE.BoxGeometry(w, h, d).translate(x, y, z)));

/* Scene builder: shared bookkeeping for products, airflow paths, x-ray shell and instanced scenery. */
export function createKit() {
  const M = materials();
  const root = new THREE.Group();
  const shell = new THREE.Group(); root.add(shell);
  const kit = new THREE.Group(); root.add(kit);
  const E = { edge: [], faint: [], fire: [] };
  const products = [], labels = [];
  const paths = { supply: [], fresh: [], exhaust: [], smoke: [], press: [] };
  const inst = { desk: [], chair: [], table: [], diffuser: [], grille: [], column: [], bed: [], counter: [], car: [], rack: [], server: [], pallet: [], person: [], dash: [] };

  const put = (slug, obj, pos, dir, extra = {}) => {
    orient(obj, dir); obj.position.copy(pos);
    obj.userData.slug = slug; bake(obj); root.add(obj);
    const rec = { slug, obj, floor: extra.floor, hero: extra.hero !== false, role: extra.role || null, fireFloor: extra.fireFloor || false, tag: extra.tag || null };
    products.push(rec);
    return rec;
  };
  const tag = (slug, grp, floor, anchor, hero = true) => {
    grp.userData.slug = slug;
    products.push({ slug, obj: grp, floor, hero, anchor: anchor ? V(...anchor) : null });
  };
  const slab = (a, b) => {
    const s = new THREE.Mesh(new THREE.BoxGeometry(b[0] - a[0], b[1] - a[1], b[2] - a[2]), [M.slabEdge, M.slabEdge, M.slab, M.slabEdge, M.slabEdge, M.slabEdge]);
    s.position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2); s.userData.keep = true; shell.add(s);
    edgesBox(E.edge, a, b);
    return s;
  };
  const solid = (a, b, mat = M.concrete, set = E.faint) => {
    box(shell, mat, b[0] - a[0], b[1] - a[1], b[2] - a[2], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2);
    if (set) edgesBox(set, a, b);
  };
  const xwall = (a, b, mat, set, t = .08) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(Math.max(t, b[0] - a[0]), b[1] - a[1], Math.max(t, b[2] - a[2])), mat);
    m.position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2); shell.add(m); edgesBox(set, a, b);
    return m;
  };
  const fwall = (a, b) => xwall(a, b, M.fireWall, E.fire, .12);
  const pwall = (a, b) => xwall(a, b, M.partition, E.faint);
  const glass = (a, b, mat = M.glass) => xwall(a, b, mat, E.faint);
  const ground = (y = -.02, size = 260) => {
    const g = new THREE.Mesh(new THREE.PlaneGeometry(size, size), new THREE.MeshStandardMaterial({ color: 0x05080c, roughness: 1, metalness: 0 }));
    g.rotation.x = -HALF; g.position.y = y; root.add(g);
    const grid = new THREE.GridHelper(size, size / 2, 0x1d2c44, 0x0e1622); grid.position.y = y + .02; grid.material.transparent = true; grid.material.opacity = .55; root.add(grid);
  };

  const instance = (geo, mat, list, fn) => {
    if (!list.length) return null;
    const im = new THREE.InstancedMesh(geo, mat, list.length), m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(1, 1, 1), p = new THREE.Vector3();
    list.forEach((a, i) => { s.set(1, 1, 1); q.identity(); fn(a, p, q, s); m.compose(p, q, s); im.setMatrixAt(i, m); });
    im.userData.keep = true; root.add(im); return im;
  };
  const yaw = (q, a) => q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), a || 0);

  function finish() {
    const desk = mergeBoxes([[1.6, .04, .8, 0, .74, 0], [.04, .72, .76, -.76, .36, 0], [.04, .72, .76, .76, .36, 0], [.5, .45, .02, 0, 1.0, -.3], [.5, .05, .5, 0, .46, .7], [.05, .44, .05, 0, .22, .7]]);
    instance(desk, M.furniture, inst.desk, (a, p) => p.set(a[0], a[1], a[2]));
    const table = mergeGeometries([new THREE.CylinderGeometry(.5, .5, .04, 20).translate(0, .74, 0), new THREE.CylinderGeometry(.05, .05, .72, 8).translate(0, .36, 0), new THREE.BoxGeometry(.45, .05, .45).translate(.8, .46, 0), new THREE.BoxGeometry(.45, .05, .45).translate(-.8, .46, 0)]);
    instance(table, M.furniture, inst.table, (a, p) => p.set(a[0], a[1], a[2]));
    instance(mergeBoxes([[1.6, .45, 2.0, 0, .22, 0], [1.6, .9, .08, 0, .45, -1.0]]), M.furniture, inst.bed, (a, p) => p.set(a[0], a[1], a[2]));
    instance(new THREE.BoxGeometry(2.2, .9, .7), M.aluDark, inst.counter, (a, p) => p.set(a[0], a[1], a[2]));
    const dif = mergeGeometries([new THREE.BoxGeometry(.6, .03, .6), new THREE.BoxGeometry(.42, .04, .42).translate(0, -.02, 0), new THREE.BoxGeometry(.24, .05, .24).translate(0, -.03, 0)]);
    instance(dif, M.paintLight, inst.diffuser, (a, p) => p.set(a[0], a[1], a[2]));
    instance(new THREE.BoxGeometry(1, 1, .04), M.aluDark, inst.grille, (a, p, q, s) => { p.set(a[0], a[1], a[2]); q.setFromEuler(new THREE.Euler(a[3], 0, 0)); s.set(a[4], a[5], 1); });
    instance(new THREE.BoxGeometry(.6, 1, .6), M.concrete, inst.column, (a, p, q, s) => { p.set(a[0], a[1], a[2]); s.set(a[4] || 1, a[3], a[5] || a[4] || 1); });
    // car: body + cabin, length along x; a = [x, y, z, yaw]
    const car = mergeBoxes([[4.3, .62, 1.75, 0, .52, 0], [2.3, .5, 1.55, -.2, 1.08, 0], [.5, .3, 1.8, 1.9, .42, 0], [.5, .3, 1.8, -1.9, .42, 0]]);
    instance(car, M.car, inst.car, (a, p, q) => { p.set(a[0], a[1], a[2]); yaw(q, a[3]); });
    const wheels = mergeGeometries([[-1.35, -.8], [-1.35, .8], [1.35, -.8], [1.35, .8]].map(([x, z]) => new THREE.CylinderGeometry(.32, .32, .22, 14).rotateX(HALF).translate(x, .32, z)));
    instance(wheels, M.rubber, inst.car, (a, p, q) => { p.set(a[0], a[1], a[2]); yaw(q, a[3]); });
    // pallet rack bay: a = [x, y, z, levels, length]
    const rack = (n) => mergeBoxes([...[-1, 1].flatMap(s => [[.09, n * 1.6 + .2, .09, s * 1.35, (n * 1.6 + .2) / 2, -.5], [.09, n * 1.6 + .2, .09, s * 1.35, (n * 1.6 + .2) / 2, .5]]),
      ...Array.from({ length: n }, (_, i) => [[2.8, .1, .08, 0, .15 + i * 1.6, -.5], [2.8, .1, .08, 0, .15 + i * 1.6, .5]]).flat()]);
    instance(rack(4), M.rack, inst.rack, (a, p, q) => { p.set(a[0], a[1], a[2]); yaw(q, a[3]); });
    instance(new THREE.BoxGeometry(1.1, 1.15, 1.0), M.cargo, inst.pallet, (a, p, q) => { p.set(a[0], a[1], a[2]); yaw(q, a[3]); });
    // server rack: a = [x, y, z, yaw]
    instance(new THREE.BoxGeometry(.6, 2.1, 1.1).translate(0, 1.05, 0), M.server, inst.server, (a, p, q) => { p.set(a[0], a[1], a[2]); yaw(q, a[3]); });
    instance(new THREE.PlaneGeometry(.56, 1.9).translate(0, 1.05, .556), M.serverFace, inst.server, (a, p, q) => { p.set(a[0], a[1], a[2]); yaw(q, a[3]); });
    // people: a = [x, y, z]
    const person = mergeGeometries([new THREE.CylinderGeometry(.17, .2, 1.0, 8).translate(0, 1.0, 0), new THREE.SphereGeometry(.13, 10, 8).translate(0, 1.66, 0), new THREE.BoxGeometry(.3, .5, .2).translate(0, .25, 0)]);
    instance(person, M.person, inst.person, (a, p) => p.set(a[0], a[1], a[2]));
    instance(new THREE.PlaneGeometry(1, .15).rotateX(-HALF), M.lane, inst.dash, (a, p, q, s) => { p.set(a[0], a[1], a[2]); s.set(a[3] || 3, 1, 1); });

    bake(shell); bake(kit);
    for (const g of root.children) if (g.isGroup && !g.userData.slug && g.children.some(c => c.isMesh && !c.userData.baked)) bake(g);
    for (const p of products) if (!p.obj.children.some(c => c.userData.baked) && p.obj.isGroup) bake(p.obj);

    const lineMat = { edge: M.edge, faint: M.edgeFaint, fire: M.edgeFire };
    for (const k of Object.keys(E)) {
      if (!E[k].length) continue;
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
    for (const p of products) if (!p.obj.userData.ctl && p.obj.children.length && !p.obj.userData.size) p.radius = 1.4;
    for (const k of Object.keys(paths)) if (!paths[k].length) delete paths[k];
  }

  return { M, root, shell, kit, E, products, labels, paths, inst, put, tag, slab, solid, fwall, pwall, glass, ground, finish };
}
