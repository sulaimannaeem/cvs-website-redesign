"""Arabic build: extract translatable strings from the English site, then write /ar/ from ar.json.

    python3 i18n.py extract   -> i18n/catalog.json + i18n/todo/chunk_*.json (untranslated strings)
    python3 i18n.py build     -> site/ar/**, products.ar.json, i18n-ar.js
"""
import json, re, sys, hashlib, html, shutil
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent / 'site'
AR_DIR = ROOT / 'ar'
I18N = SRC / 'i18n'
AR_FILE = I18N / 'ar.json'

JS_STRINGS = [
    'Roof & Plant Room', 'Fresh-air intake, exhaust and smoke extraction at roof level, with acoustic treatment for plant noise.',
    'Offices & Occupied Floors', 'Zone-level airflow control for occupant comfort, with balanced and accessible air distribution.',
    'Corridors & Escape Routes', 'UL Classified dampers for corridor smoke management systems, where installation areas are restricted and hard to access.',
    'Fire Compartments', 'Preventing the spread of flame and smoke where ducts pass through fire-rated walls and floors.',
    'Data Centres', 'Reliable, efficient air movement and control for mission-critical white space.',
    'Commercial Kitchens', 'Grease duct insulation compliant with NFPA 96, plus fire-resisting kitchen extract ductwork.',
    'Car Parks', 'Jet fan ventilation and smoke extraction for enclosed and basement car parks.',
    'Tunnels & Infrastructure', 'Severe-duty ventilation and dampers for road, rail and metro tunnels and hazardous areas.',
    'Smoke Control', 'Kitchen Exhaust', 'Tunnels', 'Buildings', 'Industrial',
    'more on the product page', 'Models', 'Full product page', 'Request a quote', 'In this range', 'documents', 'View',
    'All products', 'product', 'products', 'Range', 'Quick view', 'doc', 'docs', 'models', 'No products match',
    'Try a different search or clear the filters.', 'Clear filters',
]
PRODUCT_FIELDS = ('name', 'family', 'teaser')
PRODUCT_LISTS = ('desc', 'bullets')

OVERRIDES = {
    '<span class="line"><span>Understanding</span></span><span class="line"><span>the HVAC</span></span><span class="line"><span>Industry</span></span>':
    '<span class="line"><span>نفهم</span></span><span class="line"><span>صناعة التكييف</span></span><span class="line"><span>والتهوية</span></span>',
    '/assets/img/hero-products.svg"': '/assets/img/hero-products-rtl.svg"',
    '/assets/img/hero-contact.svg"': '/assets/img/hero-contact-rtl.svg"',
    '/assets/img/cta-map.svg"': '/assets/img/cta-map-rtl.svg"',
}
SPLIT = re.compile(r'(<!--.*?-->|<[^>]+>)', re.S)
ATTR = re.compile(r'\b(alt|title|placeholder|aria-label)="([^"]*)"')
META = re.compile(r'(<meta (?:name="description"|property="og:(?:title|description)") content=")([^"]*)(")')
HREF = re.compile(r'\bhref="(/(?!/|assets/|ar/)[^"]*)"')
CODE = re.compile(r"[A-Z0-9][A-Z0-9\s\-/.·&+,()%:'’]*")


def key(s):
    return hashlib.sha1(s.encode()).hexdigest()[:12]


DOC_NAMES = {html.unescape(d['name']).strip() for p in json.load(open(ROOT / 'assets/data/products.json')) for g in p.get('docs') or [] for d in g['items']}


def wanted(s):
    s = s.strip()
    if s in DOC_NAMES: return False
    if not re.search(r'[A-Za-z]{2}', s): return False
    if CODE.fullmatch(s): return False
    if re.fullmatch(r'[\w.+-]+@[\w.-]+|https?://\S+|\+?[\d\s()-]+', s): return False
    return True


def pages():
    return [p for p in ROOT.rglob('index.html') if AR_DIR not in p.parents]


def walk(doc, text_fn, attr_fn):
    out, skip = [], None
    for tok in SPLIT.split(doc):
        if not tok: continue
        if tok.startswith('<'):
            m = re.match(r'<(/?)([a-zA-Z0-9]+)', tok)
            if m:
                name = m.group(2).lower()
                if skip and m.group(1) and name == skip: skip = None
                elif not m.group(1) and name in ('script', 'style') and not tok.endswith('/>'): skip = name
            out.append(attr_fn(tok))
        elif skip:
            out.append(tok)
        else:
            out.append(text_fn(tok))
    return ''.join(out)


def collect():
    found = {}

    def add(s):
        s = html.unescape(s).strip()
        if wanted(s): found.setdefault(s, None)

    def t(tok):
        add(tok); return tok

    def a(tok):
        for m in ATTR.finditer(tok): add(m.group(2))
        m = META.search(tok)
        if m: add(m.group(2))
        return tok

    for p in sorted(pages()):
        walk(p.read_text(), t, a)
    for s in JS_STRINGS: add(s)
    for p in json.load(open(ROOT / 'assets/data/products.json')):
        for f in PRODUCT_FIELDS: add(p.get(f) or '')
        for f in PRODUCT_LISTS:
            for x in p.get(f) or []: add(x)
    return list(found)


