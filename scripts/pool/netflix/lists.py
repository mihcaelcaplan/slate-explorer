"""Wikipedia's lists of Netflix originals, row by row -> .cache/rows.json. From the bulk dump."""
import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'b')]
import collections, json, re
import lookup as dump, parse as P
L=['List of Netflix original programming']+[f'List of ended Netflix original programming ({y})' for y in('2012–2015','2016–2020','2021–2025','2026–present')]
rows=[]
for t,p in dump.pages(L).items():
    x=P.no_comments(P.strip_refs(p['text'])); h2=h3=''
    for sec in re.split(r'(?m)^(?===)',x):
        m=re.match(r'(==+)\s*(.*?)\s*==+',sec)
        if not m: continue
        if len(m[1])==2: h2,h3,h4=m[2],'',''
        elif len(m[1])==3: h3,h4=m[2],''
        else: h4=m[2]
        path=' > '.join(y for y in (h2,h3,h4) if y)
        for tab in re.findall(r'(?ms)^\{\|.*?^\|\}',sec):
            head=None; carry={}
            for r in re.split(r'\n\|-[^\n]*',tab):
                cells=re.split(r'\n\s*[|!]|\|\||!!','\n'+r.strip())[1:]
                if head is None:
                    hs=[P.text_of(re.sub(r'^[^|\[\{]*\|(?!\|)','',c)).strip() for c in cells]
                    if 'Title' in hs: head=hs
                    continue
                out={}; k=0; cells=list(cells)
                for i,hn in enumerate(head):
                    if i in carry and carry[i][0]>0: out[hn]=carry[i][1]; carry[i][0]-=1; continue
                    if k>=len(cells): break
                    c=cells[k]; k+=1; s=re.search(r'rowspan\s*=\s*"?(\d+)',c); c=re.sub(r'^\s*(?:[\w-]+\s*=\s*"?[^|"]*"?\s*)+\|','',c)
                    if s: carry[i]=[int(s[1])-1,c]
                    out[hn]=c
                if 'Title' not in out: continue
                a=re.search(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]',out['Title']); f=lambda k: re.sub(r'\s+',' ',P.text_of(re.sub(r'\{\{sort\|[^|]*\|([^{}]*)\}\}',r'\1',out.get(k,'') or ''))).strip()
                rows.append(dict(list=t,list_revid=p['revid'],section=path,title=P.text_of(out['Title']).strip("' "),link=a and a[1],genre=f('Genre'),premiere=f('Premiere'),seasons=f('Seasons'),language=f('Language'),status=f('Status') or f('Finale')))
print(len(rows)); 
for r in rows: r["run"] = next((x for x in (r["seasons"], r["status"], r["language"]) if re.search(r"\bseasons?\b|\bepisodes?\b|\bparts?\b|volume|collection", x)), "")      # some ended lists have their columns shifted
os.makedirs(os.path.join(HERE, ".cache"), exist_ok=True); json.dump(rows, open(os.path.join(HERE, ".cache", "rows.json"), "w"), ensure_ascii=False, indent=0)
