"""Guided product selector data.

    python3 _src/selector.py families   -> regenerate _src/selector/families/*.json from the sources below
    build(ROOT)                         -> emit site/assets/data/selector.json + selector.ar.json (called by build_site.py)

Sources (only real data):
  * _src/selector/reference/*.json  - catalogue extracted from the CVS Product Selection Tool (louvers, dampers)
  * _src/products.json              - product names, model codes, submittal titles (which encode blade, rating, class...)
  * product descriptions (materials, standards, ranges) quoted in each family's `src` notes
  * _src/selector/mined/facts.json  - attributes read from CVS datasheet PDFs (only facts explicitly stated)
Each family file lists its ordered steps, option order, and items with attribute groups.
An item matches when, for every group, at least one row agrees with all selected values of that group's keys.
"""
import json, re, hashlib, sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
SEL = SRC / 'selector'
FAM_DIR = SEL / 'families'
P = json.load(open(SRC / 'products.json'))
BY = {p['slug']: p for p in P}
REF_D = json.load(open(SEL / 'reference' / 'dampers.json'))
REF_L = json.load(open(SEL / 'reference' / 'louvers.json'))
FACTS = json.load(open(SEL / 'mined' / 'facts.json')) if (SEL / 'mined' / 'facts.json').exists() else {}


def cut(slug):
    stem = BY[slug]['image'].rsplit('/', 1)[-1].rsplit('.', 1)[0]
    return f'/assets/img/cut/{stem}.webp'


def submittals(slug):
    out = []
    for g in BY[slug]['docs']:
        if g['group'] in ('Submittals', 'Data Sheets'):
            out += g['items']
    return out


def doc_for(slug, *tokens):
    """First submittal of `slug` whose title starts with one of the model tokens."""
    for tok in tokens:
        for d in submittals(slug):
            head = re.split(r'\s+[–-]\s*', d['name'], 1)[0].strip()
            if head == tok or tok in [x.strip() for x in re.split(r'&|,', head)]:
                return d['url']
    return None


def title_for(slug, *tokens):
    for tok in tokens:
        for d in submittals(slug):
            head = re.split(r'\s+[–-]\s*', d['name'], 1)[0].strip()
            if head == tok or tok in [x.strip() for x in re.split(r'&|,', head)]:
                return d['name']
    return None


def item(code, slug, attrs, groups=(), size=None, specs=(), doc=None, title=None, note=None):
    g = [[[k], [[v] for v in (vals if isinstance(vals, list) else [vals])]] for k, vals in attrs.items() if vals not in (None, [], '')]
    g += [list(x) for x in groups]
    it = {'c': code, 's': slug, 'g': g}
    if size: it['size'] = size
    if specs: it['sp'] = [list(x) for x in specs]
    d = doc or doc_for(slug, code)
    if d: it['doc'] = d
    t = title or title_for(slug, code)
    if t: it['t'] = t
    if note: it['note'] = note
    return it


def fam(fid, name, line, image, slugs, steps, items, src, gaps):
    return {'id': fid, 'name': name, 'line': line, 'img': image, 'slugs': slugs, 'steps': steps, 'items': items, 'src': src, 'gaps': gaps}


def step(k, label, opts=None, adv=False, hint=None, kind='opt', unit=None):
    s = {'k': k, 'label': label, 'kind': kind}
    if opts: s['opts'] = opts
    if adv: s['adv'] = True
    if hint: s['hint'] = hint
    if unit: s['unit'] = unit
    return s


def lim(key):
    l = REF_D['damper_limits'][key]
    return {'w': [l['min_width'], l['max_width']], 'h': [l['min_height'], l['max_height']]}


HOURS = {'1.5 HR': '1.5 h', '3.0 HR': '3 h'}
LINK = {'165F': '165°F (74°C)', '212F': '212°F (100°C)', '250F': '250°F (121°C)', '350F': '350°F (177°C)', 'PFL': 'PFL',
        'Standard 165F (74C)': '165°F (74°C)', 'High Temperature 212F (100C)': '212°F (100°C)'}
MAT = {'GI': 'Galvanised steel', 'SS304L': 'Stainless steel 304L', 'SS316L': 'Stainless steel 316L', 'MS': 'Mild steel', 'AL': 'Aluminium',
       'EAL': 'Extruded aluminium', 'Aluminium': 'Formed aluminium'}
FAIL = {'Fail Close': 'Fail closed', 'Fail Open': 'Fail open'}


