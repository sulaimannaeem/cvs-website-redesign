import json, os, re, html, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / 'site'
C = json.load(open(Path(__file__).parent / 'content.json'))
P = json.load(open(Path(__file__).parent / 'products.json'))
BY = {p['slug']: p for p in P}
e = lambda s: html.escape(str(s or ''), quote=True)


def img(u):
    return '/assets/img/' + u.rsplit('/', 1)[-1] if u else ''


def cut(u):
    if not u: return ''
    stem = u.rsplit('/', 1)[-1].rsplit('.', 1)[0]
    return f'/assets/img/cut/{stem}.webp' if (ROOT / 'assets' / 'img' / 'cut' / f'{stem}.webp').exists() else img(u)


def blocks(key):
    return C[key]['blocks']


def paras_after(key, heading, kinds=('p',)):
    b = blocks(key)
    out, on = [], False
    for x in b:
        if on:
            if x['t'] in ('h1', 'h2', 'h3'): break
            if x['t'] in kinds: out.append(x['v'])
        elif x['t'] in ('h1', 'h2', 'h3') and x['v'] == heading:
            on = True
    return out


def img_before(key, heading):
    b = blocks(key)
    for i, x in enumerate(b):
        if x['t'] in ('h2', 'h3') and x['v'] == heading:
            for y in reversed(b[max(0, i - 3):i]):
                if y['t'] == 'img': return img(y['v'])
    return ''


# ------------------------------------------------------------------ icons
def I(name, cls=''):
    paths = {
        'arrow': '<path d="M5 12h14M13 6l6 6-6 6"/>',
        'left': '<path d="M19 12H5M11 6l-6 6 6 6"/>',
        'chev': '<path d="m6 9 6 6 6-6"/>',
        'menu': '<path d="M4 7h16M4 12h16M4 17h16"/>',
        'x': '<path d="M6 6l12 12M18 6 6 18"/>',
        'search': '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
        'check': '<path d="M20 6 9 17l-5-5"/>',
        'ext': '<path d="M14 4h6v6M20 4l-9 9M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5"/>',
        'phone': '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/>',
        'mail': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
        'pin': '<path d="M12 21s-7-6.2-7-12a7 7 0 0 1 14 0c0 5.8-7 12-7 12z"/><circle cx="12" cy="9" r="2.5"/>',
        'globe': '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
        'grid': '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
        'building': '<path d="M4 21V5l8-3 8 3v16"/><path d="M9 21v-4h6v4M8 8h2M14 8h2M8 12h2M14 12h2"/>',
        'smoke': '<path d="M4 15c0-2 1.5-3 3-3 0-2.5 2-4 4-4 1.7 0 3 1 3.6 2.4A3 3 0 0 1 19 13c1.1.3 2 1.3 2 2.5A2.5 2.5 0 0 1 18.5 18h-12A2.5 2.5 0 0 1 4 15.5z"/><path d="M8 21h8"/>',
        'tunnel': '<path d="M3 20V12a9 9 0 0 1 18 0v8"/><path d="M7 20v-7a5 5 0 0 1 10 0v7M12 15v5"/>',
        'car': '<path d="M5 17h14v-4l-2-5H7l-2 5z"/><circle cx="8" cy="17" r="2"/><circle cx="16" cy="17" r="2"/><path d="M5 13h14"/>',
        'server': '<rect x="3" y="3" width="18" height="7" rx="2"/><rect x="3" y="14" width="18" height="7" rx="2"/><path d="M7 6.5h.01M7 17.5h.01M11 6.5h6M11 17.5h6"/>',
        'leaf': '<path d="M11 20A7 7 0 0 1 4 13c0-6 6-9 16-9 0 10-3 16-9 16z"/><path d="M4 20c4-4 7-6 11-8"/>',
    }
    return f'<svg class="{cls} ic-{name}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths[name]}</svg>'


# ------------------------------------------------------------------ layout
NAV = [('/product-lab/', 'CVS Lab'), ('/about/', 'About'), ('/projects/', 'Projects'), ('/certifications/', 'Certifications'), ('/infrastructure/', 'Infrastructure'), ('/media/', 'Media')]


def mega():
    cols = []
    for p in [x for x in P if not x['parent']]:
        kids = ''.join(f'<li><a href="/products/{k}/">{e(BY[k]["name"])}</a></li>' for k in p['children'])
        cols.append(f'<div class="mega-group"><a href="/products/{p["slug"]}/">{e(p["name"])}</a>{f"<ul>{kids}</ul>" if kids else ""}</div>')
    return f'''<div class="mega" role="region" aria-label="Products"><div class="wrap mega-inner">
      <div class="mega-intro"><span class="eyebrow">Products</span><h3 style="margin-top:14px">Certified HVAC &amp; passive fire protection</h3>
      <p>Air Distribution &amp; Balancing Solutions, Passive Fire Protection Solutions, Corridor Smoke Management System, Acoustical and Louvers &amp; Architectural Solutions.</p>
      <a class="btn btn-primary btn-sm" href="/products/" style="margin-top:8px">Explore all products {I("arrow")}</a></div>
      <div class="mega-cols">{"".join(cols)}</div></div></div>'''


def header(active):
    links = ''.join(f'<a href="{u}"{" aria-current=page" if active == u else ""}>{t}</a>' for u, t in NAV)
    mlinks = ''.join(f'<a href="{u}">{t}</a>' for u, t in [('/products/', 'Products')] + NAV + [('/careers/', 'Careers'), ('/contact/', 'Contact')])
    mlinks = f'<a class="m-search" href="/search/" data-search-open>{I("search")}<span>Search</span></a>' + mlinks
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="site-header"><div class="wrap bar">
  <a class="logo" href="/" aria-label="Central Ventilation Systems – home"><img src="/assets/img/cvs-logo-tagline.png" alt="CVS" width="161" height="56"></a>
  <nav class="nav" aria-label="Main">
    <div class="has-mega"><button aria-expanded="false" aria-haspopup="true">Products {I("chev", "chev")}</button>{mega()}</div>
    {links}
  </nav>
  <div class="header-cta">
    <button class="search-btn" type="button" aria-label="Search" aria-haspopup="dialog" aria-keyshortcuts="Control+K Meta+K /" data-search-open>{I("search")}<kbd>⌘K</kbd></button>
    <a class="lang-switch" href="__ALT__" hreflang="ar" lang="ar">عربي</a>
    <a class="btn btn-sm" href="/contact/">Contact</a>
    <button class="menu-toggle" aria-label="Menu" aria-expanded="false">{I("menu")}</button>
  </div>
