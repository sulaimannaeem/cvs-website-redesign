import json, re, html
from urllib.parse import urljoin

c = json.load(open('content.json'))
BASE = 'https://cvshvac.com/'

# (slug, name, source page key, children)
TREE = [
  ('hvac-ductwork', 'HVAC Ductwork', 'products__hvac-ductwork', [
    ('rectangular-ductwork', 'Rectangular Ductwork', 'hvac-ductwork__rectangular-ductwork'),
    ('spiral-round-seamed-ductwork', 'Spiral & Round Seamed Ductwork', 'hvac-ductwork__spiral-round-seamed-ductwork'),
  ]),
  ('non-coated-fire-rated-ductwork', 'Non-Coated Fire-Rated Ductwork', 'products__non-coated-fire-rated-ductwork', []),
  ('kitchen-exhaust-grease-duct-insulation', 'Kitchen Exhaust Grease Duct Insulation', 'products__kitchen-exhaust-grease-duct-insulation', []),
  ('fans', 'Fans', 'products__fans', [
    ('axial-fans', 'Axial Fans', 'fans__axial-fans'),
    ('smoke-fans', 'Smoke Fans', 'fans__smoke-fans'),
    ('centrifugal-fans', 'Centrifugal Fans', 'fans__centrifugal-fans'),
    ('car-park-jet-fans', 'Car Park Jet Fans', 'fans__car-park-jet-fans'),
    ('tunnel-ventilation-fans', 'Tunnel Ventilation Fans', 'fans__tunnel-ventilation-fans'),
    ('atex-ex', 'ATEX & EX', 'fans__atex-ex'),
  ]),
  ('life-safety-dampers', 'Life Safety Dampers', 'products__life-safety-dampers', [
    ('fire-dampers', 'Fire Dampers', 'life-safety-dampers__fire-dampers'),
    ('dynamic-fire-dampers', 'Dynamic Fire Dampers', 'life-safety-dampers__dynamic-fire-dampers'),
    ('static-fire-dampers', 'Static Fire Dampers', 'life-safety-dampers__static-fire-dampers'),
    ('multi-blade-fire-dampers', 'Multi-blade Fire Dampers', 'life-safety-dampers__multi-blade-fire-dampers'),
    ('smoke-dampers', 'Smoke Dampers', 'life-safety-dampers__smoke-dampers'),
    ('3v-blade-smoke-dampers', '3V Blade Smoke Dampers', 'life-safety-dampers__3v-blade-smoke-dampers'),
    ('airfoil-blade-smoke-dampers', 'Airfoil Blade Smoke Dampers', 'life-safety-dampers__airfoil-blade-smoke-dampers'),
    ('out-of-wall-front-access-smoke-dampers', 'Out of Wall & Front Access Smoke Dampers', 'life-safety-dampers__out-of-wall-front-access-smoke-dampers'),
    ('true-round-smoke-dampers', 'True Round Smoke Dampers', 'life-safety-dampers__true-round-smoke-dampers'),
    ('combination-fire-smoke-dampers', 'Combination Fire & Smoke Dampers', 'life-safety-dampers__combination-fire-smoke-dampers'),
    ('3v-blade-combination-fire-smoke-dampers', '3V Blade Combination Fire & Smoke Dampers', 'life-safety-dampers__3v-blade-combination-fire-smoke-dampers'),
    ('airfoil-blade-combination-fire-smoke-dampers', 'Airfoil Blade Combination Fire & Smoke Dampers', 'life-safety-dampers__airfoil-blade-combination-fire-smoke-dampers'),
    ('out-of-wall-front-access-combination-fire-smoke-dampers', 'Out of Wall & Front Access Combination Fire & Smoke Dampers', 'life-safety-dampers__out-of-wall-front-access-combination-fire-smoke-dampers'),
    ('true-round-combination-fire-smoke-dampers', 'True Round Combination Fire & Smoke Dampers', 'life-safety-dampers__true-round-combination-fire-smoke-dampers'),
    ('corridor-dampers', 'Corridor Dampers', 'life-safety-dampers__corridor-dampers'),
    ('ceiling-dampers', 'Ceiling Dampers', 'life-safety-dampers__ceiling-dampers'),
  ]),
  ('corridor-smoke-management-system-dampers', 'Corridor Smoke Management System Dampers', 'products__corridor-smoke-management-system-dampers', [
    ('out-of-wall-and-front-access-dampers', 'Out of Wall and Front Access Dampers', 'life-safety-dampers__out-of-wall-and-front-access-dampers'),
  ]),
  ('commercial-control-dampers', 'Commercial Control Dampers', 'products__commercial-control-dampers', [
    ('rectangular-dampers', 'Rectangular Dampers', 'commercial-control-dampers__rectangular-dampers'),
    ('round-dampers', 'Round Dampers', 'commercial-control-dampers__round-dampers'),
    ('backdraft-dampers', 'Backdraft Dampers', 'commercial-control-dampers__backdraft-dampers'),
    ('pressure-relief-dampers', 'Pressure Relief Dampers', 'commercial-control-dampers__pressure-relief-dampers'),
  ]),
  ('industrial-dampers', 'Industrial Dampers', 'products__industrial-dampers', []),
  ('tunnel-dampers', 'Tunnel Dampers', 'products__tunnel-dampers', []),
  ('sound-attenuators', 'Sound Attenuators', 'products__sound-attenuators-central-ventilation-systems', [
    ('rectangular-silencer', 'Rectangular Silencer', 'sound-attenuators__rectangular-silencer'),
    ('round-silencer', 'Round Silencer', 'sound-attenuators__round-silencer'),
  ]),
  ('louvers', 'Louvers', 'products__louvers', [
    ('sand-trap-louvers', 'Sand Trap Louvers', 'louvers__sand-trap-louvers'),
    ('fixed-louvers', 'Fixed Louvers', 'louvers__fixed-louvers'),
    ('acoustical-louvers', 'Acoustical Louvers', 'louvers__acoustical-louvers'),
    ('adjustable-louvers', 'Adjustable Louvers', 'louvers__adjustable-louvers'),
    ('combination-louvers', 'Combination Louvers', 'louvers__combination-louvers'),
    ('wind-driven-rain-louvers', 'Wind-driven Rain Louvers', 'louvers__wind-driven-rain-louvers'),
  ]),
  ('vav-boxes', 'Air Terminal Units (ATU) / VAV Boxes', 'products__air-terminal-units-atu-vav-boxes', [
    ('pressure-independent-vav-cav-boxes', 'Pressure Independent VAV/CAV Boxes', 'vav-cav-box__pressure-independent-vav-cav-boxes'),
    ('bypass-vav-cav-boxes', 'Bypass VAV/CAV Boxes', 'vav-cav-box__bypass-vav-cav-boxes'),
  ]),
  ('access-doors', 'Access Doors', 'products__access-doors', [
    ('square-rectangular-access-doors', 'Square & Rectangle Access Doors', 'access-doors__square-rectangular-access-doors'),
    ('round-access-doors', 'Round Access Doors', 'access-doors__round-access-doors'),
    ('fire-rated-access-doors', 'Fire-rated Access Doors', 'access-doors__fire-rated-access-doors'),
  ]),
]

