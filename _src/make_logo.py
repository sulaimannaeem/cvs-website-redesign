"""Rebuild cvs-logo-white.png with a readable tagline under the original mark."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / '_src' / 'img_original' / 'cvs-logo-white.png'
OUT = ROOT / 'site' / 'assets' / 'img' / 'cvs-logo-tagline.png'
TAG = 'YOUR RELIABLE HVAC PARTNER'
FONT = '/System/Library/Fonts/Avenir Next.ttc'


def font(style, size):
    for i in range(20):
        try:
            f = ImageFont.truetype(FONT, size, index=i)
        except OSError:
            break
        if f.getname()[1] == style:
            return f
    raise SystemExit(f'{style} not found')


def main():
    if not SRC.exists():
        SRC.parent.mkdir(parents=True, exist_ok=True)
        SRC.write_bytes(OUT.read_bytes())
    im = Image.open(SRC).convert('RGBA')
    mark = im.crop((0, 0, im.width, 203))
    mark = mark.crop(mark.getbbox())
    w = mark.width

    size = 60
    while True:
        f = font('Demi Bold', size)
        letters = [f.getbbox(c) for c in TAG]
        adv = [f.getlength(c) for c in TAG]
        track = (w - sum(adv)) / (len(TAG) - 1)
        if track >= size * 0.12:
            break
        size -= 1

    asc = f.getbbox('H')
    cap = asc[3] - asc[1]
    gap = round(cap * 1.1)
    canvas = Image.new('RGBA', (w, mark.height + gap + cap + 4), (0, 0, 0, 0))
    canvas.paste(mark, (0, 0))
    d = ImageDraw.Draw(canvas)
    x, y = 0.0, mark.height + gap - asc[1]
    for c, a in zip(TAG, adv):
        d.text((x, y), c, font=f, fill=(255, 255, 255, 255))
        x += a + track
    canvas = canvas.crop(canvas.getbbox())
    canvas.save(OUT, optimize=True)
    print(OUT.name, canvas.size, 'font', size)


if __name__ == '__main__':
    main()