# ------------------------------------------------------------------ life safety dampers
def life_safety():
    rows = REF_D['damper_construction']
    items = []
    lsd_types = {'fire_static', 'fire_dynamic', 'multiblade_fd', 'motorized_fd', 'mfsd', 'smoke'}

    def slug_of(c):
        code, f = c['code'], c['family']
        if f in ('fire_static',): return 'static-fire-dampers'
        if f in ('fire_dynamic',): return 'dynamic-fire-dampers'
        if f in ('multiblade_fd', 'motorized_fd'): return 'multi-blade-fire-dampers'
        if f == 'smoke':
            if '-OW-' in code or '-FA-' in code: return 'out-of-wall-front-access-smoke-dampers'
            return '3v-blade-smoke-dampers' if '3V' in code else 'airfoil-blade-smoke-dampers'
        if '-OW-' in code or '-FA-' in code: return 'out-of-wall-front-access-combination-fire-smoke-dampers'
        return '3v-blade-combination-fire-smoke-dampers' if '3V' in code else 'airfoil-blade-combination-fire-smoke-dampers'

    def doc_slug(c, s):
        # out-of-wall/front-access pages carry no submittals; the blade pages do
        if s.startswith('out-of-wall'):
            if c['family'] == 'smoke': return '3v-blade-smoke-dampers' if '3V' in c['code'] else 'airfoil-blade-smoke-dampers'
            return '3v-blade-combination-fire-smoke-dampers' if '3V' in c['code'] else 'airfoil-blade-combination-fire-smoke-dampers'
        return s

    def base_model(code):
        # curtain styles: FD-SL-OW-A -> FD-SL-OW, FD-A-I -> FD, FD-C-S/R -> FD
        m = re.match(r'^(FDD?)(-SL)?-(?:([ABC])(?:-S/R)?)(-I)?(-OW)?$', code)
        if m: return m.group(1) + (m.group(2) or '') + (m.group(5) or ''), m.group(3)
        m = re.match(r'^(FDD?)(-SL)?(-OW)-([ABC])$', code)
        if m: return m.group(1) + (m.group(2) or '') + m.group(3), m.group(4)
        return code, None

    for c in rows:
        if c['family'] not in lsd_types: continue
        f, code, ex = c['family'], c['code'], c.get('extras') or {}
        s = slug_of(c)
        base, style = base_model(code)
        func = {'mfsd': 'Combination fire & smoke damper', 'smoke': 'Smoke damper'}.get(f, 'Fire damper')
        blade = {'Standard': 'Curtain'}.get(c['blades'][0], c['blades'][0])
        if f in ('fire_static', 'fire_dynamic'): op = 'Fusible link'
        elif f == 'multiblade_fd': op = 'Manual quadrant'
        elif 'AFM' in code: op = 'Modulating'
        else: op = 'Motorised'
        install = 'Out-of-wall' if '-OW' in code else 'Front access' if '-FA' in code else 'In-wall'
        links = [LINK[x] for x in ex.get('link_temperature', []) + ex.get('fusible_link', [])]
        attrs = {
            'func': func,
            'sys': ('Dynamic' if code.startswith('FDD') else 'Static') if func == 'Fire damper' else None,
            'blade': blade,
            'install': install,
            'fire': [HOURS[x] for x in ex.get('ul_hour', [])],
            'leak': ex.get('leakage_class', []),
            'temp': [x + '°F' for x in ex.get('class_temperature', [])],
            'op': op,
            'link': links,
            'blades_op': c['operations'],
            'act': c['actuators'],
            'power': ex.get('actuator_power', []),
            'fail': [FAIL[x] for x in ex.get('operation_type', [])],
            'mount': ex.get('mounting', []),
            'frame': c['frame'] if c['frame'] != 'Standard Double T' else 'Standard double-T',
            'style': ('Style ' + style) if style else None,
            'mat': [MAT[m] for m in c['frame_materials']],
        }
        ds = doc_slug(c, s)
        toks = [base, base.replace('-SL', '')] if f in ('fire_static', 'fire_dynamic') else [code]
        items.append(item(code, s, attrs, size=lim(f), doc=doc_for(ds, *toks), title=title_for(ds, *toks)))

    # models listed on the site but not in the selection tool: attributes from submittal titles
    def t(slug, code, **a):
        return item(code, slug, a)
    items += [
        t('static-fire-dampers', 'FD-USL', func='Fire damper', sys='Static', blade='Curtain', install='In-wall', op='Fusible link', frame='Ultra-slimline'),
        t('static-fire-dampers', 'FD-RD', func='Fire damper', sys='Static', blade='True round', op='Fusible link'),
        t('dynamic-fire-dampers', 'FDD-RD', func='Fire damper', sys='Dynamic', blade='True round', op='Fusible link'),
        t('true-round-smoke-dampers', 'SSD-RD-201', func='Smoke damper', blade='True round', leak='Class I', op='Motorised'),
        t('true-round-smoke-dampers', 'SSD-RD-202', func='Smoke damper', blade='True round', leak='Class II', op='Motorised'),
        t('true-round-combination-fire-smoke-dampers', 'FSD-RD-211', func='Combination fire & smoke damper', blade='True round', fire='1.5 h', leak='Class I', op='Motorised'),
        t('true-round-combination-fire-smoke-dampers', 'FSD-RD-212', func='Combination fire & smoke damper', blade='True round', fire='1.5 h', leak='Class II', op='Motorised'),
        t('corridor-dampers', 'FSD-3V-CR-211', func='Corridor damper', blade='3V', install='In-wall', fire='1 h', leak='Class I', temp='350°F', op='Motorised'),
        t('corridor-dampers', 'FSD-3V-CR-212', func='Corridor damper', blade='3V', install='In-wall', fire='1 h', leak='Class II', temp='350°F', op='Motorised'),
        t('3v-blade-combination-fire-smoke-dampers', 'FSD-3V-CR-231', func='Corridor damper', blade='3V', fire='3 h', leak='Class I', op='Motorised'),
        t('3v-blade-combination-fire-smoke-dampers', 'FSD-3V-CR-232', func='Corridor damper', blade='3V', fire='3 h', leak='Class II', op='Motorised'),
    ]
    for it in items:
        if it['c'] in ('SSD-RD-201', 'SSD-RD-202', 'FSD-RD-211', 'FSD-RD-212', 'FSD-3V-CR-211', 'FSD-3V-CR-212', 'FSD-3V-CR-231', 'FSD-3V-CR-232'):
            # true round / corridor: actuated per the actuator wiring documents listed for these models
            pass
    ceiling = []
    for d in submittals('ceiling-dampers'):
        code, rest = [x.strip() for x in re.split(r'\s+[–-]\s*', d['name'].replace('–H', '– H'), 1)]
        if 'Thermal Blanket' in rest: continue
        blade = 'Butterfly' if 'Butterfly' in rest else 'Fabric curtain' if 'Fabric Curtain' in rest else 'Single blade' if 'Single Blade' in rest else 'Hinged door' if 'Hinged Door' in rest else None
        if 'Wood Truss' in rest and blade is None: blade = None
        shape = 'Round-to-square' if 'Round-to-Square' in rest else 'Square-to-round' if 'Square-to-Round' in rest else 'Round' if 'Round' in rest else 'Square / rectangular' if 'Square/Rectangular' in rest else None
        ceiling.append(item(code, 'ceiling-dampers', {
            'func': 'Ceiling damper', 'blade': blade, 'cshape': shape,
            'adj': 'Yes' if 'Volume Adjuster' in rest else 'No',
            'truss': 'Wood truss / joist (UL 263)' if 'Wood Truss' in rest else None,
        }, doc=d['url'], title=d['name']))
    items += ceiling

    steps = [
        step('func', 'Damper function', ['Fire damper', 'Smoke damper', 'Combination fire & smoke damper', 'Corridor damper', 'Ceiling damper'],
             hint='Fire dampers close on heat (UL 555); smoke dampers are leakage rated (UL 555S); combination dampers do both.'),
        step('sys', 'HVAC system', ['Static', 'Dynamic'], hint='Dynamic fire dampers are for HVAC systems that remain operational during a fire.'),
        step('blade', 'Blade type', ['Curtain', '3V', 'Airfoil', 'True round', 'Butterfly', 'Fabric curtain', 'Single blade', 'Hinged door']),
        step('install', 'Installation', ['In-wall', 'Out-of-wall', 'Front access'], hint='Out-of-wall and front-access models suit barriers with restricted access to the other side.'),
        step('fire', 'Fire rating (UL 555)', ['1 h', '1.5 h', '3 h'], hint='1½-hour dampers for barriers rated below 3 hours; 3-hour dampers for 3 hours or more (NFPA 90A, IBC).'),
        step('leak', 'Leakage class (UL 555S)', ['Class I', 'Class II']),
        step('temp', 'Elevated temperature rating', ['250°F', '350°F']),
        step('op', 'Operation', ['Fusible link', 'Manual quadrant', 'Motorised', 'Modulating']),
        step('cshape', 'Ceiling connection', ['Round', 'Round-to-square', 'Square / rectangular', 'Square-to-round']),
        step('adj', 'Volume adjuster', ['Yes', 'No']),
        step('size', 'Damper size', kind='size', unit='mm'),
        step('link', 'Fusible link temperature', ['165°F (74°C)', '212°F (100°C)', '250°F (121°C)', '350°F (177°C)', 'PFL'], adv=True),
        step('act', 'Actuator brand', ['Honeywell', 'Belimo'], adv=True),
        step('power', 'Actuator power', ['24V', '230V'], adv=True),
        step('fail', 'Fail-safe position', ['Fail closed', 'Fail open'], adv=True),
        step('blades_op', 'Blade operation', ['Parallel', 'Opposed'], adv=True),
        step('mount', 'Mounting', ['Vertical', 'Horizontal'], adv=True),
        step('frame', 'Frame type', ['Standard double-T', 'Slimline', 'Ultra-slimline', 'Integral', 'Hat Frame'], adv=True),
        step('style', 'Curtain style', ['Style A', 'Style B', 'Style C'], adv=True),
        step('mat', 'Frame material', ['Galvanised steel', 'Stainless steel 304L', 'Stainless steel 316L'], adv=True),
        step('truss', 'Ceiling construction', ['Wood truss / joist (UL 263)'], adv=True),
    ]
    src = ['CVS Product Selection Tool catalogue (damper construction records, size limits, actuator and rating options)',
           'Submittal titles on CVS product pages (FD-USL, FD-RD, FDD-RD, SSD-RD, FSD-RD, FSD-3V-CR, ceiling dampers)',
           'Corridor damper page: 1-hour (UL 555), Class I/II at 350°F']
    gaps = ['Size limits for true-round, corridor and ceiling dampers (datasheets needed)',
            'FSD-3V-CR-211/212 are listed as 1.5 h on the 3V combination page but 1 h on the corridor damper page',
            'Meaning of curtain styles A/B/C and the PFL link option is not stated in the data']
    return fam('life-safety', 'Life safety dampers', 'UL classified fire, smoke, combination, corridor and ceiling dampers',
               cut('life-safety-dampers'), sorted({i['s'] for i in items}), steps, items, src, gaps)