# Family grouping for the explorer
FAMILY = {
  'hvac-ductwork': 'Air Distribution', 'non-coated-fire-rated-ductwork': 'Passive Fire Protection',
  'kitchen-exhaust-grease-duct-insulation': 'Passive Fire Protection', 'fans': 'Fans & Air Movement',
  'life-safety-dampers': 'Life Safety Dampers', 'corridor-smoke-management-system-dampers': 'Life Safety Dampers',
  'commercial-control-dampers': 'Air Control', 'industrial-dampers': 'Air Control', 'tunnel-dampers': 'Air Control',
  'sound-attenuators': 'Acoustics & Louvers', 'louvers': 'Acoustics & Louvers', 'vav-boxes': 'Air Distribution',
  'access-doors': 'Air Distribution',
}

# Where each product is used (drives the building explorer + application filter)
APPS = {
  'rectangular-ductwork': ['buildings', 'datacentres'], 'spiral-round-seamed-ductwork': ['buildings', 'datacentres'],
  'hvac-ductwork': ['buildings', 'datacentres'],
  'non-coated-fire-rated-ductwork': ['smoke', 'kitchen', 'carparks', 'buildings'],
  'kitchen-exhaust-grease-duct-insulation': ['kitchen', 'smoke'],
  'fans': ['smoke', 'carparks', 'tunnels', 'buildings', 'industrial'], 'axial-fans': ['buildings', 'datacentres', 'tunnels', 'smoke'],
  'smoke-fans': ['smoke', 'carparks'], 'centrifugal-fans': ['buildings', 'kitchen', 'industrial'],
  'car-park-jet-fans': ['carparks', 'smoke'], 'tunnel-ventilation-fans': ['tunnels', 'smoke'], 'atex-ex': ['industrial'],
  'corridor-smoke-management-system-dampers': ['smoke', 'buildings'], 'out-of-wall-and-front-access-dampers': ['smoke', 'buildings'],
  'commercial-control-dampers': ['buildings', 'datacentres'], 'rectangular-dampers': ['buildings', 'datacentres'],
  'round-dampers': ['buildings'], 'backdraft-dampers': ['buildings', 'industrial'], 'pressure-relief-dampers': ['smoke', 'buildings'],
  'industrial-dampers': ['industrial', 'tunnels'], 'tunnel-dampers': ['tunnels', 'industrial'],
  'sound-attenuators': ['buildings', 'datacentres'], 'rectangular-silencer': ['buildings', 'datacentres'], 'round-silencer': ['buildings'],
  'louvers': ['buildings', 'datacentres', 'carparks'], 'vav-boxes': ['buildings'],
  'pressure-independent-vav-cav-boxes': ['buildings'], 'bypass-vav-cav-boxes': ['buildings'],
  'access-doors': ['buildings', 'kitchen'], 'fire-rated-access-doors': ['kitchen', 'smoke', 'buildings'],
}
for slug, *_ in [x for p in TREE for x in p[3]]:
    if slug not in APPS:
        if 'louver' in slug: APPS[slug] = ['buildings', 'datacentres', 'carparks']
        elif 'access-door' in slug: APPS[slug] = ['buildings', 'kitchen']
        elif 'damper' in slug: APPS[slug] = ['smoke', 'buildings', 'datacentres']
