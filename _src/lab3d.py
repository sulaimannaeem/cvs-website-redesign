"""Product Lab 3D: three.js scenes showing every CVS product installed in context.

Text lives in the HTML (hidden data blocks) so i18n.py translates it like any other page;
the JS app in site/assets/js/lab3d/ reads it from the DOM. Scene geometry lives in JS.
"""
import hashlib, json, os, re

SCENES = [
    ('tower', 'building', 'High-rise tower', True),
    ('tunnel', 'tunnel', 'Road tunnel', False),
    ('carpark', 'car', 'Car park', False),
    ('warehouse', 'grid', 'Warehouse', False),
    ('datacentre', 'server', 'Data centre', False),
]
SCENE_SOON = {'tunnel': 'Road tunnel · Coming soon', 'carpark': 'Car park · Coming soon',
              'warehouse': 'Warehouse · Coming soon', 'datacentre': 'Data centre · Coming soon'}

FLOORS = [('roof', 'Roof & plant room'), ('l7', 'Level 7 · Offices'), ('l6', 'Level 6 · Offices'), ('l5', 'Level 5 · Hotel corridor'),
          ('l4', 'Level 4 · Fire compartment'), ('l3', 'Level 3 · Offices'), ('l2', 'Level 2 · Offices'),
          ('l1', 'Level 1 · Restaurant & kitchen'), ('l0', 'Lobby'), ('b1', 'Basement plant')]

