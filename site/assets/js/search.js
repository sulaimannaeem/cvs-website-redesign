/* Site search: header command palette (⌘K, Ctrl+K, /) and the /search/ results page. */
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const AR = document.documentElement.lang === 'ar';
  const TT = (AR && window.CVS_T) || {};
  const t = (s, o = {}) => Object.keys(o).reduce((x, k) => x.split(`{${k}}`).join(o[k]), TT[s] || s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const me = document.currentScript;
  const BASE = me ? new URL(me.src, location.href).pathname.replace(/\/assets\/js\/search\.js$/, '') : '';
  const PAGE = BASE + (AR ? '/ar' : '') + '/search/';
  const SRC = BASE + '/assets/data/search-index' + (AR ? '.ar' : '') + '.json';
  const TYPES = { p: ['Product', 'Products'], f: ['Product family', 'Product families'], s: ['Service', 'Services'], c: ['Certification', 'Certifications'],
    d: ['Standard', 'Standards'], j: ['Project', 'Projects'], n: ['News', 'News'], g: ['Page', 'Pages'] };
  const BOOST = { f: 12, p: 8, s: 5, c: 3, d: 2, g: 1, j: 0, n: -2 };
  const POPULAR = ['Fire dampers', 'FSD-3V', 'Louvers', 'SAFE4', 'Smoke fans', 'VAV', 'UL 555', 'Installation training'].map(s => t(s));

  /* ---------- normalisation (case, Latin diacritics, Arabic letter variants) ---------- */
  const AMAP = { 'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ٱ': 'ا', 'ة': 'ه', 'ى': 'ي', 'ئ': 'ي', 'ؤ': 'و' };
  const normCh = c => {
    const x = c.toLowerCase();
    if (AMAP[x]) return AMAP[x];
    const code = x.charCodeAt(0);
    if ((code >= 0x64b && code <= 0x65f) || code === 0x670 || code === 0x640) return '';
    if (code >= 0x660 && code <= 0x669) return String(code - 0x660);
    return x.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  };
  const normMap = s => {
    let out = ''; const map = [];
    for (let i = 0; i < s.length; i++) { const n = normCh(s[i]); for (const ch of n) { out += ch; map.push(i); } }
    return { s: out, map };
  };
  const norm = s => normMap(String(s || '')).s;
  const WORD = /[^a-z0-9\u0600-\u06ff]+/;
  const stripAl = w => w.length > 4 && w.startsWith('وال') ? w.slice(3) : w.length > 3 && w.startsWith('ال') ? w.slice(2) : w;
  const words = s => { const out = []; for (const w of s.split(WORD)) if (w) { out.push(w); const b = stripAl(w); if (b !== w) out.push(b); } return out; };
  const compact = s => norm(s).replace(/[^a-z0-9\u0600-\u06ff]/g, '');

  /* ---------- index ---------- */
  let DATA = null, loading = null;
  const prep = e => {
    e.T = norm(e.n); e.TW = words(e.T);
    e.C = (e.c || []).map(c => ({ k: compact(c), w: words(norm(c)) }));
    e.CW = e.C.flatMap(c => c.w);
    e.KW = words(norm(e.k)); e.FW = words(norm(e.f));
    e.BW = words(norm((e.d || '') + ' ' + (e.x || '')));
    return e;
  };
  const load = () => DATA ? Promise.resolve(DATA) : (loading ||= fetch(SRC).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(d => (DATA = d.map(prep))).catch(err => { loading = null; throw err; }));

  /* ---------- scoring ---------- */
  const lvl = (ws, tk) => {
    let b = 0;
    for (const w of ws) {
      if (w === tk) return 3;
      if (w.startsWith(tk)) b = 2;
      else if (!b && tk.length >= 3 && w.includes(tk)) b = 1;
    }
    if (!b && tk.length > 3 && tk.endsWith('s')) return Math.min(2, lvl(ws, tk.slice(0, -1)));
    return b;
  };
  const lev1 = (a, b) => {
    const la = a.length, lb = b.length;
    if (Math.abs(la - lb) > 1) return false;
    let i = 0, j = 0, d = 0;
    while (i < la && j < lb) {
      if (a[i] === b[j]) { i++; j++; continue; }
      if (++d > 1) return false;
      if (la === lb && a[i] === b[j + 1] && a[i + 1] === b[j]) { i += 2; j += 2; }
      else if (la > lb) i++;
      else if (lb > la) j++;
      else { i++; j++; }
    }
    return d + (la - i) + (lb - j) <= 1;
  };
  const fuzzy = (ws, tk) => ws.some(w => w.length >= tk.length - 1 && (lev1(tk, w) || (w.length > tk.length && (lev1(tk, w.slice(0, tk.length)) || lev1(tk, w.slice(0, tk.length + 1))))));
  const MIN_FUZZY = tk => /[\u0600-\u06ff]/.test(tk) ? 4 : 5;

  const tokScore = (e, tk) => {
    const L = [[e.TW, 100, 70, 35], [e.CW, 90, 60, 30], [e.KW, 60, 45, 20], [e.FW, 30, 22, 10], [e.BW, 15, 10, 4]];
    let best = 0, sum = 0;
    for (const [ws, a, b, c] of L) { const l = lvl(ws, tk); const s = l === 3 ? a : l === 2 ? b : l === 1 ? c : 0; best = Math.max(best, s); sum += s; }
    if (!best && tk.length >= 2) for (const c of e.C) if (c.k.startsWith(tk)) { best = 60; break; } else if (tk.length >= 3 && c.k.includes(tk)) best = 30;
    if (!best && tk.length >= MIN_FUZZY(tk)) best = fuzzy(e.TW, tk) ? 30 : fuzzy(e.KW, tk) || fuzzy(e.FW, tk) ? 15 : fuzzy(e.BW, tk) ? 6 : 0;
    return best ? best + sum * .05 : 0;
  };

  const parse = q => {
    const qn = norm(q).trim().replace(/\s+/g, ' ');
    return { qn, qc: compact(q), toks: [...new Set(qn.split(WORD).filter(Boolean).map(stripAl))] };
  };
  const scoreEntry = (e, Q) => {
    let code = 0;
    if (Q.qc.length >= 2) for (const c of e.C) {
      const s = c.k === Q.qc ? 1000 : c.k.startsWith(Q.qc) ? Math.max(300, 600 - (c.k.length - Q.qc.length) * 8) : Q.qc.length >= 3 && c.k.includes(Q.qc) ? 200 : 0;
      if (s > code) code = s;
    }
    let tok = 0;
    for (const tk of Q.toks) { const s = tokScore(e, tk); if (!s) { tok = -1; break; } tok += s; }
    if ((tok < 0 || !Q.toks.length) && !code) return 0;
    let s = code + Math.max(tok, 0);
    if (e.T === Q.qn) s += 1100; else if (e.T.startsWith(Q.qn)) s += 400; else if (Q.qn.length > 2 && e.T.includes(Q.qn)) s += 200;
    return s + (BOOST[e.t] || 0) - e.T.length * .05;
  };
  const search = q => {
    const Q = parse(q);
    if (!Q.qn || !DATA) return { Q, hits: [] };
    const hits = [];
    for (const e of DATA) { const s = scoreEntry(e, Q); if (s > 0) hits.push({ e, s }); }
    hits.sort((a, b) => b.s - a.s);
    return { Q, hits };
  };

  /* ---------- highlighting ---------- */
  const mark = (text, Q, isCode) => {
    const src = String(text || '');
    if (!Q || !Q.qn) return esc(src);
    const { s, map } = normMap(src);
    const ranges = [];
    const add = (a, len) => ranges.push([map[a], map[a + len - 1] + 1]);
    if (isCode && Q.qc) {
      let k = '', km = [];
      for (let i = 0; i < s.length; i++) if (/[a-z0-9\u0600-\u06ff]/.test(s[i])) { k += s[i]; km.push(i); }
      const at = k.indexOf(Q.qc);
      if (at >= 0) ranges.push([map[km[at]], map[km[at + Q.qc.length - 1]] + 1]);
    }
    for (const tk of Q.toks) {
      if (!tk) continue;
      let from = 0, i;
      while ((i = s.indexOf(tk, from)) >= 0) {
        const start = i === 0 || WORD.test(s[i - 1]) || (s.slice(Math.max(0, i - 2), i) === 'ال');
        if (start || tk.length >= 3) add(i, tk.length);
        from = i + tk.length;
      }
    }
    if (!ranges.length) return esc(src);
    ranges.sort((a, b) => a[0] - b[0]);
    let out = '', pos = 0;
    for (const [a, b] of ranges) { if (b <= pos) continue; const st = Math.max(a, pos); out += esc(src.slice(pos, st)) + '<mark>' + esc(src.slice(st, b)) + '</mark>'; pos = b; }
    return out + esc(src.slice(pos));
  };
  const codeHit = (c, Q) => { if (!Q) return false; const k = compact(c); return (Q.qc.length >= 2 && k.includes(Q.qc)) || Q.toks.some(tk => words(norm(c)).some(w => w.startsWith(tk))); };
  const codesHTML = (e, Q, max) => {
    if (!e.c || !e.c.length) return '';
    const hit = e.c.filter(c => codeHit(c, Q)), rest = e.c.filter(c => !hit.includes(c));
    const list = [...hit, ...rest].slice(0, max > 4 ? Math.max(max, Math.min(hit.length, 12)) : max);
    const more = e.c.length - list.length;
    return `<span class="sx-codes">${list.map(c => `<code${hit.includes(c) ? ' class="hit"' : ''}>${mark(c, Q, true)}</code>`).join('')}${more > 0 ? `<span class="sx-more">+${more}</span>` : ''}</span>`;
  };
  const thumb = e => {
    const fit = 'pfc'.includes(e.t) ? 'contain' : 'cover';
    return e.i ? `<span class="sx-th ${fit}"><img src="${esc(e.i)}" alt="" loading="lazy" decoding="async"></span>`
      : `<span class="sx-th sx-th-ic" aria-hidden="true">${esc(t(TYPES[e.t][0]).slice(0, 1))}</span>`;
  };
  const badge = e => `<span class="sx-badge t-${e.t}">${esc(t(TYPES[e.t][0]))}</span>`;

  /* ---------- overlay (command palette) ---------- */
  const ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>';
  const isMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);
  $$('.search-btn kbd').forEach(k => (k.textContent = isMac ? '⌘K' : 'Ctrl K'));
  let ov, input, list, pre, active = -1, opts = [], lastFocus = null, timer;

  const build = () => {
    ov = document.createElement('div');
    ov.className = 'sx'; ov.hidden = true;
    ov.innerHTML = `<div class="sx-scrim" data-close></div>
<div class="sx-panel" role="dialog" aria-modal="true" aria-label="${esc(t('Search'))}">
  <div class="sx-bar">${ICON}
    <input class="sx-input" type="search" role="combobox" aria-expanded="false" aria-controls="sx-list" aria-autocomplete="list" aria-label="${esc(t('Search'))}"
      placeholder="${esc(t('Search products, model codes, services…'))}" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search">
    <button class="sx-close" type="button" data-close aria-label="${esc(t('Close search'))}"><kbd>Esc</kbd><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>
  <div class="sx-body"><div class="sx-pre"></div><div id="sx-list" class="sx-list" role="listbox" aria-label="${esc(t('Search results'))}"></div></div>
  <div class="sx-foot" aria-hidden="true"><span><kbd>↑</kbd><kbd>↓</kbd> ${esc(t('to navigate'))}</span><span><kbd>↵</kbd> ${esc(t('to open'))}</span><span><kbd>Esc</kbd> ${esc(t('to close'))}</span></div>
</div>`;
    document.body.appendChild(ov);
    input = $('.sx-input', ov); list = $('#sx-list', ov); pre = $('.sx-pre', ov);
    ov.addEventListener('click', e => {
      if (e.target.closest('[data-close]')) return close();
      const a = e.target.closest('[data-q]'); if (a) { e.preventDefault(); input.value = a.dataset.q; render(); input.focus(); }
    });
    input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(render, 80); });
    ov.addEventListener('keydown', onKey);
    list.addEventListener('mousemove', e => { const o = e.target.closest('[role=option]'); if (o) setActive(opts.indexOf(o), false); });
  };

  const optHTML = (e, Q, id) => `<a class="sx-opt" role="option" id="${id}" aria-selected="false" tabindex="-1" href="${esc(e.u)}">${thumb(e)}
    <span class="sx-tx"><span class="sx-t">${mark(e.n, Q)}</span><span class="sx-s">${e.f ? `<span>${mark(e.f, Q)}</span>` : ''}${codesHTML(e, Q, 3)}</span></span>${badge(e)}</a>`;

  const render = () => {
    const q = input.value;
    let html = '', top = '', n = 0;
    const id = () => `sx-o-${n++}`;
    const chipsHTML = `<div class="sx-chips">${POPULAR.map(p => `<button type="button" class="fchip" data-q="${esc(p)}">${esc(p)}</button>`).join('')}</div>`;
    if (!q.trim()) {
      const fams = (DATA || []).filter(e => e.t === 'f' && e.u.includes('?fam=')).slice(0, 6);
      top = `<div class="sx-hint">${esc(t('Type to search products, model codes, services, certifications, projects and news.'))}</div>
        <div class="sx-pop"><span class="sx-gh">${esc(t('Popular searches'))}</span>${chipsHTML}</div>`;
      if (fams.length) html += `<div role="group" aria-labelledby="sx-g-pop"><div class="sx-gh" id="sx-g-pop">${esc(t('Popular product families'))}</div>${fams.map(e => optHTML(e, null, id())).join('')}</div>`;
    } else if (!DATA) {
      top = `<div class="sx-hint">${esc(t('Loading…'))}</div>`;
    } else {
      const { Q, hits } = search(q);
      const best = hits.slice(0, 8);
      if (!best.length) {
        top = `<div class="sx-empty"><b>${esc(t('No results for “{q}”', { q: q.trim() }))}</b><p>${esc(t('Check the spelling, try a model code such as FSD-3V-211, or start from a popular search.'))}</p>${chipsHTML}</div>`;
      } else {
        const groups = [];
        for (const h of best) { let g = groups.find(x => x.t === h.e.t); if (!g) groups.push(g = { t: h.e.t, items: [] }); g.items.push(h.e); }
        html = groups.map(g => `<div role="group" aria-labelledby="sx-g-${g.t}"><div class="sx-gh" id="sx-g-${g.t}">${esc(t(TYPES[g.t][1]))}</div>${g.items.map(e => optHTML(e, Q, id())).join('')}</div>`).join('');
      }
      html += `<a class="sx-opt sx-all" role="option" id="${id()}" aria-selected="false" tabindex="-1" href="${esc(PAGE + '?q=' + encodeURIComponent(q.trim()))}">${ICON}<span>${esc(t('See all results for “{q}”', { q: q.trim() }))}</span><b>${hits.length}</b></a>`;
    }
    pre.innerHTML = top;
    list.innerHTML = html;
    opts = $$('[role=option]', list);
    input.setAttribute('aria-expanded', opts.length ? 'true' : 'false');
    setActive(q.trim() && opts.length > 1 ? 0 : -1);
  };

  const setActive = (i, scroll = true) => {
    active = i;
    opts.forEach((o, k) => { o.classList.toggle('on', k === i); o.setAttribute('aria-selected', k === i ? 'true' : 'false'); });
    if (i >= 0 && opts[i]) { input.setAttribute('aria-activedescendant', opts[i].id); if (scroll) opts[i].scrollIntoView({ block: 'nearest' }); }
    else input.removeAttribute('aria-activedescendant');
  };

  const go = () => {
    const o = opts[active];
    if (o) location.href = o.href;
    else if (input.value.trim()) location.href = PAGE + '?q=' + encodeURIComponent(input.value.trim());
  };

  function onKey(e) {
    if (e.key === 'Escape') { e.preventDefault(); close(); return; }
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault(); if (!opts.length) return;
      const d = e.key === 'ArrowDown' ? 1 : -1;
      setActive(active < 0 ? (d > 0 ? 0 : opts.length - 1) : (active + d + opts.length) % opts.length);
      return;
    }
    if (e.key === 'Enter' && e.target === input) { e.preventDefault(); go(); return; }
    if (e.key === 'Tab') {
      const f = $$('input,button,a[href]:not([tabindex="-1"])', ov.querySelector('.sx-panel')).filter(x => x.offsetParent);
      const first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  }

  const open = (q = '') => {
    if (!ov) build();
    if (!ov.hidden) { input.focus(); return; }
    lastFocus = document.activeElement;
    ov.hidden = false;
    document.documentElement.classList.add('sx-lock');
    requestAnimationFrame(() => ov.classList.add('in'));
    input.value = q; input.focus(); input.select();
    render();
    load().then(render).catch(() => { pre.innerHTML = `<div class="sx-hint">${esc(t('Search is unavailable right now. Please try again.'))}</div>`; });
  };
  const close = () => {
    if (!ov || ov.hidden) return;
    ov.classList.remove('in'); ov.hidden = true;
    document.documentElement.classList.remove('sx-lock');
    const back = !lastFocus || lastFocus === document.body || lastFocus.closest('.mobile-nav') ? $('.search-btn') : lastFocus;
    back?.focus?.();
  };

  document.addEventListener('click', e => {
    const b = e.target.closest('[data-search-open]');
    if (!b) return;
    e.preventDefault();
    const mnav = $('.mobile-nav.open'); if (mnav) $('.menu-toggle')?.click();
    open();
  });
  const typing = el => el && (el.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName));
  document.addEventListener('keydown', e => {
    if ((e.metaKey || e.ctrlKey) && !e.altKey && e.key.toLowerCase() === 'k') { e.preventDefault(); ov && !ov.hidden ? close() : open(); return; }
    if (e.key === '/' && !e.metaKey && !e.ctrlKey && !typing(document.activeElement) && !(ov && !ov.hidden)) {
      if ($('#px-q')) return;
      const page = $('#srp-q');
      e.preventDefault();
      page ? (page.focus(), page.select()) : open();
    }
  });
  load.warm = () => { if (!DATA) load().catch(() => {}); };
  $$('[data-search-open]').forEach(b => { b.addEventListener('pointerenter', load.warm, { once: true }); b.addEventListener('focus', load.warm, { once: true }); });

  /* ---------- /search/ page ---------- */
  const page = $('#srp');
  if (page) {
    const qIn = $('#srp-q'), chips = $('#srp-types'), meta = $('#srp-meta'), out = $('#srp-results');
    const params = new URLSearchParams(location.search);
    let type = params.get('type') || 'all', shown = 30, ptimer;
    qIn.value = params.get('q') || '';
    const sync = () => {
      const u = new URLSearchParams();
      if (qIn.value.trim()) u.set('q', qIn.value.trim());
      if (type !== 'all') u.set('type', type);
      history.replaceState(null, '', location.pathname + (u.toString() ? '?' + u : ''));
    };
    const cardHTML = (e, Q) => `<a class="sr" href="${esc(e.u)}">${thumb(e)}
      <span class="sr-bd"><span class="sr-top">${badge(e)}${e.f ? `<span class="sr-f">${mark(e.f, Q)}</span>` : ''}</span>
      <span class="sr-t">${mark(e.n, Q)}</span>${e.d ? `<span class="sr-d">${mark(e.d, Q)}</span>` : ''}${codesHTML(e, Q, 8)}</span></a>`;
    const suggestions = () => {
      const fams = DATA.filter(e => e.t === 'f').slice(0, 8);
      return `<div class="srp-sug"><span class="sx-gh">${esc(t('Popular searches'))}</span><div class="sx-chips">${POPULAR.map(p => `<button type="button" class="fchip" data-q="${esc(p)}">${esc(p)}</button>`).join('')}</div>
        <span class="sx-gh" style="margin-top:34px">${esc(t('Popular product families'))}</span><div class="srp-fams">${fams.map(e => cardHTML(e, null)).join('')}</div></div>`;
    };
    const renderPage = () => {
      const q = qIn.value.trim();
      if (!DATA) return;
      const { Q, hits } = search(q);
      if (!q) {
        chips.innerHTML = ''; meta.textContent = '';
        out.innerHTML = suggestions();
        document.title = `${t('Search')} | Central Ventilation Systems`;
        return;
      }
      document.title = `${q} – ${t('Search')} | Central Ventilation Systems`;
      const counts = {}; hits.forEach(h => (counts[h.e.t] = (counts[h.e.t] || 0) + 1));
      if (type !== 'all' && !counts[type]) type = 'all';
      chips.innerHTML = hits.length ? `<button type="button" class="fchip${type === 'all' ? ' on' : ''}" data-type="all" aria-pressed="${type === 'all'}">${esc(t('All'))} · ${hits.length}</button>` +
        Object.keys(TYPES).filter(k => counts[k]).map(k => `<button type="button" class="fchip${type === k ? ' on' : ''}" data-type="${k}" aria-pressed="${type === k}">${esc(t(TYPES[k][1]))} · ${counts[k]}</button>`).join('') : '';
      const list = type === 'all' ? hits : hits.filter(h => h.e.t === type);
      meta.textContent = hits.length ? t(list.length === 1 ? '{n} result for “{q}”' : '{n} results for “{q}”', { n: list.length, q }) : '';
      if (!hits.length) {
        out.innerHTML = `<div class="sx-empty srp-empty"><h2 class="h-md">${esc(t('No results for “{q}”', { q }))}</h2><p>${esc(t('Check the spelling, try a model code such as FSD-3V-211, or start from a popular search.'))}</p></div>` + suggestions();
        return;
      }
      out.innerHTML = list.slice(0, shown).map(h => cardHTML(h.e, Q)).join('') +
        (list.length > shown ? `<button type="button" class="btn btn-sm srp-more">${esc(t('Show more'))} · ${list.length - shown}</button>` : '');
    };
    qIn.addEventListener('input', () => { clearTimeout(ptimer); ptimer = setTimeout(() => { shown = 30; renderPage(); sync(); }, 80); });
    chips.addEventListener('click', e => { const b = e.target.closest('[data-type]'); if (!b) return; type = b.dataset.type; shown = 30; renderPage(); sync(); });
    out.addEventListener('click', e => {
      const s = e.target.closest('[data-q]'); if (s) { qIn.value = s.dataset.q; type = 'all'; renderPage(); sync(); qIn.focus(); return; }
      if (e.target.closest('.srp-more')) { shown += 30; renderPage(); }
    });
    meta.textContent = t('Loading…');
    load().then(() => { meta.textContent = ''; renderPage(); if (!qIn.value) qIn.focus(); })
      .catch(() => { meta.textContent = t('Search is unavailable right now. Please try again.'); });
  }
})();
