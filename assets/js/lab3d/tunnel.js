import * as THREE from 'three';
import * as F from './models.js';
import { V, HALF, edgesBox, line, run, createKit, applyStates } from './kit.js';

const { box } = F;

/* Cut-and-cover road tunnel, one-way traffic towards +x, with a ventilation building over the shaft. */
const X0 = -50, X1 = 50, Z0 = -5.5, Z1 = 5.5, H = 7, ROOF = 7.6;
const SH = { x: 22, z: -3 };
const VB = { x0: 17, x1: 36, z0: -6.5, z1: 1.5, y1: 15.5 };
const XP = { x: -26, z0: -10.5 };
const FIRE_X = 12;

const VIEW = {
  home: { pos: V(40, 27, 60), target: V(9, 5, -1) }, homeNarrow: V(60, 38, 92),
  presets: {
    fire: { pos: V(-1, 5.2, 15), target: V(10, 3.4, 0) },
    jets: { pos: V(-14, 4.6, 14), target: V(4, 5, -1) },
    shaft: { pos: V(30, 8, 16), target: V(22, 8.4, -3) },
    fans: { pos: V(44, 21, 18), target: V(28, 11, -3) },
    escape: { pos: V(-14, 6, 14), target: V(-26, 2.4, -6) },
  },
  enclosed: (v) => (v.z < Z0 - .2 && !(Math.abs(v.x - XP.x) < 2.6 && v.y < 4)) || Math.abs(v.x) > X1 + 2 || (v.y > ROOF && v.y < VB.y1 && v.x > VB.x0 && v.x < VB.x1 && v.z < VB.z0 - .2),
  high: (p) => p.floor === 'vent',
};

function normal({ withCtl, air }) {
  applyStates(withCtl, { jetFan: { speed: 5 }, shaftDamper: { open: 0 }, extractFan: { speed: 0 }, pressFan: { speed: 0 }, backdraft: { open: 0 } });
  air.setAll({ fresh: 1, smoke: 0, press: 0, supply: 1 });
}

const ACTIONS = {
  detect({ fire }) { fire.start(); },
  jets({ role, fire, air }) {
    for (const p of role('jetFan')) p.ctl.speedTarget = 22;
    fire.setWind(3.2, 0); air.set('fresh', 1);
  },
  shaft({ role }) { for (const p of role('shaftDamper')) p.ctl.set(1, .5); },
  fans({ role, fire, air }) {
    for (const p of role('extractFan')) p.ctl.speedTarget = 16;
    fire.setExtract(true); air.set('smoke', 1);
  },
  escape({ role, air }) {
    for (const p of role('pressFan')) p.ctl.speedTarget = 18;
    for (const p of role('backdraft')) p.ctl.set(1, 1.5);
    air.set('press', 1);
  },
  safe() {},
};

