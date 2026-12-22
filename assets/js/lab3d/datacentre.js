import * as THREE from 'three';
import * as F from './models.js';
import { V, HALF, edgesBox, line, run, createKit, applyStates } from './kit.js';

const { box, cyl } = F;

/* Two data halls on a raised floor, a cooling gallery behind them and roof plant above. Hall B (+x) has the fire. */
const X0 = -22, X1 = 22, Z0 = -12, Z1 = 12, RF = .8, CL = 4.2, RT = 6, RT1 = 6.3;
const GZ = -7.5, NOC = 13, UPS = -13;
const ROWS = [[-4.4, 0], [-1.6, Math.PI], [2.6, 0], [5.4, Math.PI]];
const COLD = [-3, 4], HOT = [-6.1, .5, 7.1];
const MAIN = { y: 7.3, z: -9.5 }, VY = 4.9;
const PURGE = [[-16, 6], [8, 6]];
const FIRE = V(9.1, RF + 1.2, -3.55);

const VIEW = {
  home: { pos: V(30, 25, 38), target: V(1, 2, -1) }, homeNarrow: V(46, 38, 60),
  presets: {
    fire: { pos: V(14, 3.2, 1.5), target: V(9, 2, -3.5) },
    isolate: { pos: V(12, 9, 3), target: V(6, 5, -7.5) },
    discharge: { pos: V(14, 7, 14), target: V(17, 2.6, 2) },
    hold: { pos: V(18, 12, 18), target: V(9, 3, 0) },
    purge: { pos: V(20, 13, 16), target: V(8, 5, 4) },
  },
  enclosed: (v) => v.x > X1 + .2 || v.x < X0 - .2 || v.z < Z0 - .2,
  high: (p) => p.floor === 'roof',
};

const inB = (p) => p.obj.position.x > 0;

function normal({ withCtl, air }) {
  applyStates(withCtl, { isoFire: { open: 1 }, purgeDamper: { open: 0 }, gasRelief: { open: 0 }, outsideAir: { mod: true }, purgeFan: { speed: 0 }, vav: { mod: true } });
  air.setAll({ supply: 1, exhaust: 1, fresh: 1, smoke: 0, press: 0 });
}

const ACTIONS = {
  detect({ fire }) { fire.start(); },
  isolate({ byRole, role, air }) {
    for (const p of byRole(p => p.role === 'isoFire' && inB(p))) p.ctl.set(0, .8);
    for (const p of role('outsideAir')) { p.ctl.modulate = false; p.ctl.set(0, .8); }
    air.set('fresh', 0);
  },
  discharge({ byRole, air }) {
    for (const p of byRole(p => p.role === 'gasRelief' && inB(p))) p.ctl.set(1, 2.5);
    air.set('press', 1);
  },
  hold({ byRole, fire, air }) {
    for (const p of byRole(p => p.role === 'gasRelief')) p.ctl.set(0, 1);
    fire.stop(); air.set('press', 0);
  },
  purge({ byRole, fire, air }) {
    for (const p of byRole(p => p.role === 'purgeDamper' && inB(p))) p.ctl.set(1, 1);
    for (const p of byRole(p => p.role === 'purgeFan' && inB(p))) p.ctl.speedTarget = 18;
    fire.setExtract(true); air.set('smoke', 1);
  },
  safe({ role, air }) {
    for (const p of role('isoFire')) p.ctl.set(1, .8);
    for (const p of role('outsideAir')) { p.ctl.modulate = true; p.ctl.rate = .6; }
    air.set('fresh', 1);
  },
};