APPS.setdefault('life-safety-dampers', ['smoke', 'buildings', 'datacentres'])

GROUPS = {'Submittals', 'Info/Brochures', 'Info/ Brochures', 'Installation', 'Specifications', 'Performance Data',
          'Catalogues', 'Installation Manuals', 'References', 'Data Sheets', 'Accessories', 'DGNB', 'EPD', 'Product Brochure'}
ICONS = ('pdf-icons', 'word-file-icons', 'excel')
BRAND_LOGOS = ('safe4', 'novenco', 'unifrax', 'ruskin', 'tamco', 'logo', 'damper-series')

ALL_NAMES = {p[1] for p in TREE} | {x[1] for p in TREE for x in p[3]}


def fix_url(u):
    u = html.unescape(u)
    u = re.sub(r'(?<!:)//+', '/', u)
    if u.startswith('/Products'): u = '/wp-content' + u
    if u.startswith('/') and not u.startswith('/wp-content'): u = '/wp-content/Products' + u
    return urljoin(BASE, u)


def name_from_url(u):
    n = u.rsplit('/', 1)[-1].rsplit('.', 1)[0].replace('-', ' ').replace('&', ' & ')
    return re.sub(r'\s+', ' ', n).strip().title()


def parse_product(key):
    b = c[key]['blocks']
    i = next(j for j, x in enumerate(b) if x['t'] == 'h1')
    title = b[i]['v']
    imgs = [x['v'] for x in b[i + 1:i + 4] if x['t'] == 'img']
    brand = next((u for u in imgs if any(k in u.lower().rsplit('/', 1)[-1] for k in BRAND_LOGOS) or u.lower().rsplit('/', 1)[-1] in ('cvs.jpg', 'cvs-louver-series.jpg')), None)
    image = next((u for u in imgs if u != brand), None)
    try:
        end = next(j for j, x in enumerate(b) if x['t'] == 'h2' and x['v'] == 'Related Products')
    except StopIteration:
        end = len(b)
    body = b[i + 1:end]
    desc, bullets, docs = [], [], []
    grp, last_item = None, None
    mode = 'desc'
    for k, x in enumerate(body):
        t, v = x['t'], x['v']
        if t == 'img':
            if any(s in v for s in ICONS): mode = 'docs'
            continue
        if t == 'h3' and v == 'Product Information':
            continue
        if t == 'h3' and (v in GROUPS):
            mode = 'docs'; grp = {'group': v.replace('Info/ ', 'Info/').replace('Info/Brochures', 'Info & Brochures'), 'items': []}
            docs.append(grp); last_item = None; continue
        if t == 'h3' and v in ALL_NAMES and mode == 'docs':
            break  # child-product listing on category pages
        if mode == 'desc' and t in ('p', 'h4', 'h5'):
            desc.append(v); continue
        if mode == 'desc' and t == 'li':
            bullets.append(v); continue
        if mode == 'desc' and t == 'h3':
            mode = 'docs'
        if mode == 'docs':
            if grp is None:
                grp = {'group': 'Documents', 'items': []}; docs.append(grp)
            if t == 'h3':
                last_item = {'name': v, 'url': None}; grp['items'].append(last_item)
            elif t == 'pdf':
                u = fix_url(v)
                if last_item and last_item['url'] is None:
                    last_item['url'] = u
                else:
                    last_item = {'name': name_from_url(u), 'url': u}; grp['items'].append(last_item)
    for g in docs:
        g['items'] = [it for it in g['items'] if it['url']]
    docs = [g for g in docs if g['items']]
    # merge duplicated groups
    merged = {}
    for g in docs:
        merged.setdefault(g['group'], []).extend(g['items'])
    docs = [{'group': k, 'items': v} for k, v in merged.items()]
    related = [x['v'] for x in b[end:] if x['t'] == 'h3']
    return dict(title=title, brand=brand, image=image, desc=desc, bullets=bullets, docs=docs, related=related)


