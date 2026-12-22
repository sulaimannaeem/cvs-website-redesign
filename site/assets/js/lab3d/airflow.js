import * as THREE from 'three';

export const FLOW_COLORS = { supply: '#4da3ff', fresh: '#6ff0ff', exhaust: '#ffa24a', smoke: '#d0d3d8', press: '#a9f0ff' };

const VERT = `
attribute float aAlpha; attribute float aSize; attribute vec3 aColor;
uniform float uScale; varying float vA; varying vec3 vC;
void main(){
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  gl_PointSize = clamp(aSize * uScale / -mv.z, 2.5, 9.0);
  gl_Position = projectionMatrix * mv;
  vA = aAlpha; vC = aColor;
}`;
const FRAG = `
uniform float uOpacity; varying float vA; varying vec3 vC;
void main(){
  vec2 p = gl_PointCoord - .5; float d = length(p);
  float a = smoothstep(.5, .0, d); a *= a;
  if (a * vA < .01) discard;
  gl_FragColor = vec4(vC * (1.0 + 1.6 * smoothstep(.22, .0, d)), a * vA * uOpacity);
}`;

export function createAirflow(paths, { count = 2200, weights = {} } = {}) {
  const P = [], groups = Object.keys(paths);
  for (const g of groups) for (const pts of paths[g]) {
    const cum = [0];
    for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + pts[i].distanceTo(pts[i - 1]));
    P.push({ g, pts, cum, L: cum[cum.length - 1] });
  }
  const weight = { supply: 1, fresh: 1.4, exhaust: 1.3, smoke: 2.2, press: 1.4, ...weights };
  const total = P.reduce((a, p) => a + p.L * weight[p.g], 0);
  const parts = [];
  for (let pi = 0; pi < P.length; pi++) {
    const p = P[pi], n = Math.max(8, Math.round(count * p.L * weight[p.g] / total));
    for (let k = 0; k < n; k++) parts.push({ pi, s: Math.random() * p.L, v: (p.g === 'smoke' ? 4.6 : 3.2) * (.8 + Math.random() * .4), j: [(Math.random() - .5) * .26, (Math.random() - .5) * .2, (Math.random() - .5) * .26] });
  }
  const N = parts.length;
  const pos = new Float32Array(N * 3), col = new Float32Array(N * 3), alpha = new Float32Array(N), size = new Float32Array(N);
  const c = new THREE.Color();
  parts.forEach((q, i) => {
    c.set(FLOW_COLORS[P[q.pi].g]); col.set([c.r, c.g, c.b], i * 3);
    size[i] = (P[q.pi].g === 'smoke' ? .5 : .3) * (.7 + Math.random() * .6);
  });
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage));
  geo.setAttribute('aColor', new THREE.BufferAttribute(col, 3));
  geo.setAttribute('aAlpha', new THREE.BufferAttribute(alpha, 1).setUsage(THREE.DynamicDrawUsage));
  geo.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
  geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 18, 0), 80);
  const mk = (depthTest, opacity) => new THREE.ShaderMaterial({
    vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false, depthTest,
    blending: THREE.AdditiveBlending, uniforms: { uScale: { value: 400 }, uOpacity: { value: opacity } },
  });
  const front = new THREE.Points(geo, mk(true, 1)), xray = new THREE.Points(geo, mk(false, .32));
  front.renderOrder = 10; xray.renderOrder = 9; front.frustumCulled = xray.frustumCulled = false;
  const group = new THREE.Group(); group.add(xray, front);

  const level = Object.fromEntries(groups.map(g => [g, 0])), target = Object.fromEntries(groups.map(g => [g, 0]));
  const tmp = new THREE.Vector3();

  function sample(p, s, out) {
    const { pts, cum } = p;
    let i = 1; while (i < cum.length - 1 && cum[i] < s) i++;
    const t = (s - cum[i - 1]) / ((cum[i] - cum[i - 1]) || 1);
    return out.lerpVectors(pts[i - 1], pts[i], Math.min(1, Math.max(0, t)));
  }

  return {
    group,
    set(g, on) { if (g in target) target[g] = on ? 1 : 0; },
    setAll(map) { for (const k in map) this.set(k, map[k]); },
    setVisible(v) { group.visible = v; },
    setScale(px) { front.material.uniforms.uScale.value = xray.material.uniforms.uScale.value = px; },
    update(dt) {
      if (!group.visible) return;
      for (const g of groups) level[g] += (target[g] - level[g]) * Math.min(1, dt * 1.6);
      for (let i = 0; i < N; i++) {
        const q = parts[i], p = P[q.pi], lv = level[p.g];
        if (lv < .01) { alpha[i] = 0; continue; }
        q.s += q.v * dt * (.35 + .65 * lv);
        if (q.s > p.L) q.s -= p.L;
        sample(p, q.s, tmp);
        pos[i * 3] = tmp.x + q.j[0]; pos[i * 3 + 1] = tmp.y + q.j[1]; pos[i * 3 + 2] = tmp.z + q.j[2];
        const e = Math.min(1, q.s / 1.2, (p.L - q.s) / 1.6);
        alpha[i] = lv * Math.max(0, e) * .95;
      }
      geo.attributes.position.needsUpdate = true; geo.attributes.aAlpha.needsUpdate = true;
    },
  };
}
