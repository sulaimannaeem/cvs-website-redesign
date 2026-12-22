(() => {
  const me = document.currentScript;
  const BASE = me ? new URL(me.src, location.href).pathname.replace(/\/assets\/js\/selector\.js$/, '') : '';
  const root = document.getElementById('selector');
  if (!root) return;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const AR = document.documentElement.lang === 'ar', L = BASE + (AR ? '/ar' : '');
  let T = {};
  const t = s => T[s] || s;
  const num = n => Number(n).toLocaleString(AR ? 'ar-EG' : 'en-US');
  const ico = {
    arrow: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
    back: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>',
    chev: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>',
    doc: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/></svg>',
    link: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>',
    reset: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg>',
    check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>',
  };

  let DATA = null, F = null;
  const state = { f: null, sel: {}, skip: new Set(), size: {}, open: null, adv: false, more: false };

  /* ---------------- engine ---------------- */
  const prep = f => {
    f.items.forEach(it => { it.keys = new Set(it.g.flatMap(g => g[0])); });
    f.stepBy = Object.fromEntries(f.steps.map(s => [s.k, s]));
  };
  const sizeActive = sz => ['w', 'h', 'd'].some(k => sz[k] > 0);
  const sizeOk = (it, sz) => {
    if (!sizeActive(sz)) return true;
    if (!it.size) return false;
    for (const k of ['w', 'h', 'd']) {
      if (!(sz[k] > 0)) continue;
      const r = it.size[k]; if (!r) return false;
      if (r[0] != null && sz[k] < r[0]) return false;
      if (r[1] != null && sz[k] > r[1]) return false;
    }
    return true;
  };
  const match = (it, sel, skipKey, sz = state.size) => {
    for (const k in sel) if (k !== skipKey && !it.keys.has(k)) return false;
    for (const [keys, rows] of it.g) {
      const ks = keys.map((k, i) => [k, i]).filter(([k]) => k !== skipKey && sel[k] != null);
      if (ks.length && !rows.some(r => ks.every(([k, i]) => r[i] === sel[k]))) return false;
    }
    return skipKey === 'size' || sizeOk(it, sz);
  };
  const valuesOf = (it, k, sel) => {
    const out = new Set();
    for (const [keys, rows] of it.g) {
      const i = keys.indexOf(k); if (i < 0) continue;
      const others = keys.map((kk, j) => [kk, j]).filter(([kk]) => kk !== k && sel[kk] != null);
      rows.forEach(r => { if (r[i] != null && others.every(([kk, j]) => r[j] === sel[kk])) out.add(r[i]); });
    }
    return out;
  };
  const results = () => F.items.filter(it => match(it, state.sel));
  const stepInfo = s => {
    const base = F.items.filter(it => match(it, state.sel, s.k));
    if (s.kind === 'size') {
      const sized = base.filter(it => it.size);
      const dims = ['w', 'h', 'd'].filter(k => sized.some(it => it.size[k]));
      const range = Object.fromEntries(dims.map(k => {
        const r = sized.map(it => it.size[k]).filter(Boolean);
        const lo = Math.min(...r.map(x => x[0] ?? Infinity)), hiList = r.map(x => x[1]);
        return [k, [isFinite(lo) ? lo : null, hiList.some(x => x == null) ? null : Math.max(...hiList)]];
      }));
      return { visible: sized.length > 0 || sizeActive(state.size), dims, range, base };
    }
    const counts = new Map();
    s.opts.forEach(v => counts.set(v, 0));
    base.forEach(it => { if (it.keys.has(s.k)) valuesOf(it, s.k, state.sel).forEach(v => counts.set(v, (counts.get(v) || 0) + 1)); });
    const has = base.some(it => it.keys.has(s.k));
    const live = s.opts.filter(v => counts.get(v) > 0);
    return { visible: has || state.sel[s.k] != null, counts, live, base };
  };

  /* ---------------- URL state ---------------- */
  const RESERVED = new Set(['q', 'app', 'fam', 'f', 'w', 'h', 'd', 'skip']);
  const uk = k => RESERVED.has(k) ? 'p_' + k : k;
  const readURL = () => {
    const p = new URLSearchParams(location.search);
    state.f = DATA.families.some(f => f.id === p.get('f')) ? p.get('f') : null;
    state.sel = {}; state.skip = new Set(); state.size = {}; state.more = false;
    if (!state.f) return;
    F = DATA.families.find(f => f.id === state.f);
    F.steps.forEach(s => { const v = p.get(uk(s.k)); if (s.kind === 'opt' && v != null && s.opts.includes(v)) state.sel[s.k] = v; });
    ['w', 'h', 'd'].forEach(k => { const v = parseFloat(p.get(k)); if (v > 0) state.size[k] = v; });
    (p.get('skip') || '').split(',').filter(k => F.stepBy[k]).forEach(k => state.skip.add(k));
    state.adv = F.steps.some(s => s.adv && (state.sel[s.k] != null));
    state.open = nextStep();
  };
  const writeURL = (push) => {
    const p = new URLSearchParams();
    if (state.f) {
      p.set('f', state.f);
      for (const k in state.sel) p.set(uk(k), state.sel[k]);
      ['w', 'h', 'd'].forEach(k => state.size[k] > 0 && p.set(k, state.size[k]));
      if (state.skip.size) p.set('skip', [...state.skip].join(','));
    }
    const url = location.pathname + (p.toString() ? '?' + p : '') + location.hash;
    history[push ? 'pushState' : 'replaceState']({ sx: 1 }, '', url);
  };

  /* ---------------- helpers ---------------- */
  const answered = s => s.kind === 'size' ? sizeActive(state.size) : state.sel[s.k] != null;
  const visibleSteps = () => F.steps.map(s => [s, stepInfo(s)]).filter(([, i]) => i.visible);
  const isImplied = (s, info) => s.kind === 'opt' && !answered(s) && info.live.length === 1 && info.base.every(it => it.keys.has(s.k));
  const nextStep = () => {
    for (const [s, i] of visibleSteps()) {
      if (s.adv && !state.adv) continue;
      if (!answered(s) && !state.skip.has(s.k) && !isImplied(s, i)) return s.k;
    }
    return null;
  };
  const productName = it => t(F.names[it.s] || it.s);
  const fmtSize = sz => sz.d ? `Ø ${num(sz.d)} mm` : `${num(sz.w || 0)} × ${num(sz.h || 0)} mm`;
  const rangeTxt = r => r ? (r[0] != null && r[1] != null ? `${num(r[0])}–${num(r[1])} mm` : r[0] != null ? `${t('from')} ${num(r[0])} mm` : r[1] != null ? `${t('up to')} ${num(r[1])} mm` : '') : '';

  /* ---------------- render: family picker ---------------- */
  const renderPicker = () => {
    root.innerHTML = `<div class="psel-pick-head"><div><span class="eyebrow">${t('Guided selector')}</span><h2 class="h-md">${t('Choose a product family')}</h2></div>
      <p>${t('Start by picking the main product — each family has its own filters.')}</p></div>
      <div class="psel-fams">${DATA.families.map((f, i) => `<button class="psel-fam" data-f="${f.id}" style="animation-delay:${i * 40}ms">
        <span class="im"><img src="${f.img}" alt="" loading="lazy" width="240" height="180"></span>
        <span class="bd"><b>${esc(t(f.name))}</b><small>${esc(t(f.line))}</small>
        <span class="ct">${num(f.items.length)} ${t(f.items.length === 1 ? 'model' : 'models')} ${ico.arrow}</span></span></button>`).join('')}</div>`;
  };

  /* ---------------- render: configurator ---------------- */
  const optBtn = (s, v, n, on) => `<button type="button" class="psel-opt${on ? ' on' : ''}${!n && !on ? ' off' : ''}" data-k="${s.k}" data-v="${esc(v)}" aria-pressed="${on}"${!n && !on ? ` title="${esc(t('Outside the range of the remaining models'))}"` : ''}>
    <span>${esc(t(v))}</span><small>${on ? ico.check : num(n)}</small></button>`;

  const stepHTML = (s, info, idx) => {
    const done = answered(s), skipped = state.skip.has(s.k), implied = isImplied(s, info), open = state.open === s.k;
    let val = '';
    if (s.kind === 'size') val = done ? fmtSize(state.size) : skipped ? t('No preference') : '';
    else val = done ? t(state.sel[s.k]) : implied ? `${t('Only option')}: ${t(info.live[0])}` : skipped ? t('No preference') : '';
    let body = '';
    if (s.kind === 'size') {
      const dims = info.dims.length ? info.dims : ['w', 'h'];
      const lbl = { w: 'Width', h: 'Height', d: 'Diameter' };
      body = `<form class="psel-size" data-k="size">${dims.map(k => `<label><span>${t(lbl[k])} <small>${rangeTxt(info.range[k])}</small></span>
        <input type="number" inputmode="numeric" min="1" step="1" name="${k}" value="${state.size[k] || ''}" placeholder="mm"></label>`).join('')}
        <button class="btn btn-sm btn-primary" type="submit">${t('Apply')}</button>${done ? `<button class="btn btn-sm btn-ghost" type="button" data-clear-size>${t('Clear')}</button>` : `<button type="button" class="psel-skip" data-skip="size">${t('No preference')}</button>`}
        <p class="psel-size-note">${t('Allowed range')}: ${dims.map(k => `${t(lbl[k])} ${rangeTxt(info.range[k]) || '—'}`).join(' · ')}</p></form>`;
    } else {
      body = `<div class="psel-opts" role="group" aria-label="${esc(t(s.label))}">${s.opts.map(v => optBtn(s, v, info.counts.get(v) || 0, state.sel[s.k] === v)).join('')}
        ${!done ? `<button type="button" class="psel-skip" data-skip="${s.k}">${t('No preference')}</button>` : ''}</div>`;
    }
    return `<section class="psel-step${open ? ' open' : ''}${done ? ' done' : ''}${implied ? ' implied' : ''}${skipped ? ' skipped' : ''}" data-k="${s.k}">
      <h3><button type="button" class="psel-step-h" aria-expanded="${open}" aria-controls="sxb-${s.k}" data-toggle="${s.k}">
        <span class="n">${String(idx).padStart(2, '0')}</span><span class="lbl">${esc(t(s.label))}</span><span class="val">${esc(val)}</span>${ico.chev}</button></h3>
      <div class="psel-step-b" id="sxb-${s.k}"${open ? '' : ' hidden'}>${s.hint ? `<p class="psel-hint">${esc(t(s.hint))}</p>` : ''}${body}</div></section>`;
  };

  const cardSpecs = (it, vis) => {
    const chips = [];
    for (const [s] of vis) {
      if (s.kind !== 'opt' || chips.length >= 5) continue;
      const vals = [...valuesOf(it, s.k, state.sel)];
      if (!vals.length || state.sel[s.k] != null) continue;
      chips.push(`<span><i>${esc(t(s.label))}</i>${esc(vals.slice(0, 3).map(t).join(' / '))}${vals.length > 3 ? ' …' : ''}</span>`);
    }
    (it.sp || []).slice(0, 3).forEach(([k, v]) => chips.push(`<span><i>${esc(t(k))}</i>${esc(t(v))}</span>`));
    if (it.size && !it.size.d && it.size.w && it.size.w[1]) chips.push(`<span><i>${t('Width')} × ${t('Height')}</i>${num(it.size.w[0])}–${num(it.size.w[1])} × ${num(it.size.h[0])}–${num(it.size.h[1])} mm</span>`);
    return chips.join('');
  };
  const card = (it, vis, i) => `<article class="psel-card" style="animation-delay:${Math.min(i, 8) * 30}ms">
    <a class="im" href="${L}/products/${it.s}/" tabindex="-1" aria-hidden="true"><img src="${F.images[it.s]}" alt="" loading="lazy" width="120" height="90"></a>
    <div class="bd"><div class="top"><b class="code">${esc(it.c)}</b><span class="pn">${esc(productName(it))}</span></div>
      ${it.t && it.t !== it.c ? `<p class="ttl">${esc(it.t)}</p>` : ''}
      <div class="psel-specs">${cardSpecs(it, vis)}</div>
      <div class="acts"><a href="${L}/products/${it.s}/">${t('View product page')} ${ico.arrow}</a>${it.doc ? `<a href="${esc(it.doc)}" target="_blank" rel="noopener">${ico.doc}${t('Datasheet')}</a>` : ''}</div></div></article>`;

  const summaryRows = vis => vis.filter(([s]) => answered(s)).map(([s]) => [t(s.label), s.kind === 'size' ? fmtSize(state.size) : t(state.sel[s.k])]);

  const quoteHref = (list, vis) => {
    const it = list[0];
    const lines = [`${t('Selector configuration')} — ${t(F.name)}`, `${t('Product')}: ${productName(it)}`,
      `${t('Recommended')}: ${[...new Set(list.map(x => x.c))].join(', ')}`, ...summaryRows(vis).map(([a, b]) => `${a}: ${b}`), location.href];
    return `${L}/contact/?product=${encodeURIComponent(productName(it))}&msg=${encodeURIComponent(lines.join('\n'))}`;
  };

  const pickCard = (list, vis) => {
    const codes = [...new Set(list.map(x => x.c))], it = list[0], rows = summaryRows(vis);
    return `<div class="psel-final" tabindex="-1"><span class="eyebrow">${t(codes.length > 3 ? 'Your shortlist' : 'Your selection')}</span>
      <div class="psel-final-top"><img src="${F.images[it.s]}" alt="" width="120" height="90"><div><small>${t('Recommended')}</small><b>${codes.map(esc).join(' · ')}</b><span>${esc(productName(it))}</span></div></div>
      ${rows.length ? `<dl>${rows.map(([a, b]) => `<div><dt>${esc(a)}</dt><dd>${esc(b)}</dd></div>`).join('')}</dl>` : ''}
      <div class="psel-final-acts"><a class="btn btn-primary btn-sm" href="${quoteHref(list, vis)}">${t('Request a quote')} ${ico.arrow}</a>
        <a class="btn btn-ghost btn-sm" href="${L}/products/${it.s}/">${t('View product page')}</a>
        ${it.doc ? `<a class="btn btn-ghost btn-sm" href="${esc(it.doc)}" target="_blank" rel="noopener">${t('Datasheet')}</a>` : ''}</div></div>`;
  };

  const renderConfig = (focusKey) => {
    const vis = visibleSteps();
    const list = results().sort((a, b) => a.c.localeCompare(b.c, 'en', { numeric: true }));
    const ess = vis.filter(([s]) => !s.adv), adv = vis.filter(([s]) => s.adv);
    const doneN = vis.filter(([s, i]) => answered(s) || isImplied(s, i)).length;
    const advSel = adv.filter(([s]) => answered(s)).length;
    let n = 0;
    const showFinal = list.length > 0 && (new Set(list.map(x => x.c)).size <= 3 || !ess.some(([s, i]) => !answered(s) && !state.skip.has(s.k) && !isImplied(s, i)));
    const LIM = 8;
    root.innerHTML = `<div class="psel-head">
        <button type="button" class="psel-back" data-back>${ico.back}<span>${t('Back to families')}</span></button>
        <div class="psel-title"><img src="${F.img}" alt="" width="64" height="48"><div><span class="eyebrow">${t('Guided selector')}</span><h2>${esc(t(F.name))}</h2></div></div>
        <div class="psel-tools"><span class="psel-prog" aria-hidden="true"><i style="width:${vis.length ? (doneN / vis.length) * 100 : 0}%"></i></span>
          <span class="psel-progt">${num(doneN)} ${t('of')} ${num(vis.length)}</span>
          <button type="button" class="psel-tool" data-reset>${ico.reset}<span>${t('Reset')}</span></button>
          <button type="button" class="psel-tool" data-copy>${ico.link}<span>${t('Copy link')}</span></button></div></div>
      <div class="psel-body">
        <div class="psel-steps">${ess.map(([s, i]) => stepHTML(s, i, ++n)).join('')}
          ${adv.length ? `<button type="button" class="psel-adv" aria-expanded="${state.adv}" data-adv>${t('Refine further')} <small>(${t('optional')}${advSel ? ' · ' + num(advSel) : ''})</small>${ico.chev}</button>
          <div class="psel-advb"${state.adv ? '' : ' hidden'}>${adv.map(([s, i]) => stepHTML(s, i, ++n)).join('')}</div>` : ''}
        </div>
        <aside class="psel-res" aria-label="${esc(t('Live results'))}">
          <div class="psel-res-h"><span class="eyebrow">${t('Live results')}</span><b role="status" aria-live="polite">${num(list.length)} ${t(list.length === 1 ? 'matching model' : 'matching models')}</b>
            <button type="button" class="psel-res-x" data-sheet="0">${t('Hide')}</button></div>
          ${Object.keys(state.sel).length || sizeActive(state.size) ? `<div class="psel-sel">${vis.filter(([s]) => answered(s)).map(([s]) => `<button type="button" class="fchip on" data-unset="${s.k}" title="${esc(t('Clear'))}">${esc(s.kind === 'size' ? fmtSize(state.size) : t(state.sel[s.k]))} ×</button>`).join('')}</div>` : ''}
          ${showFinal ? pickCard(list, vis) : list.length ? `<p class="psel-nudge">${t('Narrow down with the steps to get a recommendation.')}</p>` : ''}
          ${list.length ? `<div class="psel-list">${list.slice(0, state.more ? list.length : LIM).map((it, i) => card(it, vis, i)).join('')}</div>
            ${list.length > LIM && !state.more ? `<button type="button" class="btn btn-ghost btn-sm psel-more" data-more>${t('More models')} · ${num(list.length - LIM)}</button>` : ''}`
            : `<div class="psel-empty"><p>${t('No models match these choices.')}</p><button type="button" class="btn btn-sm" data-undo>${t('Undo last choice')}</button></div>`}
        </aside></div>
      <div class="psel-mbar"><b>${num(list.length)} ${t(list.length === 1 ? 'matching model' : 'matching models')}</b><button type="button" class="btn btn-sm btn-primary" data-sheet="1">${t('Show matches')}</button></div>`;
    if (focusKey) $(`.psel-step[data-k="${CSS.escape(focusKey)}"] .psel-step-h`, root)?.focus({ preventScroll: true });
  };

  const render = (focusKey) => {
    document.body.classList.toggle('psel-config', !!state.f);
    if (!state.f) { F = null; renderPicker(); return; }
    renderConfig(focusKey);
  };

  /* ---------------- actions ---------------- */
  const order = [];
  const advance = (k) => {
    state.open = nextStep();
    if (!state.open && !state.adv && new Set(results().map(x => x.c)).size > 3 && F.steps.some(s => s.adv && stepInfo(s).visible)) { state.adv = true; state.open = nextStep(); }
    writeURL(); render(state.open || k);
    const el = state.open && $(`.psel-step[data-k="${CSS.escape(state.open)}"]`, root);
    if (el && matchMedia('(max-width: 900px)').matches) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
  };
  const choose = (k, v) => {
    if (state.sel[k] === v) { delete state.sel[k]; }
    else {
      state.sel[k] = v; state.skip.delete(k);
      if (!results().length) {
        // a zero-count option was picked: drop the latest conflicting choices until something matches
        for (let i = order.length - 1; i >= 0 && !results().length; i--) if (order[i] !== k && state.sel[order[i]] != null) { delete state.sel[order[i]]; order.splice(i, 1); }
        for (const s of [...F.steps].reverse()) { if (results().length) break; if (s.k !== k && state.sel[s.k] != null) delete state.sel[s.k]; }
      }
      order.push(k);
    }
    state.more = false;
    advance(k);
  };

  root.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.f) { state.f = b.dataset.f; F = DATA.families.find(f => f.id === state.f); state.sel = {}; state.skip = new Set(); state.size = {}; state.adv = false; state.open = null; state.open = nextStep(); writeURL(true); render(); root.scrollIntoView({ behavior: 'smooth', block: 'start' }); return; }
    if (b.hasAttribute('data-back')) { state.f = null; writeURL(true); render(); root.scrollIntoView({ behavior: 'smooth', block: 'start' }); return; }
    if (b.dataset.k && b.classList.contains('psel-opt')) return choose(b.dataset.k, b.dataset.v);
    if (b.dataset.skip) { state.skip.add(b.dataset.skip); return advance(b.dataset.skip); }
    if (b.dataset.toggle) { state.open = state.open === b.dataset.toggle ? null : b.dataset.toggle; render(b.dataset.toggle); return; }
    if (b.dataset.unset) { const k = b.dataset.unset; if (k === 'size') state.size = {}; else delete state.sel[k]; state.open = k; writeURL(); render(); return; }
    if (b.hasAttribute('data-clear-size')) { state.size = {}; return advance('size'); }
    if (b.hasAttribute('data-adv')) { state.adv = !state.adv; state.open = state.adv ? (nextStep() || state.open) : state.open; render(); return; }
    if (b.hasAttribute('data-reset')) { state.sel = {}; state.skip = new Set(); state.size = {}; state.more = false; order.length = 0; state.open = nextStep(); writeURL(); render(state.open); return; }
    if (b.hasAttribute('data-more')) { state.more = true; render(); return; }
    if (b.hasAttribute('data-undo')) { const k = order.pop(); if (k) delete state.sel[k]; else state.sel = {}, state.size = {}; writeURL(); render(); return; }
    if (b.hasAttribute('data-copy')) {
      const done = () => { const s = $('[data-copy] span', root); if (s) { s.textContent = t('Link copied'); setTimeout(() => (s.textContent = t('Copy link')), 1800); } };
      (navigator.clipboard?.writeText(location.href) || Promise.reject()).then(done, () => { prompt('', location.href); });
      return;
    }
    if (b.dataset.sheet) { document.body.classList.toggle('psel-sheet', b.dataset.sheet === '1'); return; }
  });
  root.addEventListener('submit', e => {
    const f = e.target.closest('.psel-size'); if (!f) return;
    e.preventDefault();
    const d = Object.fromEntries(new FormData(f));
    state.size = {}; ['w', 'h', 'd'].forEach(k => { const v = parseFloat(d[k]); if (v > 0) state.size[k] = v; });
    state.skip.delete('size'); state.more = false;
    advance('size');
  });
  root.addEventListener('keydown', e => {
    const o = e.target.closest('.psel-opt'); if (!o || !['ArrowRight', 'ArrowLeft', 'ArrowDown', 'ArrowUp'].includes(e.key)) return;
    const all = $$('.psel-opt, .psel-skip', o.parentElement), i = all.indexOf(o);
    const fwd = (e.key === 'ArrowRight') !== AR || e.key === 'ArrowDown';
    all[(i + (fwd ? 1 : -1) + all.length) % all.length]?.focus(); e.preventDefault();
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') document.body.classList.remove('psel-sheet'); });
  addEventListener('popstate', () => { if (!DATA) return; readURL(); render(); });

  /* ---------------- view switch (selector / grid / building) ---------------- */
  const views = { selector: $('#view-selector'), grid: $('#view-grid'), building: $('#view-building') };
  const setView = v => {
    Object.entries(views).forEach(([k, el]) => el && (el.hidden = k !== v));
    $$('.view-toggle button').forEach(x => x.classList.toggle('on', x.dataset.view === v));
    document.body.dataset.pxView = v;
  };
  $$('.view-toggle button').forEach(b => b.addEventListener('click', () => setView(b.dataset.view)));
  const q = $('#px-q');
  q?.addEventListener('input', () => { if (q.value.trim() && document.body.dataset.pxView === 'selector') setView('grid'); });
  const sp = new URLSearchParams(location.search);
  setView(!sp.has('f') && (sp.has('q') || sp.has('app') || sp.has('fam') || location.hash.startsWith('#p=')) ? 'grid' : 'selector');

  /* ---------------- load ---------------- */
  Promise.all([fetch(BASE + '/assets/data/selector.json').then(r => r.json()), AR ? fetch(BASE + '/assets/data/selector.ar.json').then(r => r.json()).catch(() => ({ t: {} })) : { t: {} }])
    .then(([d, a]) => {
      DATA = d; T = a.t || {};
      d.families.forEach(prep);
      readURL(); render();
      root.classList.add('ready');
    });
})();
