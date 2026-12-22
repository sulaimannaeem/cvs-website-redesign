import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const ease = (t) => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;

export function createStage(canvas, { mobile }) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, mobile ? 1.5 : 1.75));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x03060b);
  scene.fog = new THREE.Fog(0x03060b, 110, 260);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), .04).texture;
  scene.environmentIntensity = .85;

  scene.add(new THREE.HemisphereLight(0xa8c0ff, 0x080a0e, .55));
  const key = new THREE.DirectionalLight(0xfff4e8, 1.7); key.position.set(40, 70, 55); scene.add(key);
  const rim = new THREE.DirectionalLight(0x7fa6ff, .7); rim.position.set(-50, 30, -40); scene.add(rim);

  const camera = new THREE.PerspectiveCamera(36, 1, .1, 700);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true; controls.dampingFactor = .08;
  controls.minDistance = 1.2; controls.maxDistance = 170;
  controls.maxPolarAngle = Math.PI * .88;
  controls.zoomSpeed = .9; controls.rotateSpeed = .6; controls.panSpeed = .8;
  controls.screenSpacePanning = true;

  let composer = null, bloom = null;
  if (!mobile) {
    const rt = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 });
    composer = new EffectComposer(renderer, rt);
    composer.addPass(new RenderPass(scene, camera));
    bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), .32, .45, .95);
    composer.addPass(bloom);
    composer.addPass(new OutputPass());
  }

  const size = { w: 1, h: 1 };
  const resize = () => {
    const r = canvas.parentElement.getBoundingClientRect();
    size.w = Math.max(1, r.width | 0); size.h = Math.max(1, r.height | 0);
    renderer.setSize(size.w, size.h, false);
    composer && composer.setSize(size.w, size.h);
    camera.aspect = size.w / size.h; camera.updateProjectionMatrix();
  };
  new ResizeObserver(resize).observe(canvas.parentElement);
  resize();

  let tween = null;
  const flyTo = (pos, target, dur = 1.4) => {
    tween = { p0: camera.position.clone(), t0: controls.target.clone(), p1: pos.clone(), t1: target.clone(), s: performance.now(), d: dur * 1000 };
  };
  const stepTween = (now) => {
    if (!tween) return false;
    const k = Math.min(1, (now - tween.s) / tween.d), e = ease(k);
    camera.position.lerpVectors(tween.p0, tween.p1, e);
    controls.target.lerpVectors(tween.t0, tween.t1, e);
    if (k >= 1) tween = null;
    return true;
  };

  const render = () => { composer ? composer.render() : renderer.render(scene, camera); };

  return { renderer, scene, camera, controls, render, flyTo, stepTween, size, resize, get tweening() { return !!tween; }, cancelTween() { tween = null; } };
}
