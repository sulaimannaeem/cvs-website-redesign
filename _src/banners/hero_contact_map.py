"""Blueprint-style regional map of CVS locations -> site/assets/img/hero-contact.webp (+ -rtl variant)

python3 _src/banners/hero_contact_map.py
Coastlines: Natural Earth 1:50m admin-0 countries (public domain), trimmed to the region in region.geojson.
"""
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
IMG = HERE.parents[1] / 'site/assets/img'
GEO = HERE / 'region.geojson'
W, H, S = 1600, 900, 2                     # output size, supersample factor
BOX = (14, 2, 75, 46)                      # lon0, lat0, lon1, lat1 kept in region.geojson

if not GEO.exists():
    src = json.load(open('/tmp/ne50.geojson'))
    feats = []
    for ft in src['features']:
        g = ft['geometry']
        polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        keep = []
        for poly in polys:
            ring = poly[0]
            xs, ys = [p[0] for p in ring], [p[1] for p in ring]
            if max(xs) < BOX[0] or min(xs) > BOX[2] or max(ys) < BOX[1] or min(ys) > BOX[3]:
                continue
            keep.append([[[round(x, 3), round(y, 3)] for x, y in r] for r in poly])
        if keep:
            feats.append({'n': ft['properties']['ADMIN'], 'p': keep})
    GEO.write_text(json.dumps(feats, separators=(',', ':')))
REGION = json.load(open(GEO))

# name, lon, lat, kind (m = manufacturing, d = distributor), label anchor side
SITES = [
    ('SHARJAH · HQ', 55.45, 25.30, 'hq'),
    ('DAMMAM', 50.10, 26.43, 'm'),
    ('DOHA', 51.53, 25.29, 'm'),
    ('AL MINYA', 30.75, 28.10, 'm'),
    ('KUWAIT', 48.03, 29.33, 'd'),
    ('OMAN', 58.40, 23.59, 'd'),
]
LABEL_OFF = {'SHARJAH · HQ': (26, -44), 'DAMMAM': (-18, -26), 'DOHA': (-16, 30), 'AL MINYA': (20, -18), 'KUWAIT': (18, -16), 'OMAN': (20, 26)}
LABEL_LEFT = {'DAMMAM', 'DOHA'}


def font(px, bold=False):
    return ImageFont.truetype('/System/Library/Fonts/SFNSMono.ttf', px * S) if not bold else ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', px * S, index=1)