</div></header>
<nav class="mobile-nav" aria-label="Menu">{mlinks}<a class="lang-switch" href="__ALT__" hreflang="ar" lang="ar">عربي</a><a class="btn btn-primary" href="/contact/">Get in touch {I("arrow")}</a></nav><div class="menu-scrim"></div>'''


BRANDS = [
    ('safe4', 'SAFE4', 'Non-coated fire-resisting ductwork & life safety dampers'),
    ('novenco', 'NOVENCO Building & Industry', 'Smoke exhaust, car park & tunnel ventilation'),
    ('cvs', 'CVS', 'Control dampers, louvers, sound attenuators & VAV boxes'),
    ('flamebar', 'FLAMEBAR', 'Coated fire-resisting ductwork'),
    ('novovent', 'NOVOVENT', 'General ventilation'),
    ('unifrax', 'UNIFRAX', 'Fire-rated insulation'),
    ('mayair', 'MAYAIR', 'ESPs & UL listed air filters'),
]


def brand_logo(slug, name, cls='blogo'):
    return (f'<span class="{cls}"><img class="m" src="/assets/img/brands/{slug}.webp" alt="{e(name)}" loading="lazy">'
            f'<img class="c" src="/assets/img/brands/{slug}-c.webp" alt="" loading="lazy"></span>')


BRAND_INFO = {
    'safe4': ('Non-coated fire-resisting ductwork & life safety dampers',
              ['Ductwork tested to BS 476 Part 24 and EN 1366', 'UL classified life safety dampers', 'Certifire certified, up to 4 hours'],
              [('Fire-resisting ductwork', '/products/non-coated-fire-rated-ductwork/'), ('Life safety dampers', '/products/life-safety-dampers/')]),
    'novenco': ('Smoke exhaust, car park & tunnel ventilation fans',
                ['AMCA certified performance', 'Smoke fans tested to EN 12101-3', 'Up to 92% efficiency with ZerAx®'],
                [('NOVENCO fans', '/products/fans/')]),
    'flamebar': ('Coated fire-resisting ductwork',
                 ['Tested to BS 476 Part 24 and EN 1366', 'Certified by BRE Global, UK', 'Up to 4 hours stability, integrity and insulation'],
                 [('Enquire', '/contact/')]),
    'novovent': ('General ventilation fans for domestic and industrial use',
                 ['Tested to EN 12101-3:2015', 'Smoke clearance up to 2 hours at 400 °C', 'Sickle blades for improved air performance'],
                 [('Enquire', '/contact/')]),
    'unifrax': ('Fire-rated duct insulation',
                ['Tested to ASTM E2336 and ISO 6944', 'Classified by Underwriters Laboratories (UL)', 'Rated for 2-hour ducts'],
                [('Grease duct insulation', '/products/kitchen-exhaust-grease-duct-insulation/')]),
    'mayair': ('UL listed electrostatic precipitators (ESPs) & air filters',
               ['UL listed electrostatic precipitators', 'A wide range of air filters'],
               [('Enquire', '/contact/')]),
}


def foot_brands():
    btns, pops = '', ''
    for s, n, _ in BRANDS:
        if s not in BRAND_INFO: continue
        cover, pts, links = BRAND_INFO[s]
        lis = ''.join(f'<li>{I("check")}<span>{e(t)}</span></li>' for t in pts)
        hrefs = ''.join(f'<a href="{u}">{e(t)} {I("arrow")}</a>' for t, u in links)
        btns += (f'<button type="button" class="blogo fb-{s}" aria-expanded="false" aria-controls="fbp-{s}" aria-label="{e(n)}">'
                 f'<img class="m" src="/assets/img/brands/{s}.webp" alt="" loading="lazy"><img class="c" src="/assets/img/brands/{s}-c.webp" alt="" loading="lazy"></button>')
        pops += (f'<div class="fb-pop" id="fbp-{s}" role="dialog" aria-label="{e(n)}" tabindex="-1" hidden><span class="fb-arrow" aria-hidden="true"></span>'
                 f'<button type="button" class="fb-x" aria-label="Close">{I("x")}</button>'
                 f'<img class="fb-logo" src="/assets/img/brands/{s}-c.webp" alt="" loading="lazy"><p class="fb-cover">{e(cover)}</p>'
                 f'<ul>{lis}</ul><div class="fb-links">{hrefs}</div></div>')
    return f'<div class="foot-brands"><h4>Our brands</h4><div class="fb-row">{btns}</div>{pops}</div>'


def brand_slider():
    items = ''.join(f'<li class="bs-item"{" aria-hidden=true" if dup else ""}>{brand_logo(s, n)}<small>{e(t)}</small></li>'
                    for dup in (False, True) for s, n, t in BRANDS if s != 'cvs')
    return f'<div class="brand-strip" role="region" aria-label="Our brands"><div class="bs-track"><ul>{items}</ul></div></div>'


def year_badge(cls=''):
    return f'<div class="yr20 {cls}" role="img" aria-label="Celebrating 25+ years"><span class="yr-c" aria-hidden="true">Celebrating</span><b aria-hidden="true">25<i class="yr-p">+</i></b><span class="yr-y" aria-hidden="true">years</span></div>'


def footer():
    top = [x for x in P if not x['parent']]
    pl = ''.join(f'<li><a href="/products/{p["slug"]}/">{e(p["name"])}</a></li>' for p in top[:8])
    pl2 = ''.join(f'<li><a href="/products/{p["slug"]}/">{e(p["name"])}</a></li>' for p in top[8:])
    return f'''<footer class="site-footer"><div class="wrap">
  <div class="foot-top">
    <div class="foot-brand"><a class="foot-logo" href="/" aria-label="Central Ventilation Systems – home"><img src="/assets/img/cvs-logo-tagline.png" alt="CVS – Your Reliable HVAC Partner" width="760" height="264" loading="lazy"></a>
      <p style="max-width:34ch">Certified air distribution, air control, and passive fire protection solutions. Family-owned, with over 25 years of industry experience.</p>
      <p style="margin-top:18px"><a href="mailto:sales@cvshvac.com" style="color:#fff">sales@cvshvac.com</a><br><a href="tel:+97165336355">+971 6 533 6355</a></p>
      {social()}</div>
    <div><h4>Products</h4><ul>{pl}</ul></div>
    <div><h4>&nbsp;</h4><ul>{pl2}<li><a href="/products/" style="color:var(--orange-2)">All products →</a></li></ul></div>
    <div><h4>Company</h4><ul>{''.join(f'<li><a href="{u}">{t}</a></li>' for u, t in NAV)}<li><a href="/careers/">Careers</a></li><li><a href="/contact/">Contact</a></li></ul>
      <h4 style="margin-top:28px">Our presence</h4><p style="margin:0">Manufacturing: U.A.E · K.S.A · Qatar · Egypt<br>Distributors: Kuwait · Oman · Bahrain · Canada</p></div>
  </div>
  {foot_brands()}
  <div class="foot-bottom"><span>© <span data-year>2026</span> – Central Ventilation Systems. All rights reserved.</span><span>UL · AMCA · BS · EN · NFPA · IBC · ASFP · SMACNA · DW144</span></div>
</div></footer>'''


SOCIAL = [
    ('LinkedIn', 'https://www.linkedin.com/company/central-ventilation-systems-cvs',
     '<path d="M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM3 9.75h4V21H3zM9.5 9.75h3.8v1.6h.06c.53-1 1.83-2.05 3.77-2.05 4.03 0 4.77 2.65 4.77 6.1V21h-4v-5c0-1.2-.02-2.73-1.66-2.73-1.67 0-1.92 1.3-1.92 2.64V21h-4z"/>'),
    ('YouTube', 'https://www.youtube.com/@centralventilationsystemsc2810',
     '<path d="M23 7.2a3 3 0 0 0-2.1-2.1C19 4.6 12 4.6 12 4.6s-7 0-8.9.5A3 3 0 0 0 1 7.2 31 31 0 0 0 .5 12a31 31 0 0 0 .5 4.8 3 3 0 0 0 2.1 2.1c1.9.5 8.9.5 8.9.5s7 0 8.9-.5a3 3 0 0 0 2.1-2.1 31 31 0 0 0 .5-4.8 31 31 0 0 0-.5-4.8zM9.75 15.02V8.98L15.5 12z"/>'),
]


VIDEO_ID = 'wqoDb5BnG-c'


def video_block(cls=''):
    return (f'<div class="vid rv {cls}" data-yt="{VIDEO_ID}"><img src="/assets/img/video-poster.webp" alt="" loading="lazy">'
            f'<button class="vid-play" aria-label="Play the CVS corporate video"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l11-6.5z"/></svg></button>'
            f'<div class="vid-cap"><span class="eyebrow">Corporate video</span><b>Inside Central Ventilation Systems</b></div></div>')


def social():
    return '<div class="social">' + ''.join(
        f'<a href="{u}" target="_blank" rel="noopener" aria-label="{n}" title="{n}"><svg viewBox="0 0 24 24" aria-hidden="true">{d}</svg></a>'
        for n, u, d in SOCIAL) + '</div>'


import time
VER = int(time.time())


def layout(path, title, desc, body, active='', scripts=('main',), preload=None):
    sc = ''.join(f'<script src="/assets/js/{s}.js?v={VER}" defer></script>' for s in (*scripts, 'search'))
    pre = f'<link rel="preload" as="image" href="{preload}">' if preload else ''
    full = f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc[:300])}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc[:300])}"><meta property="og:type" content="website">
<meta name="theme-color" content="#000000">
<link rel="icon" href="/assets/img/cropped-cropped-CVS-favicon-192x192.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600&family=JetBrains+Mono:wght@500&display=swap">
<link rel="stylesheet" href="/assets/css/style.css?v={VER}">{pre}
<link rel="alternate" hreflang="en" href="{path}"><link rel="alternate" hreflang="ar" href="/ar{path}">
{sc}
</head><body>
{header(active)}
<main id="main">{body}</main>
{footer()}
</body></html>'''
    full = full.replace('__ALT__', '/ar' + path)
    out = ROOT / path.strip('/') / 'index.html' if path != '/' else ROOT / 'index.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(full)


def page_hero(eyebrow, title, lead='', crumbs=None, bg=None, aside=''):
    cr = ''
    if crumbs:
        cr = '<div class="crumbs">' + '<span>/</span>'.join(f'<a href="{u}">{e(t)}</a>' if u else f'<span style="opacity:1">{e(t)}</span>' for u, t in crumbs) + '</div>'
    bgh = f'<div class="bg-img"><img src="{bg}" alt="" fetchpriority="high"></div>' if bg else '<div class="bg-img grid-bg fade" style="opacity:.6"></div>'
    return f'''<section class="page-hero">{bgh}<div class="wrap" style="position:relative;z-index:1">
  {cr}<div style="margin-top:{'34px' if cr else '0'}"><span class="eyebrow">{e(eyebrow)}</span></div>
  <h1 class="h-xl rv">{title}</h1>{f'<p class="lead rv rv-d1">{e(lead)}</p>' if lead else ''}{aside}</div></section>'''


def cta(title='Built for critical spaces.<span class="cta-sub">Ready for yours.</span>', text="For more than 25 years, CVS has engineered air distribution and fire-safety systems for the region's most demanding buildings. Tell us what you're building, and our engineers will take it from there."):
    return f'''<section class="cta-sec"><div class="cta-art" aria-hidden="true"><img src="/assets/img/cta-map.svg" alt="" loading="lazy" decoding="async"></div><div class="wrap"><div class="cta rv">
  <div><span class="eyebrow">Get in touch</span><h2 style="margin:24px 0 20px">{title}</h2><p class="lead" style="margin:0">{e(text)}</p></div>
  <div class="actions"><a class="btn btn-primary" href="/contact/">Contact us {I("arrow")}</a><a class="btn btn-ghost" href="/products/">Products</a></div>
</div></div></section>'''


