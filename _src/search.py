"""Site search: the /search/ page and the build-time index (search-index.json, search-index.ar.json).

Entry keys are kept short: t type, n title, u url, f subtitle, d display text, c codes, k aliases, x extra words, i image.
Types: p product, f product family, s service, c certification, d standard, j project, n news, g page.
"""
import json, re, html
from pathlib import Path
from urllib.parse import quote

import i18n

STOP = set('the and for with from that this are our its into can all any has have been was were their which while such also more most other than then them they these those will within when where what who your you not but per via each both only over under use used using well very may must out own same some upto about after before between during including through'.split())

ALIASES = [
    (r'combination fire', 'FSD combination fire smoke damper UL 555 UL 555S'),
    (r'^(?!.*fire).*smoke dampers?\b', 'SSD smoke damper UL 555S'),
    (r'fire dampers?$', 'FD FDD fire damper UL 555 curtain'),
    (r'dynamic fire', 'FDD dynamic'), (r'static fire', 'FD static'), (r'multi-blade', 'MB multi blade multiblade'),
    (r'\b3v\b', '3V'), (r'airfoil', 'AF aerofoil'), (r'true round', 'RD round circular'),
    (r'out-of-wall|out of wall', 'OW FA out of wall front access'),
    (r'corridor', 'CSD corridor smoke damper CR UL 555S'), (r'ceiling', 'C-RD ceiling radiation damper'),
    (r'vav', 'VAV CAV ATU air terminal unit variable air volume constant air volume box'),
    (r'life safety dampers', 'UL 555 UL 555S UL classified'),
    (r'silencer|attenuator', 'silencer attenuator acoustic noise SAFE4'),
    (r'fire-rated ductwork|fire-rated-ductwork|fire resisting', 'SAFE4 SAFE4i fire resisting ductwork BS 476 EN 1366 Certifire smoke extract'),
    (r'grease duct', 'NFPA 96 grease duct kitchen extract wrap'),
    (r'\bfans?\b', 'NOVENCO AMCA fan'), (r'smoke fans', 'EN 12101-3 smoke exhaust fan'), (r'jet fans', 'jet fan car park'),
    (r'tunnel', 'tunnel metro'), (r'atex', 'ATEX explosion proof hazardous'),
    (r'louver', 'AMCA louver weather'), (r'sand trap', 'STL sand trap'),
    (r'access doors?', 'AD access panel hatch'), (r'^hvac ductwork|rectangular ductwork|spiral', 'SMACNA DW144 DW/144 duct'),
    (r'control dampers|backdraft|pressure relief|rectangular dampers|round dampers', 'AMCA volume control damper VCD'),
    (r'industrial dampers', 'industrial isolation damper'),
]
ALIASES_AR = [(r'louver', 'لوفر لوفرات'), (r'damper', 'دامبر دامبرات خانق خانقات'), (r'\bfans?\b', 'مروحة فان'),
              (r'silencer|attenuator', 'سايلنسر'), (r'duct', 'دكت'), (r'access door', 'باب تفتيش'), (r'vav', 'في اي في')]
DOC_STOP = {'CVS', 'VAC', 'BMS', 'II', 'HVAC', 'MSDS', 'TDS', 'OB', 'EX', 'XT', 'E2', 'DGNB', 'PDF', 'IOM', 'UL'}

SERVICES = [
    ('Certified installation training', 'Certified installation training for our fire-rated products, so installations follow approved standards and industry best practices.',
     '/certifications/', 'training course installer installation fire rated certified', 'تدريب دورة تركيب معتمد'),
    ('Fire-rated installation & inspection', 'Installation of fire-resisting ductwork with inspection and certification by trained, civil defence approved inspectors on project completion.',
     '/products/non-coated-fire-rated-ductwork/', 'installation inspection civil defense defence approval site SAFE4', 'تركيب فحص الدفاع المدني'),
    ('Testing & certification', 'Independent testing and certification to UL, AMCA, BS, EN and NFPA standards for every product family.',
     '/certifications/', 'testing test lab fire test certificate approval UL AMCA', 'اختبار شهادة اعتماد'),
    ('Design & engineering support', 'Our team works with consultants, contractors and project stakeholders on product selection, specifications and submittals.',
     '/contact/', 'engineering design selection specification submittal consultant contractor technical support', 'تصميم هندسة دعم فني استشاري مقاول'),
    ('Local manufacturing', 'Manufacturing facilities in the UAE, Saudi Arabia, Qatar and Egypt, empowered by automation and smart technology.',
     '/infrastructure/', 'factory manufacturing production fabrication facility Sharjah Dammam Doha Minya', 'مصنع تصنيع إنتاج الشارقة الدمام الدوحة المنيا'),
    ('Technical documents & downloads', 'Brochures, data sheets, installation manuals and certificates for every product.',
     '/products/', 'brochure datasheet data sheet submittal manual pdf download catalogue catalog IOM', 'كتيب كتالوج دليل تحميل مستندات'),
    ('Request a quote', 'Send an enquiry to your nearest CVS office for pricing, lead times and project support.',
     '/contact/', 'quote quotation price pricing enquiry inquiry RFQ sales', 'عرض سعر استفسار مبيعات'),
    ('Product selection in the CVS Lab', 'Explore a building floor by floor and see which CVS products protect and ventilate each zone.',
     '/product-lab/', 'product lab selection selector configurator 3D building explorer application', 'اختيار مختبر مبنى مختبر المنتجات'),
]

