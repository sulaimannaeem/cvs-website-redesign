"""Product Lab: full-screen interactive building showing where every product goes."""

ZONES = [
    ('roof', 'R', 'Roof & plant deck', 'Fresh air comes in, smoke and exhaust go out, and the plant is kept quiet.', (330, 30, 900, 190)),
    ('offices', 'L5', 'Offices', 'Balanced, quiet and comfortable air for every zone of the open-plan floor.', (340, 130, 880, 150)),
    ('datacentre', 'L4', 'Data centre', 'Precise cooling airflow and fast isolation for mission-critical white space.', (340, 230, 880, 150)),
    ('corridor', 'L3', 'Corridors & escape routes', 'Corridor smoke management keeps escape routes clear of smoke.', (340, 330, 880, 150)),
    ('kitchen', 'L2', 'Restaurant & kitchen', 'Fire-rated grease extract, and fire dampers wherever ducts cross a compartment wall.', (340, 430, 880, 150)),
    ('lobby', 'L1', 'Lobby', 'Weatherproof louvers and accessible ductwork at street level.', (340, 530, 900, 190)),
    ('carpark', 'B1', 'Basement car park', 'Jet fans move fresh air and smoke without any ductwork.', (340, 660, 920, 200)),
    ('tunnel', '', 'Road tunnel', 'Severe-duty fans and dampers for tunnel ventilation and smoke control.', (1200, 640, 400, 290)),
    ('industrial', '', 'Industrial plant', 'Explosion-proof and heavy-duty equipment for hazardous process areas.', (0, 470, 360, 260)),
]
ZNAME = {z[0]: z[2] for z in ZONES}

