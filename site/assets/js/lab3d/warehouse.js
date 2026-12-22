import * as THREE from 'three';
import * as F from './models.js';
import { V, HALF, edgesBox, line, run, createKit, applyStates } from './kit.js';

const { box, cyl } = F;

/* High-bay warehouse with a fire-rated solvent store (ATEX zone) and offices along the +x end. */
const X0 = -26, X1 = 26, Z0 = -15, Z1 = 15, H = 11, RT = 11.3;
const AX = { x0: 10, z1: -6, h: 6 };
const OF = { x0: 10, z0: 5, h: 3.6 };
const FIRE = V(6.4, .3, -9.3);
const FANS = [-18, -10, -2, 6].flatMap(x => [[x, -6], [x, 4]]);
const NEAR = FANS.filter(([x]) => x > -5);
const ATEX = [19, 23], AZ = -13.6;

const VIEW = {
  home: { pos: V(42, 34, 52), target: V(1, 3.5, -1) }, homeNarrow: V(131, 84, 40), targetNarrow: V(8, 2, -1),
  presets: {
    fire: { pos: V(19, 7, 4), target: V(6, 3, -9.3) },
    office: { pos: V(30, 15, 30), target: V(18, 6, 10) },
    roof: { pos: V(10, 24, 22), target: V(-6, 11, -1) },
    makeup: { pos: V(-14, 4, 10), target: V(-26, 2, -2) },
    atex: { pos: V(16, 12, 4), target: V(20, 5, -11) },
  },
  enclosed: (v) => v.x > X1 + .2 || v.x < X0 - .2 || v.z < Z0 - .2,
  high: (p) => p.floor === 'roof',
};

function normal({ withCtl, air }) {
  applyStates(withCtl, { smokeFan: { speed: 0 }, atexFan: { speed: 10 }, industrial: { open: 1 }, backdraft: { open: .7 }, relief: { open: .5 } });
  air.setAll({ supply: 1, fresh: 1, exhaust: 1, smoke: 0 });
}

const ACTIONS = {
  detect({ fire }) { fire.start(); },
  hvac({ role, air }) { for (const p of role('relief')) p.ctl.set(0, .8); air.set('supply', 0); },
  vent({ role, fire, air }) {
    for (const p of role('smokeFan')) p.ctl.speedTarget = 20;
    fire.setExtract(true); air.set('smoke', 1);
  },
  makeup({ air }) { air.set('fresh', 1); },
  atex({ role, air }) {
    for (const p of role('atexFan')) p.ctl.speedTarget = 18;
    for (const p of role('industrial')) p.ctl.set(1);
    for (const p of role('backdraft')) p.ctl.set(1, 1.2);
    air.set('exhaust', 1);
  },
  safe() {},
};