# ------------------------------------------------------------------ building svg
def building_svg():
    floors = [(120, 190, 'Offices'), (190, 260, 'Corridors'), (260, 330, 'Data centre'), (330, 400, 'Restaurant & kitchen'), (400, 470, 'Lobby'), (470, 560, 'Basement car park')]
    fl = ''.join(f'<rect class="floor" x="150" y="{a}" width="540" height="{b - a}"/><text class="label" x="672" y="{b - 10}" text-anchor="end">{t}</text>' for a, b, t in floors)
    ducts = ''.join(f'<path class="duct" d="M190 {a + 16} H640"/><path class="flow" d="M190 {a + 16} H640"/>' for a, b, t in floors[:5])
    desks = ''.join(f'<rect class="stroke" x="{x}" y="168" width="34" height="8" rx="2"/><path class="stroke" d="M{x + 6} 176v12M{x + 28} 176v12"/>' for x in range(250, 640, 70))
    vavs = ''.join(f'<rect x="{x}" y="132" width="20" height="10" rx="2" fill="rgba(240,240,250,.55)"/>' for x in (300, 420, 540))
    doors = ''.join(f'<rect class="stroke" x="{x}" y="226" width="18" height="34"/>' for x in range(230, 650, 60))
    racks = ''.join(f'<rect class="stroke" x="{x}" y="288" width="22" height="42" rx="2"/><path class="stroke" d="M{x + 4} 296h14M{x + 4} 304h14M{x + 4} 312h14"/>' for x in range(470, 650, 32))
    cars = ''.join(f'<g transform="translate({x} 528)"><path class="stroke" d="M0 20h60v-10l-10-10H14L4 10H0z"/><circle class="stroke" cx="14" cy="22" r="6"/><circle class="stroke" cx="46" cy="22" r="6"/></g>' for x in (200, 300, 400, 560))

    def fan(cx, cy, r=10):
        return f'<g><circle class="stroke" cx="{cx}" cy="{cy}" r="{r}"/><g class="fan"><path d="M{cx} {cy}l0 -{r - 2}M{cx} {cy}l{(r - 2) * .87:.1f} {(r - 2) * .5:.1f}M{cx} {cy}l-{(r - 2) * .87:.1f} {(r - 2) * .5:.1f}" stroke="rgba(240,240,250,.85)" stroke-width="1.6"/></g></g>'
    roof = (f'<rect class="floor" x="400" y="70" width="230" height="50"/>' +
            ''.join(f'<path class="stroke" d="M560 {y}h56"/>' for y in range(80, 116, 6)) +
            f'<rect class="stroke" x="420" y="82" width="70" height="28" rx="3"/><text class="label" x="455" y="100" text-anchor="middle" style="font-size:8px">AHU</text>' +
            fan(240, 104, 12) + fan(290, 104, 12) + '<text class="label" x="160" y="112">Roof &amp; plant</text>')
    jets = fan(250, 486, 8) + fan(400, 486, 8) + fan(560, 486, 8)
    tunnel = ('<path class="floor" d="M720 570V520a60 40 0 0 1 120 0v50" style="display:none"/>'
              '<path class="stroke" d="M710 570 V512 Q855 440 1000 512 V570" style="stroke-width:1.4"/>'
              '<path class="stroke" d="M720 560h280" style="stroke-dasharray:14 10"/>' + fan(800, 500, 9) + fan(900, 494, 9) +
              '<text class="label" x="990" y="590" text-anchor="end">Tunnel</text>')
    kitchen = ('<path class="stroke" d="M230 362h60l-8 14h-44z" style="stroke:rgba(240,240,250,.7)"/>'
               '<path d="M260 362V346" stroke="rgba(240,240,250,.35)" stroke-width="5" fill="none"/>'
               '<rect class="stroke" x="232" y="382" width="56" height="18"/>' +
               ''.join(f'<circle class="stroke" cx="{x}" cy="384" r="7"/>' for x in range(400, 640, 50)))
    walls = '<path d="M440 190V400" stroke="rgba(255,91,31,.7)" stroke-width="1.5" stroke-dasharray="3 5"/><path d="M350 190V260" stroke="rgba(255,91,31,.7)" stroke-width="1.5" stroke-dasharray="3 5"/>'
    dampers = ''.join(f'<rect x="434" y="{y}" width="12" height="12" fill="#ff5b1f"/>' for y in (200, 270, 340))
    lobby = ''.join(f'<rect class="stroke" x="{x}" y="420" width="26" height="50"/>' for x in (360, 388, 416))
    riser = '<path class="duct" d="M190 540V96"/><path class="flow" d="M190 540V96" style="animation-direction:reverse"/>'

    zones = [('roof', 150, 60, 540, 60), ('offices', 150, 120, 540, 70), ('corridor', 150, 190, 290, 70), ('compartments', 425, 190, 30, 210),
             ('datacentre', 455, 260, 235, 70), ('kitchen', 150, 330, 540, 70), ('carpark', 150, 470, 540, 90), ('tunnel', 705, 450, 295, 120)]
    zr = ''.join(f'<rect class="zone" data-z="{z}" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"><title>{z}</title></rect>' for z, x, y, w, h in zones)
    hots = [('roof', 520, 50), ('offices', 600, 152), ('corridor', 300, 210), ('compartments', 470, 228), ('datacentre', 520, 278), ('kitchen', 340, 360), ('carpark', 480, 512), ('tunnel', 850, 530)]
    names = {'roof': 'Roof & plant room', 'offices': 'Offices', 'corridor': 'Corridors', 'compartments': 'Fire compartments', 'datacentre': 'Data centre', 'kitchen': 'Kitchen', 'carpark': 'Car park', 'tunnel': 'Tunnel'}
    hs = ''.join(f'<g class="hot" data-z="{z}" tabindex="0" role="button" aria-label="{names[z]}"><circle class="pulse" cx="{x}" cy="{y}" r="14"/><circle class="core" cx="{x}" cy="{y}" r="14"/><text x="{x}" y="{y}">{i + 1}</text></g>' for i, (z, x, y) in enumerate(hots))
    return f'''<svg class="bld" viewBox="0 30 1000 580" role="img" aria-label="Interactive building cutaway showing where CVS products are used">
  <defs>
  <pattern id="g" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="rgba(240,240,250,.045)"/></pattern></defs>
  <rect width="1000" height="610" fill="url(#g)"/>
  <path d="M0 470H1000" stroke="rgba(240,240,250,.4)" stroke-width="1"/>
  <rect x="0" y="470" width="1000" height="140" fill="rgba(240,240,250,.025)"/>
  {roof}{fl}{desks}{doors}{racks}{kitchen}{lobby}{cars}{jets}{tunnel}{ducts}{vavs}{riser}{walls}{dampers}{zr}{hs}
</svg>'''


def explorer_block(dark=True):
    return f'''<div class="explorer">
  <div class="bld-wrap rv"><span class="bld-hint"><i></i>Tap a hotspot</span>{building_svg()}</div>
  <aside class="zone-panel rv rv-d1" aria-live="polite"><div class="zone-tabs"></div><h3>Roof &amp; Plant Room</h3><p></p><div class="zone-list"></div>
  <a class="link-arrow" href="/product-lab/" style="margin-top:auto;padding-top:22px">Open the full CVS Lab {I("arrow")}</a></aside>
</div>'''


DRAWER = f'''<aside class="drawer" id="drawer" aria-label="Product quick view"><div class="drawer-head"><small></small><button class="icon-btn drawer-close" aria-label="Close">{I("x")}</button></div><div class="drawer-body"></div></aside><div class="drawer-bg"></div>'''


FAM_COLOR = {'Passive Fire Protection': '#ff5b1f', 'Life Safety Dampers': '#ffb21e', 'Fans & Air Movement': '#1fc8ff',
             'Air Distribution': '#3d7bff', 'Air Control': '#a66bff', 'Acoustics & Louvers': '#2fe0a2'}


# ------------------------------------------------------------------ data
def build_data():
    out = []
    for p in P:
        out.append({k: p[k] for k in ('slug', 'name', 'parent', 'family', 'apps', 'teaser', 'desc', 'bullets', 'models', 'docs', 'children', 'doc_count')} |
                   {'image': cut(p['image']), 'brand': img(p['brand']), 'color': FAM_COLOR[p['family']]})
    d = ROOT / 'assets' / 'data'; d.mkdir(parents=True, exist_ok=True)
    (d / 'products.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')))


# ------------------------------------------------------------------ pages
PROJECT_NAMES = [x['v'] for x in blocks('projects') if x['t'] == 'h2' and x['v'] not in ('Partnering in Creating Landmarks', 'Iconic Projects')]
def project_img(n):
    u = img_before('projects', n)
    enh = u.replace('/assets/img/', '/assets/img/projects-enh/')
    return enh if (ROOT / enh.lstrip('/')).exists() else u


PROJECT_IMG = {n: project_img(n) for n in PROJECT_NAMES}
FACILITIES = [('United Arab Emirates', 'Sharjah', 'CVS in United Arab Emirates (UAE)'), ('Saudi Arabia', 'Dammam', 'CVS in Kingdom of Saudi Arabia (KSA)'),
              ('Qatar', 'Doha', 'CVS in State of Qatar'), ('Egypt', 'Al Minya', 'CVS in Arab Republic of Egypt')]


def news_items():
    b = blocks('media'); items = []
    for i, x in enumerate(b):
        if x['t'] == 'h2' and x['v'] != "WHAT'S HAPPENING":
            im = b[i - 1]['v'] if b[i - 1]['t'] == 'img' else ''
            ps = []
            for y in b[i + 1:]:
                if y['t'] != 'p': break
                ps.append(y['v'])
            items.append({'title': x['v'], 'img': img(im), 'text': ps})
    return items


def proj_card(n, i=0, tag='Iconic project'):
    return f'<a class="proj" href="/projects/"><img src="{PROJECT_IMG.get(n, "")}" alt="{e(n)}" loading="lazy" width="340" height="453"><span class="idx">{i + 1:02d} / {len(PROJECT_NAMES):02d}</span><div class="meta"><small>{tag}</small><h3>{e(n)}</h3></div></a>'