# ------------------------------------------------------------------ control dampers
def control():
    items = []
    names = {'vcd': 'Volume control', 'nrd': 'Backdraft', 'prd': 'Pressure relief'}
    slugs = {'vcd': 'rectangular-dampers', 'nrd': 'backdraft-dampers', 'prd': 'pressure-relief-dampers'}
    for c in REF_D['damper_construction']:
        f = c['family']
        if f not in names: continue
        mats = []
        for fm, bms in c['blade_materials'].items():
            for bt in c['blades']:
                allowed = (c.get('blade_materials_by_blade') or {}).get(bt, bms)
                for bm in bms:
                    if bm in allowed:
                        for fin in c['finishes'].get(fm, ['Mill']):
                            mats.append([MAT[fm], bt, MAT[bm], {'Mill': 'Mill finish'}.get(fin, fin)])
        groups = [[['mat', 'blade', 'bmat', 'finish'], mats]]
        if c['operators']:
            ops = [['Manual quadrant', '', '', '', '']] if 'Quadrant' in c['operators'] else []
            if 'Actuator' in c['operators']:
                for brand, typ, ctl, aux, fb, pw in c['actuator_chain']:
                    ops.append(['Actuator', brand, typ, ctl, pw])
            groups.append([['op', 'act', 'atype', 'actl', 'power'], [[x or None for x in r] for r in ops]])
        if c.get('counters'):
            groups.append([['counter', 'cweight'], [[k, w] for k, ws in c['counters'].items() for w in ws]])
        attrs = {'func': names[f], 'shape': 'Rectangular', 'frame': c['frame'], 'blades_op': c['operations']}
        if not c['operators']: attrs['op'] = 'Gravity / airflow'
        s = slugs[f]
        items.append(item(c['code'], s, attrs, groups, size=lim(f), doc=doc_for(s, c['code'], c['code'].replace('-', ' ')),
                          title=title_for(s, c['code'], c['code'].replace('-', ' '))))

    def t(slug, code, note=None, **a):
        it = item(code, slug, a)
        if note: it['note'] = note
        return it
    items += [
        t('round-dampers', 'ED', func='Volume control', shape='Round', op='Manual quadrant'),
        t('round-dampers', 'ED-I', func='Volume control', shape='Round', op='Manual quadrant'),
        t('round-dampers', 'RD', func='Volume control', shape='Round', op='Manual quadrant', note='Heavy duty quadrant'),
        t('round-dampers', 'DW', func='Volume control', shape='Round', op='Manual quadrant', ins='Insulated'),
        t('round-dampers', 'RI', func='Volume control', shape='Round', op='Actuator'),
        t('round-dampers', 'R-PB', func='Volume control', shape='Round', op='Manual quadrant', blade='Multi-blade', blades_op='Parallel'),
        t('round-dampers', 'R-OB', func='Volume control', shape='Round', op='Manual quadrant', blade='Multi-blade', blades_op='Opposed'),
        t('backdraft-dampers', 'BF', func='Backdraft', shape='Round', blade='Butterfly', op='Gravity / airflow'),
        t('backdraft-dampers', 'CD', func='Backdraft', shape='Round', op='Gravity / airflow', counter='Counterbalanced'),
        t('backdraft-dampers', 'HCB-700', func='Backdraft', shape='Rectangular', duty='Heavy duty', op='Gravity / airflow'),
        t('backdraft-dampers', 'HCB-750', func='Backdraft', shape='Rectangular', duty='Heavy duty', op='Gravity / airflow'),
        t('pressure-relief-dampers', 'RCD', func='Pressure relief', op='Gravity / airflow'),
        t('pressure-relief-dampers', 'HCB-700', func='Pressure relief', shape='Rectangular', duty='Heavy duty', op='Gravity / airflow'),
        t('pressure-relief-dampers', 'HCB-750', func='Pressure relief', shape='Rectangular', duty='Heavy duty', op='Gravity / airflow'),
    ]
    for it in items:
        n = it.pop('note', None)
        if n: it['sp'] = [['Quadrant', 'Heavy duty']]
        if it['c'] == 'R-PB' or it['c'] == 'R-OB':
            it['doc'] = doc_for('round-dampers', 'R-PB'); it['t'] = title_for('round-dampers', 'R-PB')
    steps = [
        step('func', 'Damper function', ['Volume control', 'Backdraft', 'Pressure relief'],
             hint='Volume control dampers balance or shut off air; backdraft dampers prevent reverse flow; pressure relief dampers open at a set pressure.'),
        step('shape', 'Duct shape', ['Rectangular', 'Round']),
        step('op', 'Operation', ['Manual quadrant', 'Actuator', 'Gravity / airflow']),
        step('blade', 'Blade type', ['3V', 'Airfoil', '1V', 'Butterfly', 'Multi-blade']),
        step('blades_op', 'Blade operation', ['Parallel', 'Opposed']),
        step('frame', 'Frame type', ['Flanged Frame', 'Extruded Frame', 'Hat Frame', 'L Frame']),
        step('size', 'Damper size', kind='size', unit='mm'),
        step('mat', 'Frame material', ['Galvanised steel', 'Stainless steel 304L', 'Stainless steel 316L', 'Mild steel', 'Aluminium', 'Extruded aluminium'], adv=True),
        step('bmat', 'Blade material', ['Galvanised steel', 'Stainless steel 304L', 'Stainless steel 316L', 'Mild steel', 'Aluminium'], adv=True),
        step('finish', 'Finish', ['Mill finish', 'Red Oxide Paint', 'Galvanic Paint'], adv=True),
        step('act', 'Actuator brand', ['Honeywell', 'Belimo', 'Siemens'], adv=True),
        step('atype', 'Actuator type', ['Non Spring Return', 'Spring Return', 'Fire & Smoke'], adv=True),
        step('actl', 'Actuator control', ['Modulating', 'On/Off + Floating', 'On/Off'], adv=True),
        step('power', 'Actuator power', ['24V', '120V', '230V', '100V-240V'], adv=True),
        step('counter', 'Counterweight', ['Internal', 'External', 'Counterbalanced'], adv=True),
        step('cweight', 'Counterweight type', ['IN-Linkage', 'Counter Washer', 'EX-Linkage', 'Counter Arm'], adv=True),
        step('duty', 'Duty', ['Heavy duty'], adv=True),
        step('ins', 'Insulation', ['Insulated'], adv=True),
    ]
    src = ['CVS Product Selection Tool catalogue: CDF-100, CDH-125, CDF-165, CB-600, CB-601 construction, actuator chains, counterweights, size limits',
           'Submittal titles for round, butterfly, counterbalanced, heavy-duty and static pressure relief models']
    gaps = ['Round control damper (ED, ED-I, RD, DW, RI, R-PB/OB), BF, CD, HCB-700/750 and RCD sizes, materials and blade data',
            'Selection tool lists CDF-100 with an extruded frame; the site submittal calls it a flanged frame']
    return fam('control', 'Control dampers', 'Volume control, backdraft and pressure relief dampers — AMCA certified',
               cut('commercial-control-dampers'), sorted({i['s'] for i in items}), steps, items, src, gaps)