SPEC_STANDARDS = [
    ('UL 555', 'Fire dampers', 'fire-dampers'), ('UL 555S', 'Smoke dampers', 'smoke-dampers'),
    ('BS 476-24', 'Fire resistance of ventilation ducts', 'non-coated-fire-rated-ductwork'),
    ('EN 1366-1', 'Fire resistance tests for ventilation ducts', 'non-coated-fire-rated-ductwork'),
    ('EN 1366-8', 'Smoke extraction ducts', 'non-coated-fire-rated-ductwork'),
    ('EN 12101-3', 'Powered smoke and heat exhaust ventilators', 'smoke-fans'),
    ('NFPA 90A', 'Air conditioning and ventilating systems', 'life-safety-dampers'),
    ('NFPA 96', 'Commercial kitchen ventilation and grease ducts', 'kitchen-exhaust-grease-duct-insulation'),
]
CERT_ALIASES = {'ul': 'UL 555 UL 555S Underwriters Laboratories UL classified', 'ulc': 'Underwriters Laboratories of Canada',
                'certifire': 'Exova Warringtonfire', 'mpa': 'MPA Braunschweig iBMB Germany', 'smacna': 'SMACNA DW144 DW/144'}

LABELS = ['Product', 'Product family', 'Service', 'Certification', 'Standard', 'Project', 'News', 'Page',
          'Products', 'Product families', 'Services', 'Certifications', 'Standards', 'Projects', 'Pages',
          'All', 'Popular searches', 'Popular product families', 'Quick links',
          '{n} result for “{q}”', '{n} results for “{q}”', 'No results for “{q}”', 'See all results for “{q}”',
          'Check the spelling, try a model code such as FSD-3V-211, or start from a popular search.',
          'Type to search products, model codes, services, certifications, projects and news.',
          'Search is unavailable right now. Please try again.', 'Loading…', 'Close search', 'Search results',
          'to navigate', 'to open', 'to close', 'Show more', 'codes', 'Search',
          'Fire dampers', 'Louvers', 'Smoke fans', 'Installation training', 'Search with product code or name']
i18n.JS_STRINGS.extend(s for s in LABELS if s not in i18n.JS_STRINGS)


def page(g):
    I, layout, page_hero = g['I'], g['layout'], g['page_hero']
    body = f'''{page_hero('Search', 'Search', 'Search any product, model code, service, certification, project or news story.', [('/', 'Home'), (None, 'Search')])}
<section class="srp" id="srp"><div class="wrap">
  <form class="srp-form" role="search" action="/search/" onsubmit="return false">
    <label class="search srp-in"><span class="sr-only">Search the site</span>{I("search")}<input id="srp-q" name="q" type="search" placeholder="Search with product code or name" autocomplete="off" spellcheck="false" enterkeyhint="search" aria-controls="srp-results"></label>
  </form>
  <div class="chips srp-types" id="srp-types" role="toolbar" aria-label="Filter results by type"></div>
  <p class="srp-meta" id="srp-meta" aria-live="polite"></p>
  <div class="srp-list" id="srp-results"></div>
</div></section>'''
    layout('/search/', 'Search | Central Ventilation Systems', 'Search products, model codes, services, certifications, projects and news from Central Ventilation Systems.', body, '/search/')


def clip(s, n=180):
    s = re.sub(r'\s+', ' ', s or '').strip()
    if len(s) <= n: return s
    return s[:n].rsplit(' ', 1)[0].rstrip(',;:–-.') + '…'