# slug -> (floor, where it goes). Floors match FLOORS ids used by tower.js.
TOWER = {
    'smoke-fans': ('roof', 'Roof-mounted smoke extract fan. During a fire it pulls smoke up the fire-rated riser and out of the building.'),
    'axial-fans': ('roof', 'Axial fan supplying fresh air to pressurise the escape stair, and for general supply and extract duty.'),
    'centrifugal-fans': ('roof', 'Centrifugal fan at the top of the kitchen extract riser, drawing grease-laden air from the kitchen hood.'),
    'backdraft-dampers': ('roof', 'Backdraft damper after the stair pressurisation fan, preventing reverse airflow when the fan stops.'),
    'pressure-relief-dampers': ('roof', 'Pressure relief damper on the stair core, venting excess pressure while the stair is pressurised.'),
    'rectangular-silencer': ('roof', 'Attenuator on the air handling unit outlet, cutting fan noise before it travels down the ductwork.'),
    'round-silencer': ('roof', 'Round silencer on the stair pressurisation fan, keeping fan noise off the roof and out of the stair.'),
    'fixed-louvers': ('roof', 'Fixed louver on the plant room fresh-air intake.'),
    'acoustical-louvers': ('roof', 'Acoustic louver screen around the plant deck, reducing equipment noise for neighbours.'),
    'sand-trap-louvers': ('roof', 'Fresh-air intake louver that separates sand and dust before it reaches the plant.'),
    'wind-driven-rain-louvers': ('roof', 'Intake louver that rejects wind-driven rain at the plant room wall.'),
    'adjustable-louvers': ('roof', 'Adjustable louver on the facade, controlling outside air for free cooling.'),
    'combination-louvers': ('roof', 'Combination louver on the plant room: weather protection and airflow control in one.'),
    'airfoil-blade-combination-fire-smoke-dampers': ('l7', 'Combination fire/smoke damper where the main duct leaves the riser shaft.'),
    'spiral-round-seamed-ductwork': ('l7', 'Spiral round ductwork distributing supply air across the open-plan office.'),
    'round-dampers': ('l7', 'Round control damper balancing airflow in the branch ducts.'),
    'bypass-vav-cav-boxes': ('l7', 'Bypass VAV box for zones served by constant-volume air handling units.'),
    'round-access-doors': ('l7', 'Round access door on the spiral duct for inspection.'),
    '3v-blade-combination-fire-smoke-dampers': ('l5', '3V-blade combination fire/smoke damper where the corridor duct crosses into the riser.'),
    'corridor-dampers': ('l5', 'UL-classified corridor damper in the corridor ceiling, part of the corridor smoke management system.'),
    'out-of-wall-front-access-combination-fire-smoke-dampers': ('l5', 'Combination fire/smoke damper with out-of-wall, front-access installation.'),
    '3v-blade-smoke-dampers': ('l5', '3V-blade smoke damper on the corridor branch duct.'),
    'out-of-wall-front-access-smoke-dampers': ('l5', 'Smoke damper installed out of the wall with front access, for tight corridor ceilings.'),
    'smoke-dampers': ('l5', 'Smoke damper controlling how smoke moves through the duct system during a fire.'),
    'out-of-wall-and-front-access-dampers': ('l5', 'Corridor smoke management damper serviced from the front where the wall itself cannot be reached.'),
    'rectangular-ductwork': ('l4', 'Main rectangular supply duct running through the ceiling void from the riser.'),
    'multi-blade-fire-dampers': ('l4', 'Multi-blade fire damper where the large supply main leaves the riser shaft.'),
    'square-rectangular-access-doors': ('l4', 'Access door in the duct for inspecting and cleaning dampers and coils.'),
    'rectangular-dampers': ('l4', 'Rectangular control damper balancing supply air to each office zone.'),
    'static-fire-dampers': ('l4', 'Static fire damper for systems that shut down on a fire alarm.'),
    'pressure-independent-vav-cav-boxes': ('l4', 'Pressure-independent VAV box delivering exactly the airflow each zone needs, whatever the duct pressure.'),
    'ceiling-dampers': ('l4', 'Ceiling radiation damper keeping the fire-rated ceiling intact at diffuser openings.'),
    'airfoil-blade-smoke-dampers': ('l4', 'Low-leakage airfoil-blade smoke damper that opens on the fire floor to extract smoke.'),
    'non-coated-fire-rated-ductwork': ('l4', 'SAFE4 fire-rated ductwork forming the smoke extract riser, crossing compartment walls without fire dampers and with no coating needed.'),
    'combination-fire-smoke-dampers': ('l1', 'Combination fire/smoke damper at the riser connection on this floor.'),
    'fire-dampers': ('l1', 'Fire damper where the duct passes through the compartment wall between restaurant and kitchen.'),
    'true-round-combination-fire-smoke-dampers': ('l1', 'True-round combination fire/smoke damper at a fire-rated wall on round duct.'),
    'true-round-smoke-dampers': ('l1', 'True-round smoke damper on round branch ducts in the restaurant.'),
    'kitchen-exhaust-grease-duct-insulation': ('l1', 'Grease duct insulation wrapped around the kitchen extract duct, to NFPA 96.'),
    'fire-rated-access-doors': ('l1', 'Fire-rated access door on the grease duct for cleaning and inspection.'),
    'dynamic-fire-dampers': ('l0', 'Dynamic fire damper, rated to close against airflow in systems that keep running during a fire.'),
}
OTHER = {
    'car-park-jet-fans': ('carpark', 'Jet fans push air and smoke towards the extract points, with no ductwork needed.'),
    'tunnel-ventilation-fans': ('tunnel', 'Reversible jet fans at the tunnel crown, controlling air quality and the direction of smoke.'),
    'tunnel-dampers': ('tunnel', 'Heavy-duty tunnel damper in the ventilation shaft, opening or isolating the shaft as needed.'),
    'atex-ex': ('warehouse', 'ATEX-certified fan for explosive atmospheres in the process area.'),
    'industrial-dampers': ('warehouse', 'Heavy-duty industrial damper for process and high-temperature airflow.'),
}

ROLES = {
    'fire': 'Fire scenario: closes as its fusible link melts at 74 °C.',
    'combo': 'Fire scenario: closes on the alarm signal so smoke cannot spread through the ductwork.',
    'smokeFire': 'Fire scenario: opens on the fire floor to extract smoke.',
    'smokeOther': 'Fire scenario: stays closed to protect this floor.',
    'vav': 'Fire scenario: closes when the air handling unit stops.',
    'ceiling': 'Fire scenario: closes to keep the fire-rated ceiling intact.',
    'corridor': 'Fire scenario: closes to protect the escape corridor.',
    'smokeFan': 'Fire scenario: runs at full speed to exhaust smoke.',
    'pressFan': 'Fire scenario: starts to pressurise the escape stair.',
    'backdraft': 'Fire scenario: opens as the pressurisation fan starts.',
    'relief': 'Fire scenario: opens to limit the stair pressure.',
    'kitchenFan': 'Fire scenario: stops with the kitchen extract system.',
    'control': 'Fire scenario: closes with the supply air system.',
    'louver': 'Fire scenario: closes as the air handling unit stops.',
}

