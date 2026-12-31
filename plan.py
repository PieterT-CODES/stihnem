# Plan vyluk ZSR (tyzdenny, mesacny a rocny PDF) do stranky/plan.json.
# Tyzdenny plan je schvaleny, preto v jeho dnoch plati namiesto mesacneho.
# Pouzitie: python3 plan.py [ulozene_tabulky.json]   (treba pdfplumber, ak sa stahuje)
import calendar, datetime, html, io, json, re, sys, time, unicodedata, urllib.parse
from vyluky import Stanice, nacitaj_stanice, stiahni

ZDROJ = 'https://zsr.sk/sluzby-verejnosti/pre-cestujucich/plan-vyluk'
VYSTUP = 'stranky/plan.json'

# co si pod skratkou predstavi cestujuci; prve pravidlo, ktore sedi, vyhrava
UCELY = [(r'nástup', 'oprava nástupišťa'), (r'priecest', 'oprava priecestia'), (r'tunel', 'práce v tuneli'), (r'priepust', 'oprava priepustu pod traťou'),
         (r'rýchlostnej cesty', 'stavba cesty nad traťou'), (r'nadjazd', 'oprava nadjazdu nad traťou'), (r'\bMO\b|most', 'oprava mosta'),
         (r'podval|podv\.', 'výmena podvalov'), (r'moderniz', 'modernizácia trate'), (r'výhyb|srdcov', 'oprava výhybiek'), (r'výrub|orez', 'výrub porastu pri trati'),
         (r'KRTV|^Ú ?TV|ÚTV|úprava TV|6 kV|TNS|ÚTM', 'práce na elektrickom vedení'), (r'\bPZZ\b|\bSZZ\b|ETCS', 'práce na zabezpečovacom zariadení'),
         (r'koľaj|zvršk|roštu|rozchod|zváran|údržba|GPK|čisten|SVP', 'oprava koľaje')]


def ucel(t):
    return next((n for r, n in UCELY if re.search(r, t, re.I)), 'práce na trati')


# nazvy v plane, ktore sa od grafikonu lisia viac nez skratkou
PREPIS = [(r'T\.Bohuslavice', 'Trenč. Bohuslavice'), (r'Nové M\.n\.V', 'Nové Mesto nad Váhom'), (r'V\.Leváre', 'Veľké Leváre'), (r'Odb\.? ?(?=[MV])', 'Odb. '), (r'Sp\. ?Nová', 'Spišská Nová'),
          (r'Sp\. ?Vlachy', 'Spišské Vlachy'), (r'Oslany z$', 'Oslany'), (r'Bratislava predmestie', 'Bratislava predm.'), (r'Bratislava [Vv]ajnory', 'Bratislava-Vajnory'), (r'Bratislava Lamač', 'Bratislava-Lamač'),
          (r'Bratislava Nové Mesto', 'Bratislava-Nové Mesto'), (r'Prievidza nákladná stanica', 'Prievidza'), (r'Trenč\. ', 'Trenčianske '), (r'^Holíč(?= [–-]|$)', 'Holíč nad Moravou'), (r'Poprad(?![\w-])', 'Poprad-Tatry')]


# ---- miesto: 'Senkvice - Pezinok 2 + TV' -> dve stanice a kolaj ----
def ocisti(t):
    t = re.sub(r'\b(ŽST|žst\.?|zast\.|Zast\.|dopr\.)\s*', '', t)
    t = re.sub(r'\b[Vv]ýh\. ?z\.\s*|\b[Vv]ýh\.\s*', '', t)
    for a, b in PREPIS:
        t = re.sub(a, b, t)
    return re.sub(r'\s+', ' ', t).strip(' ,')


CHVOST = re.compile(r'\s*(\+ ?\S*TV\b.*|\bTV\b.*|\bTZZ\b.*|\bSZZ\b.*|\(.*|výh\. ?č\..*|\bv\. ?č\..*|\bk\. ?č\..*|\bkoľ\..*|\bstred DKS.*|\bč(iast|asť)?\..*|\b[np]sk\b.*|\bzr\.st.*|6 ?kV.*)$')


