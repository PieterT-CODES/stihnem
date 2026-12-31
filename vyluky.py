# Vyluky zo stranky ZSSK (a rucny vyluky_ine.json) do web/vyluky.js. Grafikon ZSR vedie nahradne autobusy ako vlaky,
# az tento zoznam povie, ktory vlak nahradza autobus a odkial odchadza.
# Pouzitie: python3 vyluky.py [ulozena_stranka.html]
import html, json, re, sys, time, unicodedata, urllib.parse, urllib.request

ZDROJ = 'https://www.zssk.sk/vyluky/'
AGENT = {'User-Agent': 'Stihnem-web/2.7 (+https://github.com/PieterT-CODES/stihnem)'}
VYSTUP = 'web/vyluky.js'


def stiahni(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60) as o:
        return o.read()


def text(h):
    """HTML na obycajny text v jednom riadku."""
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).strip()


# ---- nazvy stanic ----
def slova(n):
    n = unicodedata.normalize('NFD', n.lower())
    n = ''.join(c for c in n if not unicodedata.combining(c))
    return re.findall(r'[a-z0-9]+', n)


def nacitaj_stanice(subor='web/stanice.js'):
    s = open(subor, encoding='utf-8').read()
    return json.loads(re.search(r'window\.STANICE=(\[.*?\]);\n', s, re.S)[1])


class Stanice:
    """Grafikon skracuje (Holíč n.Moravou), ZSSK pise cele (Holíč nad Moravou)."""
    def __init__(self, zoznam):
        self.zoznam = zoznam
        self.presne = {}
        for s in zoznam:
            self.presne.setdefault(tuple(slova(s[1])), s)

    def najdi(self, nazov):
        w = tuple(slova(nazov))
        if not w:
            return None
        if w in self.presne:
            return self.presne[w]
        kand = [s for s in self.zoznam if self.sedi(slova(s[1]), w)]
        return max(kand, key=lambda s: s[4]) if kand else None

    @staticmethod
    def sedi(a, b):
        # prve slovo musi byt cele aspon na jednej strane, dalsie mozu byt skratene
        return len(a) == len(b) and all(x == y or min(len(x), len(y)) <= 4 and (x.startswith(y) or y.startswith(x)) for x, y in zip(a, b)) \
            and (a[0] == b[0] or len(a) > 1 and min(len(a[0]), len(b[0])) >= 1)


# ---- miesto, kde stoji nahradny autobus ----
def miesto(t):
    """'autobusová zastávka ,,Holíč,MsÚ“' -> {'z': 'Holíč, MsÚ'}; pred stanicou -> {'p': 1}; nestoji -> {'x': 1}"""
    if re.search(r'neobsluhuje|nezastavuje|nestojí', t):
        return {'x': 1}
    if re.search(r'^pred (železničnou |želez\. )?(stanicou|zastávkou)|^pred staničnou budovou|^pred výpravnou', t):
        return {'p': 1}
    m = re.search(r'zastávk\w*\s*[„",\'“”]*(.+?)[„"\'“”.]*$', t)
    n = re.sub(r'\s*,+\s*', ', ', (m[1] if m else t)).strip(' ,„“”"\'')
    return {'z': n} if m else {'t': n}


def rozsahy(dni):
    """Zoznam dni 13.12.2026,14.12.2026... -> [['2026-12-13', '2027-12-11']]"""
    d = sorted({time.strftime('%Y-%m-%d', time.strptime(x.strip(), '%d.%m.%Y')) for x in dni if x.strip()})
    o = []
    for x in d:
        c = time.mktime(time.strptime(x + ' 12', '%Y-%m-%d %H'))
        if o and round((c - o[-1][2]) / 86400) == 1:
            o[-1][1:] = [x, c]
        else:
            o.append([x, x, c])
    return [x[:2] for x in o]


TYPY = [('NÁHRADNÁ AUTOBUSOVÁ DOPRAVA', 'Náhradný autobus'), ('NÁSTUP A VÝSTUP NA OPAČNEJ STRANE', 'Nástup na opačnej strane'),
        ('ODRIEKNUTIE', 'Zrušené vlaky'), ('ODKLON', 'Vlaky idú inou trasou'), ('ZMENA', 'Zmena jazdy vlakov'), ('NEBUDÚ', 'Vlaky niekde nezastavia')]