# ------------------------------------------------------------------ industrial & tunnel dampers
def industrial():
    items = []
    for d in submittals('industrial-dampers'):
        code, rest = [x.strip() for x in re.split(r'\s+[–-]\s+', d['name'], 1)]
        a = {'app': ['Industrial', 'Tunnel'],
             'blade': 'Airfoil' if 'Airfoil' in rest else 'Round',
             'blades_op': 'Opposed' if 'Opposed' in rest else 'Parallel' if 'Parallel' in rest else None,
             'func': 'Isolation' if 'Isolation' in rest else 'Control',
             'series': code.split('-')[0] + ('-' + code.split('-')[1] if code.startswith('HD') else ''),
             'mat': ['Galvanised steel', 'Mild steel', 'Stainless steel']}
        items.append(item(code, 'industrial-dampers', a, doc=d['url'], title=d['name']))
    steps = [
        step('app', 'Application', ['Industrial', 'Tunnel'], hint='Severe-duty dampers with heavy-duty flanged frames for infrastructure and tunnel ventilation.'),
        step('func', 'Function', ['Control', 'Isolation']),
        step('blade', 'Blade type', ['Airfoil', 'Round']),
        step('blades_op', 'Blade operation', ['Opposed', 'Parallel']),
        step('series', 'Series', ['NAH', 'HD-292', 'HD-392', 'HD-492']),
        step('mat', 'Material', ['Galvanised steel', 'Mild steel', 'Stainless steel'], adv=True),
    ]
    return fam('industrial', 'Industrial & tunnel dampers', 'Heavy-duty airfoil and round-blade dampers for severe duty',
               cut('industrial-dampers'), ['industrial-dampers', 'tunnel-dampers'], steps, items,
               ['Submittal titles (blade, operation, control/isolation)', 'Industrial/tunnel damper description: galvanized, mild and stainless steel'],
               ['Pressure classes and size ranges for NAH-720/721 variants -1 to -4 and HD series'])


# ------------------------------------------------------------------ louvers
def louvers():
    items = []
    fam_lbl = {'fixed': 'Fixed', 'trap': 'Sand trap', 'acoustical': 'Acoustical'}
    slug_of = {'fixed': 'fixed-louvers', 'trap': 'sand-trap-louvers', 'acoustical': 'acoustical-louvers'}
    alias = {'FLD-4': 'FL-D-4'}
    seen = set()
    blade_lbl = {'Fixed Blade': 'Fixed', 'Drainable Fixed Blade': 'Drainable', 'Airfoil Blade': 'Airfoil', 'J Blade': 'J-blade'}
    for m in REF_L['models']:
        code = alias.get(m['code'], m['code'])
        seen.add(code)
        perf = []
        if m['water_penetration_mps']: perf.append('Water penetration rated')
        if m['family'] == 'trap': perf.append('Sand rejection')
        if m['has_acoustics']: perf.append('Acoustic attenuation')
        mats = []
        for typ in m['types']:
            for mt in REF_L['materials']:
                if mt['type'] == typ: mats.append(MAT[mt['name']])
        a = {'type': fam_lbl[m['family']],
             'cons': ['Formed' if x == 'formed' else 'Extruded' for x in m['types']],
             'mat': mats, 'depth': f"{m['depth_mm']} mm", 'blade': 'Vertical' if m['family'] == 'trap' else blade_lbl[m['blade_family']],
             'bank': m['bank'], 'perf': perf, 'finish': [f['name'] for f in REF_L['finishes']],
             'frame_t': [f'{float(x):.1f} mm' for x in m['frame_thicknesses']], 'blade_t': [f'{float(x):.1f} mm' for x in m['blade_thicknesses']]}
        sp = [('Depth', f"{m['depth_mm']} mm"), ('Minimum size', f"{m['min_width_mm']} × {m['min_height_mm']} mm")]
        if m['water_penetration_mps']: sp.append(('Water penetration begins at', f"{m['water_penetration_mps']:.2f} m/s"))
        s = slug_of[m['family']]
        toks = [code, code.replace('-XT', '–XT')]
        d = doc_for(s, *toks)
        t = title_for(s, *toks) or m['name']
        if code == 'XA-8.8':
            d = submittals(s)[0]['url']; t = submittals(s)[0]['name']
        items.append(item(code, s, a, size={'w': [m['min_width_mm'], None], 'h': [m['min_height_mm'], None]}, specs=sp, title=t, doc=d))
    depth = {'2': 50, '4': 100, '5': 125, '6': 150, '8': 200}
    extra = []
    for slug, typ in (('fixed-louvers', 'Fixed'), ('adjustable-louvers', 'Adjustable'), ('combination-louvers', 'Combination'), ('wind-driven-rain-louvers', 'Wind-driven rain')):
        for d in submittals(slug):
            code, rest = [x.strip() for x in re.split(r'\s+[–-]\s+', d['name'], 1)]
            if code in seen: continue
            seen.add(code)
            dm = re.match(r'(\d)”', rest)
            steel = 'Steel' in rest
            blade = ('Drainable' if 'Drainable' in rest and 'Standard or' not in rest else 'J-blade' if '“J”' in rest else 'Vertical' if 'Vertical' in rest
                     else 'Adjustable' if typ == 'Adjustable' else 'Fixed + adjustable' if typ == 'Combination' else 'Fixed')
            perf = (['Wind-driven rain'] if 'Wind Driven Rain' in rest or 'Sand/Rain' in rest else []) + (['Sand rejection'] if 'Sand' in rest else []) + \
                   (['Sight proof'] if 'Sight Proof' in rest else []) + (['Snow resistance'] if 'Snow' in rest else [])
            if typ == 'Wind-driven rain' and not perf: perf = None
            a = {'type': typ, 'cons': 'Formed' if steel else None, 'mat': 'Galvanised steel' if steel else None,
                 'depth': f'{depth[dm.group(1)]} mm' if dm else None, 'blade': blade, 'perf': perf}
            extra.append(item(code, slug, a, specs=[('Depth', f'{dm.group(1)}"')] if dm else [], doc=d['url'], title=d['name']))
    items += extra
    steps = [
        step('type', 'Louver type', ['Fixed', 'Sand trap', 'Acoustical', 'Wind-driven rain', 'Adjustable', 'Combination'],
             hint='CVS louvers are AMCA certified for air performance, wind-driven sand and water penetration.'),
        step('perf', 'Performance need', ['Water penetration rated', 'Wind-driven rain', 'Sand rejection', 'Acoustic attenuation', 'Sight proof', 'Snow resistance']),
        step('cons', 'Construction', ['Formed', 'Extruded'], hint='Formed: galvanised, stainless or aluminium sheet. Extruded: extruded aluminium.'),
        step('mat', 'Material', ['Galvanised steel', 'Stainless steel 304L', 'Stainless steel 316L', 'Formed aluminium', 'Extruded aluminium']),
        step('depth', 'Louver depth', ['50 mm', '100 mm', '125 mm', '150 mm', '200 mm', '300 mm', '400 mm', '600 mm']),
        step('blade', 'Blade type', ['Fixed', 'Drainable', 'J-blade', 'Airfoil', 'Vertical', 'Adjustable', 'Fixed + adjustable']),
        step('bank', 'Bank', ['Single bank', 'Double bank']),
        step('size', 'Louver size', kind='size', unit='mm'),
        step('finish', 'Finish', ['Mill Finish', 'PVDF', 'Powder Coated', 'Painted'], adv=True, hint='PVDF, powder-coated and painted finishes in RAL colours.'),
        step('frame_t', 'Frame thickness', ['1.2 mm', '1.5 mm', '2.0 mm', '3.0 mm'], adv=True),
        step('blade_t', 'Blade thickness', ['1.2 mm', '1.5 mm', '2.0 mm', '3.0 mm'], adv=True),
    ]
    return fam('louvers', 'Louvers', 'Fixed, sand trap, acoustical, wind-driven rain, adjustable and combination louvers',
               cut('louvers'), sorted({i['s'] for i in items}), steps, items,
               ['CVS Product Selection Tool louver catalogue (16 models: depth, materials, thicknesses, blade, bank, min size, water penetration)',
                'Submittal titles for FL-D, EL-4, SFL-4, SFL-D-6, AFL-D, SAFL, CFL-D, RD, SED, XSD, D-HV'],
               ['Free area, pressure drop and AMCA performance curves (the reference tool computes these server-side)',
                'Materials, thicknesses and minimum sizes for adjustable, combination and wind-driven rain louvers'])


