import * as THREE from 'three';
import * as F from './models.js';
import { V, HALF, edgesBox, line, run, createKit, applyStates } from './kit.js';

const { box } = F;

/* Single-level basement car park under a street slab. Jet fans drive air towards the extract plant room at +x. */
const X0 = -24, X1 = 24, Z0 = -14, Z1 = 14, H = 3.2, TOP = 3.5;
const PL = { x0: 17, z0: Z0, z1: -5 };
const EL = { x0: 17, z0: 5, z1: Z1 };
const IN = { x: -22, z: -12 };
const LINES = [-11.5, -7.5], EY = 2.2, RISER = { x: 23, z: -9.5 };
const FIRE = V(-4, .4, -11.6);

const VIEW = {
  home: { pos: V(38, 24, 38), target: V(8, 0, -3) }, homeNarrow: V(50, 33, 62),
  presets: {
    fire: { pos: V(-1, 2.6, -2), target: V(-4, 1.2, -11) },
    jets: { pos: V(-17, 2.8, 2.5), target: V(2, 1.4, -9) },
    extract: { pos: V(8, 6.5, 4), target: V(19.5, 1.6, -9.5) },
    riser: { pos: V(30, 7, 2), target: V(22.5, 3.5, -9.5) },
    supply: { pos: V(-14, 6.5, -2), target: V(-21, 2.5, -12) },
    elec: { pos: V(12, 2.7, 3), target: V(17, 2.4, 9.5) },
  },
  enclosed: (v) => v.z < Z0 - .2 || v.x > X1 + .2 || v.x < X0 - .2 || (v.y < H && v.x > PL.x0 && v.z < PL.z1) || (v.y < H && v.x > EL.x0 && v.z > EL.z0),
  high: (p) => p.floor === 'street',
};

function normal({ withCtl, air }) {
  applyStates(withCtl, { jetFan: { speed: 7 }, extractFan: { speed: 7 }, backdraft: { open: 1 }, supplyFan: { speed: 7 }, fire: { open: 1 } });
  air.setAll({ fresh: 1, supply: 1, exhaust: 1, smoke: 0 });
}

const ACTIONS = {
  detect({ fire }) { fire.start(); },
  jets({ role, fire, air }) {
    for (const p of role('jetFan')) p.ctl.speedTarget = 22;
    fire.setWind(2.6, .2); air.set('supply', 1);
  },
  extract({ role, fire, air }) {
    for (const p of role('extractFan')) p.ctl.speedTarget = 18;
    for (const p of role('backdraft')) p.ctl.set(1, 1.5);
    fire.setExtract(true); air.setAll({ smoke: 1, exhaust: 0 });
  },
  riser() {},
  supply({ role, air }) { for (const p of role('supplyFan')) p.ctl.speedTarget = 18; air.set('fresh', 1); },
  isolate({ role }) { for (const p of role('fire')) p.ctl.set(0, .8); },
  safe() {},
};