# slug, x, y, zone, where it goes, fire-scenario state
PLACES = [
    ('smoke-fans', 470, 116, 'roof', 'Roof-mounted smoke extract fan. During a fire it pulls smoke up the fire-rated riser and out of the building.', 'run'),
    ('axial-fans', 555, 116, 'roof', 'Axial fan supplying fresh air to pressurise the escape stair, and for general supply and extract duty.', 'run'),
    ('acoustical-louvers', 640, 112, 'roof', 'Acoustic louver screen around the plant deck, reducing equipment noise for neighbours.', None),
    ('rectangular-silencer', 920, 124, 'roof', 'Attenuator on the air handling unit outlet, cutting fan noise before it travels down the ductwork.', None),
    ('centrifugal-fans', 1010, 116, 'roof', 'Centrifugal fan at the top of the kitchen extract riser, drawing grease-laden air from the kitchen hood.', None),
    ('backdraft-dampers', 1060, 72, 'roof', 'Backdraft damper on the exhaust outlet, preventing reverse airflow when the fan stops.', 'open'),
    ('sand-trap-louvers', 1180, 98, 'roof', 'Fresh-air intake louver that separates sand and dust before it reaches the plant.', None),
    ('wind-driven-rain-louvers', 1180, 134, 'roof', 'Intake louver that rejects wind-driven rain at the plant room wall.', None),

    ('spiral-round-seamed-ductwork', 470, 176, 'offices', 'Spiral round ductwork distributing supply air across the open-plan office.', None),
    ('round-dampers', 545, 176, 'offices', 'Round control damper balancing airflow in the branch ducts.', None),
    ('rectangular-ductwork', 625, 176, 'offices', 'Main rectangular supply duct running through the ceiling void from the riser.', None),
    ('pressure-independent-vav-cav-boxes', 710, 190, 'offices', 'Pressure-independent VAV box delivering exactly the airflow each zone needs, whatever the duct pressure.', 'off'),
    ('ceiling-dampers', 795, 196, 'offices', 'Ceiling radiation damper keeping the fire-rated ceiling intact at diffuser openings.', 'close'),
    ('bypass-vav-cav-boxes', 880, 190, 'offices', 'Bypass VAV box for zones served by constant-volume air handling units.', 'off'),
    ('round-silencer', 965, 176, 'offices', 'Round silencer in the branch duct, keeping meeting rooms quiet.', None),
    ('square-rectangular-access-doors', 1050, 176, 'offices', 'Access door in the duct for inspecting and cleaning dampers and coils.', None),

    ('rectangular-dampers', 560, 276, 'datacentre', 'Rectangular control dampers modulating cooling air to the server aisles.', None),
    ('multi-blade-fire-dampers', 700, 276, 'datacentre', 'Multi-blade fire damper on large ducts passing through the data hall fire wall.', 'close'),
    ('airfoil-blade-smoke-dampers', 880, 276, 'datacentre', 'Low-leakage airfoil-blade smoke damper isolating the data hall air system on smoke detection.', 'close'),
    ('airfoil-blade-combination-fire-smoke-dampers', 1100, 276, 'datacentre', 'Combination fire/smoke damper where the main duct leaves the riser shaft.', 'close'),
    ('adjustable-louvers', 1180, 306, 'datacentre', 'Adjustable louver on the facade, controlling outside air for free cooling.', None),

    ('out-of-wall-front-access-smoke-dampers', 480, 376, 'corridor', 'Smoke damper installed out of the wall with front access, for tight corridor ceilings.', 'open'),
    ('out-of-wall-and-front-access-dampers', 570, 376, 'corridor', 'Corridor smoke management damper serviced from the front where the wall itself cannot be reached.', 'open'),
    ('corridor-dampers', 660, 394, 'corridor', 'UL-classified corridor damper in the corridor ceiling, part of the corridor smoke management system.', 'open'),
    ('smoke-dampers', 760, 376, 'corridor', 'Smoke damper controlling how smoke moves through the duct system during a fire.', 'open'),
    ('3v-blade-smoke-dampers', 850, 376, 'corridor', '3V-blade smoke damper on the corridor branch duct.', 'open'),
    ('out-of-wall-front-access-combination-fire-smoke-dampers', 940, 376, 'corridor', 'Combination fire/smoke damper with out-of-wall, front-access installation.', 'open'),
    ('3v-blade-combination-fire-smoke-dampers', 1100, 376, 'corridor', '3V-blade combination fire/smoke damper where the corridor duct crosses into the riser.', 'open'),
    ('pressure-relief-dampers', 430, 412, 'corridor', 'Pressure relief damper on the stair core, venting excess pressure while the stair is pressurised.', 'open'),

    ('true-round-smoke-dampers', 470, 476, 'kitchen', 'True-round smoke damper on round branch ducts in the restaurant.', 'close'),
    ('dynamic-fire-dampers', 550, 476, 'kitchen', 'Dynamic fire damper, rated to close against airflow in systems that keep running during a fire.', 'close'),
    ('static-fire-dampers', 630, 476, 'kitchen', 'Static fire damper for systems that shut down on a fire alarm.', 'close'),
    ('true-round-combination-fire-smoke-dampers', 710, 476, 'kitchen', 'True-round combination fire/smoke damper at a fire-rated wall on round duct.', 'close'),
    ('fire-dampers', 800, 476, 'kitchen', 'Fire damper where the duct passes through the compartment wall between restaurant and kitchen.', 'close'),
    ('kitchen-exhaust-grease-duct-insulation', 930, 500, 'kitchen', 'Grease duct insulation wrapped around the kitchen extract duct, to NFPA 96.', None),
    ('fire-rated-access-doors', 1010, 500, 'kitchen', 'Fire-rated access door on the grease duct for cleaning and inspection.', None),
    ('combination-fire-smoke-dampers', 1100, 476, 'kitchen', 'Combination fire/smoke damper at the riser connection on this floor.', 'close'),

    ('round-access-doors', 700, 576, 'lobby', 'Round access door on the spiral duct for inspection.', None),
    ('combination-louvers', 1180, 630, 'lobby', 'Combination louver on the lobby facade: weather protection and airflow control in one.', None),
    ('non-coated-fire-rated-ductwork', 1125, 528, 'kitchen', 'Fire-rated ductwork forming the smoke and kitchen extract riser through every floor, with no coating needed.', 'open'),

    ('car-park-jet-fans', 720, 730, 'carpark', 'Jet fans push air and smoke towards the extract points, with no ductwork needed.', None),
    ('fixed-louvers', 1210, 680, 'carpark', 'Fixed louver on the car park fresh-air intake at street level.', None),

    ('tunnel-dampers', 1400, 728, 'tunnel', 'Heavy-duty tunnel damper in the ventilation shaft, opening or isolating the shaft as needed.', None),
    ('tunnel-ventilation-fans', 1480, 784, 'tunnel', 'Reversible jet fans at the tunnel crown, controlling air quality and the direction of smoke.', None),

    ('atex-ex', 110, 636, 'industrial', 'ATEX-certified fan for explosive atmospheres in the process area.', None),
    ('industrial-dampers', 200, 606, 'industrial', 'Heavy-duty industrial damper for process and high-temperature airflow.', None),
]