# ------------------------------------------------------------------ sound attenuators
def attenuators():
    items = [
        item('Rectangular silencer', 'rectangular-silencer', {'shape': 'Rectangular', 'mat': ['Galvanised steel', 'Stainless steel', 'Aluminium'],
             'infill': 'Glass fibre', 'bank': 'Stackable banks'},
             specs=[('Casing', '1.0 mm (20 ga) galvanised steel'), ('Splitters', '0.8 mm galvanised perforated sheet'), ('Testing', 'ASTM E477-13')],
             doc=doc_for('rectangular-silencer', 'Sound Attenuators Data Sheet'), title='Sound Attenuators Data Sheet'),
        item('Round silencer', 'round-silencer', {'shape': 'Round', 'mat': ['Galvanised steel', 'Stainless steel', 'Aluminium'],
             'infill': ['Glass fibre', 'Reactive (no media)'], 'pod': 'Central pod', 'conn': ['Tapped end ring', 'Spigot', 'Rolled angle flange']},
             size={'d': [300, 2100]},
             specs=[('Casing 300–650 mm', '22 ga'), ('Casing 675–1500 mm', '18 ga'), ('Casing 1525–2100 mm', '16 ga'), ('Inner casing', '0.7 mm perforated pre-galvanised')]),
    ]
    steps = [
        step('shape', 'Duct shape', ['Rectangular', 'Round'], hint='Silencers are tested to ASTM E477-13 for static insertion loss, regenerated noise and dynamic pressure drop.'),
        step('size', 'Duct diameter', kind='size', unit='mm'),
        step('infill', 'Acoustic infill', ['Glass fibre', 'Reactive (no media)']),
        step('mat', 'Casing material', ['Galvanised steel', 'Stainless steel', 'Aluminium'], hint='Galvanised steel is standard; stainless steel and aluminium on request.'),
        step('conn', 'End connection', ['Tapped end ring', 'Spigot', 'Rolled angle flange'], adv=True),
    ]
    return fam('attenuators', 'Sound attenuators', 'Rectangular and round duct silencers, stackable into large banks',
               cut('sound-attenuators'), ['rectangular-silencer', 'round-silencer'], steps, items,
               ['Rectangular and round silencer descriptions (casing, splitters, infill, gauges by diameter, end connections)'],
               ['Model codes, lengths, insertion loss and pressure-drop tables (Sound Attenuators Data Sheet / Performance Data)'])