def news_card(n, i):
    return f'''<article class="post rv rv-d{i % 3}"><div class="im"><img src="{n['img']}" alt="" loading="lazy" width="400" height="275"></div>
<div class="bd"><span class="tag">News</span><h3>{e(n['title'])}</h3>{''.join(f'<p>{e(t)}</p>' for t in n['text'])}</div></article>'''


COORDS = {'United Arab Emirates': '25.33° N  55.42° E', 'Saudi Arabia': '26.42° N  50.10° E', 'Qatar': '25.29° N  51.53° E', 'Egypt': '28.11° N  30.75° E'}

CHAPTERS = [
    dict(slug='non-coated-fire-rated-ductwork', fam='Passive Fire Protection', title='SAFE4 Fire-Resisting Ductwork', img='safe4-ductwork-studio.webp',
         text='A non-coated system for multi-compartment and single-compartment installations, including smoke extracts, kitchen extracts, pressurization and ventilation systems.',
         specs=[('4 HRS', 'Stability & integrity'), ('3 HRS', 'Insulation, up to'), ('1100 °C', 'Rated temperature')], tick='BS 476-24 · EN 1366-1/-8/-9'),
    dict(slug='life-safety-dampers', fam='Life Safety Dampers', title='UL Classified Life Safety Dampers', img='life-safety-damper-studio.webp',
         text='Fire, smoke, combination fire & smoke, corridor and ceiling dampers designed to prevent the spread of flame and smoke through ductwork and building openings.',
         specs=[('1½ / 3 HR', 'Fire endurance ratings'), ('4000 FPM', 'Smoke damper velocity'), ('Class I', 'Leakage rating')], tick='UL 555 · UL 555S · NFPA 90A'),
    dict(slug='fans', fam='Fans & Air Movement', title='NOVENCO® Fans', img='cut/Axial-Fans.webp',
         text='Life safety ventilation systems renowned for uncompromising quality and AMCA-certified performance — axial, smoke, centrifugal, car park jet, tunnel and ATEX fans.',
         specs=[('92%', 'Energy efficiency, up to'), ('EN 12101-3', 'Smoke fan standard'), ('6', 'Fan families')], tick='AMCA certified · DGNB · LEED'),
    dict(slug='louvers', fam='Acoustics & Louvers', title='Louvers & Sound Attenuators', img='louvers-product.webp',
         text='AMCA certified louvers for fresh air intake and exhaust, adding architectural style to building designs — paired with CVS-SAFE4 silencers for quiet systems.',
         specs=[('AMCA', 'Air, sand & water certified'), ('6', 'Louver models'), ('2', 'Silencer types')], tick='Wind-driven rain · Sand trap'),
]


HIGHLIGHTS = [
    ('safe4', 'Non-coated fire-resisting ductwork', 'safe4-ductwork', 'non-coated-fire-rated-ductwork', ('Certifire', 'UL'),
     ['Tested to BS 476 Part 24 and EN 1366-1, -8', 'Up to 4 hours stability & integrity, 3 hours insulation', 'Approved for ventilation, smoke, pressurisation and kitchen extract']),
    ('flamebar', 'Coated fire-resisting ductwork', 'flamebar-ductwork', None, ('BRE', 'UL'),
     ['Tested to BS 476 Part 24 and EN 1366-1, -8, -9', 'Up to 4 hours stability, integrity and insulation', 'Water-based ablative coating, classified to EN 13501']),
    ('cvs', 'HVAC ducts', 'hvac-ducts', 'hvac-ductwork', ('SMACNA', 'DW144'),
     ['SMACNA and DW144 pressure and leakage classes', 'Rectangular and circular / spiral ducts', 'Galvanised, mild, stainless and anti-microbial coated steel']),
    ('safe4', 'UL classified life safety dampers', 'life-safety-dampers', 'life-safety-dampers', ('UL',),
     ['Certified to UL 555, UL 555S and UL 555C', 'Combination fire & smoke dampers, 1.5 and 3 hours', 'Dynamic ratings up to 4000 fpm at 6 in. w.g.']),
    ('safe4', 'Sound attenuators', 'sound-attenuators', 'sound-attenuators', ('Certifire', 'Intertek'),
     ['Fire resistance tested to BS 476 Part 24', 'Performance tested to ASTM E477', 'Rectangular, round and crosstalk attenuators']),
    ('cvs', 'Commercial control dampers', 'control-dampers', 'commercial-control-dampers', ('AMCA',),
     ['AMCA certified performance', 'Volume control, non-return and pressure relief dampers', 'Extruded aluminium, galvanised or stainless steel']),
    ('cvs', 'Louvers', 'louvers', 'louvers', ('AMCA',),
     ['AMCA certified performance', 'Sand trap, acoustic, adjustable and wind-driven rain louvers', 'Extruded aluminium, galvanised or stainless steel']),
    ('cvs', 'VAV boxes', 'vav-boxes', 'vav-boxes', ('AHRI',),
     ['Pressure independent and bypass types', 'Multiple controller brands for seamless BMS integration', 'AHRI certification in progress']),
    ('unifrax', 'Fire-rated duct insulation', 'unifrax-insulation', 'kitchen-exhaust-grease-duct-insulation', ('UL', 'Intertek'),
     ['Insulfrax S Blanket and FyreWrap Elite 1.5', 'Tested to ASTM E2336, ISO 6944 and BS 476', 'Stable at high temperatures, up to 1200 °C']),
    ('novenco', 'Smoke exhaust & ventilation fans', 'novenco-fans', 'fans', ('AMCA', 'MPA'),
     ['Up to 92% efficiency with ZerAx®', 'Smoke clearance fans certified for 2 hours at 400 °C', 'Building, car park and tunnel ventilation']),
    ('novovent', 'General ventilation fans', 'novovent-fans', None, ('Applus+',),
     ['Tested to EN 12101-3:2015', 'Smoke clearance at 200, 300 and 400 °C for 2 hours', 'Sickle and serrated blades for air and acoustic performance']),
    ('mayair', 'Electrostatic precipitators & air filters', 'mayair-esp', None, ('UL Listed',),
     ['UL listed electrostatic precipitators (ESPs)', 'A wide range of air filters']),
]


def highlights():
    bname = {s: n for s, n, _ in BRANDS}
    cards = ''
    for i, (b, name, im, slug, certs, pts) in enumerate(HIGHLIGHTS):
        href = f'/products/{slug}/' if slug else '/contact/'
        cards += (f'<a class="hl" href="{href}"><span class="hl-top"><span class="hl-n mono">{i + 1:02d}</span>{brand_logo(b, bname[b], "blogo hl-brand")}</span>'
                  f'<span class="hl-im"><img src="/assets/img/hl/{im}.webp" alt="" loading="lazy"></span>'
                  f'<span class="hl-bd"><h3>{e(name)}</h3><ul>{"".join(f"<li>{e(t)}</li>" for t in pts)}</ul>'
                  f'<span class="hl-certs">{"".join(f"<span>{e(c)}</span>" for c in certs)}</span>'
                  f'<span class="hl-go">{"View product" if slug else "Enquire"} {I("arrow")}</span></span></a>')
    return f'''<section class="section-sm rule hl-sec"><div class="wrap">
  <div class="section-head"><div class="rv"><span class="eyebrow">Highlighted products</span><h2 class="h-md" style="margin-top:14px">12 certified solutions, 7 trusted brands</h2></div>
    <div class="rail-ctrl"><button aria-label="Previous">{I("left")}</button><button aria-label="Next">{I("arrow")}</button></div></div>
</div>
  <div class="rail hl-rail">{cards}</div>
  {brand_slider()}
</section>'''


ABOUT_P = [
    'Central Ventilation Systems (CVS) designs, tests, manufactures, and supplies certified air distribution, air control, and passive fire protection solutions, complying with international standards such as UL, AMCA, BS, EN, NFPA, IBC, ASFP, SMACNA, and DW144.',
    'We are a family-owned group, that has been understanding the HVAC industry for 25+ years; through the experience of providing certified HVAC solutions to over 1000 projects of varied sizes and complexities, primarily for the commercial, residential, healthcare, educational facilities, data centers and different industrial segments.',
    'The existing range of CVS products includes the BS & EN Certified Fire-Rated Ductwork System, UL Classified Life Safety Dampers, AMCA Certified Louvers, Volume Control Dampers, and Sound Attenuators.',
    'Our Research and Development team continually strives to improve our existing products as well as introduce new products to serve our customers efficiently. Maintaining quality at every stage, we work with a spirit of teamwork in achieving the various performance objectives of the consultants and building contractors. We inspect and certify our projects, and offer the assurance of all requisite approvals to be in place.',
]