def load_ar():
    return json.load(open(AR_FILE)) if AR_FILE.exists() else {}


def extract(size=3200):
    strings = collect()
    cat = {key(s): s for s in strings}
    I18N.mkdir(exist_ok=True)
    json.dump(cat, open(I18N / 'catalog.json', 'w'), ensure_ascii=False, indent=0)
    ar = load_ar()
    todo = [{'id': k, 'en': v} for k, v in cat.items() if k not in ar]
    tdir = I18N / 'todo'
    shutil.rmtree(tdir, ignore_errors=True); tdir.mkdir()
    chunks, cur, n = [], [], 0
    for item in todo:
        w = len(item['en'].split())
        if cur and n + w > size: chunks.append(cur); cur, n = [], 0
        cur.append(item); n += w
    if cur: chunks.append(cur)
    for i, c in enumerate(chunks, 1):
        json.dump(c, open(tdir / f'chunk_{i:02d}.json', 'w'), ensure_ascii=False, indent=0)
    words = sum(len(x['en'].split()) for x in todo)
    print(f'{len(cat)} strings, {len(todo)} untranslated ({words} words) in {len(chunks)} chunks')


def build():
    cat = json.load(open(I18N / 'catalog.json'))
    ar = load_ar()
    for f in sorted((I18N / 'done').glob('ar_*.json')) if (I18N / 'done').exists() else []:
        ar.update({k: v for k, v in json.load(open(f)).items() if k in cat and isinstance(v, str) and v.strip()})
    json.dump(ar, open(AR_FILE, 'w'), ensure_ascii=False, indent=0, sort_keys=True)
    miss = set()

    def tr(s):
        k = key(s)
        if k in ar: return ar[k].replace('→', '←')
        if wanted(s): miss.add(s)
        return s

    def t(tok):
        core = tok.strip()
        if not core: return tok
        u = html.unescape(core)
        if not wanted(u): return tok
        lead = tok[:len(tok) - len(tok.lstrip())]
        trail = tok[len(tok.rstrip()):]
        return lead + html.escape(tr(u), quote=False) + trail

    def a(tok):
        tok = ATTR.sub(lambda m: f'{m.group(1)}="{html.escape(tr(html.unescape(m.group(2))))}"' if wanted(html.unescape(m.group(2))) else m.group(0), tok)
        tok = META.sub(lambda m: m.group(1) + html.escape(tr(html.unescape(m.group(2)))) + m.group(3), tok)
        if 'class="lang-switch"' not in tok:
            tok = HREF.sub(lambda m: f'href="/ar{m.group(1)}"', tok)
        return tok

    shutil.rmtree(AR_DIR, ignore_errors=True)
    for p in pages():
        rel = p.relative_to(ROOT)
        en_path = '/' + str(rel.parent).strip('.') + ('/' if str(rel.parent) != '.' else '')
        en_path = en_path.replace('//', '/')
        doc = p.read_text()
        for en, arx in OVERRIDES.items(): doc = doc.replace(en, arx)
        doc = walk(doc, t, a)
        doc = doc.replace('<html lang="en">', '<html lang="ar" dir="rtl">', 1)
        doc = re.sub(r'<a class="lang-switch" href="[^"]*" hreflang="ar" lang="ar">عربي</a>',
                     f'<a class="lang-switch" href="{en_path}" hreflang="en" lang="en">English</a>', doc)
        doc = doc.replace('family=Barlow:', 'family=IBM+Plex+Sans+Arabic:wght@400;500;600&family=Barlow:', 1)
        doc = doc.replace('<script src="/assets/js/', '<script src="/assets/js/i18n-ar.js" defer></script><script src="/assets/js/', 1)
        out = AR_DIR / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(doc)

    data = json.load(open(ROOT / 'assets/data/products.json'))
    for p in data:
        for f in PRODUCT_FIELDS:
            if p.get(f): p[f] = tr(p[f].strip())
        for f in PRODUCT_LISTS:
            p[f] = [tr(x.strip()) for x in p.get(f) or []]
    json.dump(data, open(ROOT / 'assets/data/products.ar.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    js = {s: tr(s) for s in JS_STRINGS}
    (ROOT / 'assets/js/i18n-ar.js').write_text('window.CVS_T=' + json.dumps(js, ensure_ascii=False) + ';\n')
    print(f'ar pages: {len(pages())}, translations: {len(ar)}/{len(cat)}, missing: {len(miss)}')
    if miss:
        (I18N / 'missing.txt').write_text('\n'.join(sorted(miss)))


if __name__ == '__main__':
    {'extract': extract, 'build': build}[sys.argv[1]]()
