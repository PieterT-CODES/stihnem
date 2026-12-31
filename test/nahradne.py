# Nahradne autobusy a odkaz ?kam= na zlozenom webe (docs) v zaloznom rezime, ked appka nema cestovny poriadok a pyta sa sluzby.
# Spojenia su napodobnene, zoznam vyluk je skutocny. Vypocet v telefone skusa telefon.py.
import json, re, datetime as D, mimetypes, os, sys, urllib.parse
from playwright.sync_api import sync_playwright
ST = {s[1]: s for s in json.loads(re.search(r'window\.STANICE=(\[.*?\]);\n', open('docs/stanice.js').read(), re.S)[1])}
VYL = open('docs/vyluky.js').read()
W = 'https://skuska.stihnem/'
chyby = []
def ok(c, t):
    print('OK ' if c else 'CHYBA', t); c or chyby.append(t)
def T(m, den=0):
    return (D.datetime.now(D.timezone.utc).replace(second=0, microsecond=0) + D.timedelta(minutes=m, days=den)).strftime('%Y-%m-%dT%H:%M:%SZ')
def usek(vlak, stanice, od, po, den=0):
    n = len(stanice); t = lambda i: T(od + (po - od) * i // (n - 1), den)
    z = lambda i: {'name': stanice[i], 'stopId': 'sk-zsr_' + ST[stanice[i]][0], 'departure': t(i), 'scheduledDeparture': t(i), 'arrival': t(i), 'scheduledArrival': t(i)}
    return {'mode': 'REGIONAL_RAIL', 'from': z(0), 'to': z(n - 1), 'intermediateStops': [z(i) for i in range(1, n - 1)], 'startTime': t(0), 'endTime': t(n - 1), 'realTime': False,
            'displayName': vlak, 'agencyName': 'Železničná spoločnosť Slovensko, a.s.', 'headsign': stanice[-1]}
SKALICA = ['Kúty', 'Gbely', 'Kopčany', 'Holíč n.Moravou', 'Kátov', 'Skalica na Slovensku']
def spust(g, spoje, poloha, kam, vyluky=VYL, url=W, sirka=390):
    dopyty = []
    def cesta(r):
        u = r.request.url
        if u.startswith('https://api.transitous.org'):
            q = dict(urllib.parse.parse_qsl(u.split('?')[1])); dopyty.append(q)
            if 'directModes' in q and q['directModes']:
                return r.fulfill(json={'direct': [{'duration': 900, 'legs': [{'mode': m, 'distance': 1100, 'legGeometry': {'points': '_p~iF~ps|U_ulLnnqC'}}]} for m in ('WALK', 'BIKE', 'CAR')]}, headers={'access-control-allow-origin': '*'})
            return r.fulfill(json={'itineraries': [{'legs': s} for s in spoje], 'nextPageCursor': 'x'}, headers={'access-control-allow-origin': '*'})
        if u.startswith(W):
            f = u[len(W):].split('?')[0] or 'index.html'
            if f == 'poriadok.js':
                return r.fulfill(status=404)
            if f == 'vyluky.js':
                return r.fulfill(status=404) if vyluky is None else r.fulfill(body=vyluky, content_type='text/javascript')
            return r.fulfill(path='docs/' + f, content_type=mimetypes.guess_type(f)[0] or 'application/octet-stream') if os.path.isfile('docs/' + f) else r.fulfill(status=404)
        return r.abort()
    c = g.new_context(viewport={'width': sirka, 'height': 844}, device_scale_factor=2, service_workers='block', locale='sk-SK', timezone_id='America/New_York',
                      geolocation={'latitude': poloha[0], 'longitude': poloha[1]}, permissions=['geolocation'])
    c.route('**/*', cesta); p = c.new_page(); p.on('pageerror', lambda e: ok(False, 'JS ' + str(e)))
    p.goto(url + ('' if '?' in url or '#' in url else '#appka')); p.wait_for_timeout(500)
    if kam:
        p.fill('#kam', kam); p.press('#kam', 'Enter')
    p.wait_for_timeout(1500); p.dopyty = dopyty
    return p
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    sirka = lambda p: p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    KUTY, HOLIC, TRNAVA, DS, PUCHOV = (48.6660, 17.0420), (48.8080, 17.1610), (48.3775, 17.5872), (47.9930, 17.6100), (49.1208, 18.3292)

    p = spust(b, [[usek('Os 2422', SKALICA, 40, 84)], [usek('Os 2426', SKALICA, 160, 204)]], KUTY, 'skalica')
    t = p.inner_text('.vybrana'); print(t)
    ok('Náhradný autobus spred stanice' in t and 'priamy vlak' not in p.inner_text('#spoje') and 'bez prestupu' in t, 'Kúty – Skalica je autobus'); ok(p.locator('.vybrana .pas svg').count() == 1, 'ikona autobusu')
    p.screenshot(path='test/n1.png'); p.click('.vybrana'); t = p.inner_text('#okno'); print(t)
    ok('Náhradný autobus' in t and 'za vlak Os 2422' in t and 'zastávka Holíč, MsÚ' in t and 'zastávka Kopčany, kaplnka' in t and 'Lístok si kúp vopred' in t and 'Bicykle' in t, 'detail autobusu'); p.screenshot(path='test/n2.png')
    p.click('[data-zavri]'); p.click('#info'); ok('zoznamu výluk ZSSK' in p.inner_text('#okno'), 'zdroj v okne o appke')

    if '"k":"Vsetín"' in VYL:
        p = spust(b, [[usek('EC 122', ['Púchov', 'Horní Lideč', 'Vsetín'], 40, 94)], [usek('Ex 627', ['Púchov', 'Žilina'], 50, 74)]], PUCHOV, 'vsetin'); t = p.inner_text('.vybrana'); print(t)
        ok('Náhradný autobus spred stanice' in t and 'priamy vlak' not in t, 'Púchov – Vsetín je autobus'); ok('priamy vlak' in p.inner_text('.spoj >> nth=1'), 'vlak na inú trať ostáva vlakom')
        p.click('.vybrana'); ok('zastávka Vsetín, na Deltě' in p.inner_text('#okno'), 'zastávka vo Vsetíne'); p.click('[data-zavri]'); p.click('#info'); ok('Púchov – Vsetín je podľa Českých dráh.' in p.inner_text('#okno'), 'druhý zdroj v okne o appke')

    p = spust(b, [[usek('Os 2425', SKALICA[::-1][2:], 40, 70)]], HOLIC, 'kuty')
    ok('zo zastávky Holíč, MsÚ' in p.inner_text('.vybrana'), 'Holíč: autobus od úradu'); ok('Cesta vedie na zastávku Holíč, MsÚ' in p.inner_text('#cestaPopis'), 'vysvetlenie pri mape')
    d = [q['toPlace'] for q in p.dopyty if q.get('directModes')]; ok(d[-1] == '48.80735,17.16248' and len(d) == 2, f'cesta vedie k autobusu {d}'); p.screenshot(path='test/n3.png')
    n = len(p.dopyty); p.click('#obnov'); p.wait_for_timeout(1500); ok(len(p.dopyty) - n <= 2, 'obnovenie neposiela dopyty navyse')

    p = spust(b, [[usek('Os 2425', SKALICA[::-1][2:], 40, 70), usek('Os 2620', ['Kúty', 'Šaštín-Stráže', 'Senica', 'Trnava'], 85, 170)]], HOLIC, 'trnava'); t = p.inner_text('.vybrana'); print(t)
    ok('1 prestup: Kúty' in t and 'zo zastávky Holíč, MsÚ' in t, 'autobus a potom vlak'); ok(p.locator('.vybrana .pas svg').count() == 1, 'ikona iba pri autobuse')

    p = spust(b, [[usek('Os 2613', ['Trnava', 'Senica', 'Šaštín-Stráže', 'Kúty'], 40, 120), usek('Os 2422', SKALICA, 135, 179)]], TRNAVA, 'skalica'); t = p.inner_text('.vybrana'); print(t)
    ok('Kúty – Skalica na Slovensku: náhradný autobus' in t, 'vlak a potom autobus'); p.screenshot(path='test/n4.png'); ok(len([1 for q in p.dopyty if q.get('directModes')]) == 1, 'cesta na stanicu sa hlada raz')

    dnes = D.date.today(); cast = 'window.VYLUKY=' + json.dumps({'overene': 1, 'zoznam': [{'z': 'Lehnice', 'k': 'Kvetoslavov', 'zi': ST['Lehnice'][0], 'ki': ST['Kvetoslavov'][0], 'nad': True, 'typ': 'x', 'vlaky': ['Os 4304'],
           'dni': [[str(dnes - D.timedelta(1)), str(dnes + D.timedelta(2))]], 'zast': {ST['Lehnice'][0]: {'z': 'Lehnice, žel.st.'}}}]})
    TR = ['Dunajská Streda', 'Orechová Potôň', 'Lehnice', 'Kvetoslavov', 'Podunajské Biskupice', 'Bratislava-N.Mesto']
    TR = [x for x in TR if x in ST]; p = spust(b, [[usek('Os 4304', TR, 40, 100)], [usek('Os 4306', TR, 100, 160)]], DS, 'bratislava n', cast); t = p.inner_text('.vybrana'); print(t)
    ok('Lehnice – Kvetoslavov: náhradný autobus' in t and 'priamy vlak' not in t, 'autobus iba v časti cesty'); ok('priamy vlak' in p.inner_text('.spoj >> nth=1'), 'iný vlak ostáva vlakom'); p.click('.vybrana'); ok('Medzi stanicami Lehnice a Kvetoslavov ide náhradný autobus.' in p.inner_text('#okno'), 'vysvetlenie v detaile'); p.screenshot(path='test/n5.png')
    stara = cast.replace(str(dnes + D.timedelta(2)), str(dnes - D.timedelta(1))); p = spust(b, [[usek('Os 4304', TR, 40, 100)]], DS, 'bratislava n', stara); ok('priamy vlak' in p.inner_text('.vybrana'), 'po skončení výluky je to zase vlak')
    p = spust(b, [[usek('Os 2422', SKALICA, 40, 84)]], KUTY, 'skalica', None); ok('priamy vlak' in p.inner_text('.vybrana'), 'bez zoznamu výluk appka funguje')

    p = spust(b, [[usek('Os 3007', ['Trnava', 'Cífer', 'Bratislava hl.st.'], 40, 80)]], TRNAVA, None, url=W + '?kam=5613206&poloha=48.3775,17.5872'); ok(p.inner_text('#trasa') == 'Trnava – Bratislava hl.\xa0st.' and 'kam=' not in p.url and 'poloha=' in p.url, 'odkaz ?kam=číslo ' + p.url)
    p = spust(b, [[usek('Os 3007', ['Trnava', 'Cífer', 'Bratislava hl.st.'], 40, 80)]], TRNAVA, None, url=W + '?kam=bratislava hl'); ok(p.inner_text('#trasa') == 'Trnava – Bratislava hl.\xa0st.', 'odkaz ?kam=názov')
    p = spust(b, [], TRNAVA, None, url=W + '?kam=neznama'); ok(p.is_visible('#domov') and p.evaluate('document.activeElement.id') == 'kam', 'neznámy cieľ v odkaze')
    p = spust(b, [[usek('Os 2425', SKALICA[::-1][2:], 40, 70), usek('Os 2620', ['Kúty', 'Šaštín-Stráže', 'Senica', 'Trnava'], 85, 170)]], HOLIC, 'trnava', sirka=360); ok(sirka(p), 'šírka 360'); p.screenshot(path='test/n6.png', full_page=True)
    b.close()
print('CHYBY', chyby); sys.exit(bool(chyby))
