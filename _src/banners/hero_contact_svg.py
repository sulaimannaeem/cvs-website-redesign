"""Animated blueprint map of CVS locations -> site/assets/img/hero-contact.svg (+ hero-contact-rtl.svg for /ar/)

python3 _src/banners/hero_contact_svg.py
Coastlines: Natural Earth 1:50m admin-0 countries (public domain), trimmed to the region in region.geojson.
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMG = HERE.parents[1] / 'site/assets/img'
REGION = json.load(open(HERE / 'region.geojson'))
W, H = 1600, 900
HI = ('United Arab Emirates', 'Saudi Arabia', 'Qatar', 'Egypt', 'Kuwait', 'Oman')

# name, lon, lat, kind (hq / m = manufacturing / d = distributor)
SITES = [
    ('SHARJAH · HQ', 55.45, 25.30, 'hq'),
    ('DAMMAM', 50.10, 26.43, 'm'),
    ('DOHA', 51.53, 25.29, 'm'),
    ('KUWAIT', 48.03, 29.33, 'd'),
    ('OMAN', 58.40, 23.59, 'd'),
    ('AL MINYA', 30.75, 28.10, 'm'),
]
SUB = {'hq': 'Head office', 'm': 'Manufacturing', 'd': 'Distributor'}
# label offset from the dot; negative x = label on the left (text-anchor end)
LABEL = {'SHARJAH · HQ': (26, -44), 'DAMMAM': (-18, -26), 'DOHA': (-16, 30), 'AL MINYA': (20, -18), 'KUWAIT': (18, -16), 'OMAN': (20, 26)}
LABEL_RTL = dict(LABEL, OMAN=(22, -12))


def simplify(pts, tol):
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = pts[a]
        bx, by = pts[b]
        dx, dy = bx - ax, by - ay
        n = math.hypot(dx, dy) or 1e-9
        best, bi = 0, -1
        for i in range(a + 1, b):
            d = abs(dy * (pts[i][0] - ax) - dx * (pts[i][1] - ay)) / n
            if d > best:
                best, bi = d, i
        if best > tol:
            keep[bi] = True
            stack += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]


def area(pts):
    return abs(sum(pts[i][0] * pts[i - 1][1] - pts[i - 1][0] * pts[i][1] for i in range(len(pts)))) / 2


def pathd(pts, close=True):
    out = [f'M{pts[0][0]} {pts[0][1]}']
    px, py = pts[0]
    for x, y in pts[1:]:
        out.append(f'l{x - px} {y - py}')
        px, py = x, y
    return ''.join(out).replace('l0 ', 'v').replace(' -', '-') + ('z' if close else '')


def build(rtl):
    kx = 22.0 if rtl else 24.0
    ky = kx / math.cos(math.radians(26))
    x30 = (0.03 if rtl else 0.52) * W
    lat_c, y_c = 26.6, (0.43 if rtl else 0.47) * H

    def P(lon, lat):
        return (x30 + (lon - 30.75) * kx, y_c - (lat - lat_c) * ky)

    clamp = lambda p: (round(min(max(p[0], -12), W + 12)), round(min(max(p[1], -12), H + 12)))
    hi_d, lo_d = [], []
    for ft in REGION:
        for poly in ft['p']:
            raw = [P(x, y) for x, y in poly[0]]
            if max(p[0] for p in raw) < -12 or min(p[0] for p in raw) > W + 12 or max(p[1] for p in raw) < -12 or min(p[1] for p in raw) > H + 12:
                continue
            ring = [clamp(p) for p in raw]
            m = len(ring) // 2
            pts = simplify(ring[:m + 1], 0.7)[:-1] + simplify(ring[m:], 0.7)
            dedup = [pts[0]] + [p for i, p in enumerate(pts[1:], 1) if p != pts[i - 1]]
            if len(dedup) < 4 or area(dedup) < 30:
                continue
            (hi_d if ft['n'] in HI else lo_d).append(pathd(dedup))

    els = []
    add = els.append
    # graticule
    gr = []
    for lon in range(20, 80, 5):
        x = round(P(lon, 0)[0])
        if 0 < x < W:
            gr.append(f'M{x} 0V{H}')
            add(f'<text class="gl" x="{x + 6}" y="84">{lon}°E</text>')
    for lat in range(10, 45, 5):
        y = round(P(0, lat)[1])
        if 0 < y < H:
            gr.append(f'M0 {y}H{W}')
            add(f'<text class="gl" x="{14 if rtl else W - 70}" y="{y - 8}">{lat}°N</text>')
    grid = f'<path class="gr" d="{"".join(gr)}"/>'

    land = ''.join(f'<path class="c lo" pathLength="1" d="{d}"/>' for d in lo_d) + ''.join(f'<path class="c hi" pathLength="1" d="{d}"/>' for d in hi_d)

    hq = P(55.45, 25.30)
    defs, routes, dots = [], [], []
    for i, (name, lon, lat, k) in enumerate(SITES[1:]):
        p = P(lon, lat)
        dist = math.dist(hq, p)
        c = ((hq[0] + p[0]) / 2, (hq[1] + p[1]) / 2 - dist * 0.28)
        d = f'M{hq[0]:.0f} {hq[1]:.0f}Q{c[0]:.0f} {c[1]:.0f} {p[0]:.0f} {p[1]:.0f}'
        delay = 2.0 + i * .35
        defs.append(f'<mask id="m{i}" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><path class="rm" pathLength="1" style="animation-delay:{delay:.2f}s" d="{d}"/></mask>')
        routes.append(f'<path class="rt {"rm2" if k == "m" else "rd"}" mask="url(#m{i})" d="{d}"/>')

    lab = LABEL_RTL if rtl else LABEL
    for i, (name, lon, lat, k) in enumerate(SITES):
        x, y = P(lon, lat)
        delay = 1.8 if k == 'hq' else 2.0 + (i - 1) * .35 + 1.0
        st = f' style="animation-delay:{delay:.2f}s"'
        g = [f'<g class="pt"{st}>']
        if k == 'hq':
            g.append(f'<circle class="ring" cx="{x:.0f}" cy="{y:.0f}" r="32"/><circle class="ring" cx="{x:.0f}" cy="{y:.0f}" r="20"/>'
                     f'<circle class="dhq" cx="{x:.0f}" cy="{y:.0f}" r="7"/>')
        elif k == 'm':
            g.append(f'<circle class="rm3" cx="{x:.0f}" cy="{y:.0f}" r="12"/><circle class="dm" cx="{x:.0f}" cy="{y:.0f}" r="5"/>')
        else:
            g.append(f'<circle class="dd" cx="{x:.0f}" cy="{y:.0f}" r="6"/>')
        g.append('</g>')
        dots.append(''.join(g))
        if k == 'hq':
            dots.append(f'<circle class="pulse" cx="{x:.0f}" cy="{y:.0f}" r="20"/>')
        ox, oy = lab[name]
        tx = x + ox
        an = ' text-anchor="end"' if ox < 0 else ''
        dots.append(f'<g class="lb"{st}><text class="t" x="{tx:.0f}" y="{y + oy:.0f}"{an}>{name}</text>'
                    f'<text class="ts" x="{tx:.0f}" y="{y + oy + 18:.0f}"{an}>{SUB[k]}</text></g>')

    bx, by = (60 if rtl else W - 400), H - 128
    legend = (f'<g class="lg"><path class="lgb" d="M{bx} {by}h340v70h-340zM{bx} {by + 30}h340"/>'
              f'<text class="ts" x="{bx + 12}" y="{by + 20}">CVS · OUR LOCATIONS</text>'
              f'<circle class="dm" cx="{bx + 19}" cy="{by + 49}" r="5"/><text class="ts" x="{bx + 32}" y="{by + 54}">MANUFACTURING</text>'
              f'<circle class="dd" cx="{bx + 189}" cy="{by + 49}" r="5"/><text class="ts" x="{bx + 202}" y="{by + 54}">DISTRIBUTOR</text></g>')

    gx, gy = P(51, 26)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice">
<defs>
<pattern id="g" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="#5aa9ff" stroke-opacity=".06"/></pattern>
<radialGradient id="v" gradientUnits="userSpaceOnUse" cx="{gx:.0f}" cy="{gy:.0f}" r="760" gradientTransform="translate({gx:.0f} {gy:.0f}) scale(1.6 1) translate({-gx:.0f} {-gy:.0f})"><stop offset="0" stop-color="#0e2244"/><stop offset=".6" stop-color="#07111f"/><stop offset="1" stop-color="#03060d"/></radialGradient>
<linearGradient id="fade" x1="{1 if rtl else 0}" x2="{0 if rtl else 1}"><stop offset="0" stop-color="#000" stop-opacity=".95"/><stop offset=".38" stop-color="#000" stop-opacity=".7"/><stop offset=".54" stop-color="#000" stop-opacity="0"/></linearGradient>
{"".join(defs)}
</defs>
<style>
.gr{{fill:none;stroke:#7fb8f0;stroke-opacity:.13;stroke-width:1.5}}
.c{{stroke-linejoin:round}}.hi{{fill:#122a52;fill-opacity:.42;stroke:#a5d7ff;stroke-opacity:.95;stroke-width:1.4}}.lo{{fill:#0c1c38;fill-opacity:.33;stroke:#a5d7ff;stroke-opacity:.55;stroke-width:1.2}}
.rt{{fill:none;stroke-width:1.6;stroke-dasharray:6 6}}.rm2{{stroke:#ff9650;stroke-opacity:.85}}.rd{{stroke:#7fb8f0;stroke-opacity:.7}}
.rm{{fill:none;stroke:#fff;stroke-width:10}}
.ring{{fill:none;stroke:#ff8a3d;stroke-width:1.4;stroke-opacity:.45}}.dhq{{fill:#ff8a3d}}.pulse{{fill:none;stroke:#ff8a3d;stroke-width:1.4;opacity:0}}
.rm3{{fill:none;stroke:#ffb27a;stroke-opacity:.65;stroke-width:1.3}}.dm{{fill:#ffb27a}}.dd{{fill:none;stroke:#aad7ff;stroke-width:1.6}}
.lgb{{fill:none;stroke:#7fb8f0;stroke-opacity:.5}}
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;letter-spacing:.08em}}
.t{{fill:#eaf5ff;font-size:15px;font-weight:700}}.ts{{fill:#a9cdf0;font-size:12px}}.gl{{fill:#7fb8f0;fill-opacity:.35;font-size:12px}}
.pt{{transform-box:fill-box;transform-origin:center}}
@media (prefers-reduced-motion:no-preference){{
.gr,.gl{{animation:o 1.2s ease both}}
.c{{stroke-dasharray:1;animation:k 2.4s cubic-bezier(.4,0,.2,1) .2s both,f 1.2s ease 1.5s both}}
.rm{{stroke-dasharray:1;animation:k 1.1s cubic-bezier(.4,0,.2,1) both}}
.pt{{animation:p .5s cubic-bezier(.3,1.6,.5,1) both}}
.lb{{animation:o .6s ease both}}.lg{{animation:o 1s ease 3.4s both}}
.pulse{{transform-box:fill-box;transform-origin:center;animation:u 3.2s ease-out 3s infinite}}
@keyframes k{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
@keyframes f{{from{{fill-opacity:0}}}}
@keyframes o{{from{{opacity:0}}}}
@keyframes p{{from{{opacity:0;transform:scale(.2)}}}}
@keyframes u{{0%{{opacity:.7;transform:scale(1)}}100%{{opacity:0;transform:scale(2.6)}}}}
}}
</style>
<rect width="{W}" height="{H}" fill="url(#v)"/>
<rect width="{W}" height="{H}" fill="url(#g)"/>
{grid}
{"".join(els)}
{land}
{"".join(routes)}
{"".join(dots)}
{legend}
<rect width="{W}" height="{H}" fill="url(#fade)"/>
</svg>
'''
    out = IMG / ('hero-contact-rtl.svg' if rtl else 'hero-contact.svg')
    out.write_text(svg)
    print(out, len(svg.encode()), 'bytes')


if __name__ == '__main__':
    build(False)
    build(True)