def digest(texts, skip='', n=60):
    seen, out = set(re.findall(r'\w+', skip.lower())), []
    for t in texts:
        for w in re.findall(r'[^\W_]{3,}', (t or '').lower()):
            if w in seen or w in STOP or w.isdigit(): continue
            seen.add(w); out.append(w)
            if len(out) >= n: return ' '.join(out)
    return ' '.join(out)


def doc_codes(p):
    out = []
    for grp in p['docs']:
        for d in grp['items']:
            for tok in re.findall(r'[A-Z0-9][A-Z0-9()\-/.]*[A-Z0-9)]', d['name']):
                tok = tok.strip('-/.')
                if tok.count('(') > tok.count(')'): tok += ')'
                if not re.search(r'[A-Z]', tok) or tok in DOC_STOP or len(tok) < 2: continue
                if not re.search(r'[\d-]', tok) and len(tok) < 3: continue
                parts = tok.split('-')
                out.extend(parts if len(parts) > 1 and all(re.fullmatch(r'[A-Z]{3}', x) for x in parts) else [tok])
    return out


def aliases(p):
    s = p['name'].lower()
    return ' '.join(a for rx, a in ALIASES if re.search(rx, s))


def entries(g):
    P, BY, cut, img, FAM_COLOR = g['P'], g['BY'], g['cut'], g['img'], g['FAM_COLOR']
    out = []
    for p in P:
        codes = list(dict.fromkeys([m.strip() for m in p['models'] if m.strip()] + doc_codes(p)))
        par = BY.get(p['parent'])
        out.append(dict(t='f' if p['children'] else 'p', n=p['name'], u=f"/products/{p['slug']}/", f=par['name'] if par else p['family'],
                        d=p['teaser'] or (p['desc'][0] if p['desc'] else ''), c=codes, k=aliases(p) + (' ' + p['family'] if par else ''),
                        k_ar=' '.join(a for rx, a in ALIASES_AR if re.search(rx, p['name'].lower())),
                        x=[*p['desc'], *p['bullets']], i=cut(p['image'])))
    for fam in FAM_COLOR:
        if any(x['name'] == fam for x in P): continue
        lead = next(x for x in P if x['family'] == fam and not x['parent'])
        names = [x['name'] for x in P if x['family'] == fam and not x['parent']]
        out.append(dict(t='f', n=fam, u='/products/?fam=' + fam, f='Products', d='', dl=names, c=[], k='', x=[], i=cut(lead['image']), fam=fam))
    for title, text, url, kw, kw_ar in SERVICES:
        out.append(dict(t='s', n=title, u=url, f='', d=text, c=[], k=kw, k_ar=kw_ar, x=[]))
    cp = g['CERT_PRODUCTS']
    for key, name, logo, desc in g['CERT_BODIES']:
        fams = [BY[s]['name'] for _, _, s, tags in cp if key in tags]
        out.append(dict(t='c', n=name, u='/certifications/', f='Certification body', d=desc, c=[], k=CERT_ALIASES.get(key, ''), x=fams,
                        i=f'/assets/img/cert/{logo}' if logo else ''))
    for code, name, desc in g['STANDARDS']:
        out.append(dict(t='d', n=name, u='/certifications/', f=code, d=desc, c=[code], k='', x=[]))
    for code, what, slug in SPEC_STANDARDS:
        out.append(dict(t='d', n=code, u=f'/products/{slug}/' if slug in BY else '/certifications/', f=what, d=BY[slug]['name'] if slug in BY else '', c=[code], k='', x=[]))
    for n in g['PROJECT_NAMES']:
        out.append(dict(t='j', n=n, u='/projects/', f='Iconic project', d='', c=[], k='', x=[], i=g['PROJECT_IMG'].get(n, '')))
    cname = dict(g['MEDIA_CATS'])
    for it in g['news_items']():
        title = g['tidy'](it['title'])
        out.append(dict(t='n', n=title, u='/media/', f=cname[g['media_cat'](it['title'])], d=g['tidy'](it['text'][0]) if it['text'] else '',
                        c=[], k='', x=[g['tidy'](t) for t in it['text'][1:]], i=it['img']))
    pages = [
        ('Home', '/', 'Certified air distribution, air control, and passive fire protection solutions. Family-owned, with over 25 years of industry experience.', 'CVS Central Ventilation Systems', '/assets/img/hero-airflow-1280.webp'),
        ('Products', '/products/', 'Certified air distribution, air control and passive fire protection products: fire-rated ductwork, UL classified life safety dampers, NOVENCO fans, louvers, sound attenuators, VAV boxes and access doors.', 'catalogue range', ''),
        ('CVS Lab', '/product-lab/', 'Explore a building floor by floor and see which CVS products protect and ventilate each zone.', 'product lab 3D interactive building explorer', ''),
        ('About', '/about/', g['paras_after']('about-us', 'Who we are & What we Do')[0], 'company vision mission history', '/assets/img/hero-about-2.webp'),
        ('Projects', '/projects/', g['paras_after']('projects', 'Partnering in Creating Landmarks')[0], 'references landmarks portfolio', '/assets/img/hero-projects.webp'),
        ('Certifications', '/certifications/', g['paras_after']('certifications', 'Certifications and Quality Assurance')[0], 'quality assurance approvals', '/assets/img/hero-certifications-2.webp'),
        ('Infrastructure', '/infrastructure/', 'We work closely with consultants, contractors, and project stakeholders to achieve demanding performance objectives while delivering reliable HVAC and passive fire protection solutions that meet the highest industry standards.', 'factories facilities manufacturing', '/assets/img/hero-infrastructure-2.webp'),
        ('Media', '/media/', 'News, awards and events from Central Ventilation Systems.', 'news press awards events', '/assets/img/hero-media.webp'),
        ('Careers', '/careers/', g['paras_after']('careers', 'Over 25 Years of Understanding the HVAC Industry')[0], 'jobs vacancies hiring work', '/assets/img/career.webp'),
        ('Contact', '/contact/', 'To learn more about our products and solutions or to discuss your project requirements, please contact your nearest branch. Our team is ready to provide expert guidance and tailored solutions.',
         'contact address phone email location branch office Sharjah Dubai UAE Saudi Arabia Dammam Qatar Doha Egypt Oman Kuwait Bahrain', ''),
    ]
    kw_ar = {'/contact/': 'عنوان هاتف بريد فرع مكتب الإمارات السعودية قطر مصر عمان الكويت البحرين', '/careers/': 'وظائف توظيف عمل'}
    for title, url, text, kw, im in pages:
        out.append(dict(t='g', n=title, u=url, f='', d=text, c=[], k=kw, k_ar=kw_ar.get(url, ''), x=[], i=im))
    return out