products = []
for slug, name, key, kids in TREE:
    p = parse_product(key)
    p.update(slug=slug, name=name, parent=None, family=FAMILY[slug], apps=APPS.get(slug, ['buildings']),
             children=[k[0] for k in kids])
    products.append(p)
    for cs, cn, ck in kids:
        q = parse_product(ck)
        q.update(slug=cs, name=cn, parent=slug, family=FAMILY[slug], apps=APPS.get(cs, ['buildings']), children=[])
        products.append(q)

# category teaser text from /products page
pb = c['products']['blocks']
teaser = {}
for j, x in enumerate(pb):
    if x['t'] == 'h2':
        nx = pb[j + 1] if j + 1 < len(pb) else None
        img = pb[j - 1]['v'] if pb[j - 1]['t'] == 'img' else None
        if nx and nx['t'] == 'p': teaser[x['v']] = {'text': nx['v'], 'img': img}
for p in products:
    if p['name'] in teaser:
        p['teaser'] = teaser[p['name']]['text']; p['cat_image'] = teaser[p['name']]['img']
    else:
        p['teaser'] = p['desc'][0] if p['desc'] else ''
    if not p['image'] and p.get('cat_image'): p['image'] = p['cat_image']
    p['doc_count'] = sum(len(g['items']) for g in p['docs'])

json.dump(products, open('products.json', 'w'), indent=1, ensure_ascii=False)
for p in products:
    print(f"{p['slug'][:45]:45} img={'Y' if p['image'] else '-'} brand={(p['brand'] or '-').rsplit('/',1)[-1]:14} desc={len(p['desc'])} bul={len(p['bullets'])} docs={p['doc_count']} groups={[g['group'] for g in p['docs']]}")

# fallback descriptions from parent
by = {p['slug']: p for p in products}
for p in products:
    if not p['desc'] and p['parent']:
        par = by[p['parent']]
        p['desc'] = [par.get('teaser') or (par['desc'][0] if par['desc'] else '')]
    if not p['desc']:
        p['desc'] = [p['teaser']] if p.get('teaser') else []
    if not p['teaser']: p['teaser'] = p['desc'][0] if p['desc'] else ''
    sub = next((g for g in p['docs'] if g['group'] == 'Submittals'), None)
    models = []
    if sub:
        for it in sub['items']:
            m = re.split(r'\s+[–-]\s+', it['name'], 1)
            if len(m) == 2 and len(m[0]) <= 22 and m[0] not in models: models.append(m[0])
    p['models'] = models
json.dump(products, open('products.json', 'w'), indent=1, ensure_ascii=False)
print('models sample', [(p['slug'], p['models'][:6]) for p in products if p['models']][:5])
