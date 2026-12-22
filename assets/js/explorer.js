(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const AR = document.documentElement.lang === 'ar', TT = (AR && window.CVS_T) || {}, t = s => TT[s] || s, L = '/cvs-website-redesign' + (AR ? '/ar' : '');
  const ico = {
    arrow: '<svg class="ic-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
    doc: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/></svg>',
    layers: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5M2 12l10 5 10-5"/></svg>',
    ext: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 4h6v6M20 4l-9 9M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5"/></svg>',
  };
  const APPS = { smoke: 'Smoke Control', kitchen: 'Kitchen Exhaust', carparks: 'Car Parks', tunnels: 'Tunnels', datacentres: 'Data Centres', buildings: 'Buildings', industrial: 'Industrial' };

  const ZONES = {
    roof: { name: 'Roof & Plant Room', text: 'Fresh-air intake, exhaust and smoke extraction at roof level, with acoustic treatment for plant noise.',
      items: ['sand-trap-louvers', 'wind-driven-rain-louvers', 'smoke-fans', 'axial-fans', 'rectangular-silencer', 'backdraft-dampers'] },
    offices: { name: 'Offices & Occupied Floors', text: 'Zone-level airflow control for occupant comfort, with balanced and accessible air distribution.',
      items: ['pressure-independent-vav-cav-boxes', 'bypass-vav-cav-boxes', 'ceiling-dampers', 'rectangular-ductwork', 'spiral-round-seamed-ductwork', 'square-rectangular-access-doors'] },
    corridor: { name: 'Corridors & Escape Routes', text: 'UL Classified dampers for corridor smoke management systems, where installation areas are restricted and hard to access.',
      items: ['corridor-dampers', 'out-of-wall-and-front-access-dampers', '3v-blade-combination-fire-smoke-dampers', 'airfoil-blade-smoke-dampers', 'pressure-relief-dampers'] },
    compartments: { name: 'Fire Compartments', text: 'Preventing the spread of flame and smoke where ducts pass through fire-rated walls and floors.',
      items: ['dynamic-fire-dampers', 'static-fire-dampers', 'multi-blade-fire-dampers', 'non-coated-fire-rated-ductwork', 'true-round-combination-fire-smoke-dampers'] },
    datacentre: { name: 'Data Centres', text: 'Reliable, efficient air movement and control for mission-critical white space.',
      items: ['rectangular-dampers', 'axial-fans', 'rectangular-silencer', 'airfoil-blade-combination-fire-smoke-dampers', 'acoustical-louvers'] },
    kitchen: { name: 'Commercial Kitchens', text: 'Grease duct insulation compliant with NFPA 96, plus fire-resisting kitchen extract ductwork.',
      items: ['kitchen-exhaust-grease-duct-insulation', 'non-coated-fire-rated-ductwork', 'fire-rated-access-doors', 'centrifugal-fans'] },
    carpark: { name: 'Car Parks', text: 'Jet fan ventilation and smoke extraction for enclosed and basement car parks.',
      items: ['car-park-jet-fans', 'smoke-fans', 'non-coated-fire-rated-ductwork', 'fixed-louvers'] },
    tunnel: { name: 'Tunnels & Infrastructure', text: 'Severe-duty ventilation and dampers for road, rail and metro tunnels and hazardous areas.',
      items: ['tunnel-ventilation-fans', 'tunnel-dampers', 'industrial-dampers', 'atex-ex'] },
  };

  Object.values(ZONES).forEach(z => { z.name = t(z.name); z.text = t(z.text); });
  for (const k in APPS) APPS[k] = t(APPS[k]);

  let DATA = null, BY = {};
  const load = () => DATA ? Promise.resolve(DATA) : fetch(AR ? '/cvs-website-redesign/assets/data/products.ar.json' : '/cvs-website-redesign/assets/data/products.json').then(r => r.json()).then(d => { DATA = d; d.forEach(p => (BY[p.slug] = p)); return d; });

  /* ---------------- quick-view drawer ---------------- */
  const drawer = $('#drawer'), dbg = $('.drawer-bg');
  const closeDrawer = () => {
    drawer?.classList.remove('open'); dbg?.classList.remove('open'); document.body.style.overflow = '';
    if (location.hash.startsWith('#p=')) history.replaceState(null, '', location.pathname + location.search);
  };
  const openDrawer = slug => {
    const p = BY[slug]; if (!p || !drawer) return (location.href = `${L}/products/${slug}/`);
    const groups = p.docs.map(g => `
      <div style="margin-top:22px"><h4 style="font:600 13px var(--font);letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin-bottom:8px">${esc(g.group)} <span style="opacity:.6">· ${g.items.length}</span></h4>
      <div class="docs" style="border-radius:14px">${g.items.slice(0, 6).map(d => docRow(d)).join('')}
      ${g.items.length > 6 ? `<a class="doc" href="${L}/products/${p.slug}/#documents" style="justify-content:center;color:var(--blue);font-weight:600;font-size:14px">+ ${g.items.length - 6} ${t('more on the product page')}</a>` : ''}</div></div>`).join('');
    const kids = p.children.map(s => BY[s]).filter(Boolean);
    $('.drawer-body', drawer).innerHTML = `
      <div class="hero-im">${p.brand ? `<img class="brand" src="${p.brand}" alt="">` : ''}<img src="${p.image}" alt="${esc(p.name)}"></div>
      <div class="inner">
        <h2>${esc(p.name)}</h2>
        ${(p.desc.length ? p.desc.slice(0, 2) : [p.teaser]).map(t => `<p>${esc(t)}</p>`).join('')}
        ${p.models.length ? `<h4 style="font:600 13px var(--font);letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin-top:20px">${t('Models')}</h4><div class="models">${p.models.map(m => `<span style="font:600 12.5px ui-monospace,Menlo,monospace;padding:6px 10px;border-radius:8px;background:var(--surface);border:1px solid var(--line)">${esc(m)}</span>`).join('')}</div>` : ''}
        <div class="actions">
          <a class="btn btn-primary btn-sm" href="${L}/products/${p.slug}/">${t('Full product page')} ${ico.arrow}</a>
          <a class="btn btn-ghost btn-sm" href="${L}/contact/?product=${encodeURIComponent(p.name)}">${t('Request a quote')}</a>
        </div>
        ${kids.length ? `<h4 style="font:600 13px var(--font);letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin-top:26px">${t('In this range')}</h4>
          <div class="zone-list" style="margin-top:8px">${kids.map(k => `<button class="zone-item" data-open="${k.slug}" style="background:var(--surface);text-align:start;width:100%"><span class="th"><img src="${k.image}" alt=""></span><span><b style="color:var(--text)">${esc(k.name)}</b><small>${k.doc_count} ${t('documents')}</small></span>${ico.arrow}</button>`).join('')}</div>` : ''}
        ${groups}
      </div>`;
    $('.drawer-head small', drawer).textContent = p.family;
    drawer.style.setProperty('--c', p.color);
    drawer.classList.add('open'); dbg.classList.add('open'); document.body.style.overflow = 'hidden';
    $('.drawer-body', drawer).scrollTop = 0;
    history.replaceState(null, '', `#p=${slug}`);
  };
  const docRow = d => {
    const ext = (d.url.split('.').pop() || 'pdf').toLowerCase().slice(0, 4);
    return `<a class="doc" href="${esc(d.url)}" target="_blank" rel="noopener"><span class="ft ${ext}">${ext.toUpperCase()}</span><span class="nm"><b>${esc(d.name)}</b></span><span class="open">${t('View')} ${ico.ext}</span></a>`;
  };
  if (drawer) {
    $('.drawer-close', drawer).addEventListener('click', closeDrawer);
    dbg.addEventListener('click', closeDrawer);
    document.addEventListener('keydown', e => e.key === 'Escape' && closeDrawer());
    drawer.addEventListener('click', e => { const b = e.target.closest('[data-open]'); if (b) openDrawer(b.dataset.open); });
  }

  /* ---------------- building explorer ---------------- */
  const bld = $('.bld');
  if (bld) {
    const panel = $('.zone-panel'), tabs = $('.zone-tabs', panel);
    tabs.innerHTML = Object.entries(ZONES).map(([k, z]) => `<button data-z="${k}">${z.name.split(' &')[0]}</button>`).join('');
    const select = k => {
      const z = ZONES[k];
      $$('.hot, .zone', bld).forEach(el => el.classList.toggle('on', el.dataset.z === k));
      $$('button', tabs).forEach(b => b.classList.toggle('on', b.dataset.z === k));
      $('h3', panel).textContent = z.name;
      $('p', panel).textContent = z.text;
      load().then(() => {
        $('.zone-list', panel).innerHTML = z.items.map(s => BY[s]).filter(Boolean).map((p, i) =>
          `<a class="zone-item" href="${L}/products/${p.slug}/" data-slug="${p.slug}" style="animation-delay:${i * 50}ms">
            <span class="th"><img src="${p.image}" alt="" loading="lazy"></span>
            <span><b>${esc(p.name)}</b><small>${p.parent ? esc(BY[p.parent]?.name || '') + ' · ' : ''}${p.doc_count} ${t('documents')}</small></span>${ico.arrow}</a>`).join('');
      });
    };
    bld.addEventListener('click', e => { const t = e.target.closest('[data-z]'); if (t) select(t.dataset.z); });
    bld.addEventListener('keydown', e => { const t = e.target.closest('[data-z]'); if (t && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); select(t.dataset.z); } });
    tabs.addEventListener('click', e => { const t = e.target.closest('[data-z]'); if (t) select(t.dataset.z); });
    panel.addEventListener('click', e => {
      const a = e.target.closest('.zone-item'); if (!a || !drawer) return;
      e.preventDefault(); openDrawer(a.dataset.slug);
    });
    select('roof');
  }

  /* ---------------- product grid ---------------- */
  const grid = $('#px-grid');
  if (grid) {
    const params = new URLSearchParams(location.search);
    const state = { fam: params.get('fam') || 'all', app: params.get('app') || null, q: params.get('q') || '' };
    const qInput = $('#px-q'); qInput.value = state.q;
    const famSeg = $('#px-fam'), appChips = $('#px-apps'), count = $('#px-count');
    load().then(data => {
      const fams = ['all', ...new Set(data.map(p => p.family))];
      famSeg.innerHTML = fams.map(f => `<button data-f="${esc(f)}" class="${f === state.fam ? 'on' : ''}">${f === 'all' ? t('All products') : esc(f)}</button>`).join('');
      appChips.innerHTML = Object.entries(APPS).map(([k, v]) => `<button class="fchip ${state.app === k ? 'on' : ''}" data-a="${k}">${esc(v)}</button>`).join('');
      render();
      if (location.hash.startsWith('#p=')) openDrawer(location.hash.slice(3));
    });
    const render = () => {
      const s = state.q.trim().toLowerCase();
      const list = DATA.filter(p =>
        (state.fam === 'all' || p.family === state.fam) &&
        (!state.app || p.apps.includes(state.app)) &&
        (!s || (p.name + ' ' + p.family + ' ' + p.teaser + ' ' + p.models.join(' ') + ' ' + (BY[p.parent]?.name || '')).toLowerCase().includes(s)));
      count.textContent = `${list.length} ${t(list.length === 1 ? 'product' : 'products')}`;
      grid.innerHTML = list.length ? list.map((p, i) => `
        <button class="pcard rv in ${p.children.length ? 'is-cat' : ''}" data-open="${p.slug}" style="--c:${p.color};animation:fade .5s ${Math.min(i, 12) * 35}ms both">
          <span class="im"><span class="fam">${p.children.length ? t('Range') + ' · ' + p.children.length : esc(p.family)}</span><img src="${p.image}" alt="" loading="lazy" width="300" height="225"><span class="qv">${t('Quick view')}</span></span>
          <span class="bd">
            ${p.parent ? `<span class="parent">${esc(BY[p.parent]?.name || '')}</span>` : ''}
            <h3>${esc(p.name)}</h3>
            <span class="facts"><span>${ico.doc}${p.doc_count} ${t(p.doc_count === 1 ? 'doc' : 'docs')}</span>${p.models.length ? `<span>${ico.layers}${p.models.length} ${t('models')}</span>` : ''}</span>
          </span>
        </button>`).join('') : `<div class="empty" style="grid-column:1/-1"><h3>${t('No products match')}</h3><p>${t('Try a different search or clear the filters.')}</p><button class="btn btn-sm" id="px-clear" style="margin-top:12px">${t('Clear filters')}</button></div>`;
    };
    const syncURL = () => {
      const u = new URLSearchParams(); if (state.app) u.set('app', state.app); if (state.q) u.set('q', state.q);
      history.replaceState(null, '', location.pathname + (u.toString() ? '?' + u : '') + location.hash);
    };
    famSeg.addEventListener('click', e => { const b = e.target.closest('[data-f]'); if (!b) return; state.fam = b.dataset.f; $$('button', famSeg).forEach(x => x.classList.toggle('on', x === b)); render(); });
    appChips.addEventListener('click', e => { const b = e.target.closest('[data-a]'); if (!b) return; state.app = state.app === b.dataset.a ? null : b.dataset.a; $$('button', appChips).forEach(x => x.classList.toggle('on', x.dataset.a === state.app)); render(); syncURL(); });
    qInput.addEventListener('input', () => { state.q = qInput.value; render(); syncURL(); });
    grid.addEventListener('click', e => {
      if (e.target.closest('#px-clear')) { state.fam = 'all'; state.app = null; state.q = ''; qInput.value = ''; $$('button', famSeg).forEach((x, i) => x.classList.toggle('on', i === 0)); $$('button', appChips).forEach(x => x.classList.remove('on')); render(); syncURL(); return; }
      const c = e.target.closest('[data-open]'); if (c) openDrawer(c.dataset.open);
    });
    document.addEventListener('keydown', e => {
      if (e.key === '/' && document.activeElement.tagName !== 'INPUT') { e.preventDefault(); qInput.focus(); }
    });
    $$('.view-toggle button').forEach(b => b.addEventListener('click', () => {
      $$('.view-toggle button').forEach(x => x.classList.toggle('on', x === b));
      const v = b.dataset.view;
      $('#view-grid').hidden = v !== 'grid'; $('#view-building').hidden = v !== 'building';
    }));
  }
})();
