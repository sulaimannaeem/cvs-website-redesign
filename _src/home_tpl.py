COORDS = {'United Arab Emirates': '25.33° N  55.42° E', 'Saudi Arabia': '26.42° N  50.10° E', 'Qatar': '25.29° N  51.53° E', 'Egypt': '28.11° N  30.75° E'}

CHAPTERS = [
    dict(slug='non-coated-fire-rated-ductwork', fam='Passive Fire Protection', title='SAFE4 Fire-Resisting Ductwork', img='non-coated-fire-resisting-ductwork-product.webp',
         text='A non-coated system for multi-compartment and single-compartment installations, including smoke extracts, kitchen extracts, pressurization and ventilation systems.',
         specs=[('4 HRS', 'Stability & integrity'), ('3 HRS', 'Insulation, up to'), ('1100 °C', 'Rated temperature')], tick='BS 476-24 · EN 1366-1/-8/-9'),
    dict(slug='life-safety-dampers', fam='Life Safety Dampers', title='UL Classified Life Safety Dampers', img='ul-classified-life-safety-dampers-product.webp',
         text='Fire, smoke, combination fire & smoke, corridor and ceiling dampers designed to prevent the spread of flame and smoke through ductwork and building openings.',
         specs=[('1½ / 3 HR', 'Fire endurance ratings'), ('4000 FPM', 'Smoke damper velocity'), ('Class I', 'Leakage rating')], tick='UL 555 · UL 555S · NFPA 90A'),
    dict(slug='fans', fam='Fans & Air Movement', title='NOVENCO® Fans', img='cut/Axial-Fans.webp',
         text='Life safety ventilation systems renowned for uncompromising quality and AMCA-certified performance — axial, smoke, centrifugal, car park jet, tunnel and ATEX fans.',
         specs=[('92%', 'Energy efficiency, up to'), ('EN 12101-3', 'Smoke fan standard'), ('6', 'Fan families')], tick='AMCA certified · DGNB · LEED'),
    dict(slug='louvers', fam='Acoustics & Louvers', title='Louvers & Sound Attenuators', img='louvers-product.webp',
         text='AMCA certified louvers for fresh air intake and exhaust, adding architectural style to building designs — paired with CVS-SAFE4 silencers for quiet systems.',
         specs=[('AMCA', 'Air, sand & water certified'), ('6', 'Louver models'), ('2', 'Silencer types')], tick='Wind-driven rain · Sand trap'),
]