def render(rtl):
    # equirectangular, x scaled by cos(26°); offices span ~52-93% of width (LTR) or ~3-42% (RTL)
    kx = 22.0 if rtl else 24.0
    ky = kx / math.cos(math.radians(26))
    x30 = (0.03 if rtl else 0.52) * W
    lat_c, y_c = 26.6, 0.47 * H

    def P(lon, lat):
        return ((x30 + (lon - 30.75) * kx) * S, (y_c - (lat - lat_c) * ky) * S)

    w, h = W * S, H * S
    img = Image.new('RGB', (w, h), (3, 6, 13))
    # radial glow
    glow = Image.new('L', (w // 8, h // 8), 0)
    gd = ImageDraw.Draw(glow)
    cx, cy = P(51, 26)
    cx, cy = cx / 8, cy / 8
    for r in range(130, 0, -2):
        gd.ellipse([cx - r * 1.6, cy - r, cx + r * 1.6, cy + r], fill=int(255 * (1 - r / 130) ** 1.6))
    glow = glow.resize((w, h), Image.BILINEAR).filter(ImageFilter.GaussianBlur(20))
    img = Image.composite(Image.new('RGB', (w, h), (14, 34, 68)), img, glow)

    over = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    for gx in range(0, w, 20 * S):
        d.line([(gx, 0), (gx, h)], fill=(90, 169, 255, 14), width=1)
    for gy in range(0, h, 20 * S):
        d.line([(0, gy), (w, gy)], fill=(90, 169, 255, 14), width=1)
    # graticule every 5°
    f_s = font(12)
    for lon in range(20, 75, 5):
        x, _ = P(lon, 0)
        d.line([(x, 0), (x, h)], fill=(127, 184, 240, 34), width=S)
        d.text((x + 6 * S, 14 * S + 70 * S), f'{lon}°E', font=f_s, fill=(127, 184, 240, 90))
    for lat in range(10, 45, 5):
        _, y = P(0, lat)
        d.line([(0, y), (w, y)], fill=(127, 184, 240, 34), width=S)
        d.text((w - 70 * S if not rtl else 14 * S, y - 18 * S), f'{lat}°N', font=f_s, fill=(127, 184, 240, 90))
    img.paste(over, (0, 0), over)

    # land
    land = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(land)
    for ft in REGION:
        for poly in ft['p']:
            pts = [P(x, y) for x, y in poly[0]]
            hi = ft['n'] in ('United Arab Emirates', 'Saudi Arabia', 'Qatar', 'Egypt', 'Kuwait', 'Oman')
            ld.polygon(pts, fill=(18, 42, 82, 105) if hi else (12, 28, 56, 85))
    img.paste(land, (0, 0), land)
    lines = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(lines)
    for ft in REGION:
        hi = ft['n'] in ('United Arab Emirates', 'Saudi Arabia', 'Qatar', 'Egypt', 'Kuwait', 'Oman')
        for poly in ft['p']:
            pts = [P(x, y) for x, y in poly[0]]
            od.line(pts + [pts[0]], fill=(165, 215, 255, 245 if hi else 140), width=int(1.4 * S), joint='curve')
    soft = lines.filter(ImageFilter.GaussianBlur(3 * S))
    img.paste(soft, (0, 0), soft)
    img.paste(lines, (0, 0), lines)

    # routes from HQ
    fx = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    rd = ImageDraw.Draw(fx)
    hq = P(55.45, 25.30)
    for name, lon, lat, k in SITES[1:]:
        p = P(lon, lat)
        mx, my = (hq[0] + p[0]) / 2, (hq[1] + p[1]) / 2
        dist = math.dist(hq, p)
        c = (mx, my - dist * 0.28)
        pts = [((1 - t) ** 2 * hq[0] + 2 * (1 - t) * t * c[0] + t * t * p[0],
                (1 - t) ** 2 * hq[1] + 2 * (1 - t) * t * c[1] + t * t * p[1]) for t in [i / 120 for i in range(121)]]
        col = (255, 150, 80, 210) if k == 'm' else (127, 184, 240, 170)
        for i in range(0, 120, 4):                                     # dashed
            rd.line(pts[i:i + 3], fill=col, width=int(1.5 * S))
    img.paste(fx, (0, 0), fx)

    # site markers + labels
    mk = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    md = ImageDraw.Draw(mk)
    f_l, f_b = font(15, True), font(12)
    for name, lon, lat, k in SITES:
        x, y = P(lon, lat)
        if k == 'hq':
            for r, a in ((46, 40), (32, 70), (20, 120)):
                md.ellipse([x - r * S, y - r * S, x + r * S, y + r * S], outline=(255, 138, 61, a), width=int(1.4 * S))
            md.ellipse([x - 7 * S, y - 7 * S, x + 7 * S, y + 7 * S], fill=(255, 138, 61, 255))
        elif k == 'm':
            md.ellipse([x - 12 * S, y - 12 * S, x + 12 * S, y + 12 * S], outline=(255, 178, 122, 160), width=int(1.3 * S))
            md.ellipse([x - 5 * S, y - 5 * S, x + 5 * S, y + 5 * S], fill=(255, 178, 122, 255))
        else:
            md.ellipse([x - 6 * S, y - 6 * S, x + 6 * S, y + 6 * S], outline=(170, 215, 255, 230), width=int(1.6 * S))
        ox, oy = LABEL_OFF[name]
        sub = {'hq': 'Head office', 'm': 'Manufacturing', 'd': 'Distributor'}[k]
        tx, ty = x + ox * S, y + oy * S
        anchor = 'rs' if name in LABEL_LEFT else 'ls'
        tx = x - abs(ox) * S if name in LABEL_LEFT else x + abs(ox) * S
        md.text((tx, ty), name, font=f_l, fill=(234, 245, 255, 255), anchor=anchor)
        md.text((tx, ty + 18 * S), sub, font=f_b, fill=(169, 205, 240, 230), anchor=anchor)
    shadow = mk.filter(ImageFilter.GaussianBlur(6 * S))
    img.paste(shadow, (0, 0), shadow)
    img.paste(mk, (0, 0), mk)

    # legend / title block
    lg = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(lg)
    bx, by = ((60 if rtl else W - 400) * S, (H - 128) * S)
    gd.rectangle([bx, by, bx + 340 * S, by + 70 * S], outline=(127, 184, 240, 130), width=S)
    gd.line([(bx, by + 30 * S), (bx + 340 * S, by + 30 * S)], fill=(127, 184, 240, 130), width=S)
    gd.text((bx + 12 * S, by + 20 * S), 'CVS · OUR LOCATIONS', font=f_b, fill=(169, 205, 240, 220), anchor='ls')
    gd.ellipse([bx + 14 * S, by + 44 * S, bx + 24 * S, by + 54 * S], fill=(255, 178, 122, 255))
    gd.text((bx + 32 * S, by + 54 * S), 'MANUFACTURING', font=f_b, fill=(169, 205, 240, 220), anchor='ls')
    gd.ellipse([bx + 184 * S, by + 44 * S, bx + 194 * S, by + 54 * S], outline=(170, 215, 255, 230), width=int(1.5 * S))
    gd.text((bx + 202 * S, by + 54 * S), 'DISTRIBUTOR', font=f_b, fill=(169, 205, 240, 220), anchor='ls')
    img.paste(lg, (0, 0), lg)

    # dark headline side
    fade = Image.new('L', (w, 1))
    for i in range(w):
        t = i / w
        t = 1 - t if rtl else t
        a = .95 - (.25 * t / .38) if t < .38 else max(0, .7 * (1 - (t - .38) / .16))
        fade.putpixel((i, 0), int(255 * a))
    fade = fade.resize((w, h))
    img = Image.composite(Image.new('RGB', (w, h), (0, 0, 0)), img, fade)

    img = img.resize((W, H), Image.LANCZOS)
    name = 'hero-contact-rtl' if rtl else 'hero-contact'
    img.save(f'/tmp/{name}.png')
    out = IMG / f'{name}.webp'
    img.save(out, 'WEBP', quality=84, method=6)
    print(out, out.stat().st_size, 'bytes')


render(False)
render(True)
