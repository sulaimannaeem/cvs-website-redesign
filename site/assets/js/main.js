(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* header: solid on scroll, hide on scroll down */
  const header = $('.site-header');
  let lastY = 0;
  const onScroll = () => {
    const y = scrollY;
    header.classList.toggle('scrolled', y > 20);
    header.classList.toggle('hide', y > 400 && y > lastY && !document.body.classList.contains('menu-open') && !$('.has-mega.open'));
    lastY = y;
  };
  addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* mega menu */
  $$('.has-mega').forEach(m => {
    const btn = $('button', m);
    let t;
    const open = v => { m.classList.toggle('open', v); btn.setAttribute('aria-expanded', v); };
    btn.addEventListener('click', () => open(!m.classList.contains('open')));
    m.addEventListener('mouseenter', () => { clearTimeout(t); open(true); });
    m.addEventListener('mouseleave', () => { t = setTimeout(() => open(false), 160); });
    document.addEventListener('keydown', e => e.key === 'Escape' && open(false));
  });

  /* mobile nav */
  const toggle = $('.menu-toggle'), mnav = $('.mobile-nav');
  toggle?.addEventListener('click', () => {
    const o = mnav.classList.toggle('open');
    document.body.classList.toggle('menu-open', o);
    toggle.setAttribute('aria-expanded', o);
    document.body.style.overflow = o ? 'hidden' : '';
  });
  $('.menu-scrim')?.addEventListener('click', () => toggle.click());
  mnav?.addEventListener('click', e => e.target.closest('a') && mnav.classList.contains('open') && toggle.click());

  /* reveal */
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
  }), { rootMargin: '0px 0px -8% 0px', threshold: .08 });
  $$('.rv').forEach(el => io.observe(el));

  /* counters */
  const co = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    const el = e.target, end = +el.dataset.count, dur = 1600, t0 = performance.now();
    const step = t => {
      const p = Math.min(1, (t - t0) / dur), v = Math.round(end * (1 - Math.pow(1 - p, 4)));
      el.textContent = v.toLocaleString();
      if (p < 1) requestAnimationFrame(step);
    };
    reduce ? (el.textContent = end.toLocaleString()) : requestAnimationFrame(step);
    co.unobserve(el);
  }), { threshold: .6 });
  $$('[data-count]').forEach(el => co.observe(el));

  /* hero airflow canvas */
  const cv = $('#airflow');
  if (cv && !reduce) {
    const ctx = cv.getContext('2d');
    let w, h, dpr, parts = [], running = true;
    const N = innerWidth < 700 ? 70 : 150;
    const size = () => {
      dpr = Math.min(devicePixelRatio || 1, 2);
      w = cv.clientWidth; h = cv.clientHeight;
      cv.width = w * dpr; cv.height = h * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    const spawn = (p = {}) => Object.assign(p, {
      x: Math.random() * -w * .3, y: Math.random() * h, v: .6 + Math.random() * 1.6,
      l: 40 + Math.random() * 140, hue: Math.random() < .45 ? 'o' : 'b', a: .12 + Math.random() * .45, ph: Math.random() * 6.28
    });
    size(); for (let i = 0; i < N; i++) { const p = spawn(); p.x = Math.random() * w; parts.push(p); }
    addEventListener('resize', size);
    let mx = -1e4, my = -1e4;
    cv.parentElement.addEventListener('pointermove', e => { const r = cv.getBoundingClientRect(); mx = e.clientX - r.left; my = e.clientY - r.top; });
    const field = (x, y, t) => Math.sin(x * .004 + t * .0004) * .9 + Math.cos(y * .006 - t * .0003) * .5;
    const loop = t => {
      if (!running) return;
      ctx.clearRect(0, 0, w, h);
      for (const p of parts) {
        const ang = field(p.x, p.y, t) * .35;
        let dx = Math.cos(ang) * p.v * 2, dy = Math.sin(ang) * p.v * 2;
        const ddx = p.x - mx, ddy = p.y - my, d2 = ddx * ddx + ddy * ddy;
        if (d2 < 22000) { const f = (22000 - d2) / 22000; dy += (ddy > 0 ? 1 : -1) * f * 4; }
        const nx = p.x + dx, ny = p.y + dy;
        const g = ctx.createLinearGradient(p.x - p.l, p.y, nx, ny);
        const col = p.hue === 'o' ? '255,106,31' : '61,139,255';
        g.addColorStop(0, `rgba(${col},0)`); g.addColorStop(1, `rgba(${col},${p.a})`);
        ctx.strokeStyle = g; ctx.lineWidth = p.hue === 'o' ? 1.2 : .8;
        ctx.beginPath(); ctx.moveTo(p.x - p.l * Math.cos(ang), p.y - p.l * Math.sin(ang)); ctx.lineTo(nx, ny); ctx.stroke();
        p.x = nx; p.y = ny;
        if (p.x - p.l > w || p.y < -50 || p.y > h + 50) spawn(p);
      }
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
    new IntersectionObserver(([e]) => { const was = running; running = e.isIntersecting; if (running && !was) requestAnimationFrame(loop); }).observe(cv);
  }

  /* parallax */
  const px = $$('[data-parallax]');
  if (px.length && !reduce) {
    let tick = false;
    const run = () => {
      tick = false;
      px.forEach(el => {
        const r = el.parentElement.getBoundingClientRect();
        if (r.bottom < 0 || r.top > innerHeight) return;
        const k = (r.top + r.height / 2 - innerHeight / 2) / innerHeight;
        el.style.transform = `translate3d(0,${(k * -40).toFixed(1)}px,0)`;
      });
    };
    addEventListener('scroll', () => { if (!tick) { tick = true; requestAnimationFrame(run); } }, { passive: true });
    run();
  }

  /* drag-scroll rails */
  $$('.rail').forEach(r => {
    let down = false, sx, sl, moved;
    r.addEventListener('pointerdown', e => { if (e.pointerType !== 'mouse') return; down = true; moved = false; sx = e.clientX; sl = r.scrollLeft; });
    addEventListener('pointermove', e => {
      if (!down) return;
      const d = e.clientX - sx; if (Math.abs(d) > 5) { moved = true; r.classList.add('dragging'); }
      r.scrollLeft = sl - d;
    });
    addEventListener('pointerup', () => { down = false; setTimeout(() => r.classList.remove('dragging'), 0); });
    const ctl = r.closest('section')?.querySelector('.rail-ctrl');
    if (ctl) {
      const by = dir => r.scrollBy({ left: dir * (document.dir === 'rtl' ? -1 : 1) * r.clientWidth * .8, behavior: 'smooth' });
      ctl.children[0].addEventListener('click', () => by(-1));
      ctl.children[1].addEventListener('click', () => by(1));
    }
  });

  /* product page: documents filter */
  const docs = $('.docs');
  if (docs) {
    const rows = $$('.doc', docs), tabs = $$('[data-group]', docs), q = $('.docs-search', docs), empty = $('.doc-empty', docs);
    let group = 'all', model = null;
    const apply = () => {
      const s = (q?.value || '').trim().toLowerCase();
      let n = 0;
      rows.forEach(r => {
        const ok = (group === 'all' || r.dataset.g === group) && (!s || r.dataset.s.includes(s)) && (!model || r.dataset.s.includes(model.toLowerCase()));
        r.hidden = !ok; if (ok) n++;
      });
      empty.hidden = n > 0;
      const c = $('.docs-count', docs); if (c) c.textContent = `${n} document${n === 1 ? '' : 's'}`;
    };
    tabs.forEach(t => t.addEventListener('click', () => { tabs.forEach(x => x.classList.remove('on')); t.classList.add('on'); group = t.dataset.group; apply(); }));
    q?.addEventListener('input', apply);
    $$('.models button').forEach(b => b.addEventListener('click', () => {
      const on = b.classList.contains('on');
      $$('.models button').forEach(x => x.classList.remove('on'));
      model = on ? null : b.dataset.model; if (!on) b.classList.add('on');
      apply();
      if (!on) docs.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }));
    apply();
  }

  /* contact form → email */
  const form = $('#enquiry');
  form?.addEventListener('submit', e => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(form));
    const to = d.office || 'sales@cvshvac.com';
    const body = `Name: ${d.name}\nCompany: ${d.company || '-'}\nEmail: ${d.email}\nPhone: ${d.phone || '-'}\nInterested in: ${d.product || '-'}\n\n${d.message}`;
    location.href = `mailto:${to}?subject=${encodeURIComponent('Website enquiry' + (d.product ? ' – ' + d.product : ''))}&body=${encodeURIComponent(body)}`;
  });

  /* certifications: filter product families by certification body */
  const certs = $('[data-certs]');
  if (certs) {
    const btns = $$('.cb', certs), cards = $$('.cc', certs), desc = $('.cb-desc', certs);
    btns.forEach(b => b.addEventListener('click', () => {
      const k = b.dataset.body;
      btns.forEach(x => x.classList.toggle('on', x === b));
      desc.textContent = b.dataset.desc;
      certs.classList.toggle('filtered', k !== 'all');
      cards.forEach(c => c.classList.toggle('hit', k === 'all' || c.dataset.bodies.split(' ').includes(k)));
    }));
    cards.forEach(c => c.classList.add('hit'));
  }

  /* media wall: category filter + story viewer */
  const wall = $('[data-media]');
  if (wall) {
    const tiles = $$('.mn', wall), box = $('.mbox', wall), chipsM = $$('[data-mcat].fchip', wall);
    let cur = 0;
    const vis = () => tiles.filter(t => !t.hidden);
    const show = i => {
      const t = tiles[i]; cur = i;
      $('img', box).src = $('img', t).src;
      $('.mn-cat', box).textContent = $('.mn-cat', t).textContent;
      $('h3', box).textContent = $('.mn-t', t).textContent;
      $('.mbox-text', box).innerHTML = $('.mn-body', t).innerHTML;
      const v = vis(); $('.mbox-n', box).textContent = `${String(v.indexOf(t) + 1).padStart(2, '0')} / ${String(v.length).padStart(2, '0')}`;
    };
    tiles.forEach((t, i) => t.addEventListener('click', () => { show(i); box.showModal(); }));
    $$('[data-step]', box).forEach(b => b.addEventListener('click', () => {
      const v = vis(), k = v.indexOf(tiles[cur]);
      show(tiles.indexOf(v[(k + Number(b.dataset.step) + v.length) % v.length]));
    }));
    $('.mbox-x', box).addEventListener('click', () => box.close());
    box.addEventListener('click', ev => { if (ev.target === box) box.close(); });
    box.addEventListener('keydown', ev => { if (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft') $(`[data-step="${ev.key === 'ArrowRight' ? 1 : -1}"]`, box).click(); });
    chipsM.forEach(c => c.addEventListener('click', () => {
      chipsM.forEach(x => x.classList.toggle('on', x === c));
      const k = c.dataset.mcat;
      wall.classList.toggle('filtered', k !== 'all');
      tiles.forEach(t => { t.hidden = k !== 'all' && t.dataset.mcat !== k; });
    }));
  }

  /* corporate video: load YouTube only on click */
  $$('.vid').forEach(v => v.querySelector('.vid-play').addEventListener('click', () => {
    v.classList.add('playing');
    v.insertAdjacentHTML('beforeend', `<iframe src="https://www.youtube-nocookie.com/embed/${v.dataset.yt}?autoplay=1&rel=0&modestbranding=1" title="CVS corporate video" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>`);
  }));

  /* footer brand popovers */
  const fb = $('.foot-brands');
  if (fb) {
    let open = null;
    const place = (btn, pop) => {
      if (matchMedia('(max-width:760px)').matches) return;
      const c = fb.getBoundingClientRect(), b = btn.getBoundingClientRect();
      const w = pop.offsetWidth, h = pop.offsetHeight, mid = b.left + b.width / 2;
      const left = Math.min(Math.max(12, mid - w / 2), innerWidth - w - 12);
      const below = b.top - h - 14 < 8;
      pop.classList.toggle('below', below);
      pop.style.left = `${left - c.left}px`;
      pop.style.top = `${(below ? b.bottom + 14 : b.top - h - 14) - c.top}px`;
      pop.style.setProperty('--ax', `${mid - left}px`);
    };
    const close = (refocus) => {
      if (!open) return;
      const [btn, pop] = open;
      btn.setAttribute('aria-expanded', 'false'); pop.hidden = true; open = null;
      if (refocus) btn.focus();
    };
    $$('.fb-row button', fb).forEach(btn => btn.addEventListener('click', () => {
      const pop = document.getElementById(btn.getAttribute('aria-controls'));
      const same = open && open[0] === btn;
      close(false);
      if (same) return;
      pop.hidden = false; btn.setAttribute('aria-expanded', 'true'); open = [btn, pop];
      place(btn, pop); pop.focus({ preventScroll: true });
    }));
    $$('.fb-x', fb).forEach(x => x.addEventListener('click', () => close(true)));
    document.addEventListener('keydown', ev => { if (ev.key === 'Escape' && open) close(true); });
    document.addEventListener('click', ev => { if (open && !open[1].contains(ev.target) && !open[0].contains(ev.target)) close(false); });
    addEventListener('resize', () => open && place(...open));
  }

  /* year */
  $$('[data-year]').forEach(el => (el.textContent = new Date().getFullYear()));
})();
