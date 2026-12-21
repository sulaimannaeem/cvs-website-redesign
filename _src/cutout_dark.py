"""Cut a studio render on black into a transparent webp: python3 cutout_dark.py SRC OUT.webp [floor_start floor_end]"""
import sys
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage


def cut(src, out, floor=(0.78, 0.9)):
    im = Image.open(src).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    mx = a.max(axis=2)
    soft = np.clip((mx - 12) / 45, 0, 1)
    solid = ndimage.binary_closing(mx > 30, iterations=6)
    solid = ndimage.binary_fill_holes(solid)
    solid = ndimage.binary_opening(solid, iterations=3)
    labels, n = ndimage.label(solid)
    if n:
        sizes = ndimage.sum(solid, labels, range(1, n + 1))
        solid = np.isin(labels, 1 + np.flatnonzero(sizes > sizes.max() * 0.05))
    core = np.asarray(Image.fromarray((solid * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5))
                      .filter(ImageFilter.GaussianBlur(2))).astype(np.float32) / 255
    alpha = np.maximum(soft * solid, core)
    y = np.linspace(0, 1, h)[:, None]
    alpha *= np.clip((floor[1] - y) / (floor[1] - floor[0]), 0, 1)
    rgba = np.dstack([a, alpha * 255]).astype(np.uint8)
    img = Image.fromarray(rgba, 'RGBA')
    box = Image.fromarray((alpha > 0.08).astype(np.uint8) * 255).getbbox()
    img = img.crop(box)
    img.thumbnail((1200, 1200), Image.LANCZOS)
    img.save(out, 'WEBP', quality=90, method=6)
    print(out, img.size)


if __name__ == '__main__':
    f = tuple(map(float, sys.argv[3:5])) if len(sys.argv) > 4 else (0.78, 0.9)
    cut(sys.argv[1], sys.argv[2], f)
