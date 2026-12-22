"""Blueprint-style Products hero banner -> site/assets/img/hero-products.svg

python3 _src/banners/hero_products_svg.py
Also writes hero-products-rtl.svg (drawing on the left) which i18n.py swaps in for /ar/.
"""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / 'site/assets/img/hero-products.svg'
W, H = 1600, 900
f = lambda v: f'{v:.1f}'.rstrip('0').rstrip('.')
els = []


def add(s):
    els.append(s)


def line(x1, y1, x2, y2, c='d'):
    add(f'<line class="{c}" x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}"/>')


def rect(x, y, w, h, c='d', rx=0):
    r = f' rx="{f(rx)}"' if rx else ''
    add(f'<rect class="{c}" x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}"{r}/>')


def circ(cx, cy, r, c='d'):
    add(f'<circle class="{c}" cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}"/>')


def path(d, c='d'):
    add(f'<path class="{c}" d="{d}"/>')


def text(x, y, s, c='t', anchor=None):
    a = f' text-anchor="{anchor}"' if anchor else ''
    add(f'<text class="{c}" x="{f(x)}" y="{f(y)}"{a}>{s}</text>')


def callout(n, x, y, lx, ly, label, sub=None, right=True):
    """Numbered bubble at (x,y) with leader to the drawing point (lx,ly)."""
    line(lx, ly, x, y, 'l')
    circ(lx, ly, 2.6, 'dot')
    circ(x, y, 11, 'b')
    text(x, y + 4.2, str(n), 'tn', 'middle')
    tx = x + 20 if right else x - 20
    an = None if right else 'end'
    text(tx, y + 4.5, label, 't', an)
    if sub:
        text(tx, y + 22, sub, 'ts', an)


def dim_h(x1, x2, y, label, ext_from=None):
    if ext_from is not None:
        line(x1, ext_from, x1, y + 6, 'h')
        line(x2, ext_from, x2, y + 6, 'h')
    line(x1, y, x2, y, 'h')
    path(f'M{f(x1)} {f(y)}l9 -3.5v7z M{f(x2)} {f(y)}l-9 -3.5v7z', 'ar')
    text((x1 + x2) / 2, y - 6, label, 'ts', 'middle')


def dim_v(x, y1, y2, label, ext_from=None):
    if ext_from is not None:
        line(ext_from, y1, x + 6, y1, 'h')
        line(ext_from, y2, x + 6, y2, 'h')
    line(x, y1, x, y2, 'h')
    path(f'M{f(x)} {f(y1)}l-3.5 9h7z M{f(x)} {f(y2)}l-3.5 -9h7z', 'ar')
    add(f'<text class="ts" x="{f(x - 8)}" y="{f((y1 + y2) / 2)}" text-anchor="middle" transform="rotate(-90 {f(x - 8)} {f((y1 + y2) / 2)})">{label}</text>')


# ---------------------------------------------------------------- spiral duct (top)
ax, ay, bx, by, r = 600, 150, 1640, 58, 40
ang = math.atan2(by - ay, bx - ax)
ux, uy = math.cos(ang), math.sin(ang)
nx, ny = -uy, ux
L = math.hypot(bx - ax, by - ay)
line(ax + nx * r, ay + ny * r, bx + nx * r, by + ny * r)
line(ax - nx * r, ay - ny * r, bx - nx * r, by - ny * r)
deg = math.degrees(ang)
add(f'<ellipse class="d" cx="{f(ax)}" cy="{f(ay)}" rx="{f(r * .32)}" ry="{f(r)}" transform="rotate({f(deg)} {f(ax)} {f(ay)})"/>')
add(f'<ellipse class="d" cx="{f(bx)}" cy="{f(by)}" rx="{f(r * .32)}" ry="{f(r)}" transform="rotate({f(deg)} {f(bx)} {f(by)})"/>')
add(f'<ellipse class="h" cx="{f(ax)}" cy="{f(ay)}" rx="{f(r * .32 - 5)}" ry="{f(r - 5)}" transform="rotate({f(deg)} {f(ax)} {f(ay)})"/>')
seams = []
for i in range(1, 22):
    s = i * 46
    if s > L:
        break
    cx, cy = ax + ux * s, ay + uy * s
    p1 = (cx + nx * r - ux * 12, cy + ny * r - uy * 12)
    p2 = (cx - nx * r + ux * 12, cy - ny * r + uy * 12)
    seams.append(f'M{f(p1[0])} {f(p1[1])}Q{f(cx + ux * 9)} {f(cy + uy * 9)} {f(p2[0])} {f(p2[1])}')