# ------------------------------------------------------------------ fans
def fans():
    S = []

    def f(slug, series, rng, typ, apps, doc_name, **extra):
        d = next((x for g in BY[slug]['docs'] for x in g['items'] if x['name'] == doc_name), None)
        a = {'app': apps, 'type': typ, 'range': rng} | extra
        S.append(item(series, slug, a, doc=d['url'] if d else None, title=doc_name))
    f('axial-fans', 'ZerAx AZL', 'ZerAx', 'Axial', ['General ventilation'], 'Axial Flow Fans ZerAx AZL', vsd='Yes')
    f('axial-fans', 'ZerAx AZN / AZW', 'ZerAx', 'Axial', ['General ventilation'], 'Axial Flow Fans ZerAx AZN-AZW', vsd='Yes')
    f('axial-fans', 'NovAx ACN / ACW', 'NovAx', 'Axial', ['General ventilation'], 'Axial Flow Fans NovAx ACN-ACW', vsd='Yes')
    f('axial-fans', 'NovAx ACP / ACG', 'NovAx', 'Axial', ['General ventilation'], 'Axial Flow Fans NovAx ACP-ACG', vsd='Yes')
    f('axial-fans', 'NovAx ARN', 'NovAx', 'Axial', ['General ventilation'], 'Axial Flow Fans NovAx ARN', vsd='Yes')
    f('smoke-fans', 'ZerAx AZL (smoke)', 'ZerAx', 'Axial', ['Smoke extraction'], 'Smoke Fans ZerAx AZL', vsd='Yes')
    f('smoke-fans', 'ZerAx AZN (smoke)', 'ZerAx', 'Axial', ['Smoke extraction'], 'Smoke Fans ZerAx AZN', vsd='Yes')
    f('smoke-fans', 'NovAx ACN (smoke)', 'NovAx', 'Axial', ['Smoke extraction'], 'Smoke Fans NovAx ACN')
    f('smoke-fans', 'NovAx ACP / ACG (smoke)', 'NovAx', 'Axial', ['Smoke extraction'], 'Smoke Fans NovAx ACP-ACG')
    f('smoke-fans', 'NovAx ARN (smoke)', 'NovAx', 'Axial', ['Smoke extraction'], 'Smoke Fans NovAx ARN')
    f('centrifugal-fans', 'CAL', 'Centrifugal', 'Centrifugal', ['Industrial / corrosive'], 'Centrifugal Fans CAL')
    f('centrifugal-fans', 'CNA / CNB', 'Centrifugal', 'Centrifugal', ['Industrial / corrosive'], 'Centrifugal Fans CNA-CNB')
    f('centrifugal-fans', 'CND / CNF', 'Centrifugal', 'Centrifugal', ['Industrial / corrosive'], 'Centrifugal Fans CND-CNF')
    for s, n in (('AUZ / ARP', 'Jet Fans AUZ-ARP'), ('AUT / ART', 'Jet Fans AUT-ART'), ('AUO / ARO', 'Jet Fans AUO-ARO'), ('AZT', 'Jet Fans AZT'), ('CGF', 'Jet Fans CGF')):
        f('car-park-jet-fans', s, 'Jet fan', 'Jet fan', ['Car park'], n)
    for s, n in (('ARC / AUC', 'Jet Fans ARC-AUC'), ('ARR / AUR', 'Jet Fans ARR-AUR')):
        f('tunnel-ventilation-fans', s, 'Jet fan', 'Jet fan', ['Tunnel'], n)
    f('atex-ex', 'ZerAx AZN / AZW ATEX', 'ZerAx', 'Axial', ['Hazardous area (ATEX / EX)'], 'Axial Flow Fans ZerAx AZN-AZW ATEX and EX', atex=['ATEX', 'EX'])
    f('atex-ex', 'NovAx ACN / ACW ATEX', 'NovAx', 'Axial', ['Hazardous area (ATEX / EX)'], 'Axial Flow Fans NovAx ACN-ACW ATEX and EX', atex=['ATEX', 'EX'])
    f('atex-ex', 'CAL ATEX', 'Centrifugal', 'Centrifugal', ['Hazardous area (ATEX / EX)'], 'Centrifugal Fans CAL ATEX and EX', atex=['ATEX', 'EX'])
    f('atex-ex', 'CNA / CNB EX', 'Centrifugal', 'Centrifugal', ['Hazardous area (ATEX / EX)'], 'Centrifugal Fans CNA-CNB EX', atex=['EX'])
    f('atex-ex', 'CND / CNF ATEX', 'Centrifugal', 'Centrifugal', ['Hazardous area (ATEX / EX)'], 'Centrifugal Fans CND-CNF ATEX and EX', atex=['ATEX', 'EX'])
    steps = [
        step('app', 'Application', ['General ventilation', 'Smoke extraction', 'Car park', 'Tunnel', 'Industrial / corrosive', 'Hazardous area (ATEX / EX)'],
             hint='NOVENCO smoke fans are tested to EN 12101-3 for high-temperature emergency operation.'),
        step('type', 'Fan type', ['Axial', 'Centrifugal', 'Jet fan']),
        step('range', 'Fan range', ['ZerAx', 'NovAx', 'Centrifugal', 'Jet fan']),
        step('atex', 'Explosion protection', ['ATEX', 'EX']),
        step('vsd', 'Variable speed drive', ['Yes'], adv=True),
    ]
    return fam('fans', 'Fans', 'NOVENCO axial, smoke, centrifugal, jet and ATEX/EX fans',
               cut('fans'), sorted({i['s'] for i in S}), steps, S,
               ['NOVENCO catalogue titles on the fan pages', 'Fan page descriptions (applications, VSD operation, EN 12101-3)'],
               ['Diameters, airflow, pressure and temperature classes per series (NOVENCO catalogues)', 'Which jet fan series are unidirectional vs reversible'])


# ------------------------------------------------------------------ VAV
def vav():
    ctl = ['Standalone', 'BACnet', 'Modbus', 'LonWorks']
    items = [
        item('Single duct · cooling only', 'pressure-independent-vav-cav-boxes', {'type': 'Pressure independent VAV / CAV', 'heat': 'Cooling only', 'ctl': ctl},
             doc=doc_for('pressure-independent-vav-cav-boxes', 'Single Duct Air Terminal Unit, Cooling Only'), title='Single Duct Air Terminal Unit, Cooling Only'),
        item('Single duct · hot water coil', 'pressure-independent-vav-cav-boxes', {'type': 'Pressure independent VAV / CAV', 'heat': 'Hot water coil', 'ctl': ctl},
             doc=doc_for('pressure-independent-vav-cav-boxes', 'Single Duct Air Terminal Unit With Hot Water Coil'), title='Single Duct Air Terminal Unit With Hot Water Coil'),
        item('Single duct · electric heat', 'pressure-independent-vav-cav-boxes', {'type': 'Pressure independent VAV / CAV', 'heat': 'Electric heat', 'ctl': ctl},
             doc=doc_for('pressure-independent-vav-cav-boxes', 'Single Duct Air Terminal Unit With Electric Heat'), title='Single Duct Air Terminal Unit With Electric Heat'),
        item('Bypass terminal', 'bypass-vav-cav-boxes', {'type': 'Bypass', 'att': 'No', 'ctl': ctl},
             doc=doc_for('bypass-vav-cav-boxes', 'Bypass Air Terminal Unit'), title='Bypass Air Terminal Unit'),
        item('Bypass · integral attenuator', 'bypass-vav-cav-boxes', {'type': 'Bypass', 'att': 'Yes', 'ctl': ctl},
             doc=doc_for('bypass-vav-cav-boxes', 'Bypass Air Terminal Unit With Integral Sound Attenuator'), title='Bypass Air Terminal Unit With Integral Sound Attenuator'),
    ]
    for d in submittals('pressure-independent-vav-cav-boxes') + submittals('bypass-vav-cav-boxes'):
        for it in items:
            if it.get('t') == d['name']: it['doc'] = d['url']
    steps = [
        step('type', 'Terminal type', ['Pressure independent VAV / CAV', 'Bypass'],
             hint='Bypass terminals give variable air volume to a zone served by a constant-volume air handler.'),
        step('heat', 'Heating', ['Cooling only', 'Hot water coil', 'Electric heat']),
        step('att', 'Integral sound attenuator', ['Yes', 'No']),
        step('ctl', 'Controls', ctl, hint='Standalone or BMS compatible.'),
    ]
    return fam('vav', 'VAV boxes', 'Pressure-independent and bypass air terminal units',
               cut('vav-boxes'), ['pressure-independent-vav-cav-boxes', 'bypass-vav-cav-boxes'], steps, items,
               ['VAV page descriptions and submittal titles'], ['Inlet sizes, airflow ranges and sound data per unit size'])


