"""Subtle GCC blueprint map behind the "Get in touch" band -> site/assets/img/cta-map.svg (+ cta-map-rtl.svg for /ar/)

python3 _src/banners/cta_map_svg.py
"""
import math

from hero_contact_svg import IMG, REGION, HI, SITES, simplify, area, pathd

W, H = 1600, 600


def build(rtl):
    kx = 40.0
    ky = kx / math.cos(math.radians(26))
    pos = 0.33 if rtl else 0.8
    xs = pos * W
    y_c = 0.5 * H

    def P(lon, lat):
        return (xs + (lon - 55.45) * kx, y_c - (lat - 26.5) * ky)

    M = 40
    clamp = lambda p: (round(min(max(p[0], -M), W + M)), round(min(max(p[1], -M), H + M)))
    hi_d, lo_d = [], []
    for ft in REGION:
        for poly in ft['p']:
            raw = [P(x, y) for x, y in poly[0]]
            if max(p[0] for p in raw) < -M or min(p[0] for p in raw) > W + M or max(p[1] for p in raw) < -M or min(p[1] for p in raw) > H + M:
                continue
            ring = [clamp(p) for p in raw]
            m = len(ring) // 2
            pts = simplify(ring[:m + 1], 0.9)[:-1] + simplify(ring[m:], 0.9)
            pts = [pts[0]] + [p for i, p in enumerate(pts[1:], 1) if p != pts[i - 1]]
            if len(pts) < 4 or area(pts) < 40:
                continue
            (hi_d if ft['n'] in HI else lo_d).append(pathd(pts))

    gr = []
    for lon in range(30, 75, 5):
        x = round(P(lon, 0)[0])
        if 0 < x < W:
            gr.append(f'M{x} 0V{H}')
    for lat in range(15, 40, 5):
        y = round(P(0, lat)[1])
        if 0 < y < H:
            gr.append(f'M0 {y}H{W}')

    land = ''.join(f'<path class="c lo" pathLength="1" d="{d}"/>' for d in lo_d) + ''.join(f'<path class="c hi" pathLength="1" d="{d}"/>' for d in hi_d)

    hq = P(55.45, 25.30)
    defs, routes, dots = [], [], []
    for i, (name, lon, lat, k) in enumerate(SITES[1:]):
        p = P(lon, lat)
        dist = math.dist(hq, p)
        c = ((hq[0] + p[0]) / 2, (hq[1] + p[1]) / 2 - dist * 0.25)
        d = f'M{hq[0]:.0f} {hq[1]:.0f}Q{c[0]:.0f} {c[1]:.0f} {p[0]:.0f} {p[1]:.0f}'
        defs.append(f'<mask id="m{i}" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><path class="rm" pathLength="1" style="animation-delay:{1.4 + i * .3:.1f}s" d="{d}"/></mask>')
        routes.append(f'<g mask="url(#m{i})"><path class="rt {"r1" if k == "m" else "r2"}" d="{d}"/></g>')
    for i, (name, lon, lat, k) in enumerate(SITES):
        x, y = P(lon, lat)
        delay = 1.2 if k == 'hq' else 1.4 + (i - 1) * .3 + 1.0
        st = f' style="animation-delay:{delay:.1f}s"'
        if k == 'hq':
            dots.append(f'<g class="pt"{st}><circle class="ring" cx="{x:.0f}" cy="{y:.0f}" r="26"/><circle class="dhq" cx="{x:.0f}" cy="{y:.0f}" r="6"/></g>'
                        f'<circle class="pulse" cx="{x:.0f}" cy="{y:.0f}" r="18"/>')
        elif k == 'm':
            dots.append(f'<g class="pt"{st}><circle class="rg" cx="{x:.0f}" cy="{y:.0f}" r="10"/><circle class="dm" cx="{x:.0f}" cy="{y:.0f}" r="4"/></g>')
        else:
            dots.append(f'<g class="pt"{st}><circle class="dd" cx="{x:.0f}" cy="{y:.0f}" r="5"/></g>')

    cx = pos
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice">
<defs>
<radialGradient id="s" cx="{cx}" cy=".5" r=".62" gradientTransform="translate({cx} .5) scale(1 1.9) translate({-cx} -.5)"><stop offset=".25" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
<mask id="soft" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="url(#s)"/></mask>
{"".join(defs)}
</defs>
<style>
.gr{{fill:none;stroke:#7fb8f0;stroke-opacity:.1;stroke-width:1.2}}
.c{{stroke-linejoin:round}}.hi{{fill:#3d7bff;fill-opacity:.05;stroke:#a5d7ff;stroke-opacity:.5;stroke-width:1.2}}.lo{{fill:none;stroke:#a5d7ff;stroke-opacity:.26;stroke-width:1}}
.rt{{fill:none;stroke-width:1.5;stroke-dasharray:6 7}}.r1{{stroke:#ff9650;stroke-opacity:.75}}.r2{{stroke:#7fb8f0;stroke-opacity:.6}}
.rm{{fill:none;stroke:#fff;stroke-width:10}}
.ring{{fill:none;stroke:#ff8a3d;stroke-opacity:.45;stroke-width:1.3}}.dhq{{fill:#ff8a3d}}.pulse{{fill:none;stroke:#ff8a3d;stroke-width:1.3;opacity:0}}
.rg{{fill:none;stroke:#ffb27a;stroke-opacity:.55;stroke-width:1.2}}.dm{{fill:#ffb27a}}.dd{{fill:none;stroke:#aad7ff;stroke-width:1.5}}
.pt{{transform-box:fill-box;transform-origin:center}}
@media (prefers-reduced-motion:no-preference){{
.gr{{animation:o 1.4s ease both}}
.c{{stroke-dasharray:1;animation:k 2.2s cubic-bezier(.4,0,.2,1) .1s both,f 1.2s ease 1.2s both}}
.rm{{stroke-dasharray:1;animation:k 1.1s cubic-bezier(.4,0,.2,1) both}}
.rt{{animation:d 9s linear infinite}}
.pt{{animation:p .5s cubic-bezier(.3,1.6,.5,1) both}}
.pulse{{transform-box:fill-box;transform-origin:center;animation:u 3.6s ease-out 2.6s infinite}}
@keyframes k{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
@keyframes f{{from{{fill-opacity:0}}}}
@keyframes o{{from{{opacity:0}}}}
@keyframes d{{to{{stroke-dashoffset:-130}}}}
@keyframes p{{from{{opacity:0;transform:scale(.2)}}}}
@keyframes u{{0%{{opacity:.6;transform:scale(1)}}100%{{opacity:0;transform:scale(2.6)}}}}
}}
</style>
<g mask="url(#soft)">
<path class="gr" d="{"".join(gr)}"/>
{land}
{"".join(routes)}
{"".join(dots)}
</g>
</svg>
'''
    out = IMG / ('cta-map-rtl.svg' if rtl else 'cta-map.svg')
    out.write_text(svg)
    print(out, len(svg.encode()), 'bytes')


build(False)
build(True)
