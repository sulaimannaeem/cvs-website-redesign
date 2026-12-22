import * as THREE from 'three';

export function rng(seed = 1) {
  return () => {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function canvas(s) {
  const c = document.createElement('canvas');
  c.width = c.height = s;
  return [c, c.getContext('2d')];
}

function tex(c, srgb = true, rep = true) {
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  if (rep) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 4;
  return t;
}

/* Hot-dip galvanized zinc spangle: irregular crystal cells with feathered dendrites. */
let _spangle;
function spangle() {
  if (_spangle) return _spangle;
  const s = 512, [c, g] = canvas(s), r = rng(7);
  g.fillStyle = '#bdbdbd'; g.fillRect(0, 0, s, s);
  for (let i = 0; i < 300; i++) {
    const x = r() * s, y = r() * s, rad = 16 + r() * 40, v = 150 + (r() * 90 | 0);
    const n = 6 + (r() * 5 | 0), pts = [];
    for (let k = 0; k < n; k++) {
      const a = k / n * Math.PI * 2 + r() * .5, rr = rad * (.55 + r() * .6);
      pts.push([Math.cos(a) * rr, Math.sin(a) * rr]);
    }
    const feathers = [];
    for (let k = 0; k < 5; k++) feathers.push([r() * Math.PI * 2, rad * (.3 + r() * .6), (r() - .5) * 26]);
    for (const ox of [-s, 0, s]) for (const oy of [-s, 0, s]) {
      const cx = x + ox, cy = y + oy;
      if (cx < -80 || cy < -80 || cx > s + 80 || cy > s + 80) continue;
      g.beginPath();
      pts.forEach(([px, py], k) => k ? g.lineTo(cx + px, cy + py) : g.moveTo(cx + px, cy + py));
      g.closePath(); g.fillStyle = `rgb(${v},${v},${v + 4})`; g.fill();
      g.lineWidth = .7;
      for (const [a, l, dv] of feathers) {
        const w = Math.max(0, Math.min(255, v + dv));
        g.strokeStyle = `rgba(${w},${w},${w + 4},.8)`;
        g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(a) * l, cy + Math.sin(a) * l); g.stroke();
      }
    }
  }
  const id = g.getImageData(0, 0, s, s), d = id.data;
  for (let i = 0; i < d.length; i += 4) { const n = (r() - .5) * 16; d[i] += n; d[i + 1] += n; d[i + 2] += n; }
  g.putImageData(id, 0, 0);
  return (_spangle = tex(c));
}

/* Object-space triplanar spangle so merged/scaled geometry needs no UVs. */
function triplanar(mat, scale = 20, amt = .14) {
  const t = spangle();
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.tSp = { value: t };
    sh.uniforms.triScale = { value: scale };
    sh.uniforms.spAmt = { value: amt };
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vTP; varying vec3 vTN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvTP = position; vTN = normal;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform sampler2D tSp; uniform float triScale; uniform float spAmt; varying vec3 vTP; varying vec3 vTN;')
      .replace('#include <map_fragment>', `#include <map_fragment>
        vec3 tbw = pow(abs(normalize(vTN)), vec3(4.0)); tbw /= (tbw.x + tbw.y + tbw.z + 1e-5);
        vec3 tsp = texture2D(tSp, vTP.yz * triScale).rgb * tbw.x + texture2D(tSp, vTP.xz * triScale).rgb * tbw.y + texture2D(tSp, vTP.xy * triScale).rgb * tbw.z;
        diffuseColor.rgb *= mix(vec3(1.0), tsp * 1.9, spAmt);`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        roughnessFactor = clamp(roughnessFactor * (1.25 - tsp.g * 1.0), 0.12, 1.0);`);
  };
  mat.customProgramCacheKey = () => `tri${scale}-${amt}`;
  return mat;
}

function insulationTex() {
  const s = 256, [c, g] = canvas(s), r = rng(3);
  g.fillStyle = '#e7e3d8'; g.fillRect(0, 0, s, s);
  for (let i = 0; i < 2400; i++) {
    const v = 200 + r() * 50 | 0;
    g.strokeStyle = `rgba(${v},${v - 4},${v - 14},.5)`; g.lineWidth = .6;
    const x = r() * s, y = r() * s, a = r() * Math.PI;
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * 8, y + Math.sin(a) * 8); g.stroke();
  }
  g.strokeStyle = 'rgba(150,140,120,.35)'; g.lineWidth = 1;
  for (let i = 0; i <= s; i += 32) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, s); g.moveTo(0, i); g.lineTo(s, i); g.stroke(); }
  return tex(c);
}

function perforatedTex() {
  const s = 128, [c, g] = canvas(s);
  g.fillStyle = '#c9ccd0'; g.fillRect(0, 0, s, s);
  g.fillStyle = '#30343a';
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
    g.beginPath(); g.arc(x * 16 + 8 + (y % 2) * 8, y * 16 + 8, 4.2, 0, 7); g.fill();
  }
  return tex(c);
}

function meshTex() {
  const s = 64, [c, g] = canvas(s);
  g.fillStyle = '#000'; g.fillRect(0, 0, s, s);
  g.strokeStyle = '#fff'; g.lineWidth = 6;
  g.strokeRect(0, 0, s, s);
  const t = tex(c, false);
  return t;
}

function spiralSeamTex() {
  const w = 64, h = 64, [c, g] = canvas(w);
  g.fillStyle = '#000'; g.fillRect(0, 0, w, h);
  g.strokeStyle = '#fff'; g.lineWidth = 5;
  for (const o of [-h, 0, h]) { g.beginPath(); g.moveTo(0, o); g.lineTo(w, o + h); g.stroke(); }
  return tex(c, false);
}

function gridTex() {
  const s = 512, [c, g] = canvas(s);
  g.fillStyle = '#05080d'; g.fillRect(0, 0, s, s);
  g.strokeStyle = 'rgba(120,170,255,.10)'; g.lineWidth = 1;
  for (let i = 0; i <= s; i += 32) { g.beginPath(); g.moveTo(i + .5, 0); g.lineTo(i + .5, s); g.moveTo(0, i + .5); g.lineTo(s, i + .5); g.stroke(); }
  g.strokeStyle = 'rgba(120,170,255,.22)';
  for (let i = 0; i <= s; i += 128) { g.beginPath(); g.moveTo(i + .5, 0); g.lineTo(i + .5, s); g.moveTo(0, i + .5); g.lineTo(s, i + .5); g.stroke(); }
  return tex(c);
}

export function softDot(inner = 'rgba(255,255,255,1)') {
  const s = 64, [c, g] = canvas(s);
  const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, inner); gr.addColorStop(.35, 'rgba(255,255,255,.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, s, s);
  return tex(c, false, false);
}

export function flameTex() {
  const s = 128, [c, g] = canvas(s);
  const gr = g.createRadialGradient(64, 80, 2, 64, 70, 60);
  gr.addColorStop(0, 'rgba(255,250,220,1)'); gr.addColorStop(.25, 'rgba(255,190,70,.95)');
  gr.addColorStop(.6, 'rgba(255,80,20,.5)'); gr.addColorStop(1, 'rgba(255,30,0,0)');
  g.fillStyle = gr; g.beginPath(); g.ellipse(64, 72, 40, 58, 0, 0, 7); g.fill();
  return tex(c, true, false);
}

export function smokeTex() {
  const s = 128, [c, g] = canvas(s), r = rng(11);
  for (let i = 0; i < 26; i++) {
    const x = 64 + (r() - .5) * 50, y = 64 + (r() - .5) * 50, rad = 18 + r() * 26;
    const gr = g.createRadialGradient(x, y, 0, x, y, rad);
    gr.addColorStop(0, 'rgba(255,255,255,.22)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = gr; g.fillRect(0, 0, s, s);
  }
  return tex(c, false, false);
}

let _srv;
function serverTex() {
  if (_srv) return _srv;
  const [c, g] = canvas(128), r = rng(7);
  g.fillStyle = '#05070a'; g.fillRect(0, 0, 128, 128);
  for (let y = 4; y < 124; y += 6) {
    g.fillStyle = '#11161c'; g.fillRect(8, y, 112, 4);
    if (r() < .8) { g.fillStyle = r() < .85 ? '#2fe08a' : '#ffb21e'; g.fillRect(12 + (r() * 3 | 0) * 4, y + 1, 2, 2); }
    if (r() < .5) { g.fillStyle = '#3d9bff'; g.fillRect(100, y + 1, 2, 2); }
  }
  _srv = tex(c, true, false);
  return _srv;
}

let _M;
export function materials() {
  if (_M) return _M;
  const std = (o) => new THREE.MeshStandardMaterial(o);
  const perf = perforatedTex(); perf.repeat.set(6, 6);
  const ins = insulationTex(); ins.repeat.set(2, 4);
  const mesh = meshTex(); mesh.repeat.set(40, 40);
  const seam = spiralSeamTex();
  const grid = gridTex(); grid.repeat.set(6, 4);
  _M = {
    galv: triplanar(std({ color: 0xc6ccd3, metalness: .92, roughness: .36 })),
    galvIn: triplanar(std({ color: 0xaeb4ba, metalness: .85, roughness: .45, side: THREE.DoubleSide })),
    galvHeavy: triplanar(std({ color: 0xa9b0b7, metalness: .85, roughness: .42 }), 22, .12),
    spiral: triplanar(std({ color: 0xd3d8de, metalness: .92, roughness: .32, bumpMap: seam, bumpScale: 1.6, side: THREE.DoubleSide })),
    alu: std({ color: 0xdfe3e8, metalness: .95, roughness: .26 }),
    aluMatte: std({ color: 0xc7ccd2, metalness: .7, roughness: .45 }),
    aluDark: std({ color: 0x8d949c, metalness: .8, roughness: .4 }),
    paint: std({ color: 0x8a939b, metalness: .35, roughness: .45 }),
    paintLight: std({ color: 0xc4c9ce, metalness: .1, roughness: .62 }),
    paintDark: std({ color: 0x3a4048, metalness: .4, roughness: .5 }),
    motor: std({ color: 0x2c3540, metalness: .5, roughness: .42 }),
    actuator: std({ color: 0x1c1f23, metalness: .15, roughness: .55 }),
    accent: std({ color: 0xff6a1f, metalness: .1, roughness: .5 }),
    red: std({ color: 0xc0262c, metalness: .1, roughness: .55 }),
    brass: std({ color: 0xc9a43a, metalness: 1, roughness: .3 }),
    copper: std({ color: 0xb8734a, metalness: 1, roughness: .35 }),
    rubber: std({ color: 0x141518, metalness: 0, roughness: .8 }),
    tubeBlue: std({ color: 0x2f6fd6, roughness: .5 }),
    tubeRed: std({ color: 0xc8352b, roughness: .5 }),
    label: std({ color: 0xc9cac4, roughness: .8 }),
    insulation: std({ color: 0xffffff, map: ins, roughness: .95, metalness: 0 }),
    foil: std({ color: 0xd9dde0, metalness: 1, roughness: .32 }),
    perforated: std({ color: 0xffffff, map: perf, metalness: .75, roughness: .45, side: THREE.DoubleSide }),
    wool: std({ color: 0xc9b27a, roughness: .95 }),
    mesh: std({ color: 0x9aa1a8, metalness: .8, roughness: .4, alphaMap: mesh, alphaTest: .5, side: THREE.DoubleSide }),
    inside: std({ color: 0x2a2e33, metalness: .6, roughness: .6, side: THREE.DoubleSide }),
    // building (x-ray)
    slab: std({ color: 0xffffff, map: grid, metalness: .1, roughness: .9, emissive: 0x0a1424, emissiveIntensity: .6 }),
    slabEdge: std({ color: 0x0d1520, metalness: .2, roughness: .8 }),
    concrete: std({ color: 0x1a222c, metalness: .1, roughness: .85 }),
    glass: new THREE.MeshStandardMaterial({ color: 0x7fa8d8, metalness: .2, roughness: .1, transparent: true, opacity: .07, depthWrite: false, side: THREE.DoubleSide }),
    glassMatte: new THREE.MeshStandardMaterial({ color: 0x7fa8d8, metalness: 0, roughness: .9, transparent: true, opacity: .06, depthWrite: false, side: THREE.DoubleSide }),
    fireWall: new THREE.MeshStandardMaterial({ color: 0xff6a1f, emissive: 0x2a0e04, transparent: true, opacity: .045, depthWrite: false, side: THREE.DoubleSide }),
    partition: new THREE.MeshStandardMaterial({ color: 0x9cb8e0, transparent: true, opacity: .06, depthWrite: false, side: THREE.DoubleSide }),
    furniture: std({ color: 0x1c2630, metalness: .2, roughness: .7 }),
    car: std({ color: 0x3a4552, metalness: .35, roughness: .55 }),
    lamp: new THREE.MeshBasicMaterial({ color: 0xffd9a0 }),
    rack: std({ color: 0x1f4f8f, metalness: .4, roughness: .5 }),
    cargo: std({ color: 0x6b5a44, metalness: 0, roughness: .9 }),
    server: std({ color: 0x15191e, metalness: .5, roughness: .5 }),
    serverFace: std({ color: 0x0c0f12, map: serverTex(), emissive: 0xffffff, emissiveMap: serverTex(), emissiveIntensity: .9, roughness: .6 }),
    person: std({ color: 0x3a4a5c, emissive: 0x0c1a2a, roughness: .8 }),
    lane: new THREE.MeshBasicMaterial({ color: 0x8a96a8, transparent: true, opacity: .55 }),
    road: std({ color: 0x0b0f14, roughness: .95, metalness: 0 }),
    ahu: std({ color: 0xc8ccd0, metalness: .15, roughness: .55 }),
    edge: new THREE.LineBasicMaterial({ color: 0x6f9be0, transparent: true, opacity: .55 }),
    edgeFaint: new THREE.LineBasicMaterial({ color: 0x6f9be0, transparent: true, opacity: .2 }),
    edgeFire: new THREE.LineBasicMaterial({ color: 0xff7a35, transparent: true, opacity: .32 }),
  };
  return _M;
}
