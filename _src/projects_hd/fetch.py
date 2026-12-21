"""Download picks.json sources and write WebP cards."""
import json, re, time, urllib.error, urllib.request
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
OUT = ROOT / 'site/assets/img/projects-hd'
UA = {'User-Agent': 'cvs-website-redesign/1.0 (image fetch)'}


def download(url):
    req = urllib.request.Request(url.split('?')[0], headers=UA)
    for wait in (0, 5, 15):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            if e.code != 429:
                raise
    raise RuntimeError('rate limited')


def to_card(data):
    im = ImageOps.exif_transpose(Image.open(BytesIO(data)).convert('RGB'))
    im = ImageEnhance.Contrast(im).enhance(1.06)
    im = ImageEnhance.Color(im).enhance(0.94)
    w, h = im.size
    tar = 3 / 4
    if w / h > tar:
        nw, nh = int(h * tar), h
    else:
        nw, nh = w, int(w / tar)
    left = (w - nw) // 2
    top = max(0, int((h - nh) * 0.28))
    im = im.crop((left, top, left + nw, top + nh)).resize((1200, 1600), Image.LANCZOS)
    return im


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    picks = json.loads((HERE / 'picks.json').read_text())
    cands = json.loads((HERE / 'candidates.json').read_text()) if (HERE / 'candidates.json').exists() else {}
    by_title = {c['title']: c for v in cands.values() for c in v}

    attr = ['# Project image attribution', '']
    ok = {}
    for proj, meta in picks.items():
        m = dict(meta)
        if m.get('title') in by_title and 'url' in by_title[m['title']]:
            m['url'] = by_title[m['title']]['url'].split('?')[0]
            for k in ('page', 'license', 'artist'):
                m.setdefault(k, by_title[m['title']].get(k, m.get(k, '')))
        try:
            raw = download(m['url'])
            path = OUT / Path(m['file']).name
            to_card(raw).save(path, 'WEBP', quality=85, method=6)
            ok[proj] = m
            print(f'OK {path.name}')
        except Exception as ex:
            print(f'FAIL {proj}: {ex}')
        time.sleep(2)

    for proj, m in ok.items():
        line = f"- **{proj}**: `{m['file']}` — [{m['title']}]({m['page']}) — {m['license']}"
        if m.get('artist'):
            line += f" — {m['artist']}"
        if m.get('note'):
            line += f" — _{m['note']}_"
        attr.append(line)
    (HERE / 'ATTRIBUTION.md').write_text('\n'.join(attr) + '\n')
    (HERE / 'picks.json').write_text(json.dumps({**picks, **{k: {**picks[k], **v} for k, v in ok.items()}}, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()