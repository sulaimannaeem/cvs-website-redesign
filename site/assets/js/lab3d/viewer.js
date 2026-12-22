import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { SHOWCASE, bake } from './models.js';

function floorTex() {
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const g = c.getContext('2d'), r = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  r.addColorStop(0, 'rgba(0,0,0,.75)'); r.addColorStop(.55, 'rgba(0,0,0,.35)'); r.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = r; g.fillRect(0, 0, 256, 256);
  return new THREE.CanvasTexture(c);
}

export function createViewer(canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = .95;
  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), .04).texture;
  const key = new THREE.DirectionalLight(0xffffff, 1.8); key.position.set(3, 5, 4); scene.add(key);
  const rim = new THREE.DirectionalLight(0x8fb2ff, 1.0); rim.position.set(-4, 2, -3); scene.add(rim);
  scene.add(new THREE.HemisphereLight(0xbfd0ff, 0x101216, .5));

  const camera = new THREE.PerspectiveCamera(30, 1, .05, 50);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true; controls.enablePan = false; controls.autoRotate = true; controls.autoRotateSpeed = 1.8;
  controls.minDistance = 1.6; controls.maxDistance = 7;

  const shadow = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 2.6), new THREE.MeshBasicMaterial({ map: floorTex(), transparent: true, depthWrite: false }));
  shadow.rotation.x = -Math.PI / 2; scene.add(shadow);
  const ringPts = []; for (let i = 0; i <= 96; i++) { const a = i / 96 * Math.PI * 2; ringPts.push(new THREE.Vector3(Math.cos(a) * 1.15, 0, Math.sin(a) * 1.15)); }
  const ring = new THREE.Line(new THREE.BufferGeometry().setFromPoints(ringPts), new THREE.LineBasicMaterial({ color: 0xff6a1f, transparent: true, opacity: .35 }));
  scene.add(ring);
  const ticks = []; for (let i = 0; i < 72; i++) { const a = i / 72 * Math.PI * 2, l = i % 6 ? 1.19 : 1.25; ticks.push(Math.cos(a) * 1.15, 0, Math.sin(a) * 1.15, Math.cos(a) * l, 0, Math.sin(a) * l); }
  const tg = new THREE.BufferGeometry(); tg.setAttribute('position', new THREE.Float32BufferAttribute(ticks, 3));
  scene.add(new THREE.LineSegments(tg, new THREE.LineBasicMaterial({ color: 0x8aa8d8, transparent: true, opacity: .35 })));

  let model = null, ctl = null, t = 0, last = 0, running = false, slugNow = null, raf = 0;

  const resize = () => {
    const r = canvas.getBoundingClientRect();
    const w = Math.max(1, r.width | 0), h = Math.max(1, r.height | 0);
    renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
  };
  new ResizeObserver(resize).observe(canvas);

  function dispose(o) { o.traverse(c => { if (c.isMesh) c.geometry.dispose(); }); }

  function show(slug) {
    if (slug === slugNow) return;
    slugNow = slug;
    if (model) { scene.remove(model); dispose(model); }
    const make = SHOWCASE[slug];
    if (!make) { model = null; ctl = null; return; }
    model = make(); bake(model);
    const holder = new THREE.Group(); holder.add(model);
    const box = new THREE.Box3().setFromObject(model), size = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
    const s = 1.6 / Math.max(size.x, size.y, size.z);
    model.position.sub(c); holder.scale.setScalar(s); holder.position.y = size.y * s / 2 + .02;
    model = holder; scene.add(model);
    ctl = holder.children[0].userData.ctl || null;
    if (ctl) { ctl.open = ctl.target = 1; ctl.speed = 0; if (ctl.spinners.length) ctl.speedTarget = 9; }
    const h = size.y * s;
    controls.target.set(0, h / 2, 0);
    camera.position.set(2.8, h / 2 + 1.25, 4.0);
    controls.update();
    t = 0;
  }

  function frame(now) {
    raf = requestAnimationFrame(frame);
    const dt = Math.min(.05, (now - last) / 1000 || 0); last = now; t += dt;
    if (ctl) {
      if (ctl.hooks.length && !ctl.modulate) ctl.target = (Math.floor(t / 2.6) % 2) ? 0 : 1;
      ctl.update(dt, t);
    }
    controls.update();
    renderer.render(scene, camera);
  }

  return {
    show,
    start() { if (running) return; running = true; resize(); last = performance.now(); raf = requestAnimationFrame(frame); },
    stop() { running = false; cancelAnimationFrame(raf); },
    has: (slug) => !!SHOWCASE[slug],
  };
}
