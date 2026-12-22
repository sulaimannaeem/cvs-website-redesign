import * as THREE from 'three';
import { flameTex, smokeTex } from './materials.js';

const SPRITE_V = `
attribute float aSize; attribute float aAlpha; attribute float aRot;
uniform float uScale; varying float vA; varying float vR;
void main(){ vec4 mv = modelViewMatrix * vec4(position,1.0); gl_PointSize = aSize * uScale / -mv.z; gl_Position = projectionMatrix * mv; vA = aAlpha; vR = aRot; }`;
const SPRITE_F = `
uniform sampler2D map; uniform vec3 uColor; varying float vA; varying float vR;
void main(){
  vec2 p = gl_PointCoord - .5; float c = cos(vR), s = sin(vR);
  vec2 uv = vec2(c * p.x - s * p.y, s * p.x + c * p.y) + .5;
  vec4 t = texture2D(map, uv);
  gl_FragColor = vec4(uColor * t.rgb, t.a * vA);
  if (gl_FragColor.a < .004) discard;
}`;

function points(n, map, color, blending) {
  const geo = new THREE.BufferGeometry();
  const pos = new Float32Array(n * 3), size = new Float32Array(n), alpha = new Float32Array(n), rot = new Float32Array(n);
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage));
  geo.setAttribute('aSize', new THREE.BufferAttribute(size, 1).setUsage(THREE.DynamicDrawUsage));
  geo.setAttribute('aAlpha', new THREE.BufferAttribute(alpha, 1).setUsage(THREE.DynamicDrawUsage));
  geo.setAttribute('aRot', new THREE.BufferAttribute(rot, 1));
  for (let i = 0; i < n; i++) rot[i] = Math.random() * 6.28;
  const mat = new THREE.ShaderMaterial({ vertexShader: SPRITE_V, fragmentShader: SPRITE_F, transparent: true, depthWrite: false, blending,
    uniforms: { map: { value: map }, uColor: { value: new THREE.Color(color) }, uScale: { value: 400 } } });
  const pts = new THREE.Points(geo, mat); pts.frustumCulled = false;
  return { pts, pos, size, alpha, geo, mat };
}