path(''.join(seams), 's')
cl = []
line(ax - ux * 30, ay - uy * 30, bx, by, 'cl')
callout(4, 700, 66, ax + ux * 120 - nx * r, ay + uy * 120 - ny * r, 'SPIRAL DUCT', 'Spiral &amp; round seamed ductwork')

# ---------------------------------------------------------------- combination fire/smoke damper (front elevation)
dx, dy, dw, dh = 700, 262, 300, 290
rect(dx - 14, dy - 14, dw + 28, dh + 28, 'h')           # retaining angle (hidden)
rect(dx, dy, dw, dh)                                     # frame
rect(dx + 20, dy + 20, dw - 40, dh - 40)                 # inner sleeve
nb = 5
bh = (dh - 40) / nb
for i in range(nb):
    y0 = dy + 20 + i * bh
    rect(dx + 24, y0 + 4, dw - 48, bh - 8, 'd2', 3)
    for k in (.3, .5, .7):                               # 3V grooves
        line(dx + 30, y0 + bh * k, dx + dw - 30, y0 + bh * k, 's')
    circ(dx + 12, y0 + bh / 2, 4.5, 'd')                 # axle bearings
    circ(dx + dw - 12, y0 + bh / 2, 4.5, 'd')
    line(dx + dw - 12, y0 + bh / 2, dx + dw + 34, y0 + bh / 2 + 6, 'd')  # crank arms
lb_y1, lb_y2 = dy + 20 + bh / 2 + 6, dy + 20 + bh * (nb - .5) + 6
line(dx + dw + 34, lb_y1, dx + dw + 34, lb_y2, 'a')     # linkage bar
for i in range(nb):
    circ(dx + dw + 34, dy + 20 + bh * (i + .5) + 6, 3, 'a')
rect(dx + dw + 52, dy + 70, 64, 120, 'a', 4)             # actuator
rect(dx + dw + 60, dy + 80, 48, 28, 'a', 2)
line(dx + dw + 34, dy + 130, dx + dw + 52, dy + 130, 'a')
circ(dx + dw + 84, dy + 160, 12, 'a')
line(dx + dw / 2, dy - 40, dx + dw / 2, dy + dh + 40, 'cl')
line(dx - 40, dy + dh / 2, dx + dw + 40, dy + dh / 2, 'cl')
dim_h(dx, dx + dw, dy + dh + 46, 'W', dy + dh + 18)
dim_v(dx - 44, dy, dy + dh, 'H', dx - 18)
callout(1, 712, 206, dx + 24, dy + 20 + bh * .5, 'FSD-3V-211', 'UL555 · UL555S')
callout(2, 1040, 214, dx + dw + 84, dy + 70, 'ACTUATOR')

# ---------------------------------------------------------------- axial smoke fan (front elevation)
fx, fy, fr = 1300, 352, 150
circ(fx, fy, fr + 24)                                    # flange
circ(fx, fy, fr + 8, 'd2')                               # casing
circ(fx, fy, fr, 'd')                                    # bore
for i in range(16):
    a = math.tau * (i + .5) / 16
    circ(fx + math.cos(a) * (fr + 16), fy + math.sin(a) * (fr + 16), 3.2, 'd')