export function build() {
  const K = createKit();
  const { M, root, kit, E, paths, inst, labels, put, tag, slab, solid, fwall, glass } = K;
  K.ground(-.3);

  /* --- shell: base slab, street slab (x-ray), retaining walls, open front */
  slab([X0, -.3, Z0], [X1, 0, Z1]);
  glass([X0, H, Z0], [X1, TOP, Z1], M.glassMatte);
  edgesBox(E.edge, [X0, H, Z0], [X1, TOP, Z1]);
  for (let x = X0; x <= X1 + .01; x += 6) line(E.faint, [x, TOP, Z0], [x, TOP, Z1]);
  solid([X0, 0, Z0 - .3], [X1, H, Z0]);
  solid([X0 - .3, 0, Z0], [X0, H, Z1 - 7]);
  edgesBox(E.edge, [X1, 0, Z0], [X1 + .3, H, Z1]);
  glass([X1, 0, Z0], [X1 + .3, H, Z1]);
  // ramp up to street level along the -x wall
  const ramp = box(kit, M.concrete, 14.6, .25, 5.4, -17.5, 1.6, 10.8);
  ramp.rotation.z = -Math.atan2(TOP - .1, 14);
  for (const z of [8.1, 13.5]) line(E.faint, [-24, TOP, z], [-10.5, 0, z]);
  box(kit, M.road, X1 - X0, .02, Z1 - Z0, 0, .01, 0);

  /* --- columns, bays, parked cars */
  for (const x of [-16, -8, 0, 8]) for (const z of [-3.6, 3.6]) inst.column.push([x, H / 2, z, H, .9, .9]);
  for (const x of [-12, -6, 0, 6, 12]) {
    inst.dash.push([x, .03, -10, 4.2]); inst.dash.push([x, .03, 10, 4.2]);
  }
  for (const z of [-9.5, -2.1, 2.1, 9.5]) for (let x = -14.5; x < 15; x += 3) inst.dash.push([x + 1.5, .03, z, .02]);
  const bays = [[-14.6, -11.6], [-11.6, -11.6], [-1, -11.6], [2.2, -11.6], [8.6, -11.6], [11.6, -11.6],
    [-14.6, -1.6], [-8.5, -1.6], [-5.5, -1.6], [3.5, -1.6], [6.5, -1.6], [12.5, -1.6],
    [-13, 1.6], [-7, 1.6], [-1, 1.6], [5, 1.6], [11, 1.6],
    [-6, 11.6], [-3, 11.6], [3, 11.6], [6, 11.6], [12, 11.6]];
  for (const [x, z] of bays) inst.car.push([x, 0, z, HALF]);
  inst.car.push([FIRE.x, 0, FIRE.z, HALF + .04]);

  /* --- jet fans in the drive aisles, blowing towards the extract point */
  for (const x of [-14, -2, 10]) for (const z of [-6, 6]) {
    put('car-park-jet-fans', F.jetFan({ d: .45, len: 1.7 }), V(x, H - .38, z), '+x', { floor: 'b1', hero: x === -2 && z === -6, role: 'jetFan' });
  }
  for (const z of [-6.6, -5.4, 5.4, 6.6]) for (const y of [2.5, 1.6]) {
    paths.supply.push([V(-23, y, z), V(-14, y + .3, z), V(10, y + .3, z), V(16, y, z * .9 - (z < 0 ? 2 : -1))]);
  }

  /* --- smoke extract plant room: attenuator -> fan -> backdraft damper, duty + standby */
  fwall([PL.x0, 0, PL.z0], [PL.x0 + .12, H, PL.z1]);
  fwall([PL.x0, 0, PL.z1 - .12], [X1, H, PL.z1]);
  const lg = new THREE.Group(); root.add(lg);
  LINES.forEach((z, i) => {
    const hero = i === 0;
    put('rectangular-silencer', F.rectSilencer({ w: .9, h: .9, l: 1.4, n: 3 }), V(18.0, EY, z), '+x', { floor: 'plant', hero });
    run(lg, [[18.7, EY, z], [19.45, EY, z]], { w: .9, h: .9, heavy: true });
    put('smoke-fans', F.axialFan({ d: .9, len: .8, smoke: true }), V(19.85, EY, z), '+x', { floor: 'plant', hero, role: 'extractFan' });
    run(lg, [[20.25, EY, z], [20.95, EY, z]], { w: .9, h: .9, heavy: true });
    put('backdraft-dampers', F.gravityDamper({ w: .9, h: .9 }), V(21.15, EY, z), '+x', { floor: 'plant', hero, role: 'backdraft' });
    box(kit, M.aluDark, .04, 1, 1, PL.x0 - .02, EY, z);
  });
  const rg = new THREE.Group(); root.add(rg);
  for (const z of LINES) run(rg, [[21.35, EY, z], [RISER.x, EY, z]], { w: .9, h: .9, heavy: true });
  run(rg, [[RISER.x, EY, LINES[0]], [RISER.x, EY, LINES[1]]], { w: 1.0, h: .9, heavy: true });
  run(rg, [[RISER.x, EY, RISER.z], [RISER.x, 7.2, RISER.z]], { w: 1.0, h: 1.0, heavy: true });
  box(rg, M.galvHeavy, 1.4, .08, 1.4, RISER.x, 7.6, RISER.z);
  for (const s of [-1, 1]) box(rg, M.galvHeavy, .05, .4, .05, RISER.x + s * .45, 7.4, RISER.z + s * .45);
  tag('non-coated-fire-rated-ductwork', rg, 'plant', [RISER.x, 4.4, RISER.z]);
  put('fire-rated-access-doors', F.accessDoor({ fire: true, w: .35, h: .3 }), V(RISER.x, EY + .45 + .08, -10.6), '+z', { floor: 'plant' });
  for (const z of LINES) for (let i = 0; i < 3; i++) {
    const dy = (i - 1) * .25;
    paths.exhaust.push([V(9, 2.3 + dy, z + 1.5), V(16.6, EY + dy, z), V(RISER.x, EY + dy, z), V(RISER.x + dy, EY, RISER.z), V(RISER.x + dy, 7.2, RISER.z), V(RISER.x + dy, 10, RISER.z)]);
  }
  for (let i = 0; i < 4; i++) {
    const dz = (i - 1.5) * .6, z = LINES[i % 2];
    paths.smoke.push([V(FIRE.x, 2.9, FIRE.z + dz), V(4, 2.95, -10 + dz), V(16.6, EY + .2, z + dz * .3), V(RISER.x, EY, z), V(RISER.x + dz * .3, EY, RISER.z), V(RISER.x + dz * .3, 7.2, RISER.z), V(RISER.x + dz * .3, 11, RISER.z)]);
  }

  /* --- fresh-air intake shaft with street kiosk */
  const S = { x0: IN.x - 1.1, x1: IN.x + 1.1, z0: IN.z - 1.1, z1: IN.z + 1.1 };
  solid([S.x0, 0, S.z1 - .1], [S.x1, H, S.z1], M.concrete, E.faint);
  solid([S.x1 - .1, 1.9, S.z0], [S.x1, H, S.z1], M.concrete, E.faint);
  for (const [a, b] of [[[S.x0, TOP, S.z0], [S.x1, 5.6, S.z0 + .1]], [[S.x0, TOP, S.z0], [S.x0 + .1, 5.6, S.z1]], [[S.x1 - .1, TOP, S.z0], [S.x1, 5.6, S.z1]]]) solid(a, b, M.concrete, E.faint);
  slab([S.x0 - .1, 5.6, S.z0 - .1], [S.x1 + .1, 5.8, S.z1 + .1]);
  put('fixed-louvers', F.louver({ type: 'fixed', w: 2.0, h: 1.6 }), V(IN.x, 4.55, S.z1 - .05), '+z', { floor: 'street' });
  put('axial-fans', F.axialFan({ d: .8, len: .7 }), V(S.x1 + .05, 1.15, IN.z), '+x', { floor: 'intake', role: 'supplyFan' });
  for (let i = 0; i < 4; i++) {
    const d = (i - 1.5) * .4;
    paths.fresh.push([V(IN.x + d, 4.6, S.z1 + 3), V(IN.x + d, 4.6, S.z1 - .4), V(IN.x + d * .5, 2.4, IN.z), V(IN.x, 1.15 + d * .3, IN.z + d * .3), V(S.x1 + .6, 1.15 + d * .3, IN.z + d * .3), V(-14, 1.0 + d * .4, -8 + d), V(-4, 1.2, -6 + d)]);
  }

  /* --- fire-rated electrical room, ventilated through a fire damper */
  fwall([EL.x0, 0, EL.z0], [EL.x0 + .12, H, EL.z1]);
  fwall([EL.x0, 0, EL.z0], [X1, H, EL.z0 + .12]);
  for (const [x, z] of [[19, 12.6], [20.4, 12.6], [21.8, 12.6], [22.9, 8]]) box(kit, M.paintDark, x > 22 ? .7 : 1.2, 2.1, x > 22 ? 2.4 : .7, x, 1.05, z);
  const eg = new THREE.Group(); root.add(eg);
  const ey = 2.75, ez = 9.5;
  run(eg, [[11, 5.0, ez], [11, ey, ez], [16.55, ey, ez]], { w: .8, h: .4 });
  run(eg, [[17.45, ey, ez], [22.2, ey, ez]], { w: .8, h: .4, ceil: H });
  box(eg, M.aluDark, .6, .04, .4, 20, ey - .22, ez);
  box(eg, M.galvHeavy, 1.1, .5, 1.1, 11, 5.25, ez); box(eg, M.mesh, 1.0, .04, 1.0, 11, 5.52, ez);
  tag('rectangular-ductwork', eg, 'elec', [14, ey, ez]);
  put('fire-dampers', F.curtainDamper({ w: .8, h: .4 }), V(17.0, ey, ez), '+x', { floor: 'elec', role: 'fire' });
  put('square-rectangular-access-doors', F.accessDoor({ w: .4, h: .3 }), V(16.1, ey, ez + .45), '+x', { floor: 'elec' }).obj.rotation.set(HALF, 0, 0);
  for (let i = 0; i < 2; i++) paths.fresh.push([V(11 + i * .3, 7, ez), V(11 + i * .3, ey, ez), V(20, ey, ez), V(20, 1.4, ez + 1)]);

  /* --- labels */
  labels.push({ code: 'B1', key: 'b1', pos: V(X1 + .8, 1, Z1) });
  labels.push({ code: 'P', key: 'plant', pos: V(X1 + .8, H + .2, PL.z1 - 1) });
  labels.push({ code: 'E', key: 'elec', pos: V(X1 + .8, H + .2, EL.z1 - 1) });
  labels.push({ code: 'S', key: 'street', pos: V(X0 - .6, TOP + 2.4, Z0 + 4) });

  K.finish();
  const fire = { pos: FIRE.clone(), ceil: H, grilles: LINES.map(z => V(PL.x0, EY, z)), bounds: { x0: X0 + .3, x1: PL.x0, z0: Z0 + .3, z1: Z1 - .3 }, scale: .85 };
  const floors = [{ id: 'b1', y0: 0, y1: H }, { id: 'plant', y0: 0, y1: H }, { id: 'intake', y0: 0, y1: H }, { id: 'elec', y0: 0, y1: H }, { id: 'street', y0: TOP, y1: 9 }];
  return { root, products: K.products, paths, labels, fire, floors, view: VIEW, normal, actions: ACTIONS };
}