FIRE_LBL = {'close': 'Closed', 'open': 'Open', 'run': 'Running', 'off': 'Shut down'}

FLOORS = [('roof', 80, 150), ('offices', 150, 250), ('datacentre', 250, 350), ('corridor', 350, 450), ('kitchen', 450, 550), ('lobby', 550, 700), ('carpark', 700, 840)]


def scene(P, BY, e, FAM_COLOR):
    s = []
    a = s.append
    a('''<defs>
<radialGradient id="lab-sky" cx="70%" cy="10%" r="80%"><stop offset="0" stop-color="#1a2a4a" stop-opacity=".55"/><stop offset=".55" stop-color="#0a0f1c" stop-opacity=".4"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
<linearGradient id="lab-earth" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#16110d"/><stop offset="1" stop-color="#050505"/></linearGradient>
<radialGradient id="lab-fire" cx="50%" cy="80%" r="60%"><stop offset="0" stop-color="#ffd25a"/><stop offset=".35" stop-color="#ff6a1f"/><stop offset="1" stop-color="#ff2d1f" stop-opacity="0"/></radialGradient>
<pattern id="lab-grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="rgba(240,240,250,.045)"/></pattern>
<pattern id="lab-slats" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M0 1h6" stroke="rgba(240,240,250,.55)" stroke-width="1.4"/></pattern>
<pattern id="lab-hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0v8" stroke="rgba(255,178,30,.5)" stroke-width="3"/></pattern>
</defs>
<rect width="1600" height="960" fill="url(#lab-grid)"/><rect width="1600" height="700" fill="url(#lab-sky)"/>
<rect y="700" width="1600" height="260" fill="url(#lab-earth)"/><path class="ground" d="M0 700H1600"/>''')
    # zone hit areas
    for z, y0, y1 in FLOORS:
        x0 = 360 if z != 'roof' else 360
        a(f'<rect class="zone-hit" data-zone="{z}" x="{x0}" y="{y0}" width="820" height="{y1 - y0}"/>')
    a('<rect class="zone-hit" data-zone="tunnel" x="1230" y="740" width="340" height="170"/><rect class="zone-hit" data-zone="industrial" x="20" y="540" width="240" height="160"/>')

    # building shell, floors, labels
    a('<rect class="shell" x="360" y="150" width="820" height="690"/><rect class="shell soft" x="640" y="80" width="540" height="70"/>')
    for z, y0, y1 in FLOORS[1:]:
        a(f'<path class="slab" d="M360 {y0}H1180"/>')
    lv = {z[0]: (z[1], z[2]) for z in ZONES}
    for z, y0, y1 in FLOORS:
        code, name = lv[z]
        a(f'<text class="lvl" x="350" y="{y0 + 18}" text-anchor="end"><tspan class="code">{code}</tspan> {e(name)}</text>')
    # stair core + riser
    a('<rect class="core" x="360" y="150" width="70" height="690"/>')
    for z, y0, y1 in FLOORS[1:]:
        h = y1 - y0
        a(f'<path class="stair" d="M368 {y1 - 4} l27 -{h / 2 - 6} M395 {y0 + h / 2 + 2} l27 -{h / 2 - 8}"/>')
    a('<text class="tag" x="395" y="166" text-anchor="middle">Stair</text>')
    a('<rect class="core" x="1100" y="80" width="50" height="760"/><text class="tag" x="1125" y="852" text-anchor="middle">Riser</text>')
    a('<rect class="duct-v" x="1113" y="96" width="24" height="734"/>')
    # horizontal ducts + ceilings + diffusers
    for z, y0, y1 in FLOORS[1:6]:
        yd = y0 + 26
        a(f'<path class="ceil" d="M430 {y0 + 44}H1100"/><path class="duct" d="M440 {yd}H1113"/><path class="flow air" d="M1113 {yd}H440"/>')
        for x in range(500, 1090, 120):
            a(f'<path class="stub" d="M{x} {yd}V{y0 + 42}"/><rect class="diff" x="{x - 9}" y="{y0 + 42}" width="18" height="4"/>')
    a('<path class="flow air" d="M1125 96V630"/>')
    # fire walls
    for x, y0, y1 in ((700, 250, 350), (800, 450, 550), (600, 350, 450)):
        a(f'<path class="fwall" d="M{x} {y0}V{y1}"/>')
    # roof plant
    a('''<path class="roofduct" d="M470 140H1113"/>
<g class="fan big" transform="translate(470 116)"><circle r="17" class="fan-ring"/><g class="blades"><path d="M0 -14V14M-14 0H14M-10 -10L10 10M10 -10L-10 10"/></g></g><path class="stand" d="M462 133v7M478 133v7"/>
<g transform="translate(555 116)"><rect x="-22" y="-12" width="44" height="24" rx="4" class="unit"/><g class="fan sm"><circle r="9" class="fan-ring"/><g class="blades"><path d="M0 -7V7M-7 0H7"/></g></g></g>
<rect x="636" y="90" width="10" height="50" fill="url(#lab-slats)" class="louv"/>
<rect class="unit" x="700" y="96" width="200" height="44" rx="3"/><text class="tag" x="800" y="122" text-anchor="middle">AHU</text>
<rect class="unit" x="900" y="106" width="40" height="30"/><path class="stroke" d="M910 108v26M920 108v26M930 108v26"/>
<path class="unit" d="M992 136v-30a18 18 0 1 1 36 0v30z"/><g class="fan sm" transform="translate(1010 112)"><circle r="9" class="fan-ring"/><g class="blades"><path d="M0 -7V7M-7 0H7"/></g></g>
<path class="duct thin" d="M1028 112H1060V72"/><rect x="1052" y="64" width="16" height="10" class="unit"/>
<rect x="1176" y="86" width="10" height="24" fill="url(#lab-slats)" class="louv"/><rect x="1176" y="122" width="10" height="24" fill="url(#lab-slats)" class="louv"/>''')
    # offices furniture
    for x in range(470, 1090, 96):
        a(f'<path class="stroke" d="M{x} 232h44M{x + 4} 232v16M{x + 40} 232v16"/><rect class="stroke" x="{x + 14}" y="220" width="16" height="11" rx="1"/>')
    for x in (700, 870):
        a(f'<rect class="unit" x="{x - 16}" y="180" width="32" height="14" rx="2"/>')
    # data centre racks
    for x in range(460, 1090, 54):
        a(f'<rect class="rack" x="{x}" y="296" width="36" height="52" rx="2"/><path class="led" d="M{x + 6} 306h4M{x + 6} 316h4M{x + 6} 326h4M{x + 6} 336h4"/>')
    # corridor doors + people
    for x in range(450, 1090, 72):
        a(f'<rect class="stroke" x="{x}" y="408" width="20" height="42"/><circle cx="{x + 16}" cy="430" r="1.6" fill="rgba(240,240,250,.5)"/>')
    a('<g class="exit"><rect x="440" y="358" width="34" height="12" rx="2"/><text x="457" y="367" text-anchor="middle">EXIT</text></g>')
    # restaurant + kitchen
    for x in range(480, 780, 70):
        a(f'<path class="stroke" d="M{x - 18} 528h36M{x} 528v20"/><circle class="stroke" cx="{x - 22}" cy="534" r="5"/><circle class="stroke" cx="{x + 22}" cy="534" r="5"/>')
    a('''<path class="unit" d="M880 520l14-14h112l14 14z"/><rect class="stroke" x="880" y="530" width="140" height="20"/>
<path class="duct grease" d="M950 506V500H1113"/>''')
    # lobby
    a('''<path class="glass" d="M1150 580V700M1165 580V700"/><rect class="stroke" x="560" y="660" width="120" height="40" rx="3"/>
<path class="stroke" d="M840 700v-34a14 14 0 0 1 28 0v34M940 700v-34a14 14 0 0 1 28 0v34"/>''')
    # car park
    for x in range(470, 1090, 150):
        a(f'<path class="car" d="M{x} 830v-12l10-12h44l12 12h14v12z"/><circle class="wheel" cx="{x + 14}" cy="832" r="6"/><circle class="wheel" cx="{x + 64}" cy="832" r="6"/>')
    for x in (560, 720, 900):
        a(f'<g transform="translate({x} 730)"><rect class="unit" x="-26" y="-8" width="52" height="16" rx="8"/><path class="flow jet" d="M30 0H90"/></g>')
    a('''<path class="shaft" d="M1195 700V668H1225V700"/><rect x="1197" y="670" width="26" height="22" fill="url(#lab-slats)" class="louv"/>
<path class="flow air" d="M1210 676V840"/>''')
    # tunnel
    a('''<path class="tunnel" d="M1240 900V810Q1240 750 1300 750H1500Q1560 750 1560 810V900Z"/><path class="road" d="M1240 900H1560M1250 880H1550"/>
<path class="shaft" d="M1385 700V752M1415 700V752"/><rect x="1388" y="722" width="24" height="12" class="unit"/><path class="flow air" d="M1400 760V690"/>
<g transform="translate(1320 784)"><rect class="unit" x="-24" y="-8" width="48" height="16" rx="8"/></g><g transform="translate(1480 784)"><rect class="unit" x="-24" y="-8" width="48" height="16" rx="8"/></g>
<path class="flow jet" d="M1270 800H1540"/>
<g class="tcar"><path class="car" d="M0 896v-12l10-12h44l12 12h14v12z"/></g>''')
    # industrial
    a('''<path class="shell" d="M30 700V590L70 560V590L110 560V590L150 560V590L190 560V590L230 560V590H250V700Z"/>
<rect x="30" y="690" width="220" height="10" fill="url(#lab-hatch)"/>
<circle class="stroke" cx="170" cy="660" r="18"/><circle class="stroke" cx="215" cy="664" r="14"/>
<path class="duct thin" d="M110 636V575M200 606H250"/><g class="fan sm" transform="translate(110 636)"><circle r="10" class="fan-ring"/><g class="blades"><path d="M0 -8V8M-8 0H8"/></g></g>
<text class="lvl" x="30" y="545">Industrial · ATEX</text><text class="lvl" x="1240" y="736">Road tunnel</text>''')
    # fire-scenario effects
    a('''<g class="fx-fire">
<ellipse cx="760" cy="440" rx="70" ry="38" fill="url(#lab-fire)" class="flame"/>
<path class="flow smoke" d="M760 428V376H1125V140H470"/>
<path class="flow press" d="M395 140V840"/>
<text class="alarm" x="760" y="456" text-anchor="middle">Fire</text></g>''')
    # pins
    for slug, x, y, z, where, fire in PLACES:
        p = BY[slug]
        c = FAM_COLOR[p['family']]
        fs = f' data-fire="{fire}"' if fire else ''
        a(f'<g class="pin" data-slug="{slug}" data-zone="{z}" data-fam="{e(p["family"])}"{fs} style="--c:{c}" transform="translate({x} {y})" tabindex="0" role="button" aria-label="{e(p["name"])}">'
          f'<g class="pi"><circle class="halo" r="15"/><circle class="ring" r="9"/><circle class="dot" r="4.5"/><path class="xmark" d="M-4 -4L4 4M4 -4L-4 4"/></g></g>')
    return '<svg class="lab-svg" viewBox="0 0 1600 960" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Interactive building showing where each product is installed">' + ''.join(s) + '</svg>'