circ(fx, fy, 44, 'd2')                                   # hub
circ(fx, fy, 14, 'd')
blades = []
for i in range(9):
    a0 = math.tau * i / 9
    def pt(rad, da):
        return fx + math.cos(a0 + da) * rad, fy + math.sin(a0 + da) * rad
    rt = fr - 7
    p = [pt(45, -.28), pt(rt, -.04), pt(rt, .5), pt(45, .26)]
    c1 = pt(100, -.2)
    c2 = pt(96, .46)
    blades.append(f'M{f(p[0][0])} {f(p[0][1])}Q{f(c1[0])} {f(c1[1])} {f(p[1][0])} {f(p[1][1])}'
                  f'A{rt} {rt} 0 0 1 {f(p[2][0])} {f(p[2][1])}Q{f(c2[0])} {f(c2[1])} {f(p[3][0])} {f(p[3][1])}'
                  f'A45 45 0 0 0 {f(p[0][0])} {f(p[0][1])}Z')
path(''.join(blades), 'd')
line(fx - fr - 60, fy, fx + fr + 60, fy, 'cl')
line(fx, fy - fr - 60, fx, fy + fr + 60, 'cl')
# rotation arrow
path(f'M{f(fx + 72)} {f(fy - 30)}A78 78 0 0 1 {f(fx + 30)} {f(fy + 72)}', 'a')
path(f'M{f(fx + 30)} {f(fy + 72)}l12 -1 -6 -10z', 'af')
dim_h(fx - fr - 24, fx + fr + 24, fy - fr - 70, 'Ø D', fy - fr - 30)
callout(3, 1572, 506, fx + fr * .74, fy + fr * .68, 'SMOKE FAN', 'EN 12101-3 · AMCA', right=False)

# ---------------------------------------------------------------- sound attenuator (plan)
sx, sy, sw, sh = 640, 640, 420, 130
rect(sx, sy, sw, sh)
rect(sx - 12, sy - 6, 12, sh + 12, 'd')
rect(sx + sw, sy - 6, 12, sh + 12, 'd')
n = 4
gap = sh / n
pods = []
for i in range(n):
    py = sy + gap * i + gap * .22
    ph = gap * .56
    pods.append(f'M{f(sx + 46)} {f(py)}H{f(sx + sw - 46)}A{f(ph / 2)} {f(ph / 2)} 0 0 1 {f(sx + sw - 46)} {f(py + ph)}H{f(sx + 46)}A{f(ph / 2)} {f(ph / 2)} 0 0 1 {f(sx + 46)} {f(py)}Z')
path(''.join(pods), 'd2')
hatch = []
for i in range(n):
    py = sy + gap * i + gap * .22
    for k in range(sx + 60, sx + sw - 60, 14):
        hatch.append(f'M{k} {f(py + gap * .56)}l12 {f(-gap * .56)}')
path(''.join(hatch), 's')
for i in range(n + 1):
    yy = sy + gap * i
    path(f'M{sx - 70} {f(yy)}h40 M{sx - 38} {f(yy)}l-8 -3.5v7z', 'flow')
dim_h(sx, sx + sw, sy + sh + 40, 'L', sy + sh + 14)
callout(5, 1090, 586, sx + sw - 46, sy + gap * 1.5, 'SOUND ATTENUATOR', 'Rectangular silencer')

# ---------------------------------------------------------------- louver (section + elevation)
lx, ly, lw, lh = 1240, 624, 310, 150
rect(lx, ly, lw, lh)
rect(lx + 12, ly + 12, lw - 24, lh - 24, 'h')
for i in range(1, 9):
    yy = ly + 12 + i * (lh - 24) / 9
    line(lx + 12, yy, lx + lw - 12, yy, 'd2')
    line(lx + 12, yy + 4, lx + lw - 12, yy + 4, 's')
# chevron blade section beside elevation
cx0 = lx - 44
prof = []
for i in range(8):
    y0 = ly + 12 + i * 16.5
    prof.append(f'M{cx0 - 14} {y0}l14 9 -14 9')
path(''.join(prof), 'd')
line(cx0 - 22, ly, cx0 - 22, ly + lh, 'h')
line(cx0 + 8, ly, cx0 + 8, ly + lh, 'h')
callout(6, 1572, 576, lx + lw - 30, ly + 12, 'FL-D-4', 'Fixed louver · AMCA', right=False)

