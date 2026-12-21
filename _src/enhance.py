"""AI-upscale site images with Real-ESRGAN, keeping file names so the site needs no changes.

Originals are backed up once to _src/img_original/. Re-running always starts from the backup.
"""
import shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter, ImageOps


def grade(im):
    alpha = im.getchannel('A') if im.mode == 'RGBA' else None
    rgb = ImageOps.autocontrast(im.convert('RGB'), cutoff=(0.5, 0.3), preserve_tone=True)
    rgb = ImageEnhance.Color(rgb).enhance(1.22)
    rgb = ImageEnhance.Contrast(rgb).enhance(1.06)
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
    if alpha:
        rgb = rgb.convert('RGBA'); rgb.putalpha(alpha)
    return rgb

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / 'site' / 'assets' / 'img'
BACKUP = ROOT / '_src' / 'img_original'
ESR = ROOT / 'tools' / 'esr'
MAX_SIDE = 1600
SKIP = ('icon',)

if not BACKUP.exists():
    BACKUP.mkdir()
    for f in IMG.iterdir():
        if f.is_file(): shutil.copy2(f, BACKUP / f.name)

todo = [f for f in sorted(BACKUP.iterdir())
        if f.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp') and not any(s in f.name.lower() for s in SKIP)
        and max(Image.open(f).size) < MAX_SIDE]

with tempfile.TemporaryDirectory() as tmp:
    src, out = Path(tmp, 'in'), Path(tmp, 'out')
    src.mkdir(); out.mkdir()
    for f in todo:
        im = Image.open(f)
        im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB').save(src / (f.stem + '.png'))
    subprocess.run([str(ESR / 'realesrgan-ncnn-vulkan'), '-i', str(src), '-o', str(out), '-n', 'realesrgan-x4plus',
                    '-m', str(ESR / 'models'), '-f', 'png'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for f in todo:
        up = Image.open(out / (f.stem + '.png'))
        w0, h0 = Image.open(f).size
        scale = min(4, MAX_SIDE / max(w0, h0))
        up = grade(up.resize((round(w0 * scale), round(h0 * scale)), Image.LANCZOS))
        dest = IMG / f.name
        ext = f.suffix.lower()
        if ext in ('.jpg', '.jpeg'):
            up.convert('RGB').save(dest, quality=88, optimize=True, progressive=True)
        elif ext == '.webp':
            up.save(dest, 'WEBP', quality=84, method=6)
        else:
            up.save(dest, optimize=True)
        print(f'{f.name}: {w0}x{h0} -> {up.size[0]}x{up.size[1]}')
print(len(todo), 'images enhanced')