# ------------------------------------------------------------------ ductwork
def ductwork():
    hv = ['DW144', 'SMACNA', 'ASHRAE']
    items = [
        item('Rectangular ductwork', 'rectangular-ductwork', {'use': 'HVAC ventilation', 'shape': 'Rectangular', 'cons': ['Lock-formed', 'Fully welded'],
             'mat': ['Galvanised steel', 'Stainless steel', 'Aluminium', 'Carbon steel'], 'fire': 'Not fire rated', 'std': hv},
             specs=[('Size', 'Tailor-made, no size limitation'), ('Panels', 'Ducts over 3 m in multiple panels')]),
        item('Spiral round ductwork', 'spiral-round-seamed-ductwork', {'use': 'HVAC ventilation', 'shape': 'Round', 'cons': 'Spiral wound',
             'mat': ['Galvanised steel', 'Stainless steel', 'Aluminium'], 'fire': 'Not fire rated', 'std': hv},
             size={'d': [125, 3000]}, specs=[('Length', 'Up to 6000 mm'), ('Gauge', 'Up to 12g Al · 14g GI · 16g SS')]),
        item('Round seamed ductwork', 'spiral-round-seamed-ductwork', {'use': 'HVAC ventilation', 'shape': 'Round', 'cons': 'Seamed',
             'mat': ['Galvanised steel', 'Stainless steel', 'Aluminium'], 'fire': 'Not fire rated', 'std': hv},
             specs=[('Length', '1220 mm standard')]),
        item('SAFE4 fire-resisting ductwork', 'non-coated-fire-rated-ductwork',
             {'use': ['Smoke extract', 'Kitchen extract', 'Pressurisation', 'HVAC ventilation'], 'shape': ['Rectangular', 'Round', 'Oval'],
              'fire': '4 h stability & integrity', 'std': ['DW144', 'SMACNA', 'BS 476-24', 'EN 1366-1'], 'dtype': ['Type A', 'Type B']},
             specs=[('Rectangular', 'Up to 8 m × 6 m'), ('Round', 'Up to 1500 mm dia.'), ('Orientation', 'Horizontal and vertical')]),
        item('SAFE4i insulated ductwork', 'non-coated-fire-rated-ductwork',
             {'use': ['Smoke extract', 'Kitchen extract', 'Pressurisation', 'HVAC ventilation'], 'shape': ['Rectangular', 'Round', 'Oval'],
              'fire': ['4 h stability & integrity', 'Up to 3 h insulation'], 'std': ['DW144', 'SMACNA', 'BS 476-24', 'EN 1366-1'], 'dtype': ['Type A', 'Type B']},
             specs=[('Insulation', 'Up to 3 h at up to 1100 °C'), ('Escape routes', 'BS 9999 protected lobbies')]),
    ]
    for it, s in zip(items, ('rectangular-ductwork', 'spiral-round-seamed-ductwork', 'spiral-round-seamed-ductwork', 'non-coated-fire-rated-ductwork', 'non-coated-fire-rated-ductwork')):
        d = next((x for g in BY[s]['docs'] if g['group'] == 'Data Sheets' for x in g['items']), None)
        if d: it['doc'] = d['url']; it['t'] = d['name']
    steps = [
        step('use', 'Application', ['HVAC ventilation', 'Smoke extract', 'Kitchen extract', 'Pressurisation']),
        step('fire', 'Fire performance', ['Not fire rated', '4 h stability & integrity', 'Up to 3 h insulation'],
             hint='SAFE4 is tested to BS 476-24 (ISO 834) and EN 1366-1, -8 and -9.'),
        step('shape', 'Duct shape', ['Rectangular', 'Round', 'Oval']),
        step('cons', 'Construction', ['Lock-formed', 'Spiral wound', 'Seamed', 'Fully welded']),
        step('mat', 'Material', ['Galvanised steel', 'Stainless steel', 'Aluminium', 'Carbon steel']),
        step('size', 'Duct diameter', kind='size', unit='mm'),
        step('dtype', 'Fire-resisting duct type', ['Type A', 'Type B'], adv=True),
        step('std', 'Standard', ['DW144', 'SMACNA', 'ASHRAE', 'BS 476-24', 'EN 1366-1'], adv=True),
    ]
    return fam('ductwork', 'Ductwork', 'HVAC rectangular, spiral and seamed ductwork plus SAFE4 fire-resisting ductwork',
               cut('hvac-ductwork'), ['rectangular-ductwork', 'spiral-round-seamed-ductwork', 'non-coated-fire-rated-ductwork'], steps, items,
               ['Rectangular, round and SAFE4 product descriptions and system advantages'],
               ['DW144/SMACNA pressure and leakage classes per duct construction', 'Gauge tables by duct size'])


# ------------------------------------------------------------------ grease duct insulation
def insulation():
    apps = ['Kitchen exhaust grease duct', 'Smoke extract', 'Pressurisation', 'Ventilation / supply-return', 'Dryer exhaust', 'Refuse & linen chutes']
    sl = 'kitchen-exhaust-grease-duct-insulation'
    sub = {d['name']: d['url'] for d in submittals(sl)}
    items = [
        item('FyreWrap Elite 1.5 · Type A', sl, {'app': apps, 'dtype': 'Type A', 'layers': '1 layer · 38 mm', 'rating': '2 h'},
             specs=[('Thickness', '38 mm (one layer)'), ('Standards', 'NFPA 96 · ASTM E2336 · UL 2221 · BS 476-24 · EN 1366-1')]),
        item('FyreWrap Elite 1.5 · Type B', sl, {'app': apps, 'dtype': 'Type B', 'layers': '2 layers · 76 mm', 'rating': '2 h'},
             specs=[('Thickness', '76 mm (two layers)'), ('Standards', 'NFPA 96 · ASTM E2336 · UL 2221 · BS 476-24 · EN 1366-1')]),
    ]
    for it in items:
        it['doc'] = sub.get('FyreWrap Elite 1.5 Duct Insulation - Kitchen Exhaust Grease Duct')
        it['t'] = 'FyreWrap Elite 1.5 Duct Insulation - Kitchen Exhaust Grease Duct'
        it['docs'] = [[n, u] for n, u in sub.items()]
    steps = [
        step('app', 'Duct application', apps, hint='Zero clearance to combustibles; complies with NFPA 96.'),
        step('dtype', 'Duct type', ['Type A', 'Type B']),
        step('rating', 'Fire rating', ['2 h']),
    ]
    return fam('insulation', 'Grease duct insulation', 'FyreWrap Elite 1.5 for kitchen exhaust and smoke extract ducts',
               cut(sl), [sl], steps, items, ['Kitchen exhaust grease duct insulation description'], ['Ratings other than 2 h and duct size limits'])


# ------------------------------------------------------------------ access doors
def access_doors():
    mats = ['Galvanised steel', 'Mild steel', 'Aluminium', 'Aluzinc', 'Stainless steel']
    items = []
    for slug in ('square-rectangular-access-doors', 'round-access-doors', 'fire-rated-access-doors'):
        for d in submittals(slug):
            code, rest = [x.strip() for x in re.split(r'\s+[–-]\s+', d['name'], 1)]
            fr = slug == 'fire-rated-access-doors'
            a = {'duct': 'Fire-rated ductwork' if fr else ['Standard ductwork', 'Fire-rated ductwork'],
                 'shape': None if fr else ('Round' if 'Round' in rest else 'Square / rectangular'),
                 'hinge': None if fr else ('Hinged' if 'Hinged' in rest else 'Hingeless'),
                 'cons': ('Insulated' if 'Insulated' in rest and 'Un-' not in rest else 'Un-insulated' if 'Un-Insulated' in rest else 'Welded') if fr else None,
                 'cert': 'BS 476-24 · EN 1366-1' if fr else None,
                 'mat': None if fr else mats}
            sp = [('Certification', 'Certifire CF761')] if fr else []
            items.append(item(code, slug, a, doc=d['url'], title=d['name'], specs=sp))
    steps = [
        step('duct', 'Duct served', ['Standard ductwork', 'Fire-rated ductwork']),
        step('cert', 'Fire-rated panel', ['BS 476-24 · EN 1366-1'], hint='SAFE4 fire-rated access panels are certified under Certifire CF761.'),
        step('shape', 'Door shape', ['Square / rectangular', 'Round']),
        step('hinge', 'Opening', ['Hinged', 'Hingeless']),
        step('cons', 'Fire-rated construction', ['Insulated', 'Un-insulated', 'Welded'], hint='Welded panels suit fully welded kitchen extract ductwork.'),
        step('mat', 'Material', mats, adv=True),
    ]
    return fam('access-doors', 'Access doors', 'Square, rectangular, round and fire-rated access doors',
               cut('access-doors'), ['square-rectangular-access-doors', 'round-access-doors', 'fire-rated-access-doors'], steps, items,
               ['Access door descriptions and submittal titles'], ['Standard door sizes and fire-rated panel sizes / ratings'])


