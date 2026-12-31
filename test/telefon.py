# Spojenia pocitane v telefone: vyber stanice, meskania, zrusene vlaky, bez internetu, posledne ciele, odkaz s vychodiskom.
# Cas je pevny, vlaky su zo skutocneho cestovneho poriadku, sluzbu Transitous napodobni sluzba.py.
import re, sys, time
sys.path.insert(0, 'test')
from sluzba import *
from playwright.sync_api import sync_playwright
KEDY = D.datetime(2027, 1, 13, 15, 17, 20, tzinfo=TZ); NB = '\xa0'
chyby = []
def ok(c, t):
    print('OK ' if c else 'CHYBA', t); c or chyby.append(t)
def priame(a, b, od, hodin=6):
    """priame vlaky z a do b, nezavisle od vypoctu v appke: (odchod, prichod, vlak)"""
    v = []; x, y = P['st'].index(ID[a]), P['st'].index(ID[b])
    for k in (-1, 0, 1):
        den = od.date() + D.timedelta(days=k)
        for j in P['ja']:
            z = P['vz'][j[0]]
            if ide(j, den) and x in z and y in z and z.index(x) < z.index(y):
                p, d = body(j); t = zaciatok(den) + D.timedelta(minutes=j[3]); o, q = t + D.timedelta(minutes=d[z.index(x)]), t + D.timedelta(minutes=p[z.index(y)])
                if od <= o < od + D.timedelta(hours=hodin): v.append((o, q, j[4]))
    return sorted(v)