export function build() {
  const K = createKit();
  const { M, root, shell, kit, E, products, paths, inst, labels, put, tag, slab, solid, fwall, glass } = K;
  K.ground(-1.2);

  /* --- tunnel box: invert, roof, back wall (x-ray), portals */
  slab([X0, -1.2, Z0 - .6], [X1, 0, Z1 + .6]);
  glass([X0, H, Z0 - .6], [X1, ROOF, Z1 + .6], M.glassMatte);
  solid([X0, 0, Z0 - .6], [XP.x - 1.6, H, Z0]); solid([XP.x + 1.6, 0, Z0 - .6], [X1, H, Z0]);
  solid([XP.x - 1.6, 3.4, Z0 - .6], [XP.x + 1.6, H, Z0]);
  edgesBox(E.edge, [X0, 0, Z1], [X1, H, Z1 + .6]);
  for (let x = X0; x <= X1 + .01; x += 5) { line(E.faint, [x, 0, Z1 + .6], [x, H, Z1 + .6]); line(E.faint, [x, ROOF, Z0 - .6], [x, ROOF, Z1 + .6]); }
  for (const x of [X0, X1]) { edgesBox(E.edge, [x, -1.2, Z0 - .6], [x, ROOF, Z1 + .6]); }
  // road, kerbs, emergency walkway, lane markings, lights
  box(kit, M.road, X1 - X0, .02, Z1 - Z0 - 1.2, 0, .01, .6);
  solid([X0, 0, Z0], [X1, .3, Z0 + 1.2], M.concrete, null);
  line(E.edge, [X0, .3, Z0 + 1.2], [X1, .3, Z0 + 1.2]);
  for (let x = X0 + 2; x < X1; x += 6) inst.dash.push([x, .03, .35, 3]);
  for (const z of [Z0 + 1.45, Z1 - .25]) for (let x = X0; x < X1; x += 10) inst.dash.push([x + 5, .03, z, 10]);
  for (let x = X0 + 2.5; x < X1; x += 5) { box(kit, M.lamp, 1.2, .06, .14, x, H - .05, Z0 + 1.8); }

  /* --- cross passage to the parallel bore (pressurised escape route) */
  solid([XP.x - 1.6, 0, XP.z0], [XP.x - 1.4, 3.4, Z0 - .6]); solid([XP.x + 1.4, 0, XP.z0], [XP.x + 1.6, 3.4, Z0 - .6]);
  slab([XP.x - 1.6, 3.4, XP.z0], [XP.x + 1.6, 3.7, Z0]);
  fwall([XP.x - 1.4, 0, Z0 - .65], [XP.x + 1.4, 2.4, Z0 - .53]);
  box(kit, M.accent, .6, .22, .04, XP.x, 2.75, Z0 + .03).material = new THREE.MeshBasicMaterial({ color: 0x2fe08a });
  const pg = new THREE.Group(); root.add(pg);
  run(pg, [[XP.x, 3.0, -9.33], [XP.x, 3.0, -7.15]], { w: .55, h: .45 });
  put('axial-fans', F.axialFan({ d: .5, len: .5, feet: false }), V(XP.x, 3.0, -9.6), '+z', { floor: 'xp', role: 'pressFan' });
  put('backdraft-dampers', F.gravityDamper({ w: .55, h: .45 }), V(XP.x, 3.0, -7.05), '+z', { floor: 'xp', role: 'backdraft' });
  for (let i = 0; i < 4; i++) paths.press.push([V(XP.x + (i - 1.5) * .2, 3.0, XP.z0 + .3), V(XP.x + (i - 1.5) * .2, 3.0, -7.2), V(XP.x + (i - 1.5) * .5, 1.4, -6.2), V(XP.x + (i - 1.5) * .8, 1.2, Z0 + .6)]);
  for (const [x, z] of [[-24.5, -4.6], [-25.5, -4.9], [-27.2, -4.7], [-28.4, -4.4], [-21.8, -4.8]]) inst.person.push([x, .3, z]);

  /* --- traffic: queue upstream of the fire, burning car, clear road downstream */
  for (const x of [-4, -11, -18, -25, -36]) inst.car.push([x, 0, -1.7, 0]);
  for (const x of [-2, -9, -16, -31, -44]) inst.car.push([x, 0, 2.1, 0]);
  inst.car.push([FIRE_X, 0, 2.1, .08]);

  /* --- reversible jet fans at the crown */
  const jx = [-40, -18, 2, 42];
  for (const x of jx) for (const z of [-2.2, 2.2]) {
    put('tunnel-ventilation-fans', F.jetFan({ d: 1.0, len: 4.0, tunnel: true }), V(x, H - .95, z), '+x', { floor: 'bore', hero: x === 2 && z === -2.2, role: 'jetFan' });
  }
  // longitudinal airflow
  for (const [y, z] of [[1.6, -2.6], [3.4, .4], [4.6, 3.2], [6.0, 2.2], [6.0, -2.2]]) paths.fresh.push([V(X0, y, z), V(X1, y, z)]);

  /* --- ventilation shaft + building */
  slab([VB.x0, VB.y1, VB.z0], [VB.x1, VB.y1 + .35, VB.z1]);
  for (const [a, b] of [[[VB.x0, ROOF, VB.z0], [VB.x1, VB.y1, VB.z0 + .15]], [[VB.x0, ROOF, VB.z0], [VB.x0 + .15, VB.y1, VB.z1]], [[VB.x1 - .15, ROOF, VB.z0], [VB.x1, VB.y1, VB.z1]]]) glass(a, b);
  edgesBox(E.edge, [VB.x0, ROOF, VB.z0], [VB.x1, VB.y1 + .35, VB.z1]);
  for (let x = VB.x0; x <= VB.x1; x += 1.9) line(E.faint, [x, ROOF, VB.z1], [x, VB.y1, VB.z1]);
  // shaft walls through the roof slab, opening into the tunnel crown
  fwall([SH.x - 2, ROOF, SH.z - 1.4], [SH.x + 2, 11.8, SH.z - 1.28]);
  fwall([SH.x - 2, ROOF, SH.z + 1.28], [SH.x + 2, 11.8, SH.z + 1.4]);
  fwall([SH.x - 2.12, ROOF, SH.z - 1.4], [SH.x - 2, 11.8, SH.z + 1.4]);
  fwall([SH.x - 2, 11.8, SH.z - 1.4], [SH.x + 2, 11.92, SH.z + 1.4]);
  box(kit, M.paintDark, 4.2, .1, 2.6, SH.x, H - .02, SH.z).material = M.inside;
  for (const x of [SH.x - 1, SH.x + 1]) put('tunnel-dampers', F.tunnelDamper({ w: 1.7, h: 2.2 }), V(x, 8.6, SH.z), '+y', { floor: 'vent', hero: x < SH.x, role: 'shaftDamper' });
  // fan line: shaft plenum -> attenuator -> high-temperature axial fan -> attenuator -> stack
  const fy = 10.2, fz = SH.z;
  const dg = new THREE.Group(); root.add(dg);
  run(dg, [[SH.x + 2, fy, fz], [24.4, fy, fz]], { w: 1.6, h: 1.6, heavy: true });
  put('rectangular-silencer', F.rectSilencer({ w: 1.6, h: 1.6, l: 2.4, n: 4 }), V(25.6, fy, fz), '+x', { floor: 'vent' });
  const tg = new THREE.Group(); root.add(tg);
  run(tg, [[26.8, fy, fz], [27.5, fy, fz]], { w: 1.6, h: 1.6, heavy: true });
  put('smoke-fans', F.axialFan({ d: 1.5, len: 1.4, smoke: true }), V(28.3, fy, fz), '+x', { floor: 'vent', role: 'extractFan' });
  const t2 = new THREE.Group(); root.add(t2);
  run(t2, [[29.0, fy, fz], [29.6, fy, fz]], { w: 1.6, h: 1.6, heavy: true });
  put('rectangular-silencer', F.rectSilencer({ w: 1.6, h: 1.6, l: 2.4, n: 4 }), V(30.8, fy, fz), '+x', { floor: 'vent', hero: false });
  const sg = new THREE.Group(); root.add(sg);
  run(sg, [[32.0, fy, fz], [33.6, fy, fz], [33.6, 19.5, fz]], { w: 1.6, h: 1.6, heavy: true });
  for (let i = 0; i < 3; i++) {
    const dz = (i - 1) * .5;
    paths.smoke.push([V(FIRE_X + 2, H - .6, 1 + dz), V(SH.x - 2, H - .5, SH.z + dz), V(SH.x + dz * 2, H - .3, SH.z + dz), V(SH.x + dz * 2, fy, SH.z + dz), V(33.6 + dz, fy, fz + dz * .4), V(33.6 + dz, 19.5, fz + dz * .4), V(33.6 + dz, 25, fz + dz * .4)]);
  }
  // intake louvers on the building facade, cooling the plant room
  for (const [x, hero] of [[20.2, true], [23.0, false]]) {
    put('sand-trap-louvers', F.louver({ type: 'sand-trap', w: 2.2, h: 2.2 }), V(x, 12.6, VB.z1 + .1), '+z', { floor: 'vent', hero });
    paths.supply.push([V(x, 12.6, VB.z1 + 4), V(x, 12.6, VB.z1 - .6), V(x + 2, 12.0, -1.2), V(27, 11.6, -.6)]);
  }

  /* --- labels */
  labels.push({ code: 'T', key: 'bore', pos: V(X1 + .8, 1, Z1 + .6) });
  labels.push({ code: 'V', key: 'vent', pos: V(VB.x1 + .6, ROOF + 1.2, VB.z1) });
  labels.push({ code: 'XP', key: 'xp', pos: V(XP.x + 1.8, 3.8, Z0 - 1) });

  K.finish();
  const fire = { pos: V(FIRE_X, .4, 2.1), ceil: H, grilles: [V(SH.x, H - .2, SH.z)], bounds: { x0: X0, x1: X1, z0: Z0 + .3, z1: Z1 - .3 }, leakX: true, scale: 1.35 };
  const floors = [{ id: 'bore', y0: 0, y1: H }, { id: 'vent', y0: ROOF, y1: VB.y1 }, { id: 'xp', y0: 0, y1: 3.4 }];
  return { root, products, paths, labels, fire, floors, view: VIEW, normal, actions: ACTIONS, flowWeights: { fresh: .45 } };
}