def home():
    who = paras_after('home', 'WHO WE ARE')
    chapters = ''
    for i, c in enumerate(CHAPTERS):
        p = BY[c['slug']]
        docs = p['doc_count'] + sum(BY[k]['doc_count'] for k in p['children'])
        specs = ''.join(f'<div><b>{e(v)}</b><span>{e(l)}</span></div>' for v, l in c['specs'])
        chapters += f'''<section class="chapter{' flip' if i % 2 else ''}"><span class="ch-num" aria-hidden="true">0{i + 1}</span><div class="wrap">
  <div class="ch-text rv"><span class="eyebrow">0{i + 1} — {e(c['fam'])}</span><h2>{e(c['title'])}</h2><p class="lead">{e(c['text'])}</p>
    <div class="ch-specs">{specs}</div>
    <div class="ch-actions"><a class="btn" href="/products/{c['slug']}/">Learn more {I("arrow")}</a><a class="btn btn-ghost" href="/products/{c['slug']}/#documents">{docs} documents</a></div></div>
  <div class="ch-visual rv rv-d1"><span class="ring"></span><span class="ring r2"></span><span class="tick t1">{e(c['tick'])}</span><span class="tick t2">CVS / {e(p['family'])}</span>
    <img src="/assets/img/{c['img']}" alt="{e(c['title'])}" loading="lazy" data-parallax></div>
</div></section>'''
    tops = [x for x in P if not x['parent']]
    range_html = ''
    for i, p in enumerate(tops):
        n = len(p['children']) or 1
        range_html += f'''<a class="rcell" href="/products/{p['slug']}/"><div class="top"><span class="mono">{i + 1:02d}</span><span class="mono">{n} {'item' if n == 1 else 'items'}</span></div>
      <img src="{cut(p['image'])}" alt="" loading="lazy"><div class="go"><h3>{e(p['name'])}</h3>{I("arrow")}</div></a>'''
    range_html += f'<a class="rcell" href="/products/" style="justify-content:flex-end;background:var(--bg-2)"><div class="go"><h3>All {len(P)} products</h3>{I("arrow")}</div></a>'
    apps = [('smoke', 'smoke', 'Smoke Control', 'Life safety ventilation tested to EN 12101-3, with UL Classified smoke and combination dampers.'),
            ('tunnels', 'tunnel', 'Tunnel Ventilation', 'Tunnel ventilation fans and severe-duty tunnel dampers for infrastructure.'),
            ('buildings', 'building', 'Buildings', 'Commercial, residential, healthcare, educational and hospitality projects.'),
            ('carparks', 'car', 'Car Parks', 'Car park jet fans and smoke extraction for enclosed parking.'),
            ('datacentres', 'server', 'Data Centres', 'Air movement, control and acoustics for mission-critical facilities.'),
            ('buildings', 'leaf', 'Energy Efficiency', 'Life safety ventilation systems with up to 92% energy efficiency.')]
    app_html = ''.join(f'<a class="app" href="/products/?app={k}"><span class="ico">{I(ic)}</span><h3>{t}</h3><p>{d}</p></a>' for k, ic, t, d in apps)
    home_projects = [x['v'] for x in blocks('home') if x['t'] == 'h2' and x['v'] in PROJECT_NAMES]
    order = home_projects + [n for n in PROJECT_NAMES if n not in home_projects]
    rail = ''.join(proj_card(n, i) for i, n in enumerate(order))
    news = news_items()
    home_news = [n for n in news if n['title'] in ("CIBSE2024 Awards - Manufacturer of the Year – Building Performance and Innovation!", 'Successful Seminar on Kitchen Exhaust Grease Ducts!', 'Highly Commended MEP Awards for the Supplier of the Year Category!')]
    home_news[0] = dict(home_news[0], title='NOVENCO Building & Industry Manufacturing of the Year-Building Performance and Innovation Winner')
    fac = ''.join(f'<div class="fac rv rv-d{i % 3}"><div class="im"><img src="{img_before("infrastructure", h)}" alt="CVS facility in {c}" loading="lazy" width="440" height="330"></div><div class="bd"><small>Manufacturing · {city}</small><h3>{c}</h3><span class="coord">{COORDS[c]}</span></div></div>' for i, (c, city, h) in enumerate(FACILITIES))
    standards = ''.join(f'<span>{s}</span>' for s in (['UL', 'AMCA', 'BS', 'EN', 'NFPA', 'IBC', 'ASFP', 'SMACNA', 'DW144'] * 4))
    dist = ''.join(f'<span class="d">{c}</span>' for c in ['Kuwait', 'Oman', 'Bahrain', 'Canada'])
    body = f'''
<section class="hero">
  <canvas id="airflow" aria-hidden="true"></canvas>
  <div class="hero-bg"><img src="/assets/img/hero-building.webp" srcset="/assets/img/hero-building-1280.webp 1280w, /assets/img/hero-building.webp 2560w" sizes="100vw" alt="Cutaway of a high-rise showing CVS fire-rated ductwork, fire dampers containing a fire, and smoke exhaust fans on the roof" width="2560" height="1440" fetchpriority="high"></div>
  <div class="hero-tag"><span class="mono">K.S.A · U.A.E · Qatar · Egypt</span><span class="mono" style="color:var(--faint)">UL · AMCA · BS · EN · NFPA</span></div>
  <div class="wrap hero-inner">
    <span class="eyebrow">Central Ventilation Systems</span>
    <h1 class="h-xl"><span class="line"><span>Understanding</span></span><span class="line"><span>the HVAC</span></span><span class="line"><span>Industry</span></span></h1>
    <p class="lead">Air distribution &amp; control, and passive fire protection solutions — Fire Resisting Ductwork, Life Safety Dampers, Smoke Exhaust Fans, High Temperature Insulation.</p>
    <div class="hero-ctas"><a class="btn btn-primary" href="/products/">Explore products {I("arrow")}</a><a class="btn btn-ghost" href="#explore">Building explorer</a></div>
    <div class="hero-hud"><div><b>25+</b><span class="mono">Years of experience</span></div><div><b>1,000+</b><span class="mono">Projects delivered</span></div><div><b>04</b><span class="mono">Manufacturing facilities</span></div><div><b>09</b><span class="mono">International standards</span></div></div>
  </div>
  <a class="scroll-cue" href="#who" aria-label="Scroll down"></a>
</section>
<div class="marquee" aria-label="Standards we comply with"><div class="marquee-track">{standards}</div></div>

<section class="section" id="who"><div class="wrap">
  <div class="split top">
    <div class="rv"><span class="eyebrow">Who we are</span><h2 class="h-lg" style="margin-top:24px">Design. Test. Manufacture. Supply.</h2>
      <a class="link-arrow" href="/about/" style="margin-top:40px">About CVS {I("arrow")}</a></div>
    <div class="prose rv rv-d1">{''.join(f'<p>{e(t)}</p>' for t in who)}</div>
  </div>
  <div class="stats rv" style="margin-top:clamp(60px,8vw,120px)">
    <div class="stat"><b><span data-count="25">25</span>+</b><span>Years of industry experience</span></div>
    <div class="stat"><b><span data-count="1000">1,000</span>+</b><span>Projects delivered</span></div>
    <div class="stat"><b><span data-count="4">4</span></b><span>Facilities — KSA, UAE, Qatar, Egypt</span></div>
    <div class="stat"><b><span data-count="8">8</span></b><span>Countries — manufacturing &amp; distribution</span></div>
  </div>
</div></section>

{chapters}

<section class="section rule"><div class="wrap">
  <div class="section-head"><div class="rv"><span class="eyebrow">The full range</span><h2 class="h-lg">Air Distribution, Fire Protection, Acoustics &amp; Louvers</h2></div>
    <a class="btn rv" href="/products/">Product explorer {I("arrow")}</a></div>
  <div class="range rv">{range_html}</div>
</div></section>

<section class="section rule" id="explore"><div class="wrap">
  <div class="section-head"><div class="rv"><span class="eyebrow">Interactive</span><h2 class="h-lg">Inside a building, floor by floor</h2>
    <p class="lead">Select a zone to see which CVS products protect and ventilate it — from roof-top louvers to car park jet fans.</p></div></div>
  {explorer_block()}
</div></section>

<section class="section-sm rule"><div class="wrap">
  <div class="section-head"><div class="rv"><span class="eyebrow">Applications</span><h2 class="h-lg">Solutions for every sector</h2></div></div>
  <div class="apps rv">{app_html}</div>
</div></section>

<section class="section rule"><div class="wrap">
  <div class="section-head"><div class="rv"><span class="eyebrow">Project showcase</span><h2 class="h-lg">Empowering client success across industries</h2></div>
    <div class="rail-ctrl"><button aria-label="Previous">{I("left")}</button><button aria-label="Next">{I("arrow")}</button></div></div>
</div>
  <div class="rail">{rail}</div>
  <div class="wrap" style="margin-top:40px"><a class="link-arrow" href="/projects/">All {len(PROJECT_NAMES)} iconic projects {I("arrow")}</a></div>
</section>

<section class="section rule"><div class="wrap">
  <div class="section-head"><div class="rv"><span class="eyebrow">What's happening</span><h2 class="h-lg">Media center</h2></div><a class="btn rv" href="/media/">All news {I("arrow")}</a></div>
  <div class="news">{''.join(news_card(n, i) for i, n in enumerate(home_news))}</div>
</div></section>

<section class="section rule"><div class="wrap">
  <div class="section-head"><div class="rv"><span class="eyebrow">Our presence</span><h2 class="h-lg">Manufactured locally. Delivered regionally.</h2></div></div>
  <div class="presence">{fac}</div>
  <div class="dist rv"><span class="lbl">Distributors</span>{dist}</div>
</div></section>
{cta()}
{DRAWER}'''
    layout('/', 'Central Ventilation Systems | Fire Resisting Ductwork, Life Safety Dampers & Smoke Exhaust Fans',
           who[0], body, '/', ('main', 'explorer'), '/assets/img/hero-building.webp')