def bez_chvosta(t):
    """Vrati nazov a cisla kolaji: 'Pezinok 2 + TV' -> ('Pezinok', '2')"""
    while True:
        n = CHVOST.sub('', t).strip(' ,')
        if n == t:
            break
        t = n
    m = re.search(r'\s(?:TK\s*)?(\d[a-z]?(?:\s*[,/]\s*\d+[a-z]?)*)$', t)
    kolaj = ''
    if m:
        kolaj, t = m[1], t[:m.start()]
    return re.sub(r'\s+TK$', '', t).strip(' ,'), re.sub(r'\s', '', kolaj)


def miesto(t, S):
    """{'a','b'} mena, {'ai','bi'} kody stanic, 'k' kolaj; pri praci v stanici je b prazdne"""
    prvy = ocisti(re.split(r'\n|, (?=[A-ZÁČĎÉÍĽŇÓŠŤÚÝŽ])', t.replace('\n', '\n'))[0])
    casti = re.split(r' ?[–-] | [–-] ?', prvy)
    if len(casti) >= 2 and not re.search(r'\bzr\.st|\bTNS\b|\bRS\b|\bMS\b|TE ?=', prvy):
        a, _ = bez_chvosta(casti[0])
        b, k = bez_chvosta(casti[-1])
        sa, sb = S.najdi(a), S.najdi(b)
        if sa and sb and sa[0] == sb[0]:
            return {'a': a, 'b': '', 'ai': sa[0], 'bi': '', 'k': k}
        if a and b and not re.match(r'\d', b):
            return {'a': a, 'b': b, 'ai': sa[0] if sa else '', 'bi': sb[0] if sb else '', 'k': k}
    a, k = bez_chvosta(prvy)
    w = a.split(' ')
    while w and not S.najdi(' '.join(w)):
        w.pop()
    s = S.najdi(' '.join(w)) if w else None
    return {'a': ' '.join(w), 'b': '', 'ai': s[0], 'bi': '', 'k': k} if s else None


NEPODSTATNE = re.compile(r'\bTNS\b|\bRS\b|\bMS\b|6 ?kV|zr\.st|tranzit|ŠRT|ŠR\b|výťažn')
NAKLADNA = re.compile(r'nákl\. ?st|nákladn')  # praca iba v nakladnej stanici cestujucich nezaujima


# ---- mesacny plan ----
def mesacny(tabulky, S, nazov):
    m = re.search(r'(\d{1,2})_(20\d\d)', nazov)
    assert m, 'z nazvu suboru sa neda zistit mesiac: ' + nazov
    mesiac, rok, prace, stlpce, nad = int(m[1]), int(m[2]), [], None, None
    dni_v_mesiaci = calendar.monthrange(rok, mesiac)[1]
    for tab in [t for strana in tabulky for t in strana]:
        for r in tab:
            r = [(x or '').strip() for x in r]
            i = next((i for i in range(len(r) - dni_v_mesiaci + 1) if r[i:i + dni_v_mesiaci] == [str(d) for d in range(1, dni_v_mesiaci + 1)]), None)
            if i is not None:
                stlpce = i
                continue
            c = next((i for i, x in enumerate(r) if re.fullmatch(r'\d\d:\d\d ?- ?\d\d:\d\d', x)), None)
            if c is None or stlpce is None or c < 5:
                continue
            od, do = re.findall(r'\d\d:\d\d', r[c])
            dni = [f'{rok}-{mesiac:02d}-{d + 1:02d}' for d in range(dni_v_mesiaci) if r[stlpce + d]]
            assert r[c - 1] in ('A', 'N'), 'stlpec NAD nesedi: ' + '|'.join(r[:c + 1])
            prace.append({'kde': r[c - 4].replace('\n', ' '), 'co': r[c - 3].replace('\n', ' '), 'nad': int(r[c - 1] == 'A'), 'od': od, 'do': do, 'dni': dni})
    assert len(prace) > 20, 'mesacny plan ma podozrivo malo riadkov'
    return prace, [f'{rok}-{mesiac:02d}-01', f'{rok}-{mesiac:02d}-{dni_v_mesiaci}']


