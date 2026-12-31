# Ohlasi vyhladavacom stranky, ktore sa dnes zmenili. Google toto nepodporuje, ten si cita mapu stranok sam.
import datetime, json, re, sys, time, urllib.request

WEB = open('domena.txt').read().strip()
KLUC = open('indexnow.txt').read().strip()
UA = {'User-Agent': 'Stihnem-web/2.8 (+https://github.com/PieterT-CODES/stihnem)'}


def stiahni(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read().decode()


dnes = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
for pokus in range(6):  # po nasadeni chvilu trva, kym sa na adrese ukaze nova verzia
    if stiahni(f'{WEB}{KLUC}.txt').strip() == KLUC:
        break
    time.sleep(10)
mapa = re.findall(r'<loc>([^<]+)</loc>(?:<lastmod>([^<]+)</lastmod>)?', stiahni(f'{WEB}sitemap.xml?{int(time.time())}'))
adresy = [u for u, z in mapa if z[:10] == dnes or '--vsetko' in sys.argv][:9000]
print(len(adresy), 'zmenenych z', len(mapa))
if adresy:
    telo = json.dumps({'host': WEB.split('/')[2], 'key': KLUC, 'keyLocation': f'{WEB}{KLUC}.txt', 'urlList': adresy}).encode()
    r = urllib.request.urlopen(urllib.request.Request('https://api.indexnow.org/indexnow', telo, {**UA, 'Content-Type': 'application/json; charset=utf-8'}), timeout=30)
    print('IndexNow', r.status)
