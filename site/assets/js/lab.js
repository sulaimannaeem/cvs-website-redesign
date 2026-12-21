(() => {
  const root = document.querySelector('[data-lab]');
  if (!root) return;
  const $ = (s, r = root) => r.querySelector(s);
  const $$ = (s, r = root) => [...r.querySelectorAll(s)];
  const svg = $('.lab-svg'), canvas = $('.lab-canvas');
  const card = $('.lab-card'), tip = $('.lab-tip'), hud = $('.lab-hud'), tour = $('.lab-tour');
  const pins = $$('.pin'), rows = $$('.lab-row'), zones = $$('.zchip');
  const order = pins.map(p => p.dataset.slug);
  const pinBy = Object.fromEntries(pins.map(p => [p.dataset.slug, p]));
  const rowBy = Object.fromEntries(rows.map(r => [r.dataset.slug, r]));
  const BASE = { x: 0, y: 0, w: 1600, h: 960 };
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let vb = { ...BASE }, anim = 0, current = null;

  // ---------------------------------------------------------------- view box
  const apply = () => {
    svg.setAttribute('viewBox', `${vb.x} ${vb.y} ${vb.w} ${vb.h}`);
    const s = Math.min(canvas.clientWidth / vb.w, canvas.clientHeight / vb.h) || 1;
    svg.style.setProperty('--ps', Math.min(Math.max(1.05 / s, 0.45), 1.5).toFixed(3));
  };
  const clamp = v => {
    const w = Math.min(Math.max(v.w, 220), 1600), h = w * (v.h / v.w);
    return { w, h, x: Math.min(Math.max(v.x, -w * 0.4), 1600 - w * 0.6), y: Math.min(Math.max(v.y, -h * 0.4), 960 - h * 0.6) };
  };
  const fit = (x, y, w, h) => {
    const r = canvas.clientWidth / Math.max(canvas.clientHeight, 1);
    if (w / h < r) { const nw = h * r; x -= (nw - w) / 2; w = nw; } else { const nh = w / r; y -= (nh - h) / 2; h = nh; }
    return { x, y, w, h };
  };
  const go = (t, ms = 700) => {
    cancelAnimationFrame(anim);
    const from = { ...vb }, to = clamp(t), t0 = performance.now();
    if (reduce) { vb = to; return apply(); }
    const step = now => {
      const k = Math.min((now - t0) / ms, 1), e = 1 - Math.pow(1 - k, 3);
      vb = { x: from.x + (to.x - from.x) * e, y: from.y + (to.y - from.y) * e, w: from.w + (to.w - from.w) * e, h: from.h + (to.h - from.h) * e };
      apply();
      if (k < 1) anim = requestAnimationFrame(step);
    };
    anim = requestAnimationFrame(step);
  };
  const start = () => innerWidth <= 960 ? fit(330, 60, 880, 800) : fit(BASE.x, BASE.y, BASE.w, BASE.h);
  const home = () => go(start());
  const zoomBy = (f, cx = vb.x + vb.w / 2, cy = vb.y + vb.h / 2) => {
    const w = vb.w * f, h = vb.h * f;
    go({ x: cx - (cx - vb.x) * f, y: cy - (cy - vb.y) * f, w, h }, 260);
  };
  const toSvg = (ev) => {
    const r = svg.getBoundingClientRect(), s = Math.max(vb.w / r.width, vb.h / r.height);
    const ox = (r.width * s - vb.w) / 2, oy = (r.height * s - vb.h) / 2;
    return { x: vb.x - ox + (ev.clientX - r.left) * s, y: vb.y - oy + (ev.clientY - r.top) * s, s };
  };

  canvas.addEventListener('wheel', ev => {
    ev.preventDefault();
    const p = toSvg(ev);
    zoomBy(ev.deltaY > 0 ? 1.15 : 1 / 1.15, p.x, p.y);
  }, { passive: false });

  const ptrs = new Map();
  let drag = null, moved = false, pinch = 0;
  canvas.addEventListener('pointerdown', ev => {
    ptrs.set(ev.pointerId, ev);
    moved = false;
    if (ptrs.size === 1) drag = { x: ev.clientX, y: ev.clientY, vb: { ...vb }, s: toSvg(ev).s };
    if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch = Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY); }
  });
  canvas.addEventListener('pointermove', ev => {
    if (!ptrs.has(ev.pointerId)) return;
    ptrs.set(ev.pointerId, ev);
    if (ptrs.size === 2) {
      const [a, b] = [...ptrs.values()], d = Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
      if (pinch) { const c = toSvg({ clientX: (a.clientX + b.clientX) / 2, clientY: (a.clientY + b.clientY) / 2 }); const f = pinch / d; vb = clamp({ x: c.x - (c.x - vb.x) * f, y: c.y - (c.y - vb.y) * f, w: vb.w * f, h: vb.h * f }); apply(); }
      pinch = d; moved = true; return;
    }
    if (!drag) return;
    const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
    if (!moved && Math.hypot(dx, dy) < 5) return;
    if (!moved) { canvas.setPointerCapture(ev.pointerId); canvas.classList.add('dragging'); hideTip(); }
    moved = true;
    cancelAnimationFrame(anim);
    vb = clamp({ ...drag.vb, x: drag.vb.x - dx * drag.s, y: drag.vb.y - dy * drag.s });
    apply();
  });
  const up = ev => { ptrs.delete(ev.pointerId); if (ptrs.size < 2) pinch = 0; if (!ptrs.size) { drag = null; canvas.classList.remove('dragging'); } };
  canvas.addEventListener('pointerup', up);
  canvas.addEventListener('pointercancel', up);

  $$('[data-zoom]').forEach(b => b.addEventListener('click', () => {
    const z = b.dataset.zoom;
    if (z === 'reset') { stopTour(); clearZone(); return home(); }
    zoomBy(z === 'in' ? 1 / 1.4 : 1.4);
  }));

  // ---------------------------------------------------------------- tooltip
  const name = s => $('b', rowBy[s]).textContent;
  const showTip = pin => {
    const r = pin.getBoundingClientRect(), c = root.querySelector('.lab-stage').getBoundingClientRect();
    tip.textContent = name(pin.dataset.slug);
    tip.style.setProperty('--c', pin.style.getPropertyValue('--c'));
    tip.style.left = (r.left + r.width / 2 - c.left) + 'px';
    tip.style.top = (r.top - c.top) + 'px';
    tip.hidden = false;
  };
  const hideTip = () => { tip.hidden = true; };

  // ---------------------------------------------------------------- selection
  const select = (slug, { zoom = true, scroll = true } = {}) => {
    const pin = pinBy[slug];
    if (!pin) return;
    current = slug;
    pins.forEach(p => p.classList.toggle('on', p === pin));
    rows.forEach(r => r.classList.toggle('on', r.dataset.slug === slug));
    $$('.lab-info').forEach(a => { a.hidden = a.dataset.slug !== slug; });
    card.style.setProperty('--c', pin.style.getPropertyValue('--c'));
    $('.li-count').textContent = `${order.indexOf(slug) + 1} / ${order.length}`;
    card.hidden = false;
    root.classList.add('has-card');
    if (scroll && innerWidth > 960) rowBy[slug].scrollIntoView({ block: 'nearest', behavior: reduce ? 'auto' : 'smooth' });
    if (zoom) {
      const [x, y] = pin.getAttribute('transform').match(/[\d.]+/g).map(Number);
      const w = Math.min(Math.max(vb.w, 760), 900), h = w * 0.55;
      const f = fit(x - w / 2, y - h / 2, w, h);
      if (innerWidth > 960) f.x += (card.offsetWidth + 16) / 2 * f.w / canvas.clientWidth;
      else {
        const stage = root.querySelector('.lab-stage');
        scrollTo({ top: stage.getBoundingClientRect().top + scrollY - 84, behavior: reduce ? 'auto' : 'smooth' });
        f.y += Math.max(card.offsetHeight - (innerHeight - 84 - canvas.clientHeight), 0) / 2 * f.h / canvas.clientHeight;
      }
      go(f);
    }
    history.replaceState(null, '', '#p=' + slug);
  };
  const deselect = () => {
    current = null;
    card.hidden = true;
    root.classList.remove('has-card');
    pins.forEach(p => p.classList.remove('on'));
    rows.forEach(r => r.classList.remove('on'));
    history.replaceState(null, '', location.pathname + location.search);
  };
  pins.forEach(pin => {
    pin.addEventListener('pointerenter', () => !drag && showTip(pin));
    pin.addEventListener('pointerleave', hideTip);
    pin.addEventListener('focus', () => showTip(pin));
    pin.addEventListener('blur', hideTip);
    pin.addEventListener('click', () => { if (!moved) { stopTour(); select(pin.dataset.slug); } });
    pin.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); select(pin.dataset.slug); } });
  });
  rows.forEach(r => {
    r.addEventListener('click', () => { stopTour(); select(r.dataset.slug, { scroll: false }); });
    r.addEventListener('pointerenter', () => pinBy[r.dataset.slug].classList.add('hl'));
    r.addEventListener('pointerleave', () => pinBy[r.dataset.slug].classList.remove('hl'));
  });
  $('.lab-close').addEventListener('click', deselect);
  $$('[data-step]').forEach(b => b.addEventListener('click', () => {
    const vis = order.filter(s => !pinBy[s].classList.contains('off'));
    const i = vis.indexOf(current);
    select(vis[(i + Number(b.dataset.step) + vis.length) % vis.length]);
  }));
  document.addEventListener('keydown', ev => {
    if (ev.key === 'Escape') { if (!tour.hidden) stopTour(); else deselect(); }
  });

  // ---------------------------------------------------------------- filters
  const chips = $$('.fam-chip'), input = $('.lab-search input');
  const refilter = () => {
    const q = input.value.trim().toLowerCase();
    const on = new Set(chips.filter(c => c.getAttribute('aria-pressed') === 'true').map(c => c.dataset.fam));
    let any = 0;
    pins.forEach(p => {
      const fam = on.has(p.dataset.fam), hit = !q || name(p.dataset.slug).toLowerCase().includes(q) || $('small', rowBy[p.dataset.slug]).textContent.toLowerCase().includes(q);
      p.classList.toggle('off', !fam);
      p.classList.toggle('dim', fam && !hit);
      const show = fam && hit;
      rowBy[p.dataset.slug].hidden = !show;
      any += show;
    });
    $$('.lab-group').forEach(g => { g.hidden = !$$('.lab-row', g).some(r => !r.hidden); });
    $('.lab-empty').hidden = !!any;
  };
  chips.forEach(c => c.addEventListener('click', () => {
    const solo = chips.every(x => x.getAttribute('aria-pressed') === 'true');
    if (solo) chips.forEach(x => x.setAttribute('aria-pressed', String(x === c)));
    else {
      c.setAttribute('aria-pressed', String(c.getAttribute('aria-pressed') !== 'true'));
      if (!chips.some(x => x.getAttribute('aria-pressed') === 'true')) chips.forEach(x => x.setAttribute('aria-pressed', 'true'));
    }
    refilter();
  }));
  input.addEventListener('input', refilter);

  // ---------------------------------------------------------------- zones
  const clearZone = () => { root.classList.remove('zoned'); pins.forEach(p => p.classList.remove('inzone')); zones.forEach(z => z.classList.remove('on')); };
  const showZone = z => {
    const chip = zones.find(c => c.dataset.zone === z);
    if (!chip) return;
    zones.forEach(c => c.classList.toggle('on', c === chip));
    root.classList.add('zoned');
    pins.forEach(p => p.classList.toggle('inzone', p.dataset.zone === z));
    const [x, y, w, h] = chip.dataset.box.split(' ').map(Number);
    go(fit(x, y, w, h), 900);
    return chip;
  };
  zones.forEach(c => c.addEventListener('click', () => {
    stopTour();
    if (c.classList.contains('on')) { clearZone(); return home(); }
    showZone(c.dataset.zone);
  }));
  $$('.zone-hit').forEach(r => r.addEventListener('click', () => { if (!moved && !root.classList.contains('zoned')) { stopTour(); showZone(r.dataset.zone); } }));

  // ---------------------------------------------------------------- scenario
  $$('.seg button').forEach(b => b.addEventListener('click', () => {
    $$('.seg button').forEach(x => x.classList.toggle('on', x === b));
    const fire = b.dataset.mode === 'fire';
    root.classList.toggle('is-fire', fire);
    hud.hidden = !fire;
    if (fire && tour.hidden) go(fit(330, 30, 880, 520), 900);
  }));

  // ---------------------------------------------------------------- tour
  let ti = 0, timer = 0;
  const tourStep = i => {
    ti = (i + zones.length) % zones.length;
    const chip = showZone(zones[ti].dataset.zone);
    deselect();
    $('.tour-n').textContent = `${String(ti + 1).padStart(2, '0')} / ${String(zones.length).padStart(2, '0')}`;
    $('h3', tour).textContent = chip.childNodes[1].textContent;
    $('p', tour).textContent = $('.ztext', chip).textContent;
    tour.classList.remove('run'); void tour.offsetWidth; tour.classList.add('run');
    clearTimeout(timer);
    timer = setTimeout(() => tourStep(ti + 1), 6500);
  };
  const stopTour = () => { if (tour.hidden) return; clearTimeout(timer); tour.hidden = true; root.classList.remove('touring'); };
  $('[data-tour]').addEventListener('click', () => { tour.hidden = false; root.classList.add('touring'); tourStep(0); });
  $('[data-tour-next]').addEventListener('click', () => tourStep(ti + 1));
  $('[data-tour-prev]').addEventListener('click', () => tourStep(ti - 1));
  $('[data-tour-stop]').addEventListener('click', () => { stopTour(); clearZone(); home(); });

  // ---------------------------------------------------------------- init
  new ResizeObserver(() => { if (!current && !root.classList.contains('zoned')) { vb = start(); apply(); } }).observe(canvas);
  vb = start(); apply();
  const m = location.hash.match(/p=([\w-]+)/);
  if (m && pinBy[m[1]]) setTimeout(() => select(m[1]), 300);
})();
