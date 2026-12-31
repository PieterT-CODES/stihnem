# Docasne: vypise zdroje do zaznamu, nic neuklada
import re,urllib.request,urllib.parse,io,html,json,gzip,base64,pdfplumber
UA={'User-Agent':'Stihnem-web/2.7 (+https://github.com/PieterT-CODES/stihnem)'}
def dl(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=90) as o:return o.read()
def von(n,b):
    s=base64.b64encode(gzip.compress(b,9)).decode();print('@@',n,len(b),len(s))
    for i in range(0,len(s),900):print('@'+n+'|'+s[i:i+900])
t=dl('https://www.zssk.sk/vyluky/').decode('utf-8','replace');i=t.find('<table class="table" id="exclusionsTable"');k=t.find('id="exclusionsTable"')
# koniec tabulky je az po vsetkych vnorenych tabulkach
h=0
for m in re.finditer(r'<(/?)table\b',t[i:]):
    h+=-1 if m[1] else 1
    if h==0:j=i+m.end();break
von('zssk',t[i:j+1].encode())
b=dl('https://zsr.sk/sluzby-verejnosti/pre-cestujucich/plan-vyluk').decode('utf-8','replace')
von('zsrweb',re.sub(r'(?s)<(script|style|svg)\b.*?</\1>','',b[b.find('<main'):b.find('</main>')] or b).encode())
L=list(dict.fromkeys(html.unescape(x) for x in re.findall(r'href="([^"]+\.pdf)"',b)))
O={}
for x in L[:4]:
    p=pdfplumber.open(io.BytesIO(dl('https://zsr.sk'+urllib.parse.quote(x,safe=':/%'))))
    O[urllib.parse.unquote(x.split('/')[-1])]=[q.extract_tables() for q in p.pages]
von('pdf',json.dumps(O,ensure_ascii=False).encode())
