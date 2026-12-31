# Docasne: vypise tvar zdrojov do zaznamu, nic neuklada
import re,urllib.request,json,zipfile,io,csv
UA={'User-Agent':'Stihnem-web/2.7 (+https://github.com/PieterT-CODES/stihnem)'}
def dl(u,**k):
    r=urllib.request.Request(u,headers={**UA,**k.pop('h',{})},**k)
    with urllib.request.urlopen(r,timeout=60) as o:return o.status,dict(o.headers),o.read()
try:
    s,h,b=dl('https://www.zssk.sk/vyluky/');t=b.decode('utf-8','replace');print('ZSSK',s,len(t))
    for m in re.findall(r'<script[^>]*src="([^"]+)"',t):
        if 'zssk.sk' in m and ('plugins' in m or 'themes' in m):print('SRC',m)
    for m in re.findall(r'<script(?![^>]*src)[^>]*>(.*?)</script>',t,re.S):
        if re.search(r'vyluk|outage|exclusion|ajax',m,re.I):print('INLINE',len(m),m[:1500].replace('\n',' '))
    for w in('vyluka','Skalica','2422','data-'):print(w,t.count(w))
    i=t.find('Vyberte si d');print(t[max(0,i-1500):i+2500])
except Exception as e:print('ZSSK chyba',repr(e))