def spracuj(stranka, stanice):
    zac = stranka.find('id="exclusionsTable"')
    assert zac > 0, 'na stranke nie je tabulka vyluk'
    kusy = re.split(r'(?=<tr\b[^>]*showHideRow\()', stranka[zac:])[1:]
    assert kusy, 'tabulka vyluk je prazdna'
    zoznam = []
    for k in kusy:
        def udaj(n):
            return [x.strip() for x in html.unescape(re.search(rf'data-search-terms-{n}="([^"]*)"', k)[1]).split(',')]
        casy = re.findall(r'(\d\d)\.(\d\d)\.(\d{4})\s+(\d\d:\d\d)', k)
        st, vlaky, dni = udaj('stanice'), udaj('vlaky'), rozsahy(udaj('datum'))
        nad = re.search(r'\(NAD\):\s*(Áno|Nie)', k)
        assert len(st) >= 2 and len(casy) >= 2 and dni and nad, 'neuplna vyluka ' + ','.join(st)
        info = k[k.find('Dôležité informácie:'):]
        t = text(info)
        v = {'z': st[0], 'k': st[-1], 'dni': dni, 'od': casy[0][3], 'do': casy[1][3], 'nad': nad[1] == 'Áno',
             'typ': next((n for w, n in TYPY if w in t.upper()), 'Zmena jazdy vlakov'), 'vlaky': [x for x in vlaky if x]}
        for pole, nazov in (('zi', st[0]), ('ki', st[-1])):
            s = stanice.najdi(nazov)
            if s:
                v[pole] = s[0]
        if v['nad']:
            assert v['vlaky'], 'nahradna doprava bez cisel vlakov'
            zast = {}
            for tab in re.findall(r'<table\b.*?</table>', info, re.S):
                if 'zastavenia' not in tab:
                    continue
                for r in re.findall(r'<tr\b.*?</tr>', tab, re.S):
                    b = [text(x) for x in re.findall(r'<td\b.*?</td>', r, re.S)]
                    if len(b) == 2 and 'zastavenia' not in b[1]:
                        s, m = stanice.najdi(b[0]), miesto(b[1])
                        if s:
                            zast[s[0]] = m
            if zast:
                v['zast'] = zast
            if re.search(r'Predaj cestovných lístkov v NAD nie je', t):
                v['listok'] = 0
            if re.search(r'nie je možné zabezpečiť prepravu bicyklov', t):
                v['bicykel'] = 0
        zoznam.append(v)
    return zoznam


def ine(dnes, subor='vyluky_ine.json'):
    """Vyluky, ktore zoznam ZSSK nema (vlaky inych dopravcov). Pisu sa rucne, po skonceni vypadnu samy."""
    return [{k: x for k, x in v.items() if k not in ('zdroj', 'skontrolovane')} for v in json.load(open(subor, encoding='utf-8')) if v['dni'][-1][1] >= dnes]


# ---- poloha zastavok, ktore nie su pri stanici ----
def km(a, b, c, d):
    from math import asin, cos, radians, sin, sqrt
    q = sin(radians(c - a) / 2) ** 2 + cos(radians(a)) * cos(radians(c)) * sin(radians(d - b) / 2) ** 2
    return 12742 * asin(sqrt(q))


def dopln_polohy(zoznam, stanice, hladaj=None):
    """Najprv nas zoznam, potom vyhladavac Transitous. Ked sa nenajde, appka ukaze aspon nazov."""
    zname = json.load(open('zastavky.json', encoding='utf-8'))
    podla = {s[0]: s for s in stanice.zoznam}
    for v in zoznam:
        for sid, m in v.get('zast', {}).items():
            if 'z' not in m:
                continue
            g = zname.get(m['z'])
            if not g and hladaj:
                s = podla[sid]
                try:
                    for x in hladaj(m['z'], s[2], s[3]):
                        if slova(x['name']) == slova(m['z']) and x['lat'] > 0 and km(s[2], s[3], x['lat'], x['lon']) < 6:
                            g = [round(x['lat'], 5), round(x['lon'], 5)]
                            break
                except Exception as e:
                    print('poloha sa nezistila:', m['z'], e)
            if g:
                m['g'] = g
            else:
                print('bez polohy:', m['z'])


def transitous(nazov, lat, lon):
    q = urllib.parse.urlencode({'text': nazov, 'language': 'sk', 'type': 'STOP', 'place': f'{lat},{lon}', 'placeBias': 5})
    return json.loads(stiahni('https://api.transitous.org/api/v1/geocode?' + q))


if __name__ == '__main__':
    subor = sys.argv[1] if len(sys.argv) > 1 else None
    stranka = open(subor, encoding='utf-8').read() if subor else stiahni(ZDROJ).decode('utf-8')
    S = Stanice(nacitaj_stanice())
    zoznam = spracuj(stranka, S) + ine(time.strftime('%Y-%m-%d'))
    zoznam.sort(key=lambda v: (not v['nad'], v['dni'][0][0], v['z']))
    dopln_polohy(zoznam, S, None if subor else transitous)
    vysledok = {'overene': int(time.time() * 1000), 'zoznam': zoznam}
    with open(VYSTUP, 'w', encoding='utf-8') as o:
        o.write('/* Zdroj: ' + ZDROJ + ' */\nwindow.VYLUKY=' + json.dumps(vysledok, ensure_ascii=False, separators=(',', ':')).replace('},{"z"', '},\n{"z"') + ';\n')
    print(len(zoznam), 'vyluk,', sum(v['nad'] for v in zoznam), 's nahradnym autobusom')