export function build() {
  const K = createKit();
  const { M, root, kit, E, paths, inst, labels, put, tag, slab, solid, fwall, pwall, glass } = K;
  K.ground();

  /* --- shell: slab, raised floor, ceiling, roof (x-ray), walls */
  slab([X0, -.2, Z0], [X1, 0, Z1]);
  slab([X0, RF - .06, Z0], [X1, RF, Z1]);
  for (let x = X0; x <= X1 + .01; x += 4) line(E.faint, [x, CL, GZ], [x, CL, Z1]);
  glass([X0, RT, Z0], [X1, RT1, Z1], M.glassMatte);
  edgesBox(E.edge, [X0, RT, Z0], [X1, RT1, Z1]);
  edgesBox(E.edge, [X0, 0, Z0], [X1, RT, Z1]);
  solid([X0, 0, Z0 - .2], [X1, RT, Z0]);
  glass([X0 - .2, 0, Z0], [X0, RT, Z1]);
  glass([X1, 0, Z0], [X1 + .2, RT, Z1]);
  for (let x = X0; x <= X1 + .01; x += 4) line(E.faint, [x, RT1, Z0], [x, RT1, Z1]);
  fwall([X0, RF, GZ - .06], [X1, RT, GZ + .06]);
  fwall([-.06, RF, GZ], [.06, RT, Z1]);
  fwall([UPS - .06, RF, Z0], [UPS + .06, RT, GZ]);
  fwall([NOC - .06, RF, Z0], [NOC + .06, RT, GZ]);

  /* --- data halls: rack rows with contained cold aisles over perforated tiles */
  for (const [z, yaw] of ROWS) for (const side of [-1, 1]) for (let i = 0; i < 30; i++) inst.server.push([side * (1.6 + i * .62), RF, z, yaw]);
  for (const z of COLD) for (const side of [-1, 1]) {
    const xa = side < 0 ? -20.2 : 1.3, xb = side < 0 ? -1.3 : 20.2;
    glass([xa, RF + 2.2, z - .85], [xb, RF + 2.25, z + .85]);
    for (const x of [xa, xb]) edgesBox(E.faint, [x, RF, z - .85], [x, RF + 2.2, z + .85]);
    for (let x = xa + .6; x < xb; x += 1.2) inst.grille.push([x, RF + .01, z, HALF, .6, .6]);
  }

  /* --- cooling gallery: CRAH units feeding the floor void; UPS room and operations room at the ends */
  const CRAH = [-16, -9, -4, 4, 9, 16];
  for (const x of CRAH) {
    box(kit, M.ahu, 1.9, 2.2, .95, x, RF + 1.1, -9.9);
    box(kit, M.paintLight, 1.4, 1.6, .01, x, RF + 1.1, -9.42);
    box(kit, M.mesh, 1.6, .02, .7, x, RF + 2.21, -9.9);
  }
  for (let i = 0, x = -21.1; x < UPS - .6; i++, x += .92) {
    const ups = i < 2, fz = -11.3 + .4;
    box(kit, ups ? M.paintDark : M.paintLight, .88, 2.0, .8, x, RF + 1.0, -11.3);
    box(kit, M.mesh, .7, .02, .6, x, RF + 2.01, -11.3);
    if (ups) {
      box(kit, M.lamp, .26, .16, .01, x, RF + 1.55, fz + .005);
      box(kit, M.aluDark, .7, .9, .01, x, RF + .7, fz + .005);
    } else {
      for (let k = 0; k < 5; k++) box(kit, M.aluDark, .78, .05, .01, x, RF + .3 + k * .36, fz + .005);
      box(kit, M.accent, .05, .05, .012, x + .3, RF + 1.85, fz + .006);
    }
  }
  for (const x of [-20, -17.5, -15]) box(kit, M.paintDark, 1.8, 1.9, .9, x, RF + .95, -8.6);
  CRAH.forEach((x, i) => {
    const cz = x > 0 ? COLD : COLD.slice().reverse();
    const sx = x + (i % 2 ? .4 : -.4);
    paths.supply.push([V(sx, RF + .6, -9.4), V(sx, .4, -8.6), V(sx, .4, cz[0]), V(sx, RF + 1.6, cz[0]), V(sx + .1, RF + 1.6, cz[0] + (cz[0] < 0 ? -1.1 : 1.1))]);
    paths.supply.push([V(sx + .3, RF + .6, -9.4), V(sx + .3, .4, -8.6), V(sx + .3, .4, cz[1]), V(sx + .3, RF + 1.4, cz[1]), V(sx + .3, RF + 1.4, cz[1] + (cz[1] < 0 ? -1.1 : 1.1))]);
  });
  for (const x of [-15, -10, -5, 5, 10, 15]) for (const hz of HOT) paths.exhaust.push([V(x, RF + 1.4, hz), V(x, CL - .3, hz), V(x * .9, CL + .6, hz), V(x * .9, CL + .6, -9.9), V(x * .9, RF + 2.3, -9.9)]);

  /* --- roof: combination louver -> outside-air damper -> AHU -> attenuator -> fresh-air main */
  const ay = RT1 + .15 + .85;
  put('combination-louvers', F.louver({ type: 'combination', w: 1.6, h: 1.5 }), V(-14.2, ay, MAIN.z), '+x', { floor: 'roof' });
  put('rectangular-dampers', F.bladeDamper({ w: 1.4, h: 1.2, blade: 'airfoil', angles: false, sleeve: .3 }), V(-13.55, ay, MAIN.z), '+x', { floor: 'roof', role: 'outsideAir' });
  const unit = F.ahu({ l: 5, w: 1.8, h: 1.7 }); unit.position.set(-10.6, RT1, MAIN.z); F.bake(unit); root.add(unit);
  put('rectangular-silencer', F.rectSilencer({ w: 1.0, h: .8, l: 1.4, n: 3 }), V(-7.4, ay, MAIN.z), '+x', { floor: 'roof' });
  const dg = new THREE.Group(); root.add(dg);
  run(dg, [[-6.7, ay, MAIN.z], [-5.6, ay, MAIN.z], [-5.6, MAIN.y, MAIN.z], [14.4, MAIN.y, MAIN.z]], { w: .9, h: .55 });
  for (const x of [-5.6, 6]) run(dg, [[x, MAIN.y, MAIN.z], [x, VY, MAIN.z], [x, VY, GZ - .3]], { w: .7, h: .4 });
  for (const x of [-5.6, 6]) run(dg, [[x, VY, GZ + .3], [x, VY, -2]], { w: .7, h: .4 });
  for (const x of [-5.6, 6]) box(dg, M.aluDark, .6, .04, .4, x, VY - .22, -2.6);
  tag('rectangular-ductwork', dg, 'roof', [4, MAIN.y, MAIN.z]);
  for (const x of [-5.6, 6]) put('fire-dampers', F.curtainDamper({ w: .7, h: .4 }), V(x, VY, GZ), '+z', { floor: 'hallB', hero: x > 0, role: 'isoFire' });
  for (let k = 0; k < 3; k++) {
    const d = (k - 1) * .25;
    paths.fresh.push([V(-17, ay + d, MAIN.z), V(-6, ay + d, MAIN.z), V(-5.6 + d, MAIN.y, MAIN.z), V(6 + d, MAIN.y, MAIN.z), V(6 + d, VY, MAIN.z), V(6 + d, VY, -2.4), V(6 + d, CL - .2, -2.4)]);
  }
  paths.fresh.push([V(-17, ay, MAIN.z + .3), V(-5.6, MAIN.y, MAIN.z + .2), V(-5.6, VY, MAIN.z + .2), V(-5.6, VY, -2.4), V(-5.6, CL - .2, -2.4)]);

  /* --- operations room: spiral branch and pressure-independent VAV */
  pwall([NOC, RF, GZ - .08], [X1, CL, GZ]);
  const sg = new THREE.Group(); root.add(sg);
  run(sg, [[14.4, MAIN.y, MAIN.z], [14.4, VY, MAIN.z], [15.2, VY, MAIN.z]], { w: .45, round: true });
  run(sg, [[16.8, VY, MAIN.z], [21.2, VY, MAIN.z]], { w: .45, round: true });
  tag('spiral-round-seamed-ductwork', sg, 'noc', [19, VY, MAIN.z]);
  put('pressure-independent-vav-cav-boxes', F.vavBox(), V(16.0, VY, MAIN.z), '+x', { floor: 'noc', role: 'vav' });
  for (const x of [18, 20.4]) inst.diffuser.push([x, CL - .02, MAIN.z]);
  for (const x of [15.4, 17.4, 19.4]) inst.desk.push([x, RF, -10.6]);
  for (let k = 0; k < 2; k++) paths.supply.push([V(14.4 + k * .15, MAIN.y, MAIN.z), V(14.4 + k * .15, VY, MAIN.z), V(20.4, VY, MAIN.z), V(20.4, RF + 1.2, MAIN.z + .6)]);

  /* --- acoustic screen around the rooftop condensers */
  for (const x of [-10.5, -7.5, -4.5]) for (const z of [5, 8]) {
    box(kit, M.paint, 2.2, 1.1, 1.2, x, RT1 + .6, z);
    cyl(kit, M.mesh, .4, .04, 'y', x - .5, RT1 + 1.17, z); cyl(kit, M.mesh, .4, .04, 'y', x + .5, RT1 + 1.17, z);
  }
  [-11.6, -9.0, -6.4, -3.8].forEach((x, i) => put('acoustical-louvers', F.louver({ type: 'acoustical', w: 2.5, h: 1.8 }), V(x + .6, RT1 + .9, 10.1), '+z', { floor: 'roof', hero: i === 2 }));
  for (const z of [3.8, 6.4, 9.0]) put('acoustical-louvers', F.louver({ type: 'acoustical', w: 2.5, h: 1.8 }), V(-2.2, RT1 + .9, z), '+x', { floor: 'roof', hero: false });

  /* --- purge: ceiling grille -> smoke damper -> roof axial fan, one per hall */
  const pg = new THREE.Group(); root.add(pg);
  PURGE.forEach(([x, z]) => {
    const hero = x > 0;
    inst.grille.push([x, CL - .01, z, HALF, .7, .7]);
    run(pg, [[x, CL + .05, z], [x, 4.85, z]], { w: .7, h: .7, heavy: true });
    put('smoke-dampers', F.bladeDamper({ w: .7, h: .7, blade: 'flat' }), V(x, 5.15, z), '+y', { floor: 'hallB', hero, role: 'purgeDamper' });
    run(pg, [[x, 5.45, z], [x, RT1 + .2, z]], { w: .7, h: .7, heavy: true });
    box(kit, M.galvHeavy, 1.1, .3, 1.1, x, RT1 + .15, z);
    put('axial-fans', F.axialFan({ d: .8, len: .7, smoke: true, feet: false }), V(x, RT1 + .7, z), '+y', { floor: 'roof', hero, role: 'purgeFan' });
  });
  for (let k = 0; k < 4; k++) {
    const d = (k - 1.5) * .18;
    paths.smoke.push([V(FIRE.x + d, FIRE.y + .4, FIRE.z), V(FIRE.x, CL - .3, FIRE.z + 1 + d), V(8 + d, CL - .3, 6 + d), V(8 + d, RT1 + .7, 6), V(8 + d, RT1 + 4, 6)]);
  }

  /* --- gas suppression: cylinders, ceiling nozzles and pressure relief through the outside wall */
  for (let i = 0; i < 5; i++) cyl(kit, M.red, .2, 1.5, 'y', 21.2, RF + .75, 9 + i * .48);
  for (const x of [5, 11, 17]) for (const z of [-3, 4]) cyl(kit, M.galvHeavy, .05, .25, 'y', x, CL - .12, z);
  for (const [x, dir, hero] of [[X1 + .06, '+x', true], [X0 - .06, '-x', false]]) put('pressure-relief-dampers', F.gravityDamper({ w: .9, h: .7, relief: true }), V(x, 3.2, 1.2), dir, { floor: 'hallB', hero, role: 'gasRelief' });
  for (const x of [5, 11, 17]) for (const z of [-3, 4]) for (let k = 0; k < 2; k++) paths.press.push([V(x, CL - .2, z), V(x + (k - .5) * 2.4, 1.6, z + (k - .5) * 1.6), V(x + (k - .5) * 2.8, RF + .3, z + (k - .5) * 2)]);
  for (let k = 0; k < 3; k++) paths.press.push([V(15, 2.6 + k * .3, 1.2), V(X1 - .4, 3.2, 1.2 + (k - 1) * .2), V(X1 + 3, 3.2 + (k - 1) * .3, 1.2)]);

  /* --- labels */
  labels.push({ code: 'R', key: 'roof', pos: V(X1 + .8, RT1 + .6, Z1) });
  labels.push({ code: 'A', key: 'hallA', pos: V(-11, RF + .2, Z1 + .6) });
  labels.push({ code: 'B', key: 'hallB', pos: V(X1 + .8, RF + .2, Z1) });
  labels.push({ code: 'G', key: 'gallery', pos: V(-1, RF + .2, GZ - 4.6) });
  labels.push({ code: 'N', key: 'noc', pos: V(X1 + .8, RF + 1.6, -9.5) });

  K.finish();
  const fire = { pos: FIRE.clone(), ceil: CL, grilles: [V(8, CL - .1, 6)], bounds: { x0: .2, x1: X1 - .2, z0: GZ + .2, z1: Z1 - .2 }, scale: .5 };
  const floors = [{ id: 'hallA', y0: RF, y1: CL }, { id: 'hallB', y0: RF, y1: RT }, { id: 'gallery', y0: RF, y1: RT }, { id: 'noc', y0: RF, y1: RT }, { id: 'roof', y0: RT1, y1: 14 }];
  return { root, products: K.products, paths, labels, fire, floors, view: VIEW, normal, actions: ACTIONS };
}