# step id, camera preset, products featured, title, text
STEPS = [
    ('detect', 'fire', ['static-fire-dampers'], 'Fire detected on Level 4',
     'A fire starts in the office compartment. Smoke detectors signal the fire alarm panel and the life safety sequence begins.'),
    ('hvac', 'fire', ['pressure-independent-vav-cav-boxes', 'bypass-vav-cav-boxes', 'combination-louvers'], 'Normal ventilation stops',
     'The air handling unit stops and the VAV boxes close, so the building no longer feeds fresh air to the fire.'),
    ('fire', 'fireDampers', ['static-fire-dampers', 'multi-blade-fire-dampers', 'ceiling-dampers'], 'Fire dampers close',
     'Fusible links melt at 74 °C: the curtain fire damper drops in the compartment wall, the multi-blade fire damper seals the riser and ceiling dampers close.'),
    ('isolate', 'overview', ['combination-fire-smoke-dampers', 'airfoil-blade-combination-fire-smoke-dampers', '3v-blade-combination-fire-smoke-dampers', 'corridor-dampers'], 'Smoke isolation on every floor',
     'Combination fire & smoke dampers and corridor dampers close on the other floors, so smoke cannot travel through the ductwork.'),
    ('extract', 'extract', ['airfoil-blade-smoke-dampers', 'non-coated-fire-rated-ductwork'], 'Smoke extraction opens',
     'On the fire floor the airfoil-blade smoke damper opens. Smoke is drawn into SAFE4 fire-rated ductwork, which crosses the compartment wall without a damper.'),
    ('fans', 'roof', ['smoke-fans'], 'Smoke exhaust fans at full speed',
     'The roof smoke exhaust fans ramp up and discharge hot smoke above the roof, keeping the floor below tenable.'),
    ('stair', 'stair', ['axial-fans', 'round-silencer', 'backdraft-dampers', 'pressure-relief-dampers'], 'Escape stair pressurised',
     'The axial fan pushes fresh air through the round silencer and backdraft damper into the stair. Pressure relief dampers keep the doors easy to open.'),
    ('safe', 'overview', [], 'Escape routes stay clear',
     'Smoke is contained and extracted, the stair is smoke-free and people can evacuate safely.'),
]

STRINGS = {
    'loading': 'Loading 3D scene…',
    'fly': 'Locate in tower',
    'other': 'Featured in other scenes',
    'notInScene': 'Shown in a future scene',
    'step': 'Step',
    'of': 'of',
    'run': 'Run fire scenario',
    'reset': 'Reset scenario',
    'running': 'Fire scenario running',
}

CERT_RE = re.compile(r'\b(UL ?555[CS]?|ULC|EN ?12101-3|EN ?1366(?:-\d+)?|BS ?476(?:-\d+)?|NFPA ?96|AMCA|ATEX|SMACNA|DW ?/?144|AHRI)\b')
CERT_TOP = {'life-safety-dampers': ['UL'], 'corridor-smoke-management-system-dampers': ['UL'], 'fans': ['AMCA'],
            'commercial-control-dampers': ['AMCA'], 'louvers': ['AMCA'], 'sound-attenuators': ['CERTIFIRE', 'INTERTEK'],
            'vav-boxes': ['AHRI (IN PROGRESS)'], 'hvac-ductwork': ['SMACNA', 'DW/144'],
            'non-coated-fire-rated-ductwork': ['CERTIFIRE', 'UL'], 'kitchen-exhaust-grease-duct-insulation': ['INTERTEK', 'UL', 'ULC']}


def certs(p, BY):
    txt = ' '.join([p['name'], p.get('teaser') or ''] + (p.get('desc') or []) + (p.get('bullets') or []))
    found = []
    for m in CERT_RE.findall(txt):
        m = re.sub(r'^(UL|EN|BS|NFPA) ?', r'\1 ', m).replace('DW ', 'DW').replace('DW144', 'DW/144')
        if m not in found: found.append(m)
    top = p['slug'] if not p['parent'] else p['parent']
    top = BY[top]['parent'] or top
    for c in CERT_TOP.get(p['slug'], CERT_TOP.get(top, [])):
        if c not in found and not (c == 'UL' and any(x.startswith('UL ') for x in found)): found.append(c)
    return found[:5]


