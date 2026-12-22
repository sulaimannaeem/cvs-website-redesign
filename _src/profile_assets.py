"""Extract highlighted-product photos and brand logos from the 2026 company profile PDF.

    python profile_assets.py "/path/to/Dampers ADNOC - Pages 7-13.pdf"

Needs PyMuPDF, numpy, scipy, Pillow. Writes site/assets/img/hl/*.webp and site/assets/img/brands/*.webp.
"""
import sys
from pathlib import Path
import fitz
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

IMG = Path(__file__).resolve().parent.parent / 'site' / 'assets' / 'img'
HL, BR = IMG / 'hl', IMG / 'brands'

PRODUCTS = {  # page index, xref, white background to remove
    'safe4-ductwork': (4, 63228, False), 'flamebar-ductwork': (4, 63216, False), 'hvac-ducts': (4, 63217, False),
    'life-safety-dampers': (4, 63218, True), 'sound-attenuators': (4, 63220, False), 'control-dampers': (4, 63219, False),
    'louvers': (5, 63241, False), 'vav-boxes': (5, 63240, False), 'unifrax-insulation': (5, 63242, False),
    'novenco-fans': (5, 63243, False), 'novovent-fans': (5, 63244, True), 'mayair-esp': (5, 63234, True),
}
LOGOS = {  # page 6 clip in PDF points
    'safe4': (75, 405, 185, 470), 'novenco': (232, 414, 384, 465), 'cvs': (418, 420, 536, 465),
    'flamebar': (32, 522, 214, 566), 'novovent': (228, 520, 406, 576), 'unifrax': (416, 524, 556, 567),
}


def pixmap(doc, xref):
    pix = fitz.Pixmap(doc, xref)
    sm = doc.extract_image(xref).get('smask')
    if sm: pix = fitz.Pixmap(pix, fitz.Pixmap(doc, sm))
    if pix.n - pix.alpha > 3: pix = fitz.Pixmap(fitz.csRGB, pix)
    mode = 'RGBA' if pix.alpha else 'RGB'
    return Image.frombytes(mode, (pix.width, pix.height), pix.samples).convert('RGBA')


def drop_white(im, thresh=232):
    a = np.asarray(im.convert('RGB')).astype(np.int16)
    near = (a.min(axis=2) >= thresh) & (a.max(axis=2) - a.min(axis=2) < 18)
    labels, _ = ndimage.label(near)
    edge = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
    bg = np.isin(labels, edge[edge > 0])
    alpha = Image.fromarray(np.where(bg, 0, 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    alpha = Image.fromarray(np.minimum(np.asarray(alpha), np.asarray(im)[..., 3]))
    im = im.copy(); im.putalpha(alpha)
    return im


def trim(im, pad=0):
    box = im.getchannel('A').point(lambda v: 255 if v > 12 else 0).getbbox()
    if not box: return im
    l, t, r, b = box
    return im.crop((max(0, l - pad), max(0, t - pad), min(im.width, r + pad), min(im.height, b + pad)))


def unwhite(rgb):
    """Colour logo on white -> reversed colour RGBA (neutral parts white, accents kept) and white monochrome."""
    a = np.asarray(rgb.convert('RGB')).astype(np.float32) / 255
    alpha = np.clip((1 - a.min(axis=2)) * 1.15, 0, 1)
    alpha[alpha < 0.04] = 0
    safe = np.maximum(alpha, 1e-3)[..., None]
    col = np.clip((a - (1 - safe)) / safe, 0, 1)
    col[(col.max(axis=2) - col.min(axis=2)) < 0.16] = 1  # neutral lettering -> white so it reads on black
    colour = Image.fromarray(np.dstack([col * 255, alpha * 255]).astype(np.uint8))
    mono = Image.fromarray(np.dstack([np.ones_like(a) * 255, alpha[..., None] * 255]).astype(np.uint8))
    return trim(colour, 4), trim(mono, 4)


def save_logo(name, rgb, height=160):
    colour, mono = unwhite(rgb)
    for im, suffix in ((colour, '-c'), (mono, '')):
        if im.height > height: im = im.resize((round(im.width * height / im.height), height), Image.LANCZOS)
        im.save(BR / f'{name}{suffix}.webp', 'WEBP', quality=90, method=6)


def main(pdf):
    doc = fitz.open(pdf)
    HL.mkdir(exist_ok=True); BR.mkdir(exist_ok=True)
    for name, (_, xref, white) in PRODUCTS.items():
        im = pixmap(doc, xref)
        if white: im = drop_white(im)
        im = trim(im)
        im.thumbnail((640, 640), Image.LANCZOS)
        im.save(HL / f'{name}.webp', 'WEBP', quality=88, method=6)
    page = doc[6]
    for name, clip in LOGOS.items():
        pix = page.get_pixmap(clip=fitz.Rect(*clip), matrix=fitz.Matrix(8, 8), alpha=False)
        save_logo(name, Image.frombytes('RGB', (pix.width, pix.height), pix.samples))
    mayair = pixmap(doc, 63235)
    flat = Image.new('RGB', mayair.size, 'white'); flat.paste(mayair, mask=mayair.getchannel('A'))
    save_logo('mayair', flat.resize((flat.width * 3, flat.height * 3), Image.LANCZOS))


if __name__ == '__main__':
    main(sys.argv[1])
