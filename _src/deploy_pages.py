"""Copy site/ to an output folder with every root-absolute URL prefixed by a base path.

GitHub Pages project sites live under /<repo>/, while the generated site uses /assets/..., /products/... etc.
    python3 _src/deploy_pages.py /cvs-website-redesign _pages
"""
import re, shutil, sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / 'site'


def main(base, out):
    base = '/' + base.strip('/')
    out = Path(out)
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(SITE, out)
    attr = re.compile(r'\b(href|src|action|poster|data-img)="/(?!/)')
    srcset = re.compile(r'\bsrcset="([^"]*)"')
    imap = re.compile(r'(<script type="importmap">)(.*?)(</script>)', re.S)
    for p in out.rglob('*.html'):
        s = p.read_text()
        s = attr.sub(lambda m: f'{m.group(1)}="{base}/', s)
        s = imap.sub(lambda m: m.group(1) + re.sub(r'"/(?!/)', f'"{base}/', m.group(2)) + m.group(3), s)
        s = srcset.sub(lambda m: 'srcset="' + re.sub(r'(^|,\s*)/(?!/)', lambda n: f'{n.group(1)}{base}/', m.group(1)) + '"', s)
        p.write_text(s)
    for p in out.rglob('*.json'):
        s = p.read_text()
        p.write_text(re.sub(r'":"/(?!/)', f'":"{base}/', s).replace('": "/', f'": "{base}/'))
    js = out / 'assets/js/explorer.js'
    s = js.read_text()
    s = s.replace("L = AR ? '/ar' : ''", f"L = '{base}' + (AR ? '/ar' : '')").replace("'/assets/", f"'{base}/assets/")
    js.write_text(s)
    (out / '.nojekyll').write_text('')
    print(f'pages build in {out} with base {base}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