hm = lambda t: f'{t.astimezone(TZ).hour}:{t.astimezone(TZ).minute:02d}'
ZA, TT, BA, PO, KU = (49.2180, 18.7400), (48.3775, 17.5872), (48.1440, 17.1100), (49.0480, 20.3100), (48.6660, 17.0420)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    def nova(sl, poloha=TT, url=W, kedy=KEDY, sirka=390, subory=None, vyska=844, pred='', ticho=False, **k):
        c = b.new_context(viewport={'width': sirka, 'height': vyska}, device_scale_factor=2, service_workers='block', locale='sk-SK', timezone_id='America/New_York', geolocation={'latitude': poloha[0], 'longitude': poloha[1]} if poloha else None, permissions=['geolocation'] if poloha else [], **k)
        c.clock.install(time=kedy); web(c, sl, subory); pred and c.add_init_script(pred); g = c.new_page(); g.on('pageerror', lambda e: ticho or ok(False, 'JS ' + str(e))); g.goto(url + ('' if '?' in url or '#' in url else '#appka')); g.wait_for_timeout(700); return g
    def hl(g, kam, cakaj=1300):
        g.fill('#kam', kam); g.press('#kam', 'Enter'); g.wait_for_timeout(cakaj)
    pret = lambda g: g.evaluate('document.documentElement.scrollWidth<=innerWidth')
    casy = lambda g: [x.split(' – ')[0] for x in g.locator('.spoj>div:first-child b').all_inner_texts()]

    print('--- stanica a rychlost'); s = Sluzba({'Ex 621': 12}); g = nova(s, ZA); g.fill('#kam', 'kosice'); g.evaluate("window.t0=performance.now();new MutationObserver(()=>{window.t1||=document.querySelector('.spoj')&&performance.now()-t0}).observe(document.body,{subtree:true,childList:true})"); g.press('#kam', 'Enter'); g.wait_for_timeout(1300)
    t = g.evaluate('t1'); ok(t < 700, f'spojenia sú hneď, {t:.0f} ms'); ok(g.inner_text('#trasa') == 'Žilina – Košice', 'hlavná stanica, nie najbližšia zastávka: ' + g.inner_text('#trasa')); ok('Bližšie je Žilina-Záriečie' in g.inner_text('#cestaPopis'), 'vysvetlenie výberu')
    v = priame('Žilina', 'Košice', KEDY); ok(casy(g)[0] == hm(v[0][0] + D.timedelta(minutes=12)) and casy(g)[1] == hm(v[1][0]), f'časy sedia s poriadkom {casy(g)}'); ok('mešká 12 min' in g.inner_text('.vybrana') and 'práve teraz' in g.inner_text('#stav'), 'meškanie')
    ok(s.pocet('stoptimes') == 1 and s.pocet('trip') == 1 and s.pocet('plan') == 1, f'dopyty na službu {[d for d, _ in s.dopyty]}'); ok(int(s.dopyty[-1][1]['maxDirectTime']) < 3600 if 'maxDirectTime' in s.dopyty[-1][1] else True, 'strop na cestu'); ok('asi' not in g.inner_text('#sposob'), 'presná cesta'); g.screenshot(path='test/t1.png', full_page=True)
    g.click('.vybrana'); t = g.inner_text('#okno'); ok('Ex 621' in t and 'mešká 12 min' in t and 'smer Košice' in t, 'detail vlaku'); g.screenshot(path='test/t2.png'); g.click('[data-zavri]')
    n = len(casy(g)); g.click('#dalsie'); g.wait_for_timeout(900); ok(len(casy(g)) == n + 5 and s.pocet('stoptimes') == 1, f'neskoršie vlaky bez ďalšej otázky na službu {len(casy(g))}')
    s.meska['Ex 621'] = 30; g.context.clock.fast_forward(200000); g.wait_for_timeout(1200); ok(s.pocet('stoptimes') == 1, 'dlhý zoznam sa sám neobnovuje'); g.click('#obnov'); g.wait_for_timeout(1200); ok('mešká 30 min' in g.inner_text('#spoje') and s.pocet('stoptimes') == 2, 'obnovenie prinesie nové meškanie')

    s = Sluzba(); g = nova(s, (49.1500, 18.7600)); hl(g, 'kosice', 600); a = g.inner_text('#trasa'); g.context.set_geolocation({'latitude': ZA[0], 'longitude': ZA[1]}); g.wait_for_timeout(1200); ok(a != 'Žilina – Košice' and g.inner_text('#trasa') == 'Žilina – Košice', f'presnejšia poloha opraví stanicu: {a}, potom {g.inner_text("#trasa")}')
    s = Sluzba(); g = nova(s, (49.1500, 18.7600)); hl(g, 'kosice', 600); g.context.clock.fast_forward(90000); g.wait_for_timeout(300); g.context.set_geolocation({'latitude': ZA[0], 'longitude': ZA[1]}); g.wait_for_timeout(900); ok(g.inner_text('#trasa') == a, 'neskorší presun stanicu nemení')

    print('--- vlak, ktorý mal odísť a mešká'); rychle = lambda v: [x for x in v if x[1] - x[0] < D.timedelta(minutes=40)]; v = rychle(priame('Trnava', 'Bratislava hl.st.', KEDY - D.timedelta(hours=1), 1)); x = v[-1]; m = int((KEDY - x[0]).total_seconds() // 60) + 8; s = Sluzba({x[2]: m}); g = nova(s); hl(g, 'bratislava hl')
    ok(hm(x[0] + D.timedelta(minutes=m)) in casy(g) and f'mešká {m} min' in g.inner_text('#spoje'), f'{x[2]} mal ísť {hm(x[0])}, mešká {m}: {casy(g)}')
    v = rychle(priame('Trnava', 'Bratislava hl.st.', KEDY)); print('--- zrušené', v[0][2], v[1][2]); s = Sluzba(zrusene=[v[0][2], v[1][2]]); g = nova(s); hl(g, 'bratislava hl'); t = g.locator('.spoj').all_inner_texts(); z = [q for q in t if 'zrušený' in q]
    ok(len(z) == 2 and v[1][2].replace(' ', NB) in g.inner_text('#spoje').replace('\n', ' '), f'zrušené vlaky sú označené {len(z)}'); ok('zrušený' not in g.inner_text('.vybrana'), 'zvýraznený je vlak, ktorý ide'); ok(len(t) >= 6, 'náhradné vlaky pribudli'); g.screenshot(path='test/t3.png', full_page=True)
    s.zrusene.clear(); g.click('#obnov'); g.wait_for_timeout(1200); ok('zrušený' not in g.inner_text('#spoje'), 'vlak zase ide')

    print('--- meškajúci vlak nestihne prípoj'); s = Sluzba(); g = nova(s); hl(g, 'banska bystrica'); t = g.locator('.sprestupom').first.inner_text(); print('  ', t.replace('\n', ' ')); prvy, druhy = [q.replace(NB, ' ') for q in g.locator('.sprestupom >> nth=0 >> .pas em').all_inner_texts()][:2]
    s = Sluzba({prvy: 60}); g = nova(s); hl(g, 'banska bystrica'); t = g.inner_text('#spoje').replace(NB, ' '); print('  ', t.replace('\n', ' ')[:300]); r = [q.replace(NB, ' ') for q in g.locator('.spoj').all_inner_texts()]
    ok(not any(prvy in q and druhy in q for q in r), f'{prvy} o 60 min neskôr už nemá prípoj {druhy}'); ok(s.pocet('trip') <= 6, 'dopytov na vlaky ' + str(s.pocet('trip')))

    s = Sluzba({prvy: 60}); s.nezmysel = {prvy}; g = nova(s); hl(g, 'banska bystrica'); ok(not any(prvy in q and druhy in q for q in [q.replace(NB, ' ') for q in g.locator('.spoj').all_inner_texts()]), 'meškanie známe iba v prvej stanici platí aj ďalej')

    print('--- bez internetu'); s = Sluzba(); s.kod = -1; g = nova(s); hl(g, 'zilina'); ok(g.inner_text('#stav') in ('Bez internetu, časy sú podľa cestovného poriadku', 'Meškania teraz neviem zistiť, časy sú podľa cestovného poriadku') and len(casy(g)) == 5, 'výsledky aj bez siete: ' + g.inner_text('#stav')); ok('odhad' in g.inner_text('#cestaPopis') and 'asi' in g.inner_text('#sposob'), 'cesta je odhad'); ok(pret(g), 'šírka'); g.screenshot(path='test/t4.png')
    s.kod = 200; g.evaluate("dispatchEvent(new Event('online'))"); g.wait_for_timeout(1200); ok('práve teraz' in g.inner_text('#stav'), 'po pripojení sa meškania doplnia')
    s = Sluzba(); s.kod = 500; g = nova(s); hl(g, 'zilina'); ok('Meškania teraz neviem zistiť' in g.inner_text('#stav') and len(casy(g)) == 5, 'služba neodpovedá')
    s = Sluzba(); s.trasa = False; g = nova(s); hl(g, 'zilina'); ok('Presná trasa sa nenačítala' in g.inner_text('#cestaPopis') and 'práve teraz' in g.inner_text('#stav'), 'bez trasy ostáva odhad')

    print('--- posledné ciele'); s = Sluzba(); g = nova(s); ok(g.is_visible('#navod') and 'Naposledy' not in g.inner_text('#domov'), 'prvýkrát návod')
    for x in ('bratislava hl', 'zilina', 'kosice', 'piestany', 'nitra'): hl(g, x, 500); g.click('#spat'); g.wait_for_timeout(150)
    t = g.locator('#navrhy .riadok').all_inner_texts(); print('  ', t); ok(len(t) == 3 and t[0].startswith('Nitra') and t[2].startswith('Košice') and not g.is_visible('#navod'), 'tri posledné namiesto návodu'); ok(all(re.search(r'zo stanice Trnava\n?\s*\d+:\d\d', q.replace('\n\n', '\n')) for q in t), 'najbližší vlak pri každom'); ok(pret(g), 'šírka'); g.screenshot(path='test/t5.png')
    g.evaluate("window.prvy=document.querySelector('#navrhy .riadok')"); g.context.clock.fast_forward(16000); g.wait_for_timeout(100); ok(g.evaluate("prvy.isConnected"), 'bez zmeny sa riadky neprekresľujú'); g.context.clock.fast_forward(60000 * 45); g.wait_for_timeout(200); t2 = g.locator('#navrhy .riadok').all_inner_texts(); ok(t2 != t and len(t2) == 3, 'čas sa obnovuje')
    g.click('#navrhy .riadok >> nth=1'); g.wait_for_timeout(900); ok(g.inner_text('#trasa') == 'Trnava – Piešťany', 'jedno ťuknutie hľadá'); g.click('#info'); ok('Posledné ciele' in g.inner_text('#okno'), 'v okne o appke'); g.screenshot(path='test/t6.png'); g.click('#zabudni'); g.click('[data-zavri]'); g.click('#spat'); g.wait_for_timeout(200); ok(g.is_visible('#navod') and g.locator('#navrhy .riadok').count() == 0, 'zabudnutie')
    g.fill('#kam', 'trnava'); g.press('#kam', 'Enter'); g.wait_for_timeout(300); ok('práve Trnava' in g.inner_text('#okno') and g.evaluate("localStorage.ciele")=='[]', 'vlastná stanica sa medzi ciele neuloží')

    print('--- odkazy'); s = Sluzba(); g = nova(s, None, W + '?kam=5613206&od=5613676'); g.wait_for_timeout(900); ok(g.inner_text('#trasa') == f'Trnava – Bratislava hl.{NB}st.' and len(casy(g)) == 5 and not g.is_visible('#cesta') and 'od=' not in g.url and 'kam=' not in g.url, 'odkaz s východiskom sa na polohu nepýta'); ok(s.pocet('plan') == 0, 'bez polohy sa cesta nehľadá')
    g.click('#spat'); g.wait_for_timeout(200); t = g.locator('#navrhy .riadok').all_inner_texts(); ok(len(t) == 1 and t[0].startswith(f'Bratislava hl.{NB}st.') and '15:33' in t[0] and g.inner_text('#zoStanice') == 'Zo stanice Trnava', 'cieľ z odkazu si zapamätá, východisko ostane'); hl(g, 'nitra', 900); ok(g.inner_text('#trasa') == 'Trnava – Nitra', 'ďalšie hľadanie z tej istej stanice'); g.click('#spat'); g.click('#moja'); g.wait_for_timeout(200); ok(not g.is_visible('#zo'), 'návrat k polohe')
    g = nova(Sluzba(), None, W + '?od=5613676'); ok(g.is_visible('#domov') and g.inner_text('#zoStanice') == 'Zo stanice Trnava' and 'od=' not in g.url and pret(g), 'odkaz iba s východiskom'); g.screenshot(path='test/t10.png'); hl(g, 'zilina', 900); ok(g.inner_text('#trasa') == 'Trnava – Žilina' and len(casy(g)) == 5, 'hľadanie z predvyplnenej stanice')
    g.click('.vybrana'); a = g.get_attribute('#okno .kde', 'href'); ok(a == W + 'vlaky/r-723/' and os.path.isfile('docs/vlaky/r-723/index.html'), 'odkaz na stránku vlaku ' + a); g.screenshot(path='test/t11.png')
    g = nova(Sluzba(), None, W + '?kam=5613206'); ok('Stránka nemá povolenú polohu' in g.inner_text('#okno'), 'zakázaná poloha: výber stanice')
    g = nova(Sluzba(), None, W + '?kam=5613206', pred='navigator.geolocation.getCurrentPosition=()=>{};navigator.geolocation.watchPosition=()=>1'); ok('Zisťujem, kde si' in g.inner_text('#popis'), 'bez východiska čaká na polohu'); g.screenshot(path='test/t7.png'); g.click('#rucne'); g.fill('#odk', 'trnava'); g.click('#odkZ .riadok'); g.wait_for_timeout(900); ok(g.inner_text('#trasa') == f'Trnava – Bratislava hl.{NB}st.' and len(casy(g)) == 5, 'stanica zadaná ručne')

    print('--- záloha'); L = lambda n, a, z, o, q: {'mode': 'REGIONAL_RAIL', 'from': {'name': a, 'stopId': 'sk-zsr_' + ID[a], 'departure': iso(o), 'scheduledDeparture': iso(o)}, 'to': {'name': z, 'stopId': 'sk-zsr_' + ID[z], 'arrival': iso(q), 'scheduledArrival': iso(q)}, 'realTime': False, 'displayName': n, 'agencyName': 'ZSSK', 'headsign': z}
    sp = [[L('R 1', 'Trnava', 'Žilina', KEDY + D.timedelta(minutes=40), KEDY + D.timedelta(minutes=120))]]
    for n, x in (('chýba', None), ('je pokazený', 'window.PORIADOK={v:1,ja:[1'), ('má inú verziu', 'window.PORIADOK={v:9,ja:[1]};')):
        s = Sluzba(spoje=sp); g = nova(s, subory={'poriadok.js': x}, ticho=True); hl(g, 'zilina'); ok(len(casy(g)) == 1 and s.pocet('plan') == 2, f'cestovný poriadok {n}: odpovie služba')
    s = Sluzba(spoje=sp); g = nova(s, kedy=D.datetime(2028, 1, 5, 12, tzinfo=TZ)); hl(g, 'zilina'); ok(s.pocet('plan') == 2, 'po skončení platnosti odpovie služba')

    print('--- náhradný autobus medzi poslednými cieľmi'); vy = data('docs/vyluky.js', 'VYLUKY')['zoznam']; x = next((v for v in vy if v['z'] == 'Kúty' and v.get('nad')), None)
    if x:
        den = max(x['dni'][0][0], str(D.date.today())); kedy = D.datetime.fromisoformat(den + 'T09:20').replace(tzinfo=TZ); s = Sluzba(); g = nova(s, KU, kedy=kedy); hl(g, 'skalica'); print('  ', g.inner_text('.vybrana').replace('\n', ' ')); ok('Náhradný autobus' in g.inner_text('.vybrana'), 'autobus v spojení'); g.click('#spat'); g.wait_for_timeout(200); t = g.inner_text('#navrhy'); ok('náhradný autobus zo stanice Kúty' in t, 'autobus v posledných cieľoch ' + t.replace('\n', ' '))

    print('--- veľkosti'); s = Sluzba(); g = nova(s, PO, sirka=320, vyska=640); hl(g, 'bratislava hl'); ok(pret(g), '320 px výsledky'); g.click('#spat'); g.wait_for_timeout(200); ok(pret(g), '320 px úvod'); g.screenshot(path='test/t8.png'); g = nova(s, BA, sirka=1366, vyska=768); hl(g, 'banska bystrica'); g.click('#spat'); g.wait_for_timeout(200); ok(pret(g), 'počítač'); g.screenshot(path='test/t9.png')

    print('--- appka pre Android'); c = b.new_context(viewport={'width': 412, 'height': 870}, timezone_id='America/New_York'); c.clock.install(time=KEDY); g = c.new_page(); g.on('pageerror', lambda e: ok(False, 'JS ' + str(e)))
    g.add_init_script("window.cesty=[];window.Most={poloha(){setTimeout(()=>window.poloha(48.3775,17.5872,10),30)},otvor(){},klavesnica(){},zavriKlavesnicu(){},overene(){return'0'},stiahni(id,c){cesty.push(c);setTimeout(()=>odpoved(id,-1,''),60)}}")
    g.goto('file://' + os.path.abspath('out/assets/index.html')); g.wait_for_timeout(600); hl(g, 'zilina'); ok(len(casy(g)) == 5 and g.inner_text('#stav').startswith('Bez internetu'), 'spojenia aj bez internetu'); print('  ', g.evaluate('cesty.map(x=>x.split("?")[0])'))
    b.close()
print('CHYBY', chyby); sys.exit(bool(chyby))