def home():
    who = ABOUT_P[:1]
    chapters = ''
    for i, c in enumerate(CHAPTERS):
        p = BY[c['slug']]
        docs = p['doc_count'] + sum(BY[k]['doc_count'] for k in p['children'])
        specs = ''.join(f'<div><b>{e(v)}</b><span>{e(l)}</span></div>' for v, l in c['specs'])
        chapters += f'''<section class="chapter{' flip' if i % 2 else ''}" style="--c:{FAM_COLOR[p['family']]}"><span class="ch-num" aria-hidden="true">0{i + 1}</span><div class="wrap">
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
        range_html += f'''<a class="rcell" href="/products/{p['slug']}/" style="--c:{FAM_COLOR[p['family']]}"><div class="top"><span class="mono">{i + 1:02d}</span><span class="mono">{n} {'item' if n == 1 else 'items'}</span></div>
      <img src="{cut(p['image'])}" alt="" loading="lazy"><div class="go"><h3>{e(p['name'])}</h3>{I("arrow")}</div></a>'''
    range_html += f'<a class="rcell" href="/products/" style="justify-content:flex-end;background:var(--bg-2)"><div class="go"><h3>All {len(P)} products</h3>{I("arrow")}</div></a>'
    apps = [('smoke', 'smoke', 'Smoke Control', 'Life safety ventilation tested to EN 12101-3, with UL Classified smoke and combination dampers.'),
            ('tunnels', 'tunnel', 'Tunnel Ventilation', 'Tunnel ventilation fans and severe-duty tunnel dampers for infrastructure.'),
            ('buildings', 'building', 'Buildings', 'Commercial, residential, healthcare, educational and hospitality projects.'),
            ('carparks', 'car', 'Car Parks', 'Car park jet fans and smoke extraction for enclosed parking.'),
            ('datacentres', 'server', 'Data Centres', 'Air movement, control and acoustics for mission-critical facilities.'),
            ('buildings', 'leaf', 'Energy Efficiency', 'Life safety ventilation systems with up to 92% energy efficiency.')]
    APP_C = ['#ff5b1f', '#1fc8ff', '#3d7bff', '#ffb21e', '#a66bff', '#2fe0a2']
    app_html = ''.join(f'<a class="app" href="/products/?app={k}" style="--c:{APP_C[n]}"><span class="ico">{I(ic)}</span><h3>{t}</h3><p>{d}</p></a>' for n, (k, ic, t, d) in enumerate(apps))
    home_projects = [x['v'] for x in blocks('home') if x['t'] == 'h2' and x['v'] in PROJECT_NAMES]
    order = home_projects + [n for n in PROJECT_NAMES if n not in home_projects]
    rail = ''.join(proj_card(n, i) for i, n in enumerate(order))
    news = news_items()
    home_news = [n for n in news if n['title'] in ("CIBSE2024 Awards - Manufacturer of the Year – Building Performance and Innovation!", 'Successful Seminar on Kitchen Exhaust Grease Ducts!', 'Highly Commended MEP Awards for the Supplier of the Year Category!')]
    home_news[0] = dict(home_news[0], title='NOVENCO Building & Industry Manufacturing of the Year-Building Performance and Innovation Winner')
    fac = ''.join(f'<div class="fac rv rv-d{i % 3}"><div class="im"><img src="{img_before("infrastructure", h)}" alt="CVS facility in {c}" loading="lazy" width="440" height="330"></div><div class="bd"><small>Manufacturing · {city}</small><h3>{c}</h3><span class="coord">{COORDS[c]}</span></div></div>' for i, (c, city, h) in enumerate(FACILITIES))
    dist = ''.join(f'<span class="d">{c}</span>' for c in ['Kuwait', 'Oman', 'Bahrain', 'Canada'])
    body = f'''
<section class="hero">
    <canvas id="airflow" aria-hidden="true"></canvas>
  <div class="hero-bg"><img src="/assets/img/hero-airflow.webp" srcset="/assets/img/hero-airflow-1280.webp 1280w, /assets/img/hero-airflow.webp 2560w" sizes="100vw" alt="" width="2560" height="1440" fetchpriority="high"></div>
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
<section class="section" id="who"><div class="wrap">
  <div class="split top">
    <div class="rv"><span class="eyebrow">Who we are</span><h2 class="h-lg" style="margin-top:24px">Design. Test. Manufacture. Supply.</h2></div>
    <div class="rv rv-d1 who-intro">{''.join(f'<p class="lead">{e(t)}</p>' for t in who)}
      <div class="who-foot">{year_badge('sm')}<a class="link-arrow" href="/about/">About CVS {I("arrow")}</a></div></div>
  </div>
</div></section>
{highlights()}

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
           who[0], body, '/', ('main', 'explorer'), '/assets/img/hero-airflow.webp')


def products_index():
    body = f'''{page_hero('Products', 'Find the right solution', f'Browse {len(P)} certified products across {len(set(p["family"] for p in P))} families — search by name or model code, filter by application, and open any product for documents and downloads.', [('/', 'Home'), (None, 'Products')], '/assets/img/hero-products.svg')}
<div class="px-tools"><div class="wrap">
  <div class="px-row"><label class="search"><span class="sr-only">Search products</span>{I("search")}<input id="px-q" type="search" placeholder="Search products or model codes…" autocomplete="off"><kbd>/</kbd></label>
    <div class="seg" id="px-fam"></div></div>
  <div class="chips" id="px-apps"></div>
</div></div>
<section style="padding:0 0 100px"><div class="wrap">
  <div class="px-meta"><span id="px-count"></span>
    <div class="view-toggle"><button class="on" data-view="selector">{I("check")}Guided selector</button><button data-view="grid">{I("grid")}All products</button><button data-view="building">{I("building")}By building</button></div></div>
  <div id="view-selector"><div class="selector" id="selector" aria-live="polite"><noscript><p>Pick a family to start</p></noscript></div></div>
  <div id="view-grid" hidden><div class="px-grid" id="px-grid" aria-live="polite"></div></div>
  <div id="view-building" hidden>{explorer_block()}</div>
</div></section>
{cta('Need help choosing?', 'Our team works closely with consultants and contractors to achieve project performance objectives while ensuring full compliance with applicable regulations and certifications.')}
{DRAWER}'''
    layout('/products/', 'Products | Central Ventilation Systems', 'Certified air distribution, air control and passive fire protection products: fire-rated ductwork, UL classified life safety dampers, NOVENCO fans, louvers, sound attenuators, VAV boxes and access doors.', body, '/products/', ('main', 'explorer', 'selector'))


def doc_rows(p):
    rows = []
    for g in p['docs']:
        for d in g['items']:
            ext = d['url'].rsplit('.', 1)[-1].lower()[:4]
            rows.append(f'<a class="doc" href="{e(d["url"])}" target="_blank" rel="noopener" data-g="{e(g["group"])}" data-s="{e((d["name"] + " " + g["group"]).lower())}"><span class="ft {ext}">{ext.upper()}</span><span class="nm"><b>{e(d["name"])}</b><small>{e(g["group"])}</small></span><span class="open">View {I("ext")}</span></a>')
    return ''.join(rows)


def product_card_html(p):
    return f'''<a class="pcard" href="/products/{p['slug']}/" style="--c:{FAM_COLOR[p['family']]}"><span class="im"><span class="fam">{e(p['family'])}</span><img src="{cut(p['image'])}" alt="" loading="lazy" width="300" height="225"></span>
<span class="bd"><h3>{e(p['name'])}</h3><span class="facts"><span>{I("ext")}{p['doc_count']} doc{'' if p['doc_count'] == 1 else 's'}</span></span></span></a>'''