def page(P, BY, e, cut, I, FAM_COLOR, layout, ROOT, VER):
    leaves = [p for p in P if not p['children']]
    assert {p['slug'] for p in leaves} == set(TOWER) | set(OTHER), ({p['slug'] for p in leaves} ^ (set(TOWER) | set(OTHER)))
    fname = dict(FLOORS)
    fams = list(FAM_COLOR)

    def row(p, sub, other=False):
        return (f'<button class="l3-row{" l3-off" if other else ""}" data-slug="{p["slug"]}" style="--c:{FAM_COLOR[p["family"]]}">'
                f'<img src="{cut(p["image"] or p.get("cat_image"))}" alt="" loading="lazy" width="40" height="40">'
                f'<span><b>{e(p["name"])}</b><small>{e(sub)}</small></span></button>')

    groups = ''
    for f in fams:
        rows = ''.join(row(BY[s], fname[TOWER[s][0]]) for s in TOWER if BY[s]['family'] == f)
        if rows: groups += f'<div class="l3-group" style="--c:{FAM_COLOR[f]}"><h4>{e(f)}</h4>{rows}</div>'
    groups += f'<div class="l3-group l3-group-other"><h4>{e(STRINGS["other"])}</h4>{"".join(row(BY[s], SCENE_SOON[OTHER[s][0]], True) for s in OTHER)}</div>'

    data, json_out = '', []
    for s, (fl, where) in list(TOWER.items()) + list(OTHER.items()):
        p = BY[s]
        cs = certs(p, BY)
        scene = 'tower' if s in TOWER else OTHER[s][0]
        loc = fname[fl] if s in TOWER else SCENE_SOON[fl]
        data += (f'<div class="l3-pd" data-slug="{s}" data-scene="{scene}" data-floor="{fl}" data-color="{FAM_COLOR[p["family"]]}" data-img="{cut(p["image"] or p.get("cat_image"))}">'
                 f'<b>{e(p["name"])}</b><i>{e(p["family"])}</i><em>{e(loc)}</em><p class="w">{e(where)}</p><p class="t">{e(p.get("teaser") or "")}</p>'
                 f'{"".join(f"<s>{e(c)}</s>" for c in cs)}<a href="/products/{s}/">{e(p["name"])}</a></div>')
        json_out.append({'slug': s, 'name': p['name'], 'family': p['family'], 'scene': scene, 'floor': fl if s in TOWER else None,
                         'where': where, 'teaser': p.get('teaser') or '', 'certifications': cs,
                         'image': cut(p['image'] or p.get('cat_image')), 'url': f'/products/{s}/'})
    d = ROOT / 'assets' / 'data'; d.mkdir(parents=True, exist_ok=True)
    (d / 'lab-products.json').write_text(json.dumps(json_out, ensure_ascii=False, indent=1))

    data += ''.join(f'<span data-k="role_{k}">{e(v)}</span>' for k, v in ROLES.items())
    data += ''.join(f'<span data-k="{k}">{e(v)}</span>' for k, v in STRINGS.items())
    data += ''.join(f'<span data-k="floor_{k}">{e(v)}</span>' for k, v in FLOORS)

    steps = ''.join(f'<li data-step="{sid}" data-cam="{cam}" data-p="{" ".join(ps)}"><b>{e(t)}</b><span>{e(x)}</span><div class="l3-chips"></div></li>'
                    for sid, cam, ps, t, x in STEPS)
    scenes = ''.join(
        f'<button class="l3-scene{" on" if on else ""}" {"aria-pressed=true" if on else "disabled"} data-scene="{k}">{I(ic)}<span>{e(n)}</span>{"" if on else "<small>Coming soon</small>"}</button>'
        for k, ic, n, on in SCENES)
    legend = ''.join(f'<span style="--c:{c}"><i></i>{e(t)}</span>' for c, t in
                     [('#4da3ff', 'Supply air'), ('#6ff0ff', 'Fresh air'), ('#ffa24a', 'Kitchen exhaust'), ('#d0d3d8', 'Smoke extract'), ('#a9f0ff', 'Stair pressurisation')])

    mods = {}
    for fn in sorted(os.listdir(os.path.join(ROOT, 'assets/js/lab3d'))):
        if fn.endswith('.js'):
            h = hashlib.md5(open(os.path.join(ROOT, 'assets/js/lab3d', fn), 'rb').read()).hexdigest()[:10]
            mods['/assets/js/lab3d/' + fn] = f'/assets/js/lab3d/{fn}?v={h}'
    imap = json.dumps({'imports': {'three': '/assets/vendor/three/three.module.min.js', 'three/addons/': '/assets/vendor/three/addons/', **mods}}, separators=(',', ':'))
    body = f'''<section class="l3" data-l3>
  <div class="l3-stage">
    <canvas class="l3-canvas" role="img" aria-label="3D cutaway of a high-rise tower showing where CVS products are installed"></canvas>
    <div class="l3-pins" aria-hidden="true"></div>
    <div class="l3-intro"><span class="eyebrow">Product Lab · 3D</span><h1>Inside a high-rise tower</h1>
      <p>Every CVS product, installed where it works. Select a product to inspect it, follow the airflow, or run the fire scenario.</p></div>
    <nav class="l3-scenes" aria-label="Scenes">{scenes}</nav>
    <div class="l3-legend" aria-hidden="true">{legend}</div>
    <div class="l3-bar" role="toolbar" aria-label="Scene controls">
      <button class="l3-tb l3-tb-list" data-act="list" aria-label="Products">{I("grid")}<span>Products</span></button>
      <button class="l3-tb on" data-act="air" aria-pressed="true" aria-label="Airflow"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M3 8h11a3 3 0 1 0-3-3M3 12h16a3 3 0 1 1-3 3M3 16h8"/></svg><span>Airflow</span></button>
      <button class="l3-tb on" data-act="labels" aria-pressed="true" aria-label="Labels"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="17" r="2.5"/><path d="M12 14.5V4M12 4h7"/></svg><span>Labels</span></button>
      <button class="l3-tb" data-act="home" aria-label="Reset view"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg><span>Reset view</span></button>
      <button class="l3-firebtn" data-act="fire"><i></i><span class="l3-fire-run">Run fire scenario</span><span class="l3-fire-reset">Reset scenario</span></button>
    </div>
    <div class="l3-fire" hidden aria-live="polite">
      <div class="l3-fire-head"><span class="eyebrow">Fire scenario · Level 4</span><span class="l3-fire-n mono"></span></div>
      <ol class="l3-steps">{steps}</ol>
      <div class="l3-fire-bar"><i></i></div>
    </div>
    <div class="l3-load" role="status"><span></span>{e(STRINGS["loading"])}</div>
    <div class="l3-nogl" hidden><span class="eyebrow">Product Lab</span><h2>3D view unavailable</h2><p>Your browser or device does not support WebGL, which the interactive 3D tower needs. You can still browse every product and its documents.</p><a class="btn btn-primary" href="/products/">Browse all products {I("arrow")}</a></div>
    <p class="l3-hint">Drag to orbit · scroll to zoom · right-drag to pan</p>
  </div>
  <aside class="l3-list" aria-label="Products in this scene">
    <div class="l3-list-head"><div><span class="eyebrow">In this scene</span><b class="l3-count">{len(TOWER)} products</b></div><button class="l3-x" data-act="list" aria-label="Close">{I("x")}</button></div>
    <label class="l3-search">{I("search")}<input type="search" placeholder="Search products" aria-label="Search products"></label>
    <div class="l3-groups">{groups}<p class="l3-empty" hidden>No products match your search.</p></div>
  </aside>
  <aside class="l3-detail" aria-label="Product detail" hidden>
    <button class="l3-x l3-dclose" data-act="close" aria-label="Close">{I("x")}</button>
    <div class="l3-view"><canvas class="l3-vcanvas" aria-hidden="true"></canvas><img class="l3-photo" alt="" hidden>
      <div class="l3-vtabs" role="tablist"><button class="on" data-v="3d" role="tab" aria-selected="true">3D model</button><button data-v="photo" role="tab" aria-selected="false">Photo</button></div>
      <span class="l3-vhint mono">Drag to rotate</span></div>
    <div class="l3-dbody"><span class="l3-dfam eyebrow"></span><h2 class="l3-dname"></h2><span class="l3-dloc mono"></span><p class="l3-dwhere"></p>
      <div class="l3-dcerts"></div><p class="l3-dfire"></p><p class="l3-dteaser"></p>
      <div class="l3-dact"><a class="btn btn-primary btn-sm l3-dlink" href="/products/">View product page {I("arrow")}</a><button class="btn btn-ghost btn-sm" data-act="locate">Locate in tower</button></div></div>
  </aside>
  <div class="l3-data" hidden>{data}</div>
</section>
<script type="importmap">{imap}</script>
<script type="module" src="{mods['/assets/js/lab3d/main.js']}"></script>'''
    layout('/product-lab/', 'Product Lab – Inside a high-rise tower in 3D | CVS',
           'An interactive 3D high-rise tower showing where every CVS HVAC, fire and smoke damper, fan, louver, attenuator and passive fire protection product is installed, with live airflow and a fire-scenario demo.',
           body, active='/product-lab/', scripts=('main',))