def page(P, BY, e, cut, I, FAM_COLOR, layout):
    placed = {x[0] for x in PLACES}
    leaves = {p['slug'] for p in P if not p['children']}
    assert leaves == placed, (leaves - placed, placed - leaves)
    place = {x[0]: x for x in PLACES}
    fams = list(FAM_COLOR)

    chips = ''.join(f'<button class="fam-chip" data-fam="{e(f)}" aria-pressed="true" style="--c:{FAM_COLOR[f]}"><i></i>{e(f)}<span>{sum(1 for s in placed if BY[s]["family"] == f)}</span></button>' for f in fams)
    groups = ''
    for f in fams:
        rows = ''
        for s, *_ in PLACES:
            p = BY[s]
            if p['family'] != f: continue
            rows += (f'<button class="lab-row" data-slug="{s}" style="--c:{FAM_COLOR[f]}"><img src="{cut(p["image"] or p.get("cat_image"))}" alt="" loading="lazy" width="44" height="44">'
                     f'<span><b>{e(p["name"])}</b><small>{e(ZNAME[place[s][3]])}</small></span></button>')
        groups += f'<div class="lab-group" data-fam="{e(f)}" style="--c:{FAM_COLOR[f]}"><h4>{e(f)}</h4>{rows}</div>'

    zchips = ''.join(f'<button class="zchip" data-zone="{z}" data-box="{" ".join(map(str, box))}"><b>{code or "·"}</b>{e(name)}<span class="ztext" hidden>{e(t)}</span></button>' for z, code, name, t, box in ZONES)

    infos = ''
    for s, x, y, z, where, fire in PLACES:
        p = BY[s]
        par = BY.get(p['parent']) if p['parent'] else None
        bl = ''.join(f'<li>{e(b)}</li>' for b in (p.get('bullets') or [])[:3])
        fl = f'<p class="fire-state" data-fire="{fire}"><i></i>Fire scenario: <b>{FIRE_LBL[fire]}</b></p>' if fire else ''
        infos += f'''<article class="lab-info" data-slug="{s}" hidden style="--c:{FAM_COLOR[p['family']]}">
  <div class="li-img"><img src="{cut(p['image'] or p.get('cat_image'))}" alt="{e(p['name'])}" loading="lazy"></div>
  <span class="li-fam">{e(p['family'])}{f' · {e(par["name"])}' if par and par['name'] != p['family'] else ''}</span>
  <h3>{e(p['name'])}</h3>
  <div class="li-where"><span>Where it goes · {e(ZNAME[z])}</span><p>{e(where)}</p></div>{fl}
  {f'<ul>{bl}</ul>' if bl else f'<p class="li-teaser">{e(p.get("teaser", ""))}</p>'}
  <div class="li-actions"><a class="btn btn-primary btn-sm" href="/products/{s}/">Product details {I("arrow")}</a>{f'<span class="li-docs">{p["doc_count"]} documents</span>' if p.get('doc_count') else ''}</div>
</article>'''

    body = f'''<section class="lab" data-lab>
  <aside class="lab-side">
    <div class="lab-head"><span class="eyebrow">Product Lab</span><h1>See what goes where.</h1>
      <p>Every CVS product, installed in one building. Tap a pin, switch on the fire scenario, or take the guided tour.</p></div>
    <label class="lab-search">{I("search")}<input type="search" placeholder="Search products" aria-label="Search products"></label>
    <div class="fam-chips">{chips}</div>
    <div class="lab-list">{groups}<p class="lab-empty" hidden>No products match your search.</p></div>
  </aside>
  <div class="lab-stage">
    <div class="lab-bar">
      <div class="seg" role="group" aria-label="Scenario"><button class="on" data-mode="normal"><i class="dot-air"></i>Normal operation</button><button data-mode="fire"><i class="dot-fire"></i>Fire scenario</button></div>
      <button class="lab-btn tour-btn" data-tour aria-label="Guided tour">{I("arrow")}<span>Guided tour</span></button>
      <div class="zoom"><button class="lab-btn" data-zoom="in" aria-label="Zoom in">+</button><button class="lab-btn" data-zoom="out" aria-label="Zoom out">−</button><button class="lab-btn" data-zoom="reset" aria-label="Reset view">{I("grid")}</button></div>
    </div>
    <div class="lab-canvas">{scene(P, BY, e, FAM_COLOR)}</div>
    <div class="lab-hud" hidden><b><i></i>Fire detected · L3 Corridors</b><p>Smoke control sequence active: fire dampers closed, smoke dampers open on the fire floor, smoke fans running and the stair pressurised.</p>
      <div class="hud-key"><span data-fire="close"><i></i>{FIRE_LBL["close"]}</span><span data-fire="open"><i></i>{FIRE_LBL["open"]}</span><span data-fire="run"><i></i>{FIRE_LBL["run"]}</span><span data-fire="off"><i></i>{FIRE_LBL["off"]}</span></div></div>
    <div class="lab-tour" hidden><span class="tour-n"></span><h3></h3><p></p><div class="tour-nav"><button class="lab-btn" data-tour-prev aria-label="Previous">{I("left")}</button><button class="lab-btn" data-tour-next aria-label="Next">{I("arrow")}</button><button class="lab-btn" data-tour-stop aria-label="End tour">{I("x")}</button></div></div>
    <div class="lab-zones">{zchips}</div>
    <div class="lab-tip" hidden></div>
    <div class="lab-card" hidden><button class="lab-close" aria-label="Close">{I("x")}</button>{infos}
      <div class="li-step"><button class="lab-btn" data-step="-1" aria-label="Previous product">{I("left")}</button><span class="li-count"></span><button class="lab-btn" data-step="1" aria-label="Next product">{I("arrow")}</button></div></div>
    <p class="lab-hint"><i></i>Drag to pan · scroll or pinch to zoom · tap a pin</p>
  </div>
</section>'''
    layout('/product-lab/', 'Product Lab – See what goes where | CVS',
           'An interactive building showing where every CVS HVAC, damper, fan, louver and passive fire protection product is installed, including a live fire-scenario demo.',
           body, active='/product-lab/', scripts=('main', 'lab'))