def product_page(p):
    par = BY.get(p['parent'])
    crumbs = [('/', 'Home'), ('/products/', 'Products')] + ([(f'/products/{par["slug"]}/', par['name'])] if par else []) + [(None, p['name'])]
    cr = '<div class="crumbs">' + '<span>/</span>'.join(f'<a href="{u}">{e(t)}</a>' if u else f'<span style="opacity:1">{e(t)}</span>' for u, t in crumbs) + '</div>'
    brochure = next((it for g in p['docs'] if 'Brochure' in g['group'] for it in g['items']), None)
    total_docs = p['doc_count']
    kids = [BY[k] for k in p['children']]
    full = p['teaser'] if p['teaser'] else (p['desc'][0] if p['desc'] else '')
    lead = ''
    for sent in re.split(r'(?<=[.!?])\s+', full):
        if lead and len(lead) + len(sent) > 230: break
        lead = (lead + ' ' + sent).strip()
    desc = p['desc'] or [full]
    feats = ''.join(f'<li>{I("check")}<span>{e(b)}</span></li>' for b in p['bullets'])
    tabs = ''.join(f'<button class="fchip" data-group="{e(g["group"])}">{e(g["group"])} · {len(g["items"])}</button>' for g in p['docs'])
    docs_html = f'''<section class="section-sm rule" id="documents"><div class="wrap">
  <div class="section-head" style="margin-bottom:28px"><div><span class="eyebrow">Downloads</span><h2 class="h-md" style="margin-top:12px">Technical documents</h2></div></div>
  <div class="docs rv"><div class="docs-head"><div class="chips" style="margin:0"><button class="fchip on" data-group="all">All · {total_docs}</button>{tabs}</div>
    <label class="search"><span class="sr-only">Search documents</span>{I("search")}<input class="docs-search" type="search" placeholder="Search documents…"></label></div>
    <div class="docs-list">{doc_rows(p)}<div class="doc-empty" hidden>No documents match your filters.</div></div>
    <div style="padding:12px 20px;font-size:13px;color:var(--dim);border-top:1px solid var(--line);font-family:var(--mono);text-transform:uppercase;letter-spacing:.12em;font-size:11px" class="docs-count"></div></div>
</div></section>''' if p['docs'] else ''
    models = f'''<div style="margin-top:36px"><h3 style="font-size:20px">Available models <span style="color:var(--muted);font-weight:500">· {len(p['models'])}</span></h3>
      <p style="color:var(--muted);font-size:14px;margin:6px 0 0">Select a model to filter its documents.</p>
      <div class="models">{''.join(f'<button data-model="{e(m)}">{e(m)}</button>' for m in p['models'])}</div></div>''' if p['models'] else ''
    kids_html = f'''<section class="section-sm rule"><div class="wrap"><div class="section-head" style="margin-bottom:28px"><div><span class="eyebrow">The range</span><h2 class="h-md" style="margin-top:12px">{e(p['name'])}</h2></div></div>
      <div class="child-grid">{''.join(product_card_html(k) for k in kids)}</div></div></section>''' if kids else ''
    rel = [x for x in P if x['name'] in p['related'] and x['slug'] != p['slug']]
    if len(rel) < 4:
        rel += [x for x in P if x['family'] == p['family'] and x['slug'] != p['slug'] and x not in rel and x['slug'] not in p['children']][:4 - len(rel)]
    rel_html = f'''<section class="section-sm rule"><div class="wrap"><div class="section-head" style="margin-bottom:28px"><div><span class="eyebrow">Related</span><h2 class="h-md" style="margin-top:12px">Related products</h2></div></div>
      <div class="child-grid">{''.join(product_card_html(k) for k in rel[:4])}</div></div></section>''' if rel else ''
    stats = [(total_docs, 'Technical documents')] + ([(len(p['models']), 'Models')] if p['models'] else []) + ([(len(kids), 'Products in range')] if kids else [])
    body = f'''<section class="prod-hero" style="--c:{FAM_COLOR[p['family']]}"><div class="bg-img grid-bg fade" style="position:absolute;inset:0;opacity:.5"></div><div class="wrap" style="position:relative;z-index:1">{cr}
  <div class="split" style="margin-top:36px">
    <div><span class="eyebrow">{e(p['family'])}</span><h1>{e(p['name'])}</h1><p class="lead">{e(lead)}</p>
      <div class="hero-ctas" style="animation:none"><a class="btn btn-primary" href="/contact/?product={e(p['name'])}">Request a quote {I("arrow")}</a>
      {f'<a class="btn btn-ghost" href="{e(brochure["url"])}" target="_blank" rel="noopener">Download brochure</a>' if brochure else (f'<a class="btn btn-ghost" href="#documents">View documents</a>' if p['docs'] else '')}{f'<a class="btn btn-ghost" href="/product-lab/#p={p["slug"]}">See where it goes</a>' if not p['children'] else ''}</div>
      <div class="quick-facts">{''.join(f'<div><b>{n}</b><span>{t}</span></div>' for n, t in stats if n)}</div></div>
    <div class="prod-visual"><span class="ring"></span><span class="ring r2"></span>{f'<img class="brand" src="{img(p["brand"])}" alt="">' if p['brand'] else ''}<img class="main" src="{cut(p['image'])}" alt="{e(p['name'])}" width="400" height="400" data-parallax>
      {f'<span class="badge"><b>{total_docs:02d}</b>Downloads available</span>' if total_docs else ''}</div>
  </div></div></section>
<section class="section-sm"><div class="wrap"><div class="split top">
  <div class="rv"><span class="eyebrow">Product information</span><h2 class="h-md" style="margin-top:12px">Overview</h2>{models}</div>
  <div class="rv rv-d1">{''.join(f'<p style="color:var(--muted);font-size:16.5px">{e(t)}</p>' for t in desc)}{f'<h3 style="font-size:20px;margin-top:26px">System advantages</h3><ul class="feat-list">{feats}</ul>' if feats else ''}</div>
</div></div></section>
{docs_html}{kids_html}{rel_html}
{cta(f'Interested in {e(p["name"])}?', 'Talk to our team about specifications, submittals, and certified solutions for your project.')}'''
    layout(f'/products/{p["slug"]}/', f'{p["name"]} | Central Ventilation Systems', lead or p['name'], body, '/products/', ('main',), cut(p['image']))


def about():
    who = ABOUT_P
    vmc = [('Vision', '<p>To be recognized as a leading player within the HVAC industry having formidable presence across product categories.</p>'),
           ('Mission', '<p>Striving for superior quality and performance while manufacturing sustainable products. Associate with leading projects that are shaping the infrastructure landscape.</p>'),
           ('Core Attributes', '<ul class="attr-list">' + ''.join(f'<li>{t}</li>' for t in ('Striving for excellence', 'Achieving technical superiority', 'Commitment to customer satisfaction', 'Conscious of environment and costs', 'Investing in innovative methodologies')) + '</ul>')]
    adv = [('Fire-safety products tested, approved and certified', 'by renowned labs and local civil defence authority'),
           ('High quality in-house manufacturing', 'ensuring consistency and timeliness with process automation'),
           ('Saving time and hassle', 'through understanding of region’s building standards, local regulations and numerous specifications')]
    body = f'''{page_hero('About us', 'Who we are &amp; what we do', 'Certified air distribution, air control, and passive fire protection solutions for the HVAC industry.', [('/', 'Home'), (None, 'About')], '/assets/img/hero-about-2.webp', year_badge('hero-badge rv rv-d2'))}
<section class="section"><div class="wrap split top">
  <div class="prose rv">{''.join(f'<p>{e(t)}</p>' for t in who)}</div>
  <div class="img-frame rv rv-d1"><img src="/assets/img/about-team.webp" alt="CVS team in the warehouse" loading="lazy" width="1152" height="864"></div>
</div><div class="wrap">{video_block()}
  <div class="stats rv" style="margin-top:clamp(60px,8vw,120px)">
    <div class="stat"><b><span data-count="25">25</span>+</b><span>Years of industry experience</span></div>
    <div class="stat"><b><span data-count="1000">1,000</span>+</b><span>Projects delivered</span></div>
    <div class="stat"><b><span data-count="4">4</span></b><span>Facilities — KSA, UAE, Qatar, Egypt</span></div>
    <div class="stat"><b><span data-count="8">8</span></b><span>Countries — manufacturing &amp; distribution</span></div>
  </div>
</div></section>
<section class="section-sm rule"><div class="wrap">
  <div class="section-head"><div class="rv"><span class="eyebrow">Our purpose</span><h2 class="h-lg" style="max-width:20ch">High quality delivered with honesty and integrity</h2></div></div>
  <div class="cards-3">{''.join(f'<div class="vcard rv rv-d{i}"><span class="n">0{i + 1}</span><h3>{t}</h3>{d}</div>' for i, (t, d) in enumerate(vmc))}</div></div></section>
<section class="section dark grid-bg"><div class="wrap">
  <div class="section-head"><div class="rv"><span class="eyebrow">Why CVS</span><h2 class="h-lg">3 key advantages that make a real impact</h2></div></div>
  <div class="cards-3">{''.join(f'<div class="vcard rv rv-d{i}"><span class="n">0{i + 1}</span><p class="adv"><b>{e(b)}</b> {e(t)}</p></div>' for i, (b, t) in enumerate(adv))}</div>
</div></section>
{cta()}'''
    layout('/about/', 'About Us | Central Ventilation Systems', who[0], body, '/about/')


CERT_BODIES = [
    ('ul', 'UL', 'ul-classified-life-safety-dampers-logo0-m.png', 'Underwriters Laboratories. Fire and smoke dampers are UL classified to UL 555 and UL 555S.'),
    ('certifire', 'Certifire', 'Non-coated-fire_resisting-ductwork-logo0-m.png', 'Independent third-party certification of fire-resistance performance.'),
    ('intertek', 'Intertek', 'sound-attenuators-logo1-m.png', 'Independent testing, inspection and product certification.'),
    ('amca', 'AMCA', 'control-dampers-logo0-c.png', 'Air Movement and Control Association: certified air performance, air leakage and water penetration ratings.'),
    ('mpa', 'MPA · iBMB', '', 'Fire testing by MPA Braunschweig (iBMB), Germany, for smoke exhaust fans.'),
    ('ulc', 'ULC', 'smoke-control-logo2-m.png', 'Underwriters Laboratories of Canada listing.'),
    ('ahri', 'AHRI', 'vav-boxes-logo0-c.png', 'Air-Conditioning, Heating and Refrigeration Institute certification, in progress.'),
    ('smacna', 'SMACNA · DW/144', 'hvac-ducts-logo0-c.png', 'Sheet metal ductwork built to SMACNA and DW/144 construction standards.'),
]
CERT_PRODUCTS = [
    ('Non-coated-fire_resisting-ductwork', 'Non-coated fire-resisting ductwork', 'non-coated-fire-rated-ductwork', ('certifire', 'ul')),
    ('ul-classified-life-safety-dampers', 'UL classified life safety dampers', 'life-safety-dampers', ('ul',)),
    ('sound-attenuators', 'Sound attenuators', 'sound-attenuators', ('certifire', 'intertek')),
    ('novenco-fans', 'NOVENCO fans', 'fans', ('amca', 'mpa')),
    ('smoke-control', 'Smoke control & kitchen exhaust grease duct insulation', 'kitchen-exhaust-grease-duct-insulation', ('intertek', 'ul', 'ulc')),
    ('control-dampers', 'Control dampers', 'commercial-control-dampers', ('amca',)),
    ('louvers', 'Louvers', 'louvers', ('amca',)),
    ('vav-boxes', 'VAV boxes', 'vav-boxes', ('ahri',)),
    ('hvac-ducts', 'HVAC ductwork', 'hvac-ductwork', ('smacna',)),
]
STANDARDS = [
    ('UL', 'Underwriters Laboratories', 'US safety science body. Fire and smoke dampers are tested and classified to UL 555 and UL 555S.'),
    ('AMCA', 'Air Movement and Control Association', 'Certifies the performance of fans, dampers and louvers: airflow, leakage and water rejection.'),
    ('BS', 'British Standards', 'UK standards, including BS 476 fire tests for fire-resisting ductwork.'),
    ('EN', 'European Standards', 'European norms, including EN 1366 fire-resistance tests for ducts and dampers.'),
    ('NFPA', 'National Fire Protection Association', 'US fire codes, including NFPA 90A for air systems and NFPA 96 for kitchen grease ducts.'),
    ('IBC', 'International Building Code', 'The model building code that sets where fire and smoke dampers are required.'),
    ('ASFP', 'Association for Specialist Fire Protection', 'UK guidance on fire-resisting ductwork and passive fire protection.'),
    ('SMACNA', 'Sheet Metal & Air Conditioning Contractors', 'US construction standards for sheet metal ductwork.'),
    ('DW144', 'DW/144 specification', 'The UK specification for sheet metal ductwork construction.'),
]