export function build() {
  const K = createKit();
  const { M, root, kit, E, paths, inst, labels, put, tag, slab, solid, fwall, pwall, glass } = K;
  K.ground();

  /* --- shed: floor, roof (x-ray), low concrete walls, cladding */
  slab([X0, -.2, Z0], [X1, 0, Z1]);
  glass([X0, H, Z0], [X1, RT, Z1], M.glassMatte);
  edgesBox(E.edge, [X0, H, Z0], [X1, RT, Z1]);
  for (let x = X0; x <= X1 + .01; x += 6.5) { line(E.faint, [x, RT, Z0], [x, RT, Z1]); line(E.faint, [x, 0, Z0], [x, H, Z0]); }
  solid([X0, 0, Z0 - .2], [X1, 1.2, Z0]);
  glass([X0, 1.2, Z0 - .2], [X1, H, Z0]);
  solid([X0 - .2, 0, Z0], [X0, .9, Z1]);
  glass([X0 - .2, .9, Z0], [X0, H, Z1]);
  glass([X1, 0, Z0], [X1 + .2, H, Z1]);
  edgesBox(E.edge, [X0, 0, Z1], [X1, H, Z1]);
  for (const x of [-19.5, -13, -6.5, 0, 6.5]) for (const z of [-15, 15]) inst.column.push([x, H / 2, z, H, .6, .6]);
  for (let x = -22; x < 8; x += 6) inst.dash.push([x + 3, .02, 13.2, 3]);

  /* --- pallet racking */
  const rows = [-12.6, -11.5, -7.1, -6.0, -1.6, -.5, 3.9, 5.0, 9.4, 10.5];
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (const z of rows) for (let x = -21.5; x < 7; x += 2.9) {
    inst.rack.push([x, 0, z, 0]);
    for (let lv = 0; lv < 4; lv++) for (const dx of [-.68, .68]) if (rnd() > .18) inst.pallet.push([x + dx, .2 + .575 + lv * 1.6, z, (rnd() - .5) * .06]);
  }

  /* --- roof smoke exhaust fans */
  FANS.forEach(([x, z], i) => {
    put('smoke-fans', F.roofSmokeFan({ d: 1.1 }), V(x, RT, z), '+z', { floor: 'roof', hero: i === 2, role: 'smokeFan' });
    box(kit, M.inside, 1.2, .08, 1.2, x, H - .02, z);
  });
  for (const [x, z] of NEAR) for (let i = 0; i < 2; i++) {
    const d = (i - .5) * .5;
    paths.smoke.push([V(FIRE.x + d, 2.5, FIRE.z), V(FIRE.x + d * 2, 8.5, FIRE.z + d), V(x + d * .4, 10.4, z + d * .4), V(x + d * .3, RT + 1.6, z), V(x + d * .3, RT + 5, z)]);
  }

  /* --- low-level sand trap louvers on the long wall */
  [-9.5, -3.3, 3.3, 9.5].forEach((z, i) => {
    put('sand-trap-louvers', F.louver({ type: 'sand-trap', w: 2.4, h: 2.0 }), V(X0 - .05, 2.0, z), '+x', { floor: 'store', hero: i === 1 });
    for (let k = 0; k < 2; k++) paths.fresh.push([V(X0 - 4, 1.6 + k * .7, z), V(X0 + .4, 1.6 + k * .7, z), V(-23, 1.2 + k * .5, z + (k - .5)), V(-14, 1.0 + k * .6, (z + FIRE.z) / 2), V(FIRE.x - 2, 1.4, FIRE.z + (z > FIRE.z ? 1 : -1))]);
  });

  /* --- solvent store: fire-rated ATEX room with low-level spiral extract */
  fwall([AX.x0, 0, Z0], [AX.x0 + .12, AX.h, AX.z1]);
  fwall([AX.x0, 0, AX.z1 - .12], [X1, AX.h, AX.z1]);
  slab([AX.x0, AX.h, Z0], [X1, AX.h + .2, AX.z1]);
  for (let x = 11.5; x < 18; x += 1.2) for (const z of [-8, -9.3, -11.5]) for (const dy of [0, .92]) cyl(kit, (x * 3 + z) % 2 > 1 ? M.red : M.accent, .29, .88, 'y', x + (dy ? .3 : 0), .44 + dy, z);
  inst.pallet.push([15, .58, -7.2, 0], [12.8, .58, -7.2, 0]);
  const sg = new THREE.Group(); root.add(sg);
  run(sg, [[12, .7, AZ], [ATEX[1], .7, AZ]], { w: .5, round: true });
  for (const x of ATEX) run(sg, [[x, .7, AZ], [x, 6.85, AZ]], { w: .5, round: true });
  for (const x of ATEX) run(sg, [[x, 7.55, AZ], [x, 11.2, AZ]], { w: .5, round: true });
  for (const x of [13.5, 15.5, 17.5]) box(sg, M.aluDark, .4, .3, .05, x, .7, AZ + .26);
  tag('spiral-round-seamed-ductwork', sg, 'atex', [15, .7, AZ]);
  ATEX.forEach((x, i) => {
    put('industrial-dampers', F.industrialDamper({ d: .6 }), V(x, 7.2, AZ), '+y', { floor: 'store', hero: i === 0, role: 'industrial' });
    put('atex-ex', F.axialFan({ d: .7, len: .6, atex: true, feet: false }), V(x, RT + .55, AZ), '+y', { floor: 'roof', hero: i === 0, role: 'atexFan' });
    box(kit, M.galvHeavy, 1.0, .25, 1.0, x, RT + .12, AZ);
    for (let k = 0; k < 2; k++) {
      const d = (k - .5) * .16;
      paths.exhaust.push([V(12.4, .7 + d, AZ + d), V(x + d, .7, AZ + d), V(x + d, 7.2, AZ + d), V(x + d, RT + .6, AZ + d), V(x + d, RT + 4, AZ + d)]);
    }
  });
  put('wind-driven-rain-louvers', F.louver({ type: 'rain', w: 1.8, h: 1.5 }), V(X1 + .08, 3.2, -10.5), '-x', { floor: 'atex' });
  put('backdraft-dampers', F.gravityDamper({ w: 1.2, h: 1.0 }), V(X1 - .45, 3.2, -10.5), '-x', { floor: 'atex', role: 'backdraft' });
  for (let k = 0; k < 3; k++) paths.fresh.push([V(X1 + 4, 2.9 + k * .3, -10.5), V(X1 - .7, 2.9 + k * .3, -10.5), V(20, 1.6, -11.5 + k * .5), V(13, .9, AZ + .6)]);

  /* --- offices: AHU on the roof, attenuator, duct down into the office ceiling, relief to outside */
  pwall([OF.x0, 0, OF.z0], [OF.x0 + .08, OF.h, Z1]);
  pwall([OF.x0, 0, OF.z0], [X1, OF.h, OF.z0 + .08]);
  slab([OF.x0, OF.h, OF.z0], [X1, OF.h + .2, Z1]);
  for (let x = 12.5; x < 25; x += 2.6) for (const z of [7.5, 10.5]) inst.desk.push([x, 0, z]);
  const unit = F.ahu({ l: 5, w: 1.8, h: 1.7 }); unit.position.set(15.5, RT, 13.6); F.bake(unit); root.add(unit);
  put('rectangular-silencer', F.rectSilencer({ w: 1.0, h: .8, l: 1.4, n: 3 }), V(18.9, RT + 1.0, 13.6), '+x', { floor: 'roof' });
  const dg = new THREE.Group(); root.add(dg);
  const dy = 3.15;
  run(dg, [[19.6, RT + 1.0, 13.6], [21.8, RT + 1.0, 13.6], [21.8, dy, 13.6], [12, dy, 13.6]], { w: 1.0, h: .5 });
  run(dg, [[21.8, dy, 13.6], [21.8, dy, 8]], { w: .7, h: .4 });
  tag('rectangular-ductwork', dg, 'office', [21.8, 7, 13.6]);
  for (let x = 13; x < 21; x += 2.6) inst.diffuser.push([x, dy - .27, 13.2]);
  put('pressure-relief-dampers', F.gravityDamper({ w: .9, h: .7, relief: true }), V(X1 + .06, 2.4, 8.5), '+x', { floor: 'office', role: 'relief' });
  for (let k = 0; k < 3; k++) {
    const d = (k - 1) * .25;
    paths.supply.push([V(13, RT + 1.0 + d, 13.6), V(21.8 + d, RT + 1.0, 13.6), V(21.8 + d, dy, 13.6 + d), V(13, dy + d * .4, 13.6 + d), V(13, 1.2, 10)]);
  }
  paths.supply.push([V(14, 1.5, 9.5), V(22, 2.0, 8.6), V(X1 + 3, 2.4, 8.5)]);

  /* --- labels */
  labels.push({ code: 'R', key: 'roof', pos: V(X1 + .8, RT + 1, Z1) });
  labels.push({ code: 'W', key: 'store', pos: V(X1 + .8, 5, Z1) });
  labels.push({ code: 'A', key: 'atex', pos: V(X1 + .8, AX.h, AX.z1) });
  labels.push({ code: 'O', key: 'office', pos: V(X1 + .8, OF.h, Z1 - 1) });

  K.finish();
  const fire = { pos: FIRE.clone(), ceil: H, grilles: NEAR.map(([x, z]) => V(x, H - .2, z)), bounds: { x0: X0 + .3, x1: AX.x0, z0: Z0 + .3, z1: Z1 - .3 }, scale: 1.6 };
  const floors = [{ id: 'store', y0: 0, y1: H }, { id: 'atex', y0: 0, y1: AX.h }, { id: 'office', y0: 0, y1: OF.h }, { id: 'roof', y0: RT, y1: 22 }];
  return { root, products: K.products, paths, labels, fire, floors, view: VIEW, normal, actions: ACTIONS, flowWeights: { smoke: 1.4 } };
}
