"""Faithful enhancement of the 15 iconic-project photos.

Reads the untouched originals (564x773, the largest size cvshvac.com serves) from _src/img_original/,
falling back to the tracked copies in site/assets/img/, and writes site/assets/img/projects-enh/<name>.webp. Originals are never modified.

Pipeline per image:
  1. chroma denoise + light edge-preserving luma smoothing at source size (removes WebP blocking)
  2. Lanczos upscale to LONG_EDGE
  3. optional low-weight Real-ESRGAN detail blend (ESR_MIX); full-strength ESRGAN looked waxy
  4. levels from luminance percentiles, gentle S-curve, saturation normalised towards a shared target
  5. slight shared grade: cool-neutral shadows, faintly warm highlights
  6. luma-only unsharp mask (no colour halos), WebP q82

Usage: python3 _src/enhance_projects.py [--esr-mix 0.3] [--no-esr]   (ESRGAN needs Metal: run outside the sandbox)
"""
import argparse, json, shutil, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / '_src' / 'img_original'
OUT = ROOT / 'site' / 'assets' / 'img' / 'projects-enh'
ESR = ROOT / 'tools' / 'esr'
LONG_EDGE = 1640
QUALITY = 82
MAX_BYTES = 300_000
TARGET_SAT = 0.34
FLAT = {'route_2020'}


def project_files():
    C = json.load(open(ROOT / '_src' / 'content.json'))
    return [x['v'].rsplit('/', 1)[-1].rsplit('.', 1)[0] for x in C['projects']['blocks'] if x['t'] == 'img']


def source(n):
    f = SRC / f'{n}.webp'
    return f if f.exists() else ROOT / 'site' / 'assets' / 'img' / f'{n}.webp'


def shift(a, dy, dx):
    return np.roll(np.roll(a, dy, 0), dx, 1)


def bilateral(y, radius=2, sigma_s=1.6, sigma_r=0.045):
    acc = np.zeros_like(y); wsum = np.zeros_like(y)
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            n = shift(y, dy, dx)
            w = np.exp(-(dy * dy + dx * dx) / (2 * sigma_s ** 2)) * np.exp(-((n - y) ** 2) / (2 * sigma_r ** 2))
            acc += w * n; wsum += w
    return acc / wsum


def denoise(im, strength):
    ycc = np.asarray(im.convert('YCbCr'), dtype=np.float32) / 255
    y = ycc[..., 0]
    ycc[..., 0] = y + strength * (bilateral(y) - y)
    for c in (1, 2):
        ch = Image.fromarray((ycc[..., c] * 255).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1))
        ycc[..., c] = np.asarray(ch, dtype=np.float32) / 255
    chans = [Image.fromarray((ycc[..., c] * 255).clip(0, 255).round().astype(np.uint8)) for c in range(3)]
    return Image.merge('YCbCr', chans).convert('RGB')


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def tone(rgb, flat):
    a = np.asarray(rgb, dtype=np.float32) / 255
    lo, hi = np.percentile(luma(a), (0.4, 99.6))
    lo, hi = min(lo, 0.06), max(hi, 0.94)
    k = 0.6
    a = a + k * ((a - lo) / max(hi - lo, 1e-3) - a)
    a = a.clip(0, 1)
    s = 0.0 if flat else 0.12
    a = a + s * (a - a * a) * (2 * a - 1)
    a = a.clip(0, 1)
    mx, mn = a.max(-1), a.min(-1)
    sat = float(np.mean((mx - mn) / np.maximum(mx, 1e-3)))
    f = 1.0 if flat else float(np.clip(TARGET_SAT / max(sat, 1e-3), 0.92, 1.12))
    lum = luma(a)[..., None]
    a = lum + f * (a - lum)
    if not flat:
        sh = (1 - lum) ** 2
        hl = lum ** 2
        a = a + sh * np.array([-0.012, -0.002, 0.016], dtype=np.float32) + hl * np.array([0.010, 0.004, -0.008], dtype=np.float32)
    return Image.fromarray((a.clip(0, 1) * 255).round().astype(np.uint8))


def sharpen(rgb, percent):
    ycc = rgb.convert('YCbCr'); y, cb, cr = ycc.split()
    y = y.filter(ImageFilter.UnsharpMask(radius=1.3, percent=percent, threshold=3))
    return Image.merge('YCbCr', (y, cb, cr)).convert('RGB')


def run_esr(names):
    tmp = Path(tempfile.mkdtemp()); i, o = tmp / 'in', tmp / 'out'; i.mkdir(); o.mkdir()
    for n in names:
        Image.open(source(n)).convert('RGB').save(i / f'{n}.png')
    subprocess.run([str(ESR / 'realesrgan-ncnn-vulkan'), '-i', str(i), '-o', str(o), '-n', 'realesrgan-x4plus',
                    '-m', str(ESR / 'models'), '-f', 'png'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return o


def enhance(n, esr_dir, mix):
    flat = n in FLAT
    src = Image.open(source(n)).convert('RGB')
    w0, h0 = src.size
    scale = LONG_EDGE / max(w0, h0)
    size = (round(w0 * scale), round(h0 * scale))
    clean = denoise(src, 0.35 if flat else 0.55)
    up = clean.resize(size, Image.LANCZOS)
    if esr_dir and mix > 0 and not flat:
        esr = Image.open(esr_dir / f'{n}.png').convert('RGB').resize(size, Image.LANCZOS)
        up = Image.blend(up, esr, mix)
    out = sharpen(tone(up, flat), 40 if flat else 55)
    q = QUALITY
    while True:
        dest = OUT / f'{n}.webp'
        out.save(dest, 'WEBP', quality=q, method=6)
        if dest.stat().st_size <= MAX_BYTES or q <= 70: break
        q -= 3
    return size, dest.stat().st_size, q


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--esr-mix', type=float, default=0.3)
    ap.add_argument('--no-esr', action='store_true')
    ap.add_argument('--out', type=Path)
    a = ap.parse_args()
    if a.out: OUT = a.out
    OUT.mkdir(parents=True, exist_ok=True)
    names = project_files()
    esr_dir = None if a.no_esr or a.esr_mix <= 0 else run_esr([n for n in names if n not in FLAT])
    for n in names:
        size, b, q = enhance(n, esr_dir, a.esr_mix)
        print(f'{n}: 564px -> {size[0]}x{size[1]}  {b / 1024:.0f} KB  q{q}')
    if esr_dir: shutil.rmtree(esr_dir.parent, ignore_errors=True)