def certifications():
    qa = paras_after('certifications', 'Certifications and Quality Assurance')
    bname = {k: n for k, n, _, _ in CERT_BODIES}
    count = {k: sum(k in t for *_, t in CERT_PRODUCTS) for k, *_ in CERT_BODIES}
    chips = (f'<button class="cb on" data-body="all" data-desc="Every CVS product family is independently tested and certified. Select a certification body to see which products carry it.">'
             f'<span class="cb-logo"><b>All</b></span><span class="cb-n">{len(CERT_PRODUCTS)} product families</span></button>')
    for k, n, logo, d in CERT_BODIES:
        mark = f'<img src="/assets/img/cert/{logo}" alt="{e(n)}" class="{"mono" if logo.endswith("-m.png") else "col"}">' if logo else f'<b>{e(n)}</b>'
        chips += f'<button class="cb" data-body="{k}" data-desc="{e(d)}"><span class="cb-logo">{mark}</span><span class="cb-n">{e(n)} · {count[k]}</span></button>'
    cards = ''
    for i, (tile, name, slug, tags) in enumerate(CERT_PRODUCTS):
        logos = ''.join(f'<img src="/assets/img/cert/{f.name}" alt="" class="{"mono" if f.stem.endswith("-m") else "col"}" loading="lazy">'
                        for f in sorted((ROOT / 'assets' / 'img' / 'cert').glob(f'{tile}-logo*')))
        cards += (f'<a class="cc rv rv-d{i % 3}" href="/products/{slug}/" data-bodies="{" ".join(tags)}"><span class="cc-n">{i + 1:02d}</span>'
                  f'<div class="cc-im"><img src="/assets/img/cert/{tile}.webp" alt="{e(name)}" loading="lazy"></div>'
                  f'<h3>{e(name)}</h3><div class="cc-logos">{logos}</div>'
                  f'<div class="cc-tags">{"".join(f"<span>{e(bname[t])}</span>" for t in tags)}</div></a>')
    stds = ''.join(f'<div class="std rv rv-d{i % 3}"><b>{c}</b><h3>{e(n)}</h3><p>{e(d)}</p></div>' for i, (c, n, d) in enumerate(STANDARDS))
    body = f'''{page_hero('Certifications', 'Tested. Approved. Certified.', 'UL · AMCA · BS · EN · NFPA · IBC · ASFP · SMACNA · DW144', [('/', 'Home'), (None, 'Certifications')], '/assets/img/hero-certifications-2.webp')}
<section class="section"><div class="wrap split top">
  <div class="rv"><span class="eyebrow">Quality assurance</span><h2 class="h-lg" style="margin-top:14px">Certifications and quality assurance</h2></div>
  <div class="prose rv rv-d1">{''.join(f'<p>{e(t)}</p>' for t in qa)}</div></div></section>
<section class="section-sm rule certs" data-certs><div class="wrap">
  <div class="section-head"><div class="rv"><span class="eyebrow">Interactive</span><h2 class="h-lg">Who certifies what</h2>
    <p class="lead">Select a certification body to see which CVS product families carry its mark.</p></div></div>
  <div class="cb-row rv">{chips}</div>
  <p class="cb-desc" aria-live="polite">Every CVS product family is independently tested and certified. Select a certification body to see which products carry it.</p>
  <div class="cc-grid">{cards}</div>
</div></section>
<section class="section rule"><div class="wrap">
  <div class="section-head"><div class="rv"><span class="eyebrow">Explained</span><h2 class="h-lg">The standards behind every product</h2></div></div>
  <div class="std-grid">{stds}</div>
</div></section>
{cta()}'''
    layout('/certifications/', 'Certifications | Central Ventilation Systems', qa[0], body, '/certifications/')


def infrastructure():
    intro_h = 'We work closely with consultants, contractors, and project stakeholders to achieve demanding performance objectives while delivering reliable HVAC and passive fire protection solutions that meet the highest industry standards.'
    intro = paras_after('infrastructure', intro_h)
    mf = paras_after('infrastructure', 'Our Manufacturing Facilities')
    qc = paras_after('infrastructure', 'Quality Consistency')
    vals = [(t, paras_after('infrastructure', t)[-1]) for t in ('Quality Consistency', 'Relationship Orientation', 'Integrity', 'Innovation & technology')]
    vals[0] = ('Quality Consistency', [x['v'] for i, x in enumerate(blocks('infrastructure')) if x['t'] == 'p' and x['v'].startswith('At CVS, every care')][0])
    auto = paras_after('infrastructure', 'Empowered by automation and smart technology')
    fac = ''.join(f'<div class="fac rv rv-d{i % 3}"><div class="im"><img src="{img_before("infrastructure", h)}" alt="" loading="lazy" width="440" height="330"></div><div class="bd"><small style="color:var(--orange)">{city}</small><h3>{e(h)}</h3></div></div>' for i, (c, city, h) in enumerate(FACILITIES))
    body = f'''{page_hero('Infrastructure', 'Delivering excellence', intro_h, [('/', 'Home'), (None, 'Infrastructure')], '/assets/img/hero-infrastructure-2.webp')}
<section class="section"><div class="wrap split top"><div class="rv"><span class="eyebrow">Engineering excellence</span><h2 class="h-lg" style="margin-top:14px">25+ years of investment in world-class infrastructure</h2></div>
  <div class="prose rv rv-d1">{''.join(f'<p>{e(t)}</p>' for t in intro)}</div></div></section>
<section class="section-sm rule"><div class="wrap"><div class="section-head"><div class="rv"><span class="eyebrow">Facilities</span><h2 class="h-lg">Our manufacturing facilities</h2><p class="lead">{e(mf[0])}</p></div></div>
  <div class="presence">{fac}</div></div></section>
<section class="section"><div class="wrap split"><div class="img-frame rv"><img src="/assets/img/quality-consistency-2.webp" alt="Quality inspector checking galvanized ductwork" loading="lazy" width="1152" height="864"></div>
  <div class="rv rv-d1"><span class="eyebrow">Quality</span><h2 class="h-lg" style="margin:14px 0 24px">Quality consistency</h2><div class="prose">{''.join(f'<p>{e(t)}</p>' for t in qc)}</div></div></div></section>
<section class="section dark grid-bg"><div class="wrap"><div class="section-head"><div class="rv"><span class="eyebrow">Culture</span><h2 class="h-lg" style="max-width:24ch">At the core of CVS culture lies certain principles and values that every member of CVS adheres to.</h2></div></div>
  <div class="cards-4">{''.join(f'<div class="vcard rv rv-d{i % 3}"><span class="n">0{i + 1}</span><h3>{e(t)}</h3><p>{e(d)}</p></div>' for i, (t, d) in enumerate(vals))}</div></div></section>
<section class="section"><div class="wrap split"><div class="rv"><span class="eyebrow">Smart manufacturing</span><h2 class="h-lg" style="margin:14px 0 24px">Empowered by automation and smart technology</h2><div class="prose">{''.join(f'<p>{e(t)}</p>' for t in auto)}</div></div>
  <div class="img-frame rv rv-d1"><img src="/assets/img/empowered_by_automation.webp" alt="" loading="lazy"></div></div></section>
{cta()}'''
    layout('/infrastructure/', 'Infrastructure | Central Ventilation Systems', intro[0], body, '/infrastructure/')


def projects():
    intro = paras_after('projects', 'Partnering in Creating Landmarks')
    body = f'''{page_hero('Projects', 'Partnering in creating landmarks', intro[0], [('/', 'Home'), (None, 'Projects')], '/assets/img/hero-projects.webp')}
<section class="section"><div class="wrap"><div class="section-head"><div class="rv"><span class="eyebrow">Iconic projects</span><h2 class="h-lg">{len(PROJECT_NAMES)} landmarks, 1,000+ projects</h2></div></div>
  <div class="proj-grid">{''.join(proj_card(n, i).replace('class="proj"', f'class="proj rv rv-d{i % 3}"').replace('<a ', '<div ').replace('</a>', '</div>').replace(' href="/projects/"', '') for i, n in enumerate(PROJECT_NAMES))}</div></div></section>
{cta()}'''
    layout('/projects/', 'Projects | Central Ventilation Systems', intro[0], body, '/projects/')


MEDIA_T = "What's happening"
CONTACT_T = "Let's build something safer"


MEDIA_CATS = [('awards', 'Awards'), ('events', 'Events'), ('partnerships', 'Partnerships')]
AWARDS = ['CIBSE 2024 · Manufacturer of the Year', 'MEP Middle East · Highly Commended Supplier of the Year',
          'NOVENCO · Embodied Carbon Initiative, Highly Commended', 'MEP Awards 2023', 'Executive of the Year · Manufacturer & Supplier']


