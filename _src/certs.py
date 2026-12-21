"""Split the certification tiles (product photo | logos on white) into a transparent product cut-out and white logo masks."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / '_src' / 'img_original'
OUT = ROOT / 'site' / 'assets' / 'img' / 'cert'

TILES = ['Non-coated-fire_resisting-ductwork', 'ul-classified-life-safety-dampers', 'sound-attenuators', 'novenco-fans', 'smoke-control',
         'control-dampers', 'louvers', 'vav-boxes', 'hvac-ducts']

MONO = {'Non-coated-fire_resisting-ductwork': (0,), 'sound-attenuators': (0,)}


def divider(a):
    col = ((a.min(2) > 200) & (a.min(2) < 245)).mean(0)
    return int(np.argmax(col[250:420])) + 250


def product(im, dx, thresh=236):
    a = np.asarray(im.crop((0, 0, dx - 4, im.height))).astype(np.int16)
    near = (a.min(2) >= thresh) & ((a.max(2) - a.min(2)) < 16)
    labels, _ = ndimage.label(near)
    edge = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
    bg = np.isin(labels, edge[edge > 0])
    alpha = Image.fromarray(np.where(bg, 0, 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.7))
    rgba = Image.fromarray(a.astype(np.uint8)).convert('RGBA')
    rgba.putalpha(alpha)
    return rgba.crop(alpha.point(lambda v: 255 if v > 24 else 0).getbbox())


def logos(im, dx, mono=()):
    a = np.asarray(im).astype(np.int16)
    ink = (a.min(2) < 225) | ((a.max(2) - a.min(2)) > 40)
    ink[:, :dx + 3] = False
    ink[:, -8:] = False
    labels, _ = ndimage.label(ndimage.binary_dilation(ink, iterations=4))
    out = []
    objs = sorted(ndimage.find_objects(labels), key=lambda s: s[0].start)
    for n, s in enumerate(o for o in objs if (o[1].stop - o[1].start) * (o[0].stop - o[0].start) >= 300):
        y0, y1, x0, x1 = s[0].start, s[0].stop, s[1].start, s[1].stop
        if (x1 - x0) * (y1 - y0) < 300:
            continue
        crop = a[y0 - 2:y1 + 2, x0 - 2:x1 + 2]
        sat = crop.max(2) - crop.min(2)
        inkpx = crop.min(2) < 200
        colourful = n not in mono and ((sat[inkpx] > 60).mean() > .15 if inkpx.any() else False)
        if colourful:
            near = (crop.min(2) >= 228) & (sat < 22)
            labels2, _ = ndimage.label(near)
            edge = np.unique(np.concatenate([labels2[0], labels2[-1], labels2[:, 0], labels2[:, -1]]))
            bg = np.isin(labels2, edge[edge > 0])
            alpha = np.asarray(Image.fromarray(np.where(bg, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6)))
            rgb = crop.astype(np.uint8)
        else:
            dark = 255 - crop.min(2).astype(np.float32)
            alpha = np.clip((dark - 18) * 1.6, 0, 255).astype(np.uint8)
            rgb = np.full(crop.shape[:2] + (3,), 255, np.uint8)
        out.append((y0, 'c' if colourful else 'm', Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8))))
    return [(k, im) for _, k, im in sorted(out, key=lambda t: t[0])]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for t in TILES:
        im = Image.open(SRC / f'{t}.webp').convert('RGB')
        dx = divider(np.asarray(im).astype(np.int16))
        p = product(im, dx, 252 if t == 'louvers' else 236)
        p = p.resize((p.width * 2, p.height * 2), Image.LANCZOS)
        p.save(OUT / f'{t}.webp', 'WEBP', quality=90, method=6)
        for f in OUT.glob(f'{t}-logo*'):
            f.unlink()
        ls = logos(im, dx, MONO.get(t, ()))
        for i, (kind, l) in enumerate(ls):
            l.resize((l.width * 2, l.height * 2), Image.LANCZOS).save(OUT / f'{t}-logo{i}-{kind}.png', optimize=True)
        print(t, p.size, [k for k, _ in ls])


if __name__ == '__main__':
    main()