BUILDERS = [life_safety, control, industrial, louvers, attenuators, fans, vav, ductwork, insulation, access_doors]


FACTS = SEL / 'mined' / 'facts.json'


def _fact_for(models, code):
    if code in models: return models[code]
    best = max((m for m in models if code.startswith(m + '-')), key=len, default=None)
    return models[best] if best else None


def apply_facts(f):
    """Merge datasheet facts (sizes, ratings) from mined/facts.json where they map cleanly onto items."""
    if not FACTS.exists(): return f
    facts = json.loads(FACTS.read_text())
    n = 0
    for it in f['items']:
        m = _fact_for(facts.get(it['s'], {}).get('models', {}), it['c'])
        if not m: continue
        num = lambda v: isinstance(v, (int, float))
        if 'size' not in it:
            lo, hi = m.get('size_min_mm'), m.get('size_max_mm')
            if lo and hi:
                it['size'] = {'w': [lo[0], hi[0]], 'h': [lo[1], hi[1]]}
            elif num(m.get('dia_min_mm')) and num(m.get('dia_max_mm')):
                it['size'] = {'d': [m['dia_min_mm'], m['dia_max_mm']]}
        sp = it.setdefault('sp', [])
        have = {k for k, _ in sp}
        if num(m.get('depth_mm')) and 'Depth' not in have:
            sp.append(['Depth', f"{m['depth_mm']:g} mm"])
        if num(m.get('velocity_fpm')):
            v = f"{m['velocity_fpm']:g} fpm" + (f" ({m['velocity_ms']:g} m/s)" if num(m.get('velocity_ms')) else '')
            sp.append(['Rated velocity', v])
        if num(m.get('pressure_inwg')):
            sp.append(['Rated pressure', f"{m['pressure_inwg']:g} in. w.g."])
        if num(m.get('water_penetration_fpm')) and 'Water penetration begins at' not in have:
            sp.append(['Water penetration begins at', f"{m['water_penetration_fpm']:g} fpm"])
        if not sp: del it['sp']
        n += 1
    if n: f.setdefault('src', []).append(f'CVS datasheet PDFs (mined/facts.json): {n} items enriched with sizes and ratings')
    return f


def families():
    FAM_DIR.mkdir(parents=True, exist_ok=True)
    for b in BUILDERS:
        f = apply_facts(b())
        used = {k for it in f['items'] for g in it['g'] for k in g[0]} | {'size'}
        f['steps'] = [s for s in f['steps'] if s['k'] in used and (s['kind'] != 'size' or any('size' in it for it in f['items']))]
        for s in f['steps']:
            if s.get('opts'):
                present = {r[g[0].index(s['k'])] for it in f['items'] for g in it['g'] if s['k'] in g[0] for r in g[1]} - {None}
                missing = present - set(s['opts'])
                if missing: raise SystemExit(f"{f['id']}.{s['k']}: values not in option list: {missing}")
                s['opts'] = [o for o in s['opts'] if o in present]
        (FAM_DIR / f"{f['id']}.json").write_text(json.dumps(f, ensure_ascii=False, indent=1) + '\n')
        print(f"{f['id']:14} {len(f['items']):4} items  {len(f['steps']):2} steps")


# ------------------------------------------------------------------ build
UI = [
    'Guided selector', 'All products', 'By building', 'Choose a product family', 'Start by picking the main product — each family has its own filters.',
    'models', 'model', 'matching models', 'matching model', 'Back to families', 'Reset', 'Copy link', 'Link copied', 'Skip', 'Change',
    'No preference', 'Refine further', 'optional', 'Your selection', 'Your shortlist', 'Recommended', 'View product page', 'Datasheet', 'Request a quote',
    'Width', 'Height', 'Diameter', 'Apply', 'Clear', 'Allowed range', 'Outside the range of the remaining models',
    'No models match these choices.', 'Undo last choice', 'Show matches', 'Hide', 'Selections', 'Step', 'of', 'Only option',
    'Live results', 'Narrow down with the steps to get a recommendation.', 'More models', 'from', 'up to', 'Configuration', 'Product',
    'Selector configuration', 'Search products or model codes…', 'Pick a family to start', 'Open the full product range',
]


def key(s):
    return hashlib.sha1(s.encode()).hexdigest()[:12]


def strings(data):
    out = list(UI)
    for f in data['families']:
        out += [f['name'], f['line']]
        for s in f['steps']:
            out.append(s['label'])
            if s.get('hint'): out.append(s['hint'])
            out += s.get('opts', [])
        for it in f['items']:
            out += [x[0] for x in it.get('sp', [])] + [x[1] for x in it.get('sp', [])]
    return list(dict.fromkeys(out))


CODE = re.compile(r"[A-Z0-9][A-Z0-9\s\-/.·&+,()%:'’°×]*")


def translatable(s):
    s = s.strip()
    if not re.search(r'[A-Za-z]{2}', s): return False
    if CODE.fullmatch(s): return False
    if not re.search(r'[A-Za-z]{2}', re.sub(r'\b(mm|ga|fpm|m/s|in\. w\.g\.)', '', s)): return False
    return True


def build(root, P_site=None):
    files = sorted(FAM_DIR.glob('*.json'))
    order = [b.__name__ for b in BUILDERS]
    fams = [json.load(open(p)) for p in files]
    ids = ['life-safety', 'control', 'industrial', 'louvers', 'attenuators', 'fans', 'vav', 'ductwork', 'insulation', 'access-doors']
    fams.sort(key=lambda f: ids.index(f['id']) if f['id'] in ids else 99)
    names = {p['slug']: p['name'] for p in P}
    for f in fams:
        f.pop('src', None); f.pop('gaps', None)
        f['names'] = {s: names[s] for s in sorted({it['s'] for it in f['items']})}
        f['images'] = {s: cut(s) for s in f['names']}
    data = {'ui': UI, 'families': fams}
    d = root / 'assets' / 'data'; d.mkdir(parents=True, exist_ok=True)
    (d / 'selector.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    ar = json.load(open(SRC / 'i18n' / 'ar.json'))
    miss = []

    def tr(s):
        if not s or not translatable(s): return s
        k = key(s)
        if k in ar: return ar[k]
        miss.append(s); return s
    t = {s: tr(s) for s in strings(data)}
    t.update({n: tr(n) for f in fams for n in f['names'].values()})
    t = {k: v for k, v in t.items() if v != k}
    (d / 'selector.ar.json').write_text(json.dumps({'t': t}, ensure_ascii=False, separators=(',', ':')))
    if miss: (SEL / 'missing_ar.txt').write_text('\n'.join(sorted(set(miss))) + '\n')
    else: (SEL / 'missing_ar.txt').unlink(missing_ok=True)
    print(f'selector: {len(fams)} families, {sum(len(f["items"]) for f in fams)} items, ar missing {len(set(miss))}')


if __name__ == '__main__':
    {'families': families}[sys.argv[1]]()