def build_index(g):
    root = g['ROOT']
    ar = i18n.load_ar()
    miss = set()

    def tr(s):
        s = html.unescape(s or '').strip()
        if not s: return s
        k = i18n.key(s)
        if k in ar: return ar[k].replace('→', '←')
        if i18n.wanted(s): miss.add(s)
        return s

    src = entries(g)
    for lang in ('en', 'ar'):
        T = tr if lang == 'ar' else (lambda s: html.unescape(s or '').strip())
        pre = '/ar' if lang == 'ar' else ''
        rows = []
        for x in src:
            n, f, d = T(x['n']), T(x['f']), T(x['d']) or ('، ' if lang == 'ar' else ', ').join(T(s) for s in x.get('dl', []))
            u = x['u']
            if 'fam' in x: u = '/products/?fam=' + quote(T(x['fam']))
            k = ' '.join(filter(None, [x['k'], x.get('k_ar', '') if lang == 'ar' else '', x['n'] if lang == 'ar' else '']))
            r = {'t': x['t'], 'n': n, 'u': pre + u}
            if f: r['f'] = f
            if d: r['d'] = clip(d)
            if x['c']: r['c'] = x['c']
            if k.strip(): r['k'] = k.strip()
            words = digest([d[180:], *[T(t) for t in x['x']]], skip=n + ' ' + clip(d))
            if words: r['x'] = words
            if x.get('i'): r['i'] = x['i']
            rows.append(r)
        name = 'search-index.ar.json' if lang == 'ar' else 'search-index.json'
        (root / 'assets' / 'data' / name).write_text(json.dumps(rows, ensure_ascii=False, separators=(',', ':')))
    counts = {}
    for x in src: counts[x['t']] = counts.get(x['t'], 0) + 1
    print('search index:', len(src), 'entries', counts, 'ar missing:', len(miss))
    report = Path(i18n.I18N) / 'missing-search.txt'
    if miss: report.write_text('\n'.join(sorted(miss)))
    elif report.exists(): report.unlink()