# ---- tyzdenny plan: cely riadok je v jednej bunke, dni pokracuju v dalsich ----
def tyzdenny(tabulky, S):
    cele = ' '.join((x or '') for strana in tabulky for t in strana for r in t for x in r)
    m = re.search(r'(\d\d)\.(\d\d)\.(20\d\d) ?- ?(\d\d)\.(\d\d)\.(20\d\d)', cele)
    a = datetime.date(int(m[3]), int(m[2]), int(m[1]))
    dni_tyzdna = {f'{(a + datetime.timedelta(i)).day:02d}': str(a + datetime.timedelta(i)) for i in range(7)}
    prace, zle = [], 0
    for r in [r for strana in tabulky for t in strana for r in t]:
        t = re.sub(r'\s+', ' ', ' '.join((x or '').replace('\n', ' ') for x in r)).strip()
        if not re.search(r'\d\d:\d\d \d\d:\d\d \d+', t):
            continue
        q = re.match(r'(\d+) (\S+) (\S+) (.+?) (ŽTS|EE|OZT|MO|SMSÚ\S*) (.+?) (\d\d:\d\d) (\d\d:\d\d) \d+(.*)$', t)
        if not q:
            zle += 1
            continue
        chvost = re.sub(r'\d\d\.\d\d\.20\d\d', ' ', q[9])
        prace.append({'kde': q[4], 'co': q[6], 'nad': int(bool(re.search(r'(^|\s)A\s*$', chvost))), 'od': q[7], 'do': q[8],
                      'dni': [dni_tyzdna[x] for x in dict.fromkeys(re.findall(r'(?<![\d.:])\d\d(?![\d.:])', chvost)) if x in dni_tyzdna]})
    assert prace and zle <= len(prace) * .4, f'tyzdenny plan sa neda precitat ({zle} zlych z {len(prace) + zle})'
    return prace, [str(a), str(a + datetime.timedelta(6))]


# ---- rocny plan ----
def raz(s):
    """Tucny text ma v PDF kazde pismeno stvormo."""
    def w(x):
        return x[::4] if len(x) >= 4 and len(x) % 4 == 0 and all(x[i:i + 4] == x[i] * 4 for i in range(0, len(x), 4)) else x
    return ' '.join(w(x) for x in s.split(' '))


def terminy(t, rok):
    """'10. 03. – 15. 03. 2027' aj '07, 08/2027' -> [['2027-03-10','2027-03-15']]; druha hodnota: ci poznat dni"""
    q = re.sub(r'\([^)]*\)', ' ', t)
    q = re.sub(r'\s+', '', q).replace('—', '–').replace('-', '–')
    q = re.sub(r'\.+', '.', q)
    o = []
    for a, b, c, d, r in re.findall(r'(\d{1,2})\.(\d{1,2})\.?–(\d{1,2})\.(\d{1,2})\.(20\d\d)', q):
        r = int(r)
        o.append([f'{r - (int(b) > int(d))}-{int(b):02d}-{int(a):02d}', f'{r}-{int(d):02d}-{int(c):02d}'])
    if o:
        return [x for x in o if x[1] >= f'{rok}-01-01'], True
    for a, r in re.findall(r'((?:\d{1,2}[,–])*\d{1,2})/(20\d\d)', q):
        m = [int(x) for x in re.findall(r'\d+', a)]
        if 1 <= m[0] <= m[-1] <= 12:
            o.append([f'{r}-{m[0]:02d}-01', f'{r}-{m[-1]:02d}-{calendar.monthrange(int(r), m[-1])[1]}'])
    return o, False


def rocny(tabulky, S, nazov):
    rok, prace, rameno = int(re.search(r'20\d\d', nazov)[0]), [], ''
    for tab in [t for strana in tabulky for t in strana]:
        for r in tab:
            c = [raz((x or '').replace('\n', ' \n ')).strip() for x in r]
            if len(c) < 20:
                continue
            m = re.match(r'Výlukové rameno ?: ?(.+)', c[0])
            if m:
                rameno = re.sub(r'\s+', ' ', m[1])
                continue
            if not re.fullmatch(r'\d*', c[0]) or not c[2] or not re.search(r'20\d\d', c[5]):
                continue
            t, presne = terminy(c[5], rok)
            if t:
                prace.append({'rameno': rameno, 'kde': re.sub(r' *\n *', '\n', c[2]), 'co': re.sub(r'\s+', ' ', c[3]), 'nad': int('NAD' in c[6:]), 'nepretrzite': int(bool(re.search(r'\dN|\d N', c[4]))), 'terminy': t, 'presne': int(presne)})
    assert len(prace) > 80, 'rocny plan ma podozrivo malo riadkov'
    return prace, rok