export function createFire(info, { mobile }) {
  const group = new THREE.Group(); group.visible = false;
  const NF = mobile ? 40 : 90, NS = mobile ? 150 : 320, K = info.scale || 1;
  const flames = points(NF, flameTex(), 0xffffff, THREE.AdditiveBlending);
  const smoke = points(NS, smokeTex(), 0x8b9199, THREE.NormalBlending);
  smoke.pts.renderOrder = 12; flames.pts.renderOrder = 13;
  group.add(smoke.pts, flames.pts);
  const light = new THREE.PointLight(0xff7a2a, 0, 16 * K, 1.6); light.position.copy(info.pos).add(new THREE.Vector3(0, 1.2, 0)); group.add(light);
  const glowTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); const r = g.createRadialGradient(64, 64, 0, 64, 64, 64); r.addColorStop(0, 'rgba(255,140,40,.9)'); r.addColorStop(.4, 'rgba(255,70,20,.35)'); r.addColorStop(1, 'rgba(255,40,0,0)'); g.fillStyle = r; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(7 * K, 7 * K), new THREE.MeshBasicMaterial({ map: glowTex, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0 }));
  glow.rotation.x = -Math.PI / 2; glow.position.copy(info.pos).add(new THREE.Vector3(0, .03, 0)); group.add(glow);

  const fp = [], sp = [];
  for (let i = 0; i < NF; i++) fp.push({ life: Math.random(), x: 0, z: 0, v: 1 + Math.random() });
  const bounds = info.bounds;
  const wind = new THREE.Vector3();
  for (let i = 0; i < NS; i++) sp.push({ alive: false, p: new THREE.Vector3(), v: new THREE.Vector3(), age: 0, sz: 1 });

  let intensity = 0, target = 0, extract = false, emitted = 0, t = 0;
  const top = info.ceil - .35;

  function spawnSmoke(s) {
    s.alive = true; s.age = 0; s.sz = .9 + Math.random() * .8;
    s.p.copy(info.pos).add(new THREE.Vector3((Math.random() - .5) * 1.4 * K, .8 * K + Math.random() * .6, (Math.random() - .5) * 1.4 * K));
    s.v.set((Math.random() - .5) * .3, 1.3 + Math.random() * .6, (Math.random() - .5) * .3);
  }

  return {
    group,
    start() { group.visible = true; target = 1; },
    setExtract(v) { extract = v; },
    setWind(x = 0, z = 0) { wind.set(x, 0, z); },
    stop() { target = 0; extract = false; },
    reset() { target = 0; intensity = 0; extract = false; wind.set(0, 0, 0); emitted = 0; group.visible = false; sp.forEach(s => { s.alive = false; }); },
    setScale(px) { flames.mat.uniforms.uScale.value = smoke.mat.uniforms.uScale.value = px; },
    update(dt) {
      if (!group.visible) return;
      t += dt;
      intensity += (target - intensity) * Math.min(1, dt * .8);
      light.intensity = intensity * (26 + 10 * Math.sin(t * 17) + 6 * Math.sin(t * 7.3));
      glow.material.opacity = intensity * (.75 + .15 * Math.sin(t * 11));
      // flames
      for (let i = 0; i < NF; i++) {
        const f = fp[i];
        f.life += dt * f.v * 1.3;
        if (f.life > 1) { f.life = 0; const a = Math.random() * 6.28, rr = Math.sqrt(Math.random()) * 1.1 * K; f.x = Math.cos(a) * rr; f.z = Math.sin(a) * rr; f.v = 1.2 + Math.random() * 1.4; }
        const k = f.life;
        flames.pos[i * 3] = info.pos.x + f.x * (1 - k * .6); flames.pos[i * 3 + 1] = info.pos.y + .15 + k * K * (1.2 + .8 * (1 - Math.hypot(f.x, f.z) / K)); flames.pos[i * 3 + 2] = info.pos.z + f.z * (1 - k * .6);
        flames.size[i] = (.95 - k * .6) * intensity * K;
        flames.alpha[i] = Math.sin(Math.PI * k) * .55 * intensity;
      }
      // smoke
      const rate = intensity * (extract ? 60 : 40);
      emitted += rate * dt;
      let want = emitted | 0; emitted -= want;
      for (let i = 0; i < NS; i++) {
        const s = sp[i];
        if (!s.alive) { if (want > 0 && target > 0) { spawnSmoke(s); want--; } else { smoke.alpha[i] = 0; continue; } }
        s.age += dt;
        if (s.p.y < top) { s.v.y += (1.0 - s.v.y) * dt; }
        else {
          s.p.y = top - Math.random() * .05; s.v.y = 0;
          if (s.v.lengthSq() < .3) { const a = Math.atan2(s.p.z - info.pos.z, s.p.x - info.pos.x) + (Math.random() - .5) * .8; s.v.x = Math.cos(a) * (1 + Math.random() * .8); s.v.z = Math.sin(a) * (1 + Math.random() * .8); }
        }
        if (extract && s.p.y > top - .8) {
          let best = null, bd = 1e9;
          for (const g of info.grilles) { const d = g.distanceToSquared(s.p); if (d < bd) { bd = d; best = g; } }
          const pull = Math.min(3.2, 9 / (Math.sqrt(bd) + .5));
          s.v.x += (best.x - s.p.x) / Math.sqrt(bd) * pull * dt * 2; s.v.z += (best.z - s.p.z) / Math.sqrt(bd) * pull * dt * 2;
          s.v.x *= .985; s.v.z *= .985;
          if (bd < .5) { s.alive = false; smoke.alpha[i] = 0; continue; }
        } else { s.v.x *= .996; s.v.z *= .996; }
        if (wind.lengthSq() && s.p.y > top - 1.5) { s.v.x += (wind.x - s.v.x) * dt * .9; s.v.z += (wind.z - s.v.z) * dt * .9; }
        s.p.addScaledVector(s.v, dt);
        if (info.leakX && (s.p.x < bounds.x0 || s.p.x > bounds.x1)) { s.alive = false; smoke.alpha[i] = 0; continue; }
        if (s.p.x < bounds.x0 || s.p.x > bounds.x1) { s.v.x *= -.4; s.p.x = Math.min(bounds.x1, Math.max(bounds.x0, s.p.x)); }
        if (s.p.z < bounds.z0 || s.p.z > bounds.z1) { s.v.z *= -.4; s.p.z = Math.min(bounds.z1, Math.max(bounds.z0, s.p.z)); }
        const life = extract ? 14 : 30;
        if (s.age > life) { s.alive = false; smoke.alpha[i] = 0; continue; }
        smoke.pos[i * 3] = s.p.x; smoke.pos[i * 3 + 1] = s.p.y; smoke.pos[i * 3 + 2] = s.p.z;
        smoke.size[i] = (s.sz + Math.min(1.5, s.age * .25)) * 1.15;
        smoke.alpha[i] = Math.min(1, s.age * 1.5) * Math.min(1, (life - s.age) / 3) * .62 * Math.max(.25, intensity);
      }
      for (const o of [flames, smoke]) { o.geo.attributes.position.needsUpdate = true; o.geo.attributes.aSize.needsUpdate = true; o.geo.attributes.aAlpha.needsUpdate = true; }
    },
  };
}
