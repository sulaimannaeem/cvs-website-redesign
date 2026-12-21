s = open('build_site.py').read()
for a, b in [
    ('stroke="rgba(255,150,90,.9)" stroke-width="2"', 'stroke="rgba(240,240,250,.85)" stroke-width="1.6"'),
    ('style="stroke:rgba(255,150,90,.8)"', 'style="stroke:rgba(240,240,250,.7)"'),
    ('stroke="rgba(255,150,90,.8)" stroke-width="6"', 'stroke="rgba(240,240,250,.35)" stroke-width="5"'),
    ('fill="rgba(255,106,31,.6)"', 'fill="rgba(240,240,250,.55)"'),
    ('stroke="rgba(255,106,31,.55)" stroke-width="2.5" stroke-dasharray="4 4"', 'stroke="rgba(255,91,31,.7)" stroke-width="1.5" stroke-dasharray="3 5"'),
    ('fill="#ff6a1f" rx="2"', 'fill="#ff5b1f"'),
    ('<defs><linearGradient id="flowGrad" x1="0" x2="1"><stop offset="0" stop-color="#ff6a1f"/><stop offset="1" stop-color="#5b8cff"/></linearGradient>', '<defs>'),
    ('d="M20 0H0V20" fill="none" stroke="rgba(120,150,255,.06)"', 'd="M20 0H0V20" fill="none" stroke="rgba(240,240,250,.045)"'),
    ('<path d="M0 470H1000" stroke="rgba(150,180,255,.35)" stroke-width="1.5"/>', '<path d="M0 470H1000" stroke="rgba(240,240,250,.4)" stroke-width="1"/>'),
    ('<rect x="0" y="470" width="1000" height="140" fill="rgba(0,0,0,.18)"/>', '<rect x="0" y="470" width="1000" height="140" fill="rgba(240,240,250,.025)"/>'),
    ('''def proj_card(n, i=0, tag='Iconic project'):
    return f'<a class="proj" href="/projects/"><img src="{PROJECT_IMG.get(n, "")}" alt="{e(n)}" loading="lazy" width="340" height="453"><div class="meta">''',
     '''def proj_card(n, i=0, tag='Iconic project'):
    return f'<a class="proj" href="/projects/"><img src="{PROJECT_IMG.get(n, "")}" alt="{e(n)}" loading="lazy" width="340" height="453"><span class="idx">{i + 1:02d} / {len(PROJECT_NAMES):02d}</span><div class="meta">'''),
]:
    assert a in s, a
    s = s.replace(a, b)

start = s.index('def home():'); end = s.index('def products_index():')
s = s[:start] + open('home_tpl.py').read() + '\n\n' + s[end:]
open('build_site.py', 'w').write(s)
print('ok')
