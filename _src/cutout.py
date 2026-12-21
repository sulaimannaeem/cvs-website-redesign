import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

SRC = Path(__file__).resolve().parent.parent / 'site' / 'assets' / 'img'
OUT = SRC / 'cut'
OUT.mkdir(exist_ok=True)


def cut(name, thresh=232):
    im = Image.open(SRC / name).convert('RGB')
    a = np.asarray(im).astype(np.int16)
    lum = a.min(axis=2)
    spread = a.max(axis=2) - a.min(axis=2)
    near = (lum >= thresh) & (spread < 18)
    labels, _ = ndimage.label(near)
    edge = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
    bg = np.isin(labels, edge[edge > 0])
    k = max(1, round(max(im.size) / 500))
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    am = Image.fromarray(alpha).filter(ImageFilter.MinFilter(2 * k + 1)).filter(ImageFilter.GaussianBlur(0.8 * k))
    rgba = im.convert('RGBA'); rgba.putalpha(am)
    box = am.point(lambda v: 255 if v > 20 else 0).getbbox()
    if box: rgba = rgba.crop(box)
    rgba.thumbnail((1200, 1200), Image.LANCZOS)
    out = OUT / (Path(name).stem + '.webp')
    rgba.save(out, 'WEBP', quality=88, method=6)
    return out.name, round(bg.mean(), 2)


if __name__ == '__main__':
    P = json.load(open(Path(__file__).parent / 'products.json'))
    names = {p['image'].rsplit('/', 1)[-1] for p in P if p['image']}
    names |= {'non-coated-fire-resisting-ductwork-product.webp', 'ul-classified-life-safety-dampers-product.webp', 'novenco-fans.webp',
              'soundattenuators-product.webp', 'smoke-control-kitchen-exhaust-grease.webp', 'rectangular_dampers-products.webp',
              'louvers-product.webp', 'van_boxes_product.webp', 'hvac-duct-product.webp'}
    for n in sorted(names):
        if (SRC / n).exists(): print(*cut(n))
        else: print('missing', n)
