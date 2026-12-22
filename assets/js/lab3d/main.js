const root = document.querySelector('[data-l3]');
const $ = (s, r = root) => r.querySelector(s);
const $$ = (s, r = root) => [...r.querySelectorAll(s)];

function hasWebGL() {
  try { const c = document.createElement('canvas'); return !!(window.WebGLRenderingContext && (c.getContext('webgl2') || c.getContext('webgl'))); } catch { return false; }
}

if (root) {
  if (!hasWebGL()) { $('.l3-nogl').hidden = false; $('.l3-load').hidden = true; root.classList.add('l3-failed'); }
  else boot().catch((err) => { console.error(err); $('.l3-nogl').hidden = false; $('.l3-load').hidden = true; root.classList.add('l3-failed'); });
}

async function boot() {
  const THREE = await import('three');
  const [{ createStage }, { buildTower, ROOF }, { createAirflow }, { createFire }, { createViewer }] = await Promise.all([
    import('./stage.js'), import('./tower.js'), import('./airflow.js'), import('./fire.js'), import('./viewer.js')]);

  const mobile = matchMedia('(max-width: 899px), (pointer: coarse)').matches;
  const narrow = () => matchMedia('(max-width: 899px)').matches;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const rtl = document.documentElement.dir === 'rtl';

  /* ---------------- data from the page */
  const S = Object.fromEntries($$('.l3-data [data-k]').map(n => [n.dataset.k, n.textContent]));
  const D = {};
  for (const n of $$('.l3-pd')) {
    D[n.dataset.slug] = {
      slug: n.dataset.slug, scene: n.dataset.scene, floor: n.dataset.floor, color: n.dataset.color, img: n.dataset.img,
      name: $('b', n).textContent, family: $('i', n).textContent, loc: $('em', n).textContent,
      where: $('.w', n).textContent, teaser: $('.t', n).textContent, certs: $$('s', n).map(s => s.textContent), url: $('a', n).getAttribute('href'),
    };
  }

  /* ---------------- stage + scene */
  const canvas = $('.l3-canvas'), stageEl = $('.l3-stage');
  const stage = createStage(canvas, { mobile });
  const { scene, camera, controls, renderer } = stage;
  const T = buildTower({ mobile });
  scene.add(T.root);
  const air = createAirflow(T.paths, { count: mobile ? 1100 : 2600 });
  scene.add(air.group);
  const fire = createFire(T.fire, { mobile });
  scene.add(fire.group);

  const heroes = {};
  for (const p of T.products) if (p.hero && !heroes[p.slug]) heroes[p.slug] = p;
  const withCtl = T.products.filter(p => p.ctl);
  const pickables = T.products.map(p => p.obj);

  /* ---------------- product states */
  function normal() {
    for (const p of withCtl) {
      const c = p.ctl; c.modulate = false; c.rate = 1.2;
      const r = p.role;
      if (r === 'vav') { c.modulate = true; c.rate = .6; }
      else if (r === 'smokeFire' || r === 'smokeOther' || r === 'backdraft' || r === 'relief') c.set(0);
      else if (r === 'louver') c.set(.85);
      else c.set(1);
      if (c.spinners.length) c.speedTarget = r === 'kitchenFan' ? 9 : 0;
    }
    air.setAll({ supply: 1, fresh: 1, exhaust: 1, smoke: 0, press: 0 });
  }
  const byRole = (fn) => withCtl.filter(fn);
  normal();
  for (const p of withCtl) { p.ctl.open = p.ctl.target; p.ctl._last = -1; }

  /* ---------------- views */
  const HOME = { pos: new THREE.Vector3(44, 31, 80), target: new THREE.Vector3(-7, 18.5, 0) };
  if (narrow()) HOME.pos.set(62, 34, 96);
  const PRESETS = {
    overview: HOME,
    fire: { pos: new THREE.Vector3(.5, 25.5, 27), target: new THREE.Vector3(-6, 19.4, 0) },
    fireDampers: { pos: new THREE.Vector3(4.5, 19.3, 12.5), target: new THREE.Vector3(4.5, 20.3, -3) },
    extract: { pos: new THREE.Vector3(-5, 21.2, 23), target: new THREE.Vector3(-8, 19.3, 0) },
    roof: { pos: new THREE.Vector3(30, 46, 24), target: new THREE.Vector3(8, 34.5, -5) },
    stair: { pos: new THREE.Vector3(-38, 43, 25), target: new THREE.Vector3(-13, 29, -3) },
  };
  camera.position.copy(HOME.pos); controls.target.copy(HOME.target); controls.update();

  const occ = new THREE.Raycaster(), occDir = new THREE.Vector3();
  const blockW = (o, own) => {
    if (!o.isMesh) return 0;
    const m = Array.isArray(o.material) ? o.material[0] : o.material;
    let q = o; while (q) { if (q === own) return 0; q = q.parent; }
    if (m.transparent && m.opacity < .5) return m.color.r > m.color.b * 2 ? 2.5 : 0;
    return 6;
  };
  function viewFor(p) {
    const a = p.anchor.clone(), r = p.radius;
    const roof = p.floor === 'roof';
    const dist = Math.min(roof ? 11 : 8, Math.max(5.2, r * 5)) * (camera.aspect < 1 ? 1.5 : 1);
    const f = T.floors.find(x => x.id === p.floor);
    const axis = new THREE.Vector3(0, 0, 1).applyQuaternion(p.obj.getWorldQuaternion(new THREE.Quaternion()));
    const vertical = Math.abs(axis.y) > .7;
    const enclosed = (v) => (v.x > 10.05 && v.z < -3.95) || (v.x < -10.95 && v.z < -2.95) || Math.abs(v.x) > 17 || v.z < -10.5;
    let best = null;
    for (let az = 0; az < 360; az += 15) for (const el of roof ? [.45, .75] : vertical ? [-.35, .1] : [.1, .28]) {
      const t = az * Math.PI / 180, dir = new THREE.Vector3(Math.sin(t), el, Math.cos(t)).normalize();
      const pos = a.clone().addScaledVector(dir, dist);
      if (f) pos.y = Math.min(f.y1 - .45, Math.max(f.y0 + .9, pos.y));
      occDir.subVectors(pos, a); const skip = r * 1.1 + .25, len = occDir.length() - skip; occDir.normalize();
      occ.set(a.clone().addScaledVector(occDir, skip), occDir); occ.far = len;
      let block = 0; for (const h of occ.intersectObject(T.root, true)) block += blockW(h.object, p.obj);
      const face = vertical ? 0 : Math.abs(Math.abs(dir.dot(axis)) - .7) * 6;
      const score = block + face
        + (enclosed(pos) ? 20 : 0) + Math.max(0, -dir.z) * 4;
      if (!best || score < best.score) best = { score, pos };
    }
    return { pos: best.pos, target: a };
  }

  /* ---------------- interaction state */
  let interacted = false, selected = null, hovered = null, labelsOn = true, scenario = null, focus = null;
  const stopIntro = () => {
    if (interacted) return; interacted = true; root.classList.add('l3-live');
  };
  ['pointerdown', 'wheel', 'touchstart'].forEach(ev => canvas.addEventListener(ev, () => { stopIntro(); stage.cancelTween(); }, { passive: true }));

  /* ---------------- highlight bracket */
  const bracket = (() => {
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(48 * 3), 3));
    const mat = new THREE.LineBasicMaterial({ color: 0xff6a1f, transparent: true, depthTest: false });
    const l = new THREE.LineSegments(geo, mat); l.renderOrder = 20; l.visible = false; l.frustumCulled = false; scene.add(l);
    return {
      show(box, color = 0xff6a1f) {
        const b = box.clone().expandByScalar(.08), mn = b.min, mx = b.max, s = b.getSize(new THREE.Vector3()).multiplyScalar(.22), arr = [];
        for (const x of [0, 1]) for (const y of [0, 1]) for (const z of [0, 1]) {
          const c = new THREE.Vector3(x ? mx.x : mn.x, y ? mx.y : mn.y, z ? mx.z : mn.z);
          arr.push(c.x, c.y, c.z, c.x + (x ? -s.x : s.x), c.y, c.z, c.x, c.y, c.z, c.x, c.y + (y ? -s.y : s.y), c.z, c.x, c.y, c.z, c.x, c.y, c.z + (z ? -s.z : s.z));
        }
        geo.attributes.position.array.set(arr); geo.attributes.position.needsUpdate = true; mat.color.set(color); l.visible = true;
      },
      hide() { l.visible = false; },
      pulse(t) { mat.opacity = .65 + .35 * Math.sin(t * 5); },
    };
  })();

  /* ---------------- pins + floor labels */
  const pinLayer = $('.l3-pins');
  const pins = Object.values(heroes).map((p) => {
    const d = D[p.slug], el = document.createElement('button');
    el.className = 'l3-pin'; el.tabIndex = -1; el.style.setProperty('--c', d.color);
    el.innerHTML = '<i></i><span></span>'; el.lastChild.textContent = d.name;
    el.addEventListener('click', () => select(p.slug));
    el.addEventListener('pointerenter', () => hover(p.slug));
    el.addEventListener('pointerleave', () => hover(null));
    pinLayer.appendChild(el);
    return { p, el, slug: p.slug };
  });
  const flabels = T.labels.map((l) => {
    const el = document.createElement('div'); el.className = 'l3-flabel';
    el.innerHTML = '<b></b><span></span>'; el.firstChild.textContent = l.code; el.lastChild.textContent = S['floor_' + l.key] ? S['floor_' + l.key].replace(/^.*·\s*/, '') : l.name;
    pinLayer.appendChild(el); return { l, el };
  });
  const v3 = new THREE.Vector3();
  function placePins() {
    const w = stage.size.w, h = stage.size.h;
    const camPos = camera.position;
    for (const q of pins) {
      v3.copy(q.p.anchor).project(camera);
      const vis = labelsOn && v3.z < 1 && Math.abs(v3.x) < 1.05 && Math.abs(v3.y) < 1.05
        && (!focus || focus.has(q.slug) || q.slug === selected || q.slug === hovered);
      if (!vis) { if (!q.hid) { q.el.style.visibility = 'hidden'; q.hid = true; } continue; }
      if (q.hid) { q.el.style.visibility = ''; q.hid = false; }
      const x = (v3.x * .5 + .5) * w, y = (-v3.y * .5 + .5) * h;
      const dist = camPos.distanceTo(q.p.anchor);
      q.el.style.transform = `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0)`;
      const lw = q.lw || (q.lw = q.el.lastChild.offsetWidth);
      const side = x + lw <= w - 8 ? '' : x - lw >= 8 ? 'flip' : 'mid';
      if (side !== q.side) { q.el.classList.remove('flip', 'mid'); if (side) q.el.classList.add(side); q.side = side; }
      const near = (selected || focus ? false : dist < 16) || q.slug === selected || q.slug === hovered || (focus && focus.has(q.slug) && dist < 40);
      if (near !== q.near) { q.el.classList.toggle('near', near); q.near = near; }
      q.el.style.zIndex = String(1000 - Math.round(dist));
    }
    const far = camPos.distanceTo(controls.target) > 30;
    for (const q of flabels) {
      v3.copy(q.l.pos).project(camera);
      const vis = labelsOn && far && v3.z < 1 && Math.abs(v3.x) < 1 && Math.abs(v3.y) < 1;
      q.el.style.visibility = vis ? '' : 'hidden';
      if (vis) q.el.style.transform = `translate3d(${((v3.x * .5 + .5) * w).toFixed(1)}px,${((-v3.y * .5 + .5) * h).toFixed(1)}px,0)`;
    }
  }

  /* ---------------- picking */
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
  const slugOf = (o) => { while (o) { if (o.userData.slug) return o.userData.slug; o = o.parent; } return null; };
  function pick(ev) {
    const r = canvas.getBoundingClientRect();
    ndc.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const hit = ray.intersectObjects(pickables, true)[0];
    return hit ? slugOf(hit.object) : null;
  }
  let moveQueued = null, down = null;
  canvas.addEventListener('pointermove', (ev) => {
    if (ev.pointerType !== 'mouse') return;
    if (!moveQueued) requestAnimationFrame(() => { const s = pick(moveQueued); hover(s); canvas.style.cursor = s ? 'pointer' : ''; moveQueued = null; });
    moveQueued = ev;
  });
  canvas.addEventListener('pointerleave', () => hover(null));
  canvas.addEventListener('pointerdown', (ev) => { down = [ev.clientX, ev.clientY]; });
  canvas.addEventListener('pointerup', (ev) => {
    if (!down || Math.hypot(ev.clientX - down[0], ev.clientY - down[1]) > 5) return;
    const s = pick(ev); if (s) select(s);
  });

  const rows = $$('.l3-row');
  const rowOf = Object.fromEntries(rows.map(r => [r.dataset.slug, r]));
  function boxFor(slug) {
    const list = T.products.filter(p => p.slug === slug && p.hero);
    if (!list.length) return null;
    return list[0].box;
  }
  function hover(slug) {
    if (slug === hovered) return;
    if (hovered && rowOf[hovered]) rowOf[hovered].classList.remove('hov');
    hovered = slug;
    if (slug && rowOf[slug]) rowOf[slug].classList.add('hov');
    const b = slug ? boxFor(slug) : (selected ? boxFor(selected) : null);
    if (b) bracket.show(b, slug && slug !== selected ? 0xffffff : 0xff6a1f); else bracket.hide();
  }

  /* ---------------- detail panel */
  const detail = $('.l3-detail');
  let viewer = null;
  const vCanvas = $('.l3-vcanvas'), photo = $('.l3-photo');
  function setOffset() {
    const w = stage.size.w, h = stage.size.h;
    if (narrow()) {
      if (detail.hidden) return camera.clearViewOffset();
      const ph = Math.min(h * .8, detail.getBoundingClientRect().height);
      return camera.setViewOffset(w, h, 0, ph / 2, w, h);
    }
    const sb = stageEl.getBoundingClientRect();
    let start = 0, end = 0;
    if (!detail.hidden) end = detail.getBoundingClientRect().width;
    if (!firePanel.hidden) { const fb = firePanel.getBoundingClientRect(); start = (rtl ? sb.right - fb.left : fb.right - sb.left) * .8; }
    const shift = (rtl ? end - start : start - end) / 2;
    if (Math.abs(shift) < 1) return camera.clearViewOffset();
    camera.setViewOffset(w, h, -shift, 0, w, h);
  }
  function scrollRow(r) {
    const box = r.closest('.l3-groups');
    if (!box || box.scrollHeight <= box.clientHeight) return;
    const rb = r.getBoundingClientRect(), bb = box.getBoundingClientRect();
    if (rb.top < bb.top + 8) box.scrollBy({ top: rb.top - bb.top - 48, behavior: reduce ? 'auto' : 'smooth' });
    else if (rb.bottom > bb.bottom - 8) box.scrollBy({ top: rb.bottom - bb.bottom + 48, behavior: reduce ? 'auto' : 'smooth' });
  }
  function select(slug, { fly = true, keepScenario = true } = {}) {
    const d = D[slug]; if (!d) return;
    stopIntro();
    if (selected && rowOf[selected]) { rowOf[selected].classList.remove('on'); rowOf[selected].removeAttribute('aria-current'); }
    selected = slug;
    if (rowOf[slug]) { rowOf[slug].classList.add('on'); rowOf[slug].setAttribute('aria-current', 'true'); scrollRow(rowOf[slug]); }
    pins.forEach(q => q.el.classList.toggle('sel', q.slug === slug));
    $('.l3-dfam', detail).textContent = d.family;
    $('.l3-dname', detail).textContent = d.name;
    $('.l3-dloc', detail).textContent = d.loc;
    $('.l3-dwhere', detail).textContent = d.where;
    $('.l3-dteaser', detail).textContent = d.teaser;
    $('.l3-dcerts', detail).innerHTML = '';
    for (const c of d.certs) { const s = document.createElement('span'); s.textContent = c; $('.l3-dcerts', detail).appendChild(s); }
    const hero = heroes[slug];
    const role = hero && hero.role;
    const fr = $('.l3-dfire', detail); fr.textContent = role ? S['role_' + role] || '' : ''; fr.hidden = !role;
    $('.l3-dlink', detail).href = d.url;
    $('[data-act=locate]', detail).hidden = !hero;
    detail.style.setProperty('--c', d.color);
    photo.src = d.img; photo.alt = d.name;
    detail.hidden = false; root.classList.add('l3-detail-open');
    if (narrow()) root.classList.remove('l3-list-open');
    requestAnimationFrame(setOffset);
    if (!viewer) viewer = createViewer(vCanvas);
    setTab(viewer.has(slug) ? '3d' : 'photo');
    viewer.show(slug); viewer.start();
    if (hero) { const b = hero.box; bracket.show(b); if (fly) { const v = viewFor(hero); stage.flyTo(v.pos, v.target, reduce ? .01 : 1.5); } }
    else bracket.hide();
    history.replaceState(null, '', '#p=' + slug);
    void keepScenario;
  }
  function closeDetail() {
    detail.hidden = true; root.classList.remove('l3-detail-open');
    if (selected && rowOf[selected]) { rowOf[selected].classList.remove('on'); rowOf[selected].removeAttribute('aria-current'); }
    selected = null; pins.forEach(q => q.el.classList.remove('sel'));
    bracket.hide(); viewer && viewer.stop(); setOffset();
    history.replaceState(null, '', location.pathname);
  }
  function setTab(v) {
    $$('.l3-vtabs button', detail).forEach(b => { const on = b.dataset.v === v; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); });
    vCanvas.hidden = v !== '3d'; photo.hidden = v !== 'photo';
    $('.l3-vhint', detail).hidden = v !== '3d';
  }
  $$('.l3-vtabs button', detail).forEach(b => b.addEventListener('click', () => setTab(b.dataset.v)));
  addEventListener('resize', () => requestAnimationFrame(setOffset));

  /* ---------------- list */
  rows.forEach(r => {
    r.addEventListener('click', () => select(r.dataset.slug));
    r.addEventListener('mouseenter', () => hover(r.dataset.slug));
    r.addEventListener('mouseleave', () => hover(null));
    r.addEventListener('focus', () => hover(r.dataset.slug));
    r.addEventListener('blur', () => hover(null));
  });
  const q = $('.l3-search input');
  q.addEventListener('input', () => {
    const v = q.value.trim().toLowerCase(); let n = 0;
    rows.forEach(r => { const m = !v || r.textContent.toLowerCase().includes(v); r.hidden = !m; n += m; });
    $$('.l3-group').forEach(g => { g.hidden = !$$('.l3-row', g).some(r => !r.hidden); });
    $('.l3-empty').hidden = n > 0;
  });

  /* ---------------- toolbar */
  const act = {
    list() { root.classList.toggle('l3-list-open'); },
    air(btn) { const on = !btn.classList.contains('on'); btn.classList.toggle('on', on); btn.setAttribute('aria-pressed', on); air.setVisible(on); root.classList.toggle('l3-noair', !on); },
    labels(btn) { labelsOn = !btn.classList.contains('on'); btn.classList.toggle('on', labelsOn); btn.setAttribute('aria-pressed', labelsOn); },
    home() { stopIntro(); closeDetail(); stage.flyTo(HOME.pos, HOME.target, reduce ? .01 : 1.4); },
    close() { closeDetail(); },
    locate() { if (selected && heroes[selected]) { const v = viewFor(heroes[selected]); stage.flyTo(v.pos, v.target); if (narrow()) closeDetail(); } },
    fire() { scenario ? endScenario() : startScenario(); },
  };
  $$('[data-act]').forEach(b => b.addEventListener('click', () => act[b.dataset.act](b)));
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && !detail.hidden) closeDetail(); });

  /* ---------------- fire scenario */
  const firePanel = $('.l3-fire'), steps = $$('.l3-steps li'), STEP_MS = 4600;
  for (const li of steps) {
    const box = $('.l3-chips', li);
    for (const s of (li.dataset.p || '').split(' ').filter(Boolean)) {
      if (!D[s]) continue;
      const b = document.createElement('button'); b.className = 'l3-chip'; b.textContent = D[s].name; b.style.setProperty('--c', D[s].color);
      b.addEventListener('click', () => select(s)); box.appendChild(b);
    }
  }
  const ACTIONS = {
    detect() { fire.start(); },
    hvac() {
      air.setAll({ supply: 0, fresh: 0, exhaust: 0 });
      for (const p of byRole(p => p.role === 'vav')) { p.ctl.modulate = false; p.ctl.set(0, .8); }
      for (const p of byRole(p => p.role === 'louver' || p.role === 'control')) p.ctl.set(0, .8);
      for (const p of byRole(p => p.role === 'kitchenFan')) p.ctl.speedTarget = 0;
    },
    fire() { for (const p of byRole(p => (p.role === 'fire' || p.role === 'ceiling') && p.fireFloor)) p.ctl.set(0, 3); },
    isolate() { for (const p of byRole(p => p.role === 'combo' || p.role === 'corridor')) p.ctl.set(0, 1.4); },
    extract() { for (const p of byRole(p => p.role === 'smokeFire')) p.ctl.set(1, 1); fire.setExtract(true); air.set('smoke', 1); },
    fans() { for (const p of byRole(p => p.role === 'smokeFan')) p.ctl.speedTarget = 17; },
    stair() {
      for (const p of byRole(p => p.role === 'pressFan')) p.ctl.speedTarget = 18;
      for (const p of byRole(p => p.role === 'backdraft')) p.ctl.set(1, 1.5);
      for (const p of byRole(p => p.role === 'relief')) p.ctl.set(.55, .8);
      air.set('press', 1);
    },
    safe() {},
  };
  let stepTimer = 0;
  function runStep(i) {
    if (!scenario) return;
    scenario.i = i;
    steps.forEach((li, k) => { li.classList.toggle('on', k === i); li.classList.toggle('done', k < i); });
    const li = steps[i];
    $('.l3-fire-n').textContent = `${S.step} ${i + 1} ${S.of} ${steps.length}`;
    ACTIONS[li.dataset.step]();
    focus = new Set((li.dataset.p || '').split(' ').filter(Boolean));
    const cam = PRESETS[li.dataset.cam];
    if (cam && !scenario.userCam) stage.flyTo(cam.pos, cam.target, reduce ? .01 : 2.2);
    const sc = li.closest('ol') || li.parentElement;
    if (sc.scrollHeight > sc.clientHeight) sc.scrollTo({ top: li.offsetTop - sc.offsetTop - 12, behavior: reduce ? 'auto' : 'smooth' });
    const bar = $('.l3-fire-bar i'); bar.style.transition = 'none'; bar.style.width = `${i / (steps.length - 1) * 100}%`;
    if (i < steps.length - 1) {
      requestAnimationFrame(() => { bar.style.transition = `width ${STEP_MS}ms linear`; bar.style.width = `${(i + 1) / (steps.length - 1) * 100}%`; });
      stepTimer = setTimeout(() => runStep(i + 1), STEP_MS);
    }
  }
  function startScenario() {
    stopIntro();
    scenario = { i: 0, userCam: false };
    root.classList.add('l3-firing'); firePanel.hidden = false;
    requestAnimationFrame(setOffset);
    if (narrow()) { root.classList.remove('l3-list-open'); if (!detail.hidden) closeDetail(); }
    runStep(0);
  }
  function endScenario() {
    clearTimeout(stepTimer); scenario = null; focus = null;
    root.classList.remove('l3-firing'); firePanel.hidden = true;
    requestAnimationFrame(setOffset);
    steps.forEach(li => li.classList.remove('on', 'done'));
    fire.reset(); normal();
  }
  steps.forEach((li, k) => li.addEventListener('click', (e) => { if (e.target.closest('.l3-chip') || !scenario) return; clearTimeout(stepTimer); for (let j = scenario.i + 1; j <= k; j++) ACTIONS[steps[j].dataset.step](); runStep(k); }));

  /* ---------------- loop */
  let visible = true, running = false, last = performance.now(), t = 0, frames = 0, acc = 0, fps = 60, tuned = false;
  const io = new IntersectionObserver((e) => { visible = e[0].isIntersecting; kick(); }, { threshold: .02 });
  io.observe(stageEl);
  document.addEventListener('visibilitychange', kick);
  function kick() { const go = visible && !document.hidden; if (go && !running) { running = true; last = performance.now(); requestAnimationFrame(loop); } else if (!go) running = false; }

  const pxScale = () => renderer.domElement.height / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2));
  const swayBase = Math.atan2(HOME.pos.x - HOME.target.x, HOME.pos.z - HOME.target.z);
  const swayR = Math.hypot(HOME.pos.x - HOME.target.x, HOME.pos.z - HOME.target.z);

  function loop(now) {
    if (!running) return;
    requestAnimationFrame(loop);
    const dt = Math.min(.05, (now - last) / 1000); last = now; t += dt;
    frames++; acc += dt;
    if (acc > 1) { fps = frames / acc; frames = 0; acc = 0; window.__l3fps = fps; }
    if (!tuned && t > 4) { tuned = true; if (fps < 38) { renderer.setPixelRatio(1); stage.resize(); } }
    if (!interacted && !reduce && !stage.tweening) {
      const a = swayBase + Math.sin(t * .11) * .55;
      camera.position.set(HOME.target.x + Math.sin(a) * swayR, HOME.pos.y + Math.sin(t * .07) * 3, HOME.target.z + Math.cos(a) * swayR);
    }
    if (stage.stepTween(now) && scenario) scenario.userCam = false;
    controls.update();
    for (const p of withCtl) p.ctl.update(dt, t);
    const s = pxScale(); air.setScale(s); fire.setScale(s);
    air.update(dt); fire.update(dt);
    if (selected || hovered) bracket.pulse(t);
    placePins();
    stage.render();
  }

  $('.l3-load').hidden = true; root.classList.add('l3-ready');
  kick();
  const m = location.hash.match(/#p=([\w-]+)/);
  if (m && D[m[1]]) setTimeout(() => select(m[1]), 600);
  window.__l3 = { THREE, stage, T, select, startScenario, endScenario, ROOF, PRESETS };
}
