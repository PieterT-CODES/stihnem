# Docasne: vypise tvar zdrojov do zaznamu, nic neuklada
import re,urllib.request,urllib.parse,io,zipfile,csv,html
UA={'User-Agent':'Stihnem-web/2.7 (+https://github.com/PieterT-CODES/stihnem)'}
def dl(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=90) as o:return o.read()
t=dl('https://www.zssk.sk/vyluky/').decode('utf-8','replace')
for m in re.findall(r'<script(?![^>]*src)[^>]*>(.*?)</script>',t,re.S):
    if 'vsetky_stanice' in m:
        m=re.sub(r'[ \t]+',' ',m);print('SKRIPT',len(m));print(m[:9000])
i=t.find('id="exclusionsTable"');j=t.find('</table>',i);b=re.sub(r'[ \t]+',' ',t[i:j]);print('TABULKA',len(b));k=b.find('<tbody');print(b[k:k+7000])
import pdfplumber
b=dl('https://zsr.sk/sluzby-verejnosti/pre-cestujucich/plan-vyluk').decode('utf-8','replace')
L=[html.unescape(x) for x in re.findall(r'href="([^"]+\.pdf)"',b)];L=list(dict.fromkeys(L))
for x in L:print('PDF',x)
for x in L[:6]:
    u=x if x.startswith('http') else 'https://zsr.sk'+x
    try:
        p=pdfplumber.open(io.BytesIO(dl(urllib.parse.quote(u,safe=':/%'))));print('==',u.split('/')[-1],'stran',len(p.pages),p.pages[0].width,p.pages[0].height,'ciar',len(p.pages[0].lines),'rect',len(p.pages[0].rects))
        T=p.pages[0].extract_tables();print('tabuliek',len(T),[len(q) for q in T]);
        for r in (T[0] if T else [])[:14]:print('R',r)
    except Exception as e:print('PDF chyba',x,repr(e))