# ---- spolu ----
def zloz(subory):
    S = Stanice(nacitaj_stanice())
    tyzdne, mesiace, roky, rozsah = [], [], [], {'tyzdne': [], 'mesiace': [], 'rok': 0}
    for nazov, tab in subory.items():
        try:
            if 'povolen' in nazov:
                p, r = tyzdenny(tab, S)
                tyzdne += p
                rozsah['tyzdne'].append(r)
            elif 'schv' in nazov:
                p, r = mesacny(tab, S, nazov)
                mesiace += p
                rozsah['mesiace'].append(r)
            elif nazov.startswith('rocny'):
                roky, rozsah['rok'] = rocny(tab, S, nazov)
            else:
                continue
            print(f'{nazov}: {len(p) if "rocny" not in nazov else len(roky)} riadkov')
        except Exception as e:  # jeden zly subor nesmie zhodit ostatne
            print('PRESKOCENE', nazov, '-', type(e).__name__, e)
    v_tyzdni = lambda d: any(a <= d <= b for a, b in rozsah['tyzdne'])
    for p in mesiace:
        p['dni'] = [d for d in p['dni'] if not v_tyzdni(d)]
    spolu = {}
    for p in tyzdne + mesiace:
        if not p['dni'] or NEPODSTATNE.search(p['kde']):
            continue
        k = (p['kde'], p['co'], p['od'], p['do'], p['nad'])
        spolu.setdefault(k, {**p, 'dni': []})['dni'] += p['dni']
    prace = []
    for p in spolu.values():
        m = miesto(p['kde'], S)
        if m and (m['b'] or p['nad'] or not NAKLADNA.search(p['kde'])):
            prace.append({**m, 'co': ucel(p['co']), 'nad': p['nad'], 'od': p['od'], 'do': p['do'], 'dni': sorted(set(p['dni'])), 'kde': p['kde'], 'povodne': p['co']})
    rok = []
    for p in roky:
        if NEPODSTATNE.search(p['kde'].split('\n')[0]):
            continue
        # jedna praca byva v stanici aj na priľahlej trati, cestujuceho zaujima trat
        casti = [m for m in (miesto(x, S) for x in p['kde'].split('\n')) if m]
        m = next((x for x in casti if x['b']), casti[0] if casti else None)
        if m and (m['b'] or p['nad'] or not NAKLADNA.search(p['kde'])):
            rok.append({**m, 'co': ucel(p['co']), 'nad': p['nad'], 'nepretrzite': p['nepretrzite'], 'terminy': p['terminy'], 'presne': p['presne'], 'rameno': p['rameno'], 'kde': p['kde'].replace('\n', '; '), 'povodne': p['co']})
    prace.sort(key=lambda p: (p['dni'][0], p['od'], p['a'], p['b']))
    rok.sort(key=lambda p: (p['terminy'][0][0], p['a'], p['b']))
    assert rozsah['mesiace'] and rok, 'chyba mesacny alebo rocny plan'
    return {'rozsah': rozsah, 'prace': prace, 'rok': rok}


def stiahni_tabulky():
    import pdfplumber
    h = stiahni(ZDROJ).decode('utf-8')
    subory = {}
    for x in dict.fromkeys(html.unescape(x) for x in re.findall(r'href="([^"]+\.pdf)"', h)):
        nazov = unicodedata.normalize('NFC', urllib.parse.unquote(x.split('/')[-1]))
        if re.match(r'povolen|schv|rocny', nazov):
            with pdfplumber.open(io.BytesIO(stiahni('https://zsr.sk' + urllib.parse.quote(urllib.parse.unquote(x), safe=':/')))) as p:
                subory[nazov] = [s.extract_tables() for s in p.pages]
    return subory


if __name__ == '__main__':
    subory = json.load(open(sys.argv[1], encoding='utf-8')) if len(sys.argv) > 1 else stiahni_tabulky()
    v = zloz(subory)
    with open(VYSTUP, 'w', encoding='utf-8') as o:
        o.write(json.dumps({'overene': time.strftime('%Y-%m-%d'), **v}, ensure_ascii=False, separators=(',', ':')).replace('},{', '},\n{').replace('],"prace"', '],\n"prace"') + '\n')
    print(len(v['prace']), 'prac v najblizsich tyzdnoch,', len(v['rok']), 'v rocnom plane, rozsah', v['rozsah'])
