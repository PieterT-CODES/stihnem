# Zlozi web do docs/ (GitHub Pages) z tych istych suborov ako appka pre Android
import os,re,shutil,hashlib,json,subprocess,sys
from PIL import Image
from menu import menu,POCITADLO
STANICE=(('bratislava-hlavna-stanica','Bratislava'),('trnava','Trnava'),('trencin','Trenčín'),('zilina','Žilina'),('poprad-tatry','Poprad'),('kosice','Košice'),('presov','Prešov'),('banska-bystrica','Banská Bystrica'),('zvolen-osobna-stanica','Zvolen'),('nitra','Nitra'))
D='docs';shutil.rmtree(D,ignore_errors=True)
subprocess.run([sys.executable,'stranka.py',D],check=True)
h=open(D+'/index.html').read();css=re.search(r'<style>(.*?)</style>',h,re.S)[1]
def r(a,b):
    global h
    assert h.count(a)==1,a;h=h.replace(a,b)
r('<title>Stihnem</title>','''<title>Stihnem: najbližší vlak, ktorý ešte chytíš</title>
<meta name="description" content="Napíš, kam ideš. Stihnem ukáže prvý vlak, ktorý ešte stihneš. Aj odchody zo staníc, meškania naživo, poloha vlaku a výluky na Slovensku.">
<meta name="theme-color" content="#D3D5D1"><link rel="manifest" href="manifest.webmanifest"><link rel="icon" href="ikona-192.png"><link rel="apple-touch-icon" href="ikona-180.png"><meta name="apple-mobile-web-app-title" content="Stihnem">
<meta property="og:title" content="Stihnem"><meta property="og:description" content="Najbližší vlak, ktorý ešte chytíš."><meta property="og:url" content="WEB"><meta property="og:image" content="WEBikona-512.png">
<link rel="canonical" href="WEB"><script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite","name":"Stihnem","url":"WEB","inLanguage":"sk"}</script>'''.replace('WEB',open('domena.txt').read().strip()))
r('<button class="odkaz" id="stiahnut" hidden>Stiahnuť appku</button>','<div class="spodok"><a class="odkaz uvodna" href="./">Úvod</a><a class="odkaz" href="stanice/">Odchody</a><a class="odkaz" href="meskania/">Meškania</a><a class="odkaz" href="vyluky/">Výluky</a></div>')
r('#stiahnut{margin:auto auto 0}','.spodok{display:flex;flex-wrap:wrap;justify-content:center;gap:0 14px;margin-top:auto}.spodok a{display:inline-flex;align-items:center}'+open('stranky/web/menu.css').read()+open('web/uvod.css').read())
# uvod webu; appka sa ukaze pod #appka, po odkaze ?kam= alebo ?od= a vzdy, ked je nainstalovana na ploche
r('</style></head><body>','</style><script>{const q=new URLSearchParams(location.search),H=document.documentElement,s=matchMedia("(display-mode: standalone)").matches||navigator.standalone===true;H.classList.toggle("sama",s);if(q.has("kam")||q.has("od"))history.replaceState(history.state,"",location.pathname+location.search+"#appka");window.prepni=()=>H.classList.toggle("appka",s||location.hash=="#appka");prepni()}</script></head><body>\n'+open('web/uvod.html').read().replace('<!--MENU-->',menu()).replace('<!--STANICE-->',', '.join(f'<a href="stanice/{a}/">{n.replace(" ","&nbsp;")}</a>' for a,n in STANICE)))
r('<script src="stanice.js"></script>','<script src="adresa.js"></script>\n<script src="stanice.js"></script>')
r('<script src="maplibre-gl.js"></script>','<script src="maplibre-gl.js"></script>\n<script src="most-web.js"></script>')
r('<script src="appka.js"></script>','<script src="appka.js"></script>\n<script src="qrcode.js"></script>\n<script src="web.js"></script>\n'+POCITADLO)
open(D+'/index.html','w').write(h)
s=open('web/sukromie.html').read().replace('/*STYL*/',css.split('/*KONIEC STYLU*/')[0]).replace('</body>',POCITADLO+'</body>');open(D+'/sukromie.html','w').write(s)
for f in('most-web.js','web.js','qrcode.js','ukazka.webp'):shutil.copy('web/'+f,D)
bg=Image.open('res/drawable-nodpi/ikona_pozadie.png').convert('RGBA');bg.alpha_composite(Image.open('res/drawable-nodpi/ikona_vlak.png'));bg=bg.convert('RGB').crop((40,40,392,392))
for n in(180,192,512):bg.resize((n,n),Image.LANCZOS).save(f'{D}/ikona-{n}.png')
json.dump({'name':'Stihnem','short_name':'Stihnem','lang':'sk','description':'Najbližší vlak, ktorý ešte chytíš.','start_url':'./','scope':'./','id':'./','display':'standalone','background_color':'#D3D5D1','theme_color':'#D3D5D1','icons':[{'src':f'ikona-{n}.png','sizes':f'{n}x{n}','type':'image/png','purpose':p} for n in(192,512) for p in('any','maskable')]},open(D+'/manifest.webmanifest','w'),ensure_ascii=False,indent=1)
open(D+'/.nojekyll','w').close()
if os.path.exists('Stihnem.apk'):shutil.copy('Stihnem.apk',D+'/stihnem.apk')
# subor APK web ponukne, iba ak je zostaveny z aktualnej verzie kodu (AndroidManifest.xml)
import re,subprocess
def verzia():
    try:return re.search(r"versionName='([^']+)'",subprocess.run(['aapt','dump','badging','Stihnem.apk'],capture_output=True,text=True).stdout)[1]
    except (OSError,TypeError):return ''
APK=verzia()==re.search(r'versionName="([^"]+)"',open('AndroidManifest.xml').read())[1]
if not APK:
    s=open(D+'/web.js').read();n=re.sub(r'<a class="tlacidlo druhe" href="stihnem\.apk".*?</p>','',s);assert n!=s;open(D+'/web.js','w').write(n);print('POZOR: Stihnem.apk je stary, web ho neponuka')
z=sorted(os.path.relpath(os.path.join(a,f),D) for a,_,b in os.walk(D) for f in b if f not in('.nojekyll','stihnem.apk','sw.js'))
v='stihnem-'+hashlib.sha256(b''.join(open(f'{D}/{f}','rb').read() for f in z if f not in('stanice.js','vyluky.js','poriadok.js'))).hexdigest()[:10]
open(D+'/sw.js','w').write(open('web/sw.js').read().replace('/*VERZIA*/',v).replace('/*SUBORY*/',','.join(json.dumps(x) for x in z)))
print('docs',v,len(z),'suborov')
k=open('indexnow.txt').read().strip();open(f'{D}/{k}.txt','w').write(k) # verejny kluc pre IndexNow, subor dokazuje, ze web je nas
for x in('stranky.py','tabule.py'):subprocess.run([sys.executable,x],check=True) # az po zozname suborov, stranky sa do offline appky neukladaju