# ---------------------------------------------------------------- title block
tbx, tby = 1240, 806
rect(tbx, tby, 340, 70, 'h')
line(tbx, tby + 30, tbx + 340, tby + 30, 'h')
line(tbx + 200, tby + 30, tbx + 200, tby + 70, 'h')
text(tbx + 12, tby + 20, 'CVS · CENTRAL VENTILATION SYSTEMS', 'ts')
text(tbx + 12, tby + 55, 'PRODUCT RANGE', 'ts')
text(tbx + 212, tby + 55, 'SCALE NTS', 'ts')

def build(rtl):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice">
<defs>
<pattern id="g" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="#5aa9ff" stroke-opacity=".07"/></pattern>
<pattern id="G" width="100" height="100" patternUnits="userSpaceOnUse"><path d="M100 0H0V100" fill="none" stroke="#5aa9ff" stroke-opacity=".13"/></pattern>
<radialGradient id="v" cx="{.32 if rtl else .68}" cy=".42" r=".75"><stop offset="0" stop-color="#0d2142"/><stop offset=".55" stop-color="#081329"/><stop offset="1" stop-color="#03060d"/></radialGradient>
<linearGradient id="fade" x1="{1 if rtl else 0}" x2="{0 if rtl else 1}"><stop offset="0" stop-color="#000" stop-opacity=".95"/><stop offset=".38" stop-color="#000" stop-opacity=".7"/><stop offset=".54" stop-color="#000" stop-opacity="0"/></linearGradient>
</defs>
<style>
.d,.d2,.s,.h,.cl,.l,.b,.a,.flow{{fill:none;stroke-linecap:round;stroke-linejoin:round}}
.d{{stroke:#d6ecff;stroke-width:1.5}}.d2{{stroke:#9fd2ff;stroke-width:1.2}}.s{{stroke:#9fd2ff;stroke-width:.8;stroke-opacity:.55}}
.h{{stroke:#7fb8f0;stroke-width:1;stroke-dasharray:6 5;stroke-opacity:.75}}.cl{{stroke:#7fb8f0;stroke-width:.9;stroke-dasharray:22 5 3 5;stroke-opacity:.6}}
.l{{stroke:#ffb27a;stroke-width:.9;stroke-opacity:.85}}.b{{stroke:#ffb27a;stroke-width:1.2}}.a{{stroke:#ff8a3d;stroke-width:1.5}}.flow{{stroke:#7fb8f0;stroke-width:1.1}}
.ar,.af{{fill:#7fb8f0}}.af{{fill:#ff8a3d}}.dot{{fill:#ffb27a}}
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;letter-spacing:.08em}}
.t{{fill:#eaf5ff;font-size:17px;font-weight:600}}.ts{{fill:#a9cdf0;font-size:13.5px}}.tn{{fill:#ffb27a;font-size:12px;font-weight:700}}
@media (prefers-reduced-motion:no-preference){{
.d,.d2,.a{{stroke-dasharray:1400;stroke-dashoffset:1400;animation:k 2.6s cubic-bezier(.4,0,.2,1) .2s forwards}}
.s,.h,.cl,.l,.b,.flow,text,.ar,.af,.dot{{opacity:0;animation:o 1s ease 1.6s forwards}}
@keyframes k{{to{{stroke-dashoffset:0}}}}@keyframes o{{to{{opacity:1}}}}
}}
</style>
<rect width="{W}" height="{H}" fill="url(#v)"/>
<rect width="{W}" height="{H}" fill="url(#g)"/>
<rect width="{W}" height="{H}" fill="url(#G)"/>
<g transform="translate({-504 if rtl else 256} 36) scale(.84)">
{chr(10).join(els)}
</g>
<rect width="{W}" height="{H}" fill="url(#fade)"/>
</svg>
'''
    out = OUT.with_name('hero-products-rtl.svg') if rtl else OUT
    out.write_text(svg)
    print(out, len(svg.encode()), 'bytes')


build(False)
build(True)