def tidy(t):
    return t.replace('hashtag #', '#').replace('hashtag#', '#')


def media_cat(title):
    t = title.lower()
    if 'agreement' in t or 'partnered' in t and 'sponsor' not in t:
        return 'partnerships'
    if 'seminar' in t or 'exhibition' in t or 'sponsor' in t:
        return 'events'
    return 'awards'


def media():
    n = news_items()
    cname = dict(MEDIA_CATS)
    cats = [media_cat(x['title']) for x in n]
    chips = f'<button class="fchip on" data-mcat="all">All · {len(n)}</button>' + ''.join(
        f'<button class="fchip" data-mcat="{k}">{v} · {cats.count(k)}</button>' for k, v in MEDIA_CATS)
    tiles = ''
    for i, (x, c) in enumerate(zip(n, cats)):
        tiles += (f'<button class="mn{" big" if i == 0 else ""} rv rv-d{i % 3}" data-mcat="{c}" data-i="{i}" aria-label="{e(tidy(x["title"]))}">'
                  f'<img src="{x["img"]}" alt="" loading="{"eager" if i < 3 else "lazy"}"><span class="mn-shade"></span>'
                  f'<span class="mn-meta"><span class="mn-cat">{cname[c]}</span><span class="mn-t">{e(tidy(x["title"]))}</span>'
                  f'<span class="mn-more">Read story {I("arrow")}</span></span>'
                  f'<span class="mn-body" hidden>{"".join(f"<p>{e(tidy(t))}</p>" for t in x["text"])}</span></button>')
    ticker = ''.join(f'<span>{e(a)}</span>' for a in AWARDS * 2)
    body = f'''{page_hero('Media', MEDIA_T, 'Awards, events, partnerships and news from Central Ventilation Systems.', [('/', 'Home'), (None, 'Media')], '/assets/img/hero-media.webp')}
<div class="awards-tick" aria-label="Awards and recognition"><div class="awards-track">{ticker}</div></div>
<section class="section-sm media-wall" data-media><div class="wrap">
  <div class="section-head"><div class="rv"><span class="eyebrow">Newsroom</span><h2 class="h-lg">Recognition, events &amp; partnerships</h2></div>
    <div class="chips rv" style="margin:0">{chips}</div></div>
  <div class="mn-grid">{tiles}</div>
</div>
<dialog class="mbox" aria-label="News story"><button class="mbox-x" aria-label="Close">{I("x")}</button>
  <div class="mbox-in"><div class="mbox-im"><img alt=""></div><div class="mbox-bd"><span class="mn-cat"></span><h3></h3><div class="mbox-text"></div>
  <div class="mbox-nav"><button data-step="-1" aria-label="Previous story">{I("left")}</button><span class="mbox-n mono"></span><button data-step="1" aria-label="Next story">{I("arrow")}</button></div></div></div></dialog>
</section>{cta()}'''
    layout('/media/', 'Media | Central Ventilation Systems', 'News, awards and events from Central Ventilation Systems.', body, '/media/')


def careers():
    ps = paras_after('careers', 'Over 25 Years of Understanding the HVAC Industry')
    body = f'''{page_hero('Careers', '25+ years of understanding HVAC', '', [('/', 'Home'), (None, 'Careers')], '/assets/img/career.webp')}
<section class="section"><div class="wrap split"><div class="prose rv">{''.join(f'<p>{e(t)}</p>' for t in ps)}
  <a class="btn btn-primary" href="mailto:sales@cvshvac.com?subject=Careers%20enquiry" style="margin-top:12px">Get in touch {I("arrow")}</a></div>
  <div class="img-frame rv rv-d1"><img src="/assets/img/career.webp" alt="" loading="lazy" width="773" height="624"></div></div></section>{cta()}'''
    layout('/careers/', 'Careers | Central Ventilation Systems', ps[0], body, '/careers/')


def contact():
    b = blocks('contacts')
    locs = []
    for i, x in enumerate(b):
        if x['t'] == 'h2' and x['v'] not in ('Our Locations', 'Delivering Highly Accredited and Certified Products & Solutions'):
            ps = []
            for y in b[i + 1:]:
                if y['t'] != 'p': break
                ps.append(y['v'])
            locs.append((x['v'], ps))
    country = ['United Arab Emirates', 'Saudi Arabia', 'Egypt', 'Qatar', 'Oman', 'Kuwait']
    kind = ['Head office · Manufacturing', 'Manufacturing', 'Manufacturing', 'Manufacturing', 'Distributor', 'Distributor']

    def loc_html(i, name, ps):
        info = ps[0] if ps else ''
        addr = ps[1] if len(ps) > 1 else ''
        tel = re.search(r'T:\s*([+\d\s/]+?)(?=\s*E:|$)', info)
        em = re.search(r'E:\s*(\S+@\S+)', info)
        web = re.search(r'W:\s*(\S+)', info)
        rows = ''
        if tel:
            num = re.sub(r"[^+0-9]", "", tel.group(1).split("/")[0])
            rows += f'<div class="row">{I("phone")}<a href="tel:{num}">{e(tel.group(1).strip())}</a></div>'
        if em: rows += f'<div class="row">{I("mail")}<a href="mailto:{e(em.group(1))}">{e(em.group(1))}</a></div>'
        if web: rows += f'<div class="row">{I("globe")}<a href="https://{e(web.group(1))}" target="_blank" rel="noopener">{e(web.group(1))}</a></div>'
        rows += f'<div class="row">{I("pin")}<span>{e(addr)}</span></div>'
        return f'<div class="loc rv rv-d{i % 3}"><span class="tag{" d" if "Distributor" in kind[i] else ""}">{country[i]} · {kind[i]}</span><h3>{e(name)}</h3>{rows}</div>'
    cards = ''.join(loc_html(i, n, ps) for i, (n, ps) in enumerate(locs))
    tail = paras_after('contacts', 'Delivering Highly Accredited and Certified Products & Solutions')
    offices = [('sales@cvshvac.com', 'UAE – Sales (Head office)'), ('ksa@cvshvac.com', 'Saudi Arabia'), ('qatar@cvshvac.com', 'Qatar'), ('egypt@cvshvac.com', 'Egypt'), ('alamana@alamana-oman.com', 'Oman (Al Amana)'), ('ipsalesteam@dasco.com.kw', 'Kuwait (DASCO)')]
    prod_opts = ''.join(f'<option>{e(p["name"])}</option>' for p in P)
    body = f'''{page_hero('Contact us', CONTACT_T, tail[-1], [('/', 'Home'), (None, 'Contact')], '/assets/img/hero-contact.svg')}
<section class="section"><div class="wrap"><div class="section-head"><div class="rv"><span class="eyebrow">Our locations</span><h2 class="h-lg">Find your nearest branch</h2></div></div>
  <div class="cards-3">{cards}</div></div></section>
<section class="section rule"><div class="wrap split top">
  <div class="rv"><span class="eyebrow">Enquiry</span><h2 class="h-lg" style="margin:14px 0 24px">Delivering highly accredited and certified products &amp; solutions</h2><div class="prose">{''.join(f'<p>{e(t)}</p>' for t in tail[:2])}</div></div>
  <form class="form rv rv-d1" id="enquiry">
    <label>Full name<input name="name" required autocomplete="name"></label>
    <label>Company<input name="company" autocomplete="organization"></label>
    <label>Email<input name="email" type="email" required autocomplete="email"></label>
    <label>Phone<input name="phone" type="tel" autocomplete="tel"></label>
    <label>Nearest office<select name="office">{''.join(f'<option value="{m}">{t}</option>' for m, t in offices)}</select></label>
    <label>Product of interest<select name="product" id="product-select"><option value="">General enquiry</option>{prod_opts}</select></label>
    <label class="full">Message<textarea name="message" required placeholder="Tell us about your project…"></textarea></label>
    <div class="full"><button class="btn btn-primary" type="submit">Send enquiry {I("arrow")}</button></div>
  </form></div></section>
<script>(()=>{{const q=new URLSearchParams(location.search),p=q.get('product'),m=q.get('msg');if(p){{const s=document.getElementById('product-select');[...s.options].forEach(o=>{{if(o.text===p)o.selected=true}})}}if(m){{const t=document.querySelector('#enquiry textarea[name=message]');t.value=m.slice(0,2000)}}}})()</script>'''
    layout('/contact/', 'Contact Us | Central Ventilation Systems', tail[0], body, '/contact/')


def not_found():
    body = f'''{page_hero('404', 'Page not found', "The page you're looking for has moved or no longer exists.")}
<section class="section-sm"><div class="wrap"><a class="btn btn-primary" href="/">Back to home {I("arrow")}</a> <a class="btn btn-ghost" href="/products/">Browse products</a></div></section>'''
    layout('/404/', 'Page not found | Central Ventilation Systems', 'Page not found', body)
    shutil.move(ROOT / '404' / 'index.html', ROOT / '404.html'); (ROOT / '404').rmdir()


if __name__ == '__main__':
    build_data()
    import lab3d
    lab3d.page(P, BY, e, cut, I, FAM_COLOR, layout, ROOT, VER)
    home(); products_index(); about(); certifications(); infrastructure(); projects(); media(); careers(); contact(); not_found()
    for p in P: product_page(p)
    import search
    search.page(globals())
    import i18n
    i18n.build()
    import selector
    selector.build(ROOT)
    search.build_index(globals())
    print('built', sum(1 for _ in ROOT.rglob('*.html')), 'pages')
