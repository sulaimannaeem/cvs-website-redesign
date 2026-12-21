"""Search Wikimedia Commons for freely licensed, high-resolution project photos.

Writes candidates.json: {project: [{title, url, thumb, w, h, license, artist, page}]}
"""
import json, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
API = 'https://commons.wikimedia.org/w/api.php'
UA = {'User-Agent': 'cvs-website-redesign/1.0 (image research)'}

QUERIES = {
    'Diriyah Gate (DGDA) - Super Basement': ['Diriyah', 'At-Turaif Diriyah', 'Bujairi Diriyah'],
    'King Salman Park (KSF)': ['King Salman Park Riyadh', 'Riyadh skyline'],
    'Qiddiya (QIC) - Water Theme Park': ['Qiddiya', 'Tuwaiq escarpment'],
    'Etihad Rail': ['Etihad Rail', 'Etihad Rail train'],
    'Q-Rail': ['Doha Metro', 'Doha Metro station'],
    'Route 2020': ['Route 2020 Dubai Metro', 'Expo 2020 metro station', 'Dubai Metro Red Line'],
    'National Museum of Qatar': ['National Museum of Qatar'],
    'Guggenheim Museum, Abu Dhabi': ['Guggenheim Abu Dhabi', 'Saadiyat Cultural District'],
    'Louvre Museum, Abu Dhabi': ['Louvre Abu Dhabi'],
    'Al Thumama Stadium': ['Al Thumama Stadium'],
    'Al Bayt Stadium': ['Al Bayt Stadium'],
    'Al Janoub Stadium': ['Al Janoub Stadium'],
    'Sheikh Zayed Grand Mosque, Visitors Centre & Plaza': ['Sheikh Zayed Grand Mosque'],
    'Jabal Omar Development Project': ['Jabal Omar', 'Jabal Omar Makkah'],
    'Amazon Data Center, Dubai': ['data center server room', 'Dubai skyline night'],
}


def api(**p):
    p.update(format='json')
    for wait in (3, 10, 30, 60):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(API + '?' + urllib.parse.urlencode(p), headers=UA), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as err:
            if err.code != 429:
                raise
    raise RuntimeError('rate limited')


def strip(h):
    return re.sub(r'<[^>]+>', '', h or '').strip()


def search(q, n=25):
    d = api(action='query', generator='search', gsrsearch=f'{q} filetype:bitmap', gsrnamespace=6, gsrlimit=n,
            prop='imageinfo', iiprop='url|size|extmetadata', iiurlwidth=1400)
    out = []
    for p in (d.get('query', {}).get('pages') or {}).values():
        ii = (p.get('imageinfo') or [{}])[0]
        m = ii.get('extmetadata', {})
        lic = strip(m.get('LicenseShortName', {}).get('value'))
        if not ii.get('width') or ii['width'] < 1600 or not re.search(r'CC|Public domain|PD', lic, re.I) or 'NC' in lic or 'ND' in lic:
            continue
        out.append({'title': p['title'], 'url': ii['url'], 'thumb': ii.get('thumburl'), 'w': ii['width'], 'h': ii['height'],
                    'license': lic, 'artist': strip(m.get('Artist', {}).get('value'))[:80], 'page': ii.get('descriptionurl')})
    return out


out_file = HERE / 'candidates.json'
res = json.loads(out_file.read_text()) if out_file.exists() else {}
only = sys.argv[1:]
for proj, qs in QUERIES.items():
    if (only and proj not in only) or (not only and proj in res):
        continue
    seen, cands = set(), []
    for q in qs:
        for c in search(q):
            if c['title'] not in seen:
                seen.add(c['title']); cands.append(c)
    res[proj] = cands
    out_file.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(f'{len(cands):3d}  {proj}', flush=True)
