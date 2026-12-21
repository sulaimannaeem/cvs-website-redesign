"""Print the CVS logo onto workwear in the generated banners.

Usage: python3 _src/banners/add_logo.py  ->  writes _src/banners/{name}.jpg
"""
from pathlib import Path
from PIL import Image, ImageFilter
import numpy as np

HERE = Path(__file__).parent
LOGO = HERE.parent.parent / 'site/assets/img/cvs-logo-white.png'
SRC = Path('/Users/sulaimannaeem/.grok/agent-host-daemon/projects/Users-sulaimannaeem/assets')

# name: (source file, [(centre x, centre y, width px, rotation deg, shear, opacity)])
JOBS = {
    'about': ('banner-about.jpg', [(1178, 300, 104, -3, -0.10, 0.88)]),
    'certifications': ('banner-certifications-v2.jpg', [(700, 238, 58, 4, 0.0, 0.85)]),
    'infrastructure': ('banner-infrastructure.jpg', [(722, 258, 58, -6, 0.0, 0.80)]),
}


def mark():
    im = Image.open(LOGO).convert('RGBA')
    a = np.array(im)[..., 3]
    rows = np.where(a.max(1) > 40)[0]
    gap = np.where(np.diff(rows) > 4)[0]
    im = im.crop((0, 0, im.width, rows[gap[0]] + 2 if len(gap) else im.height))
    px = np.asarray(im).astype(float)
    rgb = px[..., :3]
    sat = rgb.max(2) - rgb.min(2)
    lift = np.where(sat > 60, 1.0, 0.0)[..., None]
    rgb = rgb * (1 - lift) + np.clip(rgb * 1.25 + 55, 0, 255) * lift
    im = Image.fromarray(np.dstack([rgb, px[..., 3]]).astype(np.uint8), 'RGBA')
    return im.crop(im.getbbox())


def place(base, lg, cx, cy, w, rot, shear, op):
    h = round(lg.height * w / lg.width)
    l = lg.resize((w * 3, h * 3), Image.LANCZOS)
    if shear:
        l = l.transform((l.width + int(abs(shear) * l.height), l.height), Image.AFFINE,
                        (1, shear, -shear * l.height if shear < 0 else 0, 0, 1, 0), Image.BICUBIC)
    l = l.rotate(rot, Image.BICUBIC, expand=True).resize((l.width // 3, l.height // 3), Image.LANCZOS)
    l = l.filter(ImageFilter.GaussianBlur(0.35))
    x0, y0 = cx - l.width // 2, cy - l.height // 2
    box = (x0, y0, x0 + l.width, y0 + l.height)
    patch = np.asarray(base.crop(box)).astype(float)
    lum = patch.mean(2)
    soft = np.asarray(Image.fromarray(lum.astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))).astype(float)
    shade = np.clip(lum / max(soft.mean(), 1), 0.55, 1.25)[..., None] * np.clip(soft.mean() / 70, 0.55, 1.0)
    lg_a = np.asarray(l).astype(float)
    col = np.clip(lg_a[..., :3] * shade, 0, 255)
    alpha = lg_a[..., 3:4] / 255 * op
    out = patch * (1 - alpha) + col * alpha
    base.paste(Image.fromarray(out.astype(np.uint8)), box[:2])


lg = mark()
for name, (f, spots) in JOBS.items():
    im = Image.open(SRC / f).convert('RGB')
    for s in spots:
        place(im, lg, *s)
    im.save(HERE / f'{name}.jpg', quality=94)
    print(name)
