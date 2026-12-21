from bs4 import BeautifulSoup
import json,re,glob,os
out={}
def clean(t): return re.sub(r'\s+',' ',t).strip()
for f in sorted(glob.glob('pages/*.html'))+['home.html']:
    s=BeautifulSoup(open(f).read(),'html.parser')
    for t in s(['script','style','noscript','svg']): t.decompose()
    main=s.find(attrs={'data-elementor-type':'wp-post'}) or s.find(attrs={'data-elementor-type':'wp-page'}) or s.body
    # drop sidebar product nav
    for nav in main.select('.elementor-widget-nav-menu, nav'): nav.decompose()
    blocks=[];seen=set()
    for el in main.find_all(['h1','h2','h3','h4','h5','h6','p','li','td','th','img','a','iframe','video']):
        if el.name in('img',):
            src=el.get('data-src') or el.get('src') or ''
            if 'uploads' in src:
                src=re.sub(r'-\d+x\d+(\.\w+)$',r'\1',src)
                if ('img',src) not in seen: seen.add(('img',src)); blocks.append({'t':'img','v':src,'alt':el.get('alt','')})
            continue
        if el.name in ('iframe','video'):
            blocks.append({'t':el.name,'v':el.get('src') or el.get('data-src') or ''}); continue
        if el.name=='a':
            h=el.get('href','')
            if re.search(r'\.(pdf|docx?|xlsx?)$',h.lower()) and ('pdf',h) not in seen:
                seen.add(('pdf',h)); blocks.append({'t':'pdf','v':h,'label':clean(el.get_text())})
            continue
        if el.find(['p','li','h1','h2','h3','h4','h5','h6']): continue
        txt=clean(el.get_text(' '))
        if not txt or (el.name,txt) in seen: continue
        seen.add((el.name,txt)); blocks.append({'t':el.name,'v':txt})
    out[os.path.basename(f)[:-5]]={'title':clean(s.title.get_text()) if s.title else '','blocks':blocks}
json.dump(out,open('content.json','w'),indent=1,ensure_ascii=False)
