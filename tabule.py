# Stranky stanic (docs/stanice) a vlakov (docs/vlaky) z cestovneho poriadku. Spusta sa po stranky.py, ktory pripravi styl a mapu stranok.
# Pouzitie: python3 tabule.py [2027-01-17]   (datum iba na skusky)
import base64, collections, datetime as D, hashlib, json, os, re, shutil, sys, unicodedata
from zoneinfo import ZoneInfo

import doprava
import stranky as Z
from stranky import DNI4, E, KOD, SIPKA, WEB, adresa, cele, cesta, js, km, kratko, mnozne, spoj, trva

TZ, UTC = ZoneInfo('Europe/Bratislava'), D.timezone.utc
P = js('web/poriadok.js', 'PORIADOK')
OD = D.datetime.strptime(P['od'], '%Y%m%d').date()
KAL = [base64.b64decode(k + '=' * (-len(k) % 4)) for k in P['kal']]
DIALKOVE = {'R', 'Ex', 'EC', 'EN', 'IC', 'RJ', 'RJX', 'SC', 'LE', 'NJ'}  # tieto ludia hladaju podla cisla, ostatne maju stranku iba na preklik
VLAK = '<svg class="ik" viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="3.5" width="12" height="13" rx="3"/><path d="M6 11h12M9 20l1.5-3.5M15 20l-1.5-3.5"/></svg>'
SPOJ = '\n<link rel="preconnect" href="https://api.transitous.org" crossorigin>'
PATA = f'''<p>Neoficiálna stránka appky Stihnem, nepatrí ZSSK, ŽSR ani inému dopravcovi. Časy sú informatívne, dôležitú cestu si over u dopravcu.</p>
<p>Zdroje: cestovný poriadok ŽSR a meškania cez <a href="https://transitous.org/sources/">Transitous</a>, náhradné autobusy podľa <a href="https://www.zssk.sk/vyluky/">zoznamu výluk ZSSK</a>.</p>'''


MENO = {i: cele(KOD[i][1]) if i in KOD else i for i in P['st']}
KR = {i: kratko(n) for i, n in MENO.items()}
STANICE = {i: adresa(MENO[i]) for i in P['st'] if i.startswith('56') and i in KOD}  # iba slovenske maju stranku
assert len(set(STANICE.values())) == len(STANICE), 'dve stanice s rovnakou adresou'


class Jazda:
    def __init__(self, x):
        self.vz, self.beh, self.kal, self.o, self.n, self.id = x[:6]
        self.st = [P['st'][i] for i in P['vz'][self.vz]]
        self.a, self.d, t, b = [0], [0], 0, P['pr'][self.beh]
        for i in range(0, len(b), 2):
            t += b[i]
            self.a.append(t)
            t += b[i + 1] if i + 1 < len(b) else 0
            self.d.append(t)
        m = x[6] if len(x) > 6 else ''
        self.meno = '' if not m or m.lower() in ('nad', 'regiojet', 'leo express', 'railjet xpress') else ' '.join(w if not w.isupper() else 'expres' if w == 'EXPRES' else w.capitalize() for w in m.split())
        self.dop = P['dop'][x[7] if len(x) > 7 else 0]
        self.adresa = adresa(self.n)
        self.druh = self.n.split(' ')[0]

    def ide(self, den):
        i = (den - OD).days
        return 0 <= i < P['dni'] and bool(KAL[self.kal][i >> 3] >> (i & 7) & 1)

    def znacka(self, den):
        return f'{den:%Y%m%d}_{self.o // 60:02d}:{self.o % 60:02d}_sk-zsr_{self.id}'


JAZDY = [Jazda(x) for x in P['ja']]
VLAKY = collections.defaultdict(list)
for j in JAZDY:
    VLAKY[j.n].append(j)


def zaciatok(den):
    """Poludnie minus 12 hodin, ako v GTFS; v minutach od roku 1970"""
    return int(D.datetime.combine(den, D.time(12), TZ).timestamp()) // 60 - 720


def polnoc(den):
    """Zaciatok kalendarneho dna; v den zmeny casu je to iny okamih nez zaciatok()"""
    return int(D.datetime.combine(den, D.time(0), TZ).timestamp()) // 60


def miestny(m):
    return D.datetime.fromtimestamp(m * 60, TZ)


def hm(m):
    t = miestny(m)
    return f'{t.hour}:{t.minute:02d}'


# ---------- nahradne autobusy ----------
class Nahrada:
    def __init__(self, v):
        self.v = v
        self.usek = cesta(v['zi'], v['ki'])
        self.cisla = {re.sub(r'\D', '', x) for x in v['vlaky']}

    def plati(self, j, den):
        return re.sub(r'\D', '', j.n) in self.cisla and any(a <= str(den) <= b for a, b in self.v['dni'])

    def cast(self, j):
        """Od ktorej po ktoru zastavku vlaku ide autobus, inak None"""
        i = [k for k, (a, b) in enumerate(zip(j.st, j.st[1:])) if a in self.usek and b in self.usek]
        return (i[0], i[-1] + 1) if i else None


NAHRADY = [Nahrada(v) for v in js('web/vyluky.js', 'VYLUKY')['zoznam'] if v['nad'] and v.get('zi') and v.get('ki')]


def autobus(j, den, i, k):
    """Medzi zastavkami i a k tohto vlaku ide nahradny autobus?"""
    return any(n.plati(j, den) and (c := n.cast(j)) and c[0] <= i and k <= c[1] for n in NAHRADY)


# ---------- odchody a prichody ----------
def tabule(den):
    """Vsetky odchody a prichody v jeden den: stanica -> [(cas, jazda, ina stanica, znacka, autobus)]"""
    od, po = polnoc(den), polnoc(den + D.timedelta(1))
    odch, prich = collections.defaultdict(list), collections.defaultdict(list)
    for d in (den - D.timedelta(1), den):
        z = zaciatok(d)
        for j in JAZDY:
            if not j.ide(d):
                continue
            zn, n = j.znacka(d), len(j.st) - 1
            for i, s in enumerate(j.st):
                if s not in STANICE:
                    continue
                if i < n and od <= z + j.o + j.d[i] < po:
                    odch[s].append((z + j.o + j.d[i], j, j.st[-1], zn, autobus(j, d, i, i + 1)))
                if i and od <= z + j.o + j.a[i] < po:
                    prich[s].append((z + j.o + j.a[i], j, j.st[0], zn, autobus(j, d, i - 1, i)))
    for x in (odch, prich):
        for v in x.values():
            v.sort(key=lambda r: (r[0], r[1].n))
    return odch, prich


def riadok(r):
    t, j, kam, zn, bus = r
    nf = '' if j.druh.upper() in DIALKOVE else ' rel="nofollow"'
    return f'<li data-t="{t}" data-i="{zn}"><a class="riadok" href="../../vlaky/{j.adresa}/"{nf}><b>{hm(t)}</b><span>{E(KR[kam])}<small>{E(j.n)}{" " + E(j.meno) if j.meno else ""}{", náhradný autobus" if bus else ""}</small></span><span class="m"></span></a></li>'


def priame(den):
    """Kam sa da dostat bez prestupu v jeden den: z -> do -> [(odchod, trvanie)]"""
    od, po = polnoc(den), polnoc(den + D.timedelta(1))
    o = collections.defaultdict(lambda: collections.defaultdict(list))
    for d in (den - D.timedelta(1), den):
        z = zaciatok(d)
        for j in JAZDY:
            if j.ide(d):
                for i, a in enumerate(j.st):
                    if a in STANICE and od <= z + j.o + j.d[i] < po:
                        for k in range(i + 1, len(j.st)):
                            if j.st[k] != a:
                                o[a][j.st[k]].append((z + j.o + j.d[i], j.a[k] - j.d[i]))
    return o


def prvy_posledny(casy):
    """Den cestujuceho sa zacina o tretej rano, vlak o 0:20 je este posledny vcerajsi"""
    v = sorted(casy, key=lambda m: (miestny(m).hour * 60 + miestny(m).minute - 180) % 1440)
    return hm(v[0]), hm(v[-1])


# okresne mesta a velke mesta za hranicami, v prehladoch idu pred uzlami, kde sa len prestupuje
MESTA = set('''Bánovce n.Bebravou|Banská Bystrica|Banská Štiavnica|Bardejov|Bratislava hl.st.|Bratislava-Petržalka|Brezno|Bytča|Čadca|Detva|Dolný Kubín|Dunajská Streda|Galanta|Gelnica|Hlohovec|Humenné|Ilava|Kežmarok
Komárno|Košice|Kysucké Nové Mesto|Levice|Liptovský Mikuláš|Lučenec|Malacky|Martin|Medzilaborce|Michalovce|Myjava|Nitra|Nové Mesto n.Váhom|Nové Zámky|Partizánske|Pezinok|Piešťany|Poltár|Poprad-Tatry
Považská Bystrica|Prešov|Prievidza|Púchov|Rimavská Sobota|Rožňava|Ružomberok|Sabinov|Senec|Senica|Skalica na Slovensku|Snina|Spišská Nová Ves|Stará Ľubovňa|Šaľa|Topoľčany|Trebišov|Trenčín|Trnava|Turčianske Teplice
Tvrdošín|Vranov n.Topľou|Zlaté Moravce|Zvolen osob.st.|Žarnovica|Žiar n.Hronom|Žilina|Štrbské Pleso|Praha hl.n.|Brno hl.n.|Ostrava hl.n.|Wien Hbf|Budapest-Nyugati pu|Berlin Hbf (tief)'''.replace('\n', '|').split('|'))
mesto = lambda i: KOD[i][1] in MESTA


# ---------- dni, v ktore vlak jazdi ----------
class Dni:
    """Slovny opis dni jazdy. Pracovne dni sa beru z poriadku: su to dni, v ktore jazdia vlaky "iba v pracovne dni"."""
    def __init__(self, dnes):
        self.vsetky = [dnes + D.timedelta(i) for i in range(max(0, (OD + D.timedelta(P['dni']) - dnes).days))]
        poc = collections.Counter(j.kal for j in JAZDY)
        mn = {k: frozenset(d for d in self.vsetky if 0 <= (i := (d - OD).days) and KAL[k][i >> 3] >> (i & 7) & 1) for k in poc}
        self.mn = mn
        iba = [k for k in mn if mn[k] and all(d.weekday() < 5 for d in mn[k])]
        self.prac = max((mn[k] for k in iba), key=len, default=frozenset())
        skola = [k for k in iba if .7 * len(self.prac) < len(mn[k]) < .93 * len(self.prac) and mn[k] <= self.prac]
        self.skola = mn[max(skola, key=poc.get)] if skola else frozenset()

    def text(self, m):
        f = frozenset(self.vsetky)
        if not m:
            return 'V tomto cestovnom poriadku už nejazdí.'
        a, b = min(m), max(m)
        r = frozenset(d for d in f if a <= d <= b)
        cely = len(r) > .88 * len(f)
        if not cely and len(m) <= 7:
            return f'Jazdí iba {spoj([Z.rozsah(x, y) for x, y in Z.useky([str(d) for d in m])])}.'
        kedy = '' if cely else ' '.join(([f'od {Z.den(a)}'] if a > self.vsetky[1] else []) + ([f'do {Z.den(b)}'] if b < self.vsetky[-2] else [])) + ' '
        volno = f - self.prac
        moz = [(r, 'denne'), (self.prac & r, 'v pracovné dni'), (volno & r, 'v sobotu, nedeľu a sviatok')]
        if self.skola:
            moz += [(self.skola & r, 'v pracovné dni počas školského vyučovania'), (r - self.skola, 'cez víkendy, sviatky a prázdniny'), ((self.prac - self.skola) & r, 'v pracovné dni počas prázdnin')]
        x, t = min(((len(m ^ s), t) for s, t in moz if s), key=lambda q: q[0])
        if x > .04 * len(r):
            # podla dni v tyzdni
            t = None
            podiel = [[d in m for d in r if d.weekday() == w and (d in self.prac or w > 4)] for w in range(7)]
            podiel = [sum(q) / len(q) if q else 0 for q in podiel]
            if all(q > .85 or q < .1 for q in podiel) and any(q > .85 for q in podiel):
                w = [i for i, q in enumerate(podiel) if q > .85]
                t = f'od {["pondelka", "utorka", "stredy", "štvrtka", "piatka", "soboty"][w[0]]} do {["utorka", "stredy", "štvrtka", "piatka", "soboty", "nedele"][w[-1] - 1]}' if len(w) > 2 and w[-1] - w[0] == len(w) - 1 else spoj([DNI4[i] for i in w])
                x = 1
        if not t:
            return 'Jazdí iba vo vybrané dni.'
        veta = f'{kedy}jazdí {t}' + (', výnimky bývajú okolo sviatkov' if x else '')
        return veta[0].upper() + veta[1:] + '.'


def nazov_dna(d, dnes):
    r = (d - dnes).days
    return 'dnes' if r == 0 else 'zajtra' if r == 1 else f'{DNI4[d.weekday()]} {Z.den(d)}'


# ---------- stranka stanice ----------
def stranka_stanice(i, dnes, odch, prich, prac, sobota, okolie, meta, trate):
    n, kr = MENO[i], KR[i]
    o, p = odch.get(i, []), prich.get(i, [])
    c = [f'<main>\n<section class="uvod" id="tabula" data-id="{i}">\n<h1><span id="druh">Odchody vlakov</span> <span>{E(n)}</span></h1>']
    vyl = []
    for x in [x for x in NAHRADY if any(a <= str(dnes) <= b for a, b in x.v['dni']) and i in x.usek]:
        m = (x.v.get('zast') or {}).get(i, {})
        kde = f'Autobus tu stojí na zastávke {m["z"]}.' if m.get('z') else 'Autobus tu stojí pred stanicou.' if m.get('p') else 'Autobus tu nezastaví.' if m.get('x') else (m['t'][0].upper() + m['t'][1:] + '.') if m.get('t') else ''
        sl = next((t.slug for t in trate if (q := t.zo_zssk(x.v)) and q[2]), '')
        text = f'<strong>{E(KR[x.v["zi"]])} – {E(KR[x.v["ki"]])}: náhradný autobus</strong><small>{E(kde)}</small>'
        vyl.append(f'<li><a class="riadok dva" href="../../vyluky/{sl}/"><span>{Z.BUS}{text}</span>{SIPKA}</a></li>' if sl else f'<li class="riadok dva"><span>{Z.BUS}{text}</span></li>')
    c.append('<div class="volba" role="group" aria-label="Čo chceš vidieť"><button data-druh="odchody" aria-pressed="true">Odchody</button><button data-druh="prichody" aria-pressed="false">Príchody</button></div>\n<p class="tlmene stred" id="aktual" role="status"></p>')
    for druh, v, nic in (('odchody', o, 'Dnes odtiaľto nejde žiadny vlak.'), ('prichody', p, 'Dnes sem nepríde žiadny vlak.')):
        c.append(f'<ol class="tab" id="{druh}"{" hidden" if druh == "prichody" else ""}>' + ('\n'.join(map(riadok, v)) if v else f'<li class="stred">{nic}</li>') + '</ol>')
    c.append('<script>{let n=0;for(const x of document.querySelectorAll("#odchody>[data-t]"))x.hidden=x.dataset.t*6e4<Date.now()||++n>10}</script>')
    c.append(f'<div class="akcie"><button class="tlacidlo druhe" id="dalsie" hidden>Ďalšie odchody</button><a class="tlacidlo" href="../../?od={i}" rel="nofollow">Nájsť spojenie odtiaľto</a></div>\n</section>')
    if vyl:
        c.append('<section id="vyluky"><h2>Dnes ide náhradný autobus</h2>\n<ul class="zoznam">' + '\n'.join(vyl) + '</ul></section>')
    # kam bez prestupu
    d = prac.get(i) or sobota.get(i, {})
    ciele = sorted((k for k in d if k in KOD), key=lambda k: (not mesto(k), -KOD[k][4]))[:12]
    if ciele:
        r = []
        for k in ciele:
            v = sorted(d[k])
            nazov = f'<a href="../{STANICE[k]}/">{E(KR[k])}</a>' if k in STANICE else E(KR[k])
            a, b = prvy_posledny(x[0] for x in v)
            r.append(f'<tr><td>{nazov}<small>{f"od {a} do {b}" if len(v) > 1 else "o " + a}</small></td><td class="cislo">{trva(min(x[1] for x in v))}</td><td class="cislo">{len(v)}</td></tr>')
        c.append('<section id="priame"><h2>Kam sa dostaneš bez prestupu</h2>\n<div class="tabulka priame"><table><thead><tr><th scope="col">Stanica</th><th scope="col" class="cislo">Trvá</th><th scope="col" class="cislo">Vlakov</th></tr></thead><tbody>\n' + '\n'.join(r) + '\n</tbody></table></div>\n<p class="tlmene">Priame vlaky v bežn' + ('ý pracovný deň' if prac.get(i) else 'ú sobotu') + '.</p></section>')
    c.append('</main>')
    c.append('<nav class="trate" aria-label="Stanice v okolí"><h2>Stanice v okolí</h2>\n<ul class="zoznam">\n' + '\n'.join(f'<li><a class="riadok" href="../{STANICE[k]}/"><span>{E(KR[k])}</span><small>{str(round(x)) if x >= 1 else "do 1"} km</small></a></li>' for x, k in okolie) + '\n</ul></nav>')
    pocet = len(meta['typ'].get(i, []))
    if pocet:
        a, b = prvy_posledny(x[0] for x in meta['typ'][i])
        slovo = 'odchádza' if pocet > 4 or pocet == 1 else 'odchádzajú'
        veta = f'V pracovný deň odtiaľto {slovo} {mnozne(pocet, "vlak", "vlaky", "vlakov")}, prvý o {a}, posledný o {b}.' if pocet > 1 else f'V pracovný deň odtiaľto odchádza jeden vlak o {a}.'
    else:
        veta = 'Vlaky sem jazdia iba vo vybrané dni.'
    titul = f'Odchody vlakov {n}: meškania a príchody naživo'
    popis = f'Najbližšie vlaky zo stanice {n} s meškaním naživo, príchody a priame spojenia. {veta}'
    if len(popis) > 160:
        popis = f'Najbližšie vlaky zo stanice {kr} s meškaním naživo a príchody. {veta}'
    st = KOD[i]
    graf = [{'@type': 'TrainStation', 'name': n, 'url': f'{WEB}stanice/{STANICE[i]}/', 'geo': {'@type': 'GeoCoordinates', 'latitude': st[2], 'longitude': st[3]}, 'address': {'@type': 'PostalAddress', 'addressCountry': 'SK'}}]
    hlava = SPOJ + ('' if ciele else '\n<meta name="robots" content="noindex">')  # bezne sem nic nejde
    return Z.obal(f'stanice/{STANICE[i]}/', titul, popis[:160], '\n'.join(c), '../../', meta, [('Stihnem', ''), ('Odchody vlakov', 'stanice/'), (n, f'stanice/{STANICE[i]}/')], ('stanice/', 'Všetky stanice'), PATA, 'stanice/zive.js', graf, hlava)


def najblizsie(i, kolko=8):
    v = sorted((km(KOD[i], KOD[k]), k) for k in STANICE if k != i)
    return v[:kolko]


# ---------- stranka vlaku ----------
def stranka_vlaku(n, v, dnes, dni, rovnake, meta):
    j = min(v, key=lambda j: min(dni.mn[j.kal]))  # varianta, ktora ide najskor
    prvy = min(dni.mn[j.kal])
    z, k = j.st[0], j.st[-1]
    cely = f'{n} {j.meno}'.strip()
    mn = frozenset().union(*(dni.mn[x.kal] for x in v))
    o = zaciatok(prvy) + j.o
    veta = f'Zo stanice {KR[z]}, do cieľa {KR[k]} má prísť o {hm(o + j.a[-1])}.'
    c = [f'''<main>
<section class="uvod" id="vlak">
<h1>Vlak {E(cely)} <span>{E(KR[z])} – {E(KR[k])}</span></h1>
<div class="karta stav" id="stav"><p class="hlavne">{VLAK}<strong>{"Dnes vyráža" if prvy == dnes else f"Najbližšie ide {nazov_dna(prvy, dnes)}"} o {hm(o)}</strong></p>
<p id="kde">{E(veta)}</p><p class="tlmene" id="aktual" role="status"></p></div>
<div class="akcie"><a class="tlacidlo" href="../../?kam={k}" rel="nofollow">Stihnem ho?</a></div>
</section>
<section id="trasa"><h2>Zastávky</h2>''']
    kon = dni.vsetky[-1]
    od = dnes - D.timedelta(1)
    for x in v:
        b = ''.join('1' if x.ide(od + D.timedelta(i)) else '0' for i in range((kon - od).days + 1)).rstrip('0')
        zc = zaciatok(min(dni.mn[x.kal])) + x.o
        r = []
        for i, s in enumerate(x.st):
            nz = f'<a href="../../stanice/{STANICE[s]}/">{E(KR[s])}</a>' if s in STANICE else E(KR[s])
            a, d = x.a[i], x.d[i] if i < len(x.st) - 1 else x.a[i]
            r.append(f'<li data-a="{a}" data-d="{d}"><b>{hm(zc + d)}</b><span>{nz}{f'<small class="pr">príchod {hm(zc + a)}</small>' if i and d - a > 3 else ""}</span></li>')
        c.append(f'<ol class="karta trasa" data-id="{x.id}" data-o="{x.o}" data-dni="{b}"{"" if x is j else " hidden"}>\n' + '\n'.join(r) + '</ol>')
    c.append(f'<template id="tu"><li class="tu">{VLAK}<span>Vlak je približne tu</span></li></template>')
    for x in NAHRADY:
        rozsahy = [(a, b) for a, b in x.v['dni'] if b >= str(dnes)]
        q = next((q for q in v if x.cast(q)), None)
        if rozsahy and q and re.sub(r'\D', '', n) in x.cisla:
            (a, b), u = rozsahy[0], x.cast(q)
            kedy = f'do {Z.den(b)}' if a <= str(dnes) else Z.rozsah(a, b)
            c.append(f'<p class="nad">{Z.BUS}<span>{E(KR[q.st[u[0]]])} – {E(KR[q.st[u[1]]])}: {kedy} ide náhradný autobus.</span></p>')
    c.append('</section>')
    dalsie = [d for d in sorted(mn) if d > dnes][:4]
    text = dni.text(mn)
    if 'vybrané' in text and dalsie:
        text += f' Najbližšie {spoj([Z.den(d) for d in dalsie])}.'
    c.append(f'<section id="dni"><h2>Kedy jazdí</h2>\n<p>{E(text)}</p>\n<p class="tlmene">Dopravca: {E(j.dop.rstrip("."))}.</p></section>')
    c.append('</main>')
    if rovnake:
        c.append(f'<nav class="trate" aria-label="Ďalšie vlaky na trase"><h2>Ďalšie vlaky na trase</h2>\n<ul class="zoznam">\n' + '\n'.join(f'<li><a class="riadok" href="../{x.adresa}/"{"" if x.druh.upper() in DIALKOVE else " rel=nofollow"}><span>{E(x.n)}</span><small>vyráža {hm(zaciatok(min(dni.mn[x.kal])) + x.o)}</small></a></li>' for x in rovnake) + '\n</ul></nav>')
    titul = f'Vlak {cely}: meškanie a poloha naživo, {KR[z]} – {KR[k]}'
    popis = f'Kde je práve vlak {n}, koľko mešká a kedy príde do ďalších zastávok. Ide zo stanice {KR[z]} ({hm(o)}) do stanice {KR[k]} ({hm(o + j.a[-1])}).'
    zv = lambda s: {'@type': 'TrainStation', 'name': MENO[s]}
    graf = [{'@type': 'TrainTrip', 'trainNumber': n, **({'trainName': j.meno} if j.meno else {}), 'departureStation': zv(z), 'arrivalStation': zv(k), 'departureTime': miestny(o).isoformat(), 'arrivalTime': miestny(o + j.a[-1]).isoformat(), 'provider': {'@type': 'Organization', 'name': j.dop}}]
    hlava = SPOJ + ('' if j.druh.upper() in DIALKOVE else '\n<meta name="robots" content="noindex">')
    return Z.obal(f'vlaky/{j.adresa}/', titul, popis[:160], '\n'.join(c), '../../', meta, [('Stihnem', ''), ('Kde je vlak', 'vlaky/'), (cely, f'vlaky/{j.adresa}/')], ('vlaky/', 'Všetky vlaky'), PATA, 'stanice/zive.js', graf, hlava)


# ---------- prehlady ----------
def hladanie(druh, popis, priklad):
    return f'<label class="pole"><small>{popis}</small><input id="hladaj" data-druh="{druh}" autocomplete="off" autocorrect="off" spellcheck="false" enterkeyhint="go" placeholder="{priklad}"></label>\n<ul class="zoznam" id="najdene"></ul>'


def velke(typ, kolko):
    return sorted(filter(mesto, STANICE), key=lambda i: -len(typ.get(i, [])))[:kolko]


def prehlad_stanic(meta, typ):
    v = sorted(STANICE, key=lambda i: Z.slova(MENO[i]))
    naj = velke(typ, 16)
    poc = lambda i: mnozne(len(typ.get(i, [])), 'odchod', 'odchody', 'odchodov')
    c = [f'<main>\n<section class="uvod">\n<h1>Odchody a príchody vlakov</h1>\n{hladanie("stanice", "Stanica", "Napríklad Trnava")}\n</section>']
    c.append('<section id="velke"><h2>Veľké stanice</h2>\n<ul class="zoznam">\n' + '\n'.join(f'<li><a class="riadok" href="{STANICE[i]}/"><span>{E(KR[i])}</span><small>{poc(i)}</small></a></li>' for i in naj) + '</ul>\n<p class="tlmene">Počet odchodov v bežný pracovný deň.</p></section>')
    po = {}
    for i in v:
        po.setdefault(unicodedata.normalize('NFD', MENO[i])[0].upper(), []).append(i)
    c.append('<section id="vsetky"><h2>Všetky stanice</h2>\n<div class="zoznam">' + '\n'.join(f'<details><summary class="riadok"><span>{x}</span><small>{len(q)}{SIPKA}</small></summary>\n<ul class="odkazy">' + ''.join(f'<li><a href="{STANICE[i]}/">{E(KR[i])}</a></li>' for i in q) + '</ul></details>' for x, q in po.items()) + '</div></section>\n</main>')
    return Z.obal('stanice/', 'Odchody a príchody vlakov zo všetkých staníc naživo', f'Tabuľa odchodov a príchodov s meškaním naživo pre {len(STANICE)} slovenských staníc. Vyber stanicu a uvidíš najbližšie vlaky.', '\n'.join(c), '../', meta, [('Stihnem', ''), ('Odchody vlakov', 'stanice/')], pata=PATA, skript='stanice/zive.js')


def prehlad_vlakov(meta, vlaky, dni):
    trasy = collections.defaultdict(list)
    for n, v in vlaky.items():
        j = min(v, key=lambda j: min(dni.mn[j.kal]))
        if j.druh.upper() in DIALKOVE:
            a, b = sorted((j.st[0], j.st[-1]), key=lambda i: Z.slova(MENO[i]))
            trasy[a, b].append(j)
    c = [f'<main>\n<section class="uvod">\n<h1>Kde je vlak?</h1>\n{hladanie("vlaky", "Číslo vlaku", "Napríklad 614")}\n<p>Nájdi svoj vlak a uvidíš, kde práve je, koľko mešká a kedy príde do ďalších zastávok.</p>\n</section>']
    c.append('<section id="dialkove"><h2>Rýchliky a expresy podľa trasy</h2>')
    for (a, b), v in sorted(trasy.items(), key=lambda x: (-len(x[1]), Z.slova(MENO[x[0][0]]))):
        v.sort(key=lambda j: (j.druh, int(re.sub(r'\D', '', j.n))))
        c.append(f'<h3>{E(KR[a])} – {E(KR[b])}</h3>\n<div class="stitky">' + ''.join(f'<a class="stitok" href="{j.adresa}/">{E(j.n)}</a>' for j in v) + '</div>')
    c.append('</section>\n</main>')
    return Z.obal('vlaky/', 'Kde je vlak? Poloha a meškanie vlaku podľa čísla', 'Zadaj číslo vlaku a uvidíš, kde práve je, koľko mešká a kedy príde do ďalších zastávok. Rýchliky, expresy aj osobné vlaky na Slovensku.', '\n'.join(c), '../', meta, [('Stihnem', ''), ('Kde je vlak', 'vlaky/')], pata=PATA, skript='stanice/zive.js')


# Meskania celej siete sluzba naraz nedava, preto sa pyta na prichody do uzlov, cez ktore ide vacsina rychlikov
UZLY = ['Bratislava hl.st.', 'Žilina', 'Košice', 'Leopoldov', 'Zvolen osob.st.', 'Poprad-Tatry', 'Nové Zámky', 'Púchov']


def stranka_meskani(meta, typ):
    u = [Z.PODLA[n] for n in UZLY]
    naj = velke(typ, 12)
    c = f'''<main>
<section class="uvod" id="meskania" data-stanice="{' '.join(u)}">
<h1>Meškania vlakov <span>práve teraz</span></h1>
{hladanie("vlaky", "Číslo tvojho vlaku", "Napríklad 614")}
<p class="tlmene stred" id="aktual" role="status"></p>
<ol class="tab" id="meskaju"></ol>
<p class="tlmene">Zoznam ukazuje vlaky s meškaním aspoň 3 minúty, ktoré čoskoro prídu do niektorej z týchto staníc: {E(spoj([KR[i] for i in u]))}. Iný vlak nájdeš podľa čísla alebo na tabuli stanice.</p>
</section>
<section id="velke"><h2>Meškania podľa stanice</h2>
<ul class="zoznam">
''' + '\n'.join(f'<li><a class="riadok" href="../stanice/{STANICE[i]}/"><span>{E(KR[i])}</span>{SIPKA}</a></li>' for i in naj) + '''</ul>
<p><a href="../stanice/">Všetky stanice</a></p></section>
</main>'''
    return Z.obal('meskania/', 'Meškanie vlakov dnes: ktoré vlaky práve meškajú', 'Aktuálne meškania vlakov na Slovensku. Nájdi svoj vlak podľa čísla a uvidíš, kde práve je a kedy príde do tvojej stanice.', c, '../', meta, [('Stihnem', ''), ('Meškania vlakov', 'meskania/')], pata=PATA, skript='stanice/zive.js')


def zloz(dnes, von=Z.VON):
    dnes = D.date.fromisoformat(dnes) if isinstance(dnes, str) else dnes
    Z.ROK = (dnes + D.timedelta(14)).year
    trate = [Z.Trat(t) for t in json.load(open('stranky/trate.json', encoding='utf-8'))]
    dni = Dni(dnes)
    skript = open('stranky/web/zive.js', encoding='utf-8').read()
    css = open(f'{von}/vyluky/styl.css', encoding='utf-8').read()
    meta = {'dnes': str(dnes), 'verzia': hashlib.sha256((css + skript + open('styl/zrno.js', encoding='utf-8').read()).encode()).hexdigest()[:8]}
    for x in ('stanice', 'vlaky', 'meskania'):
        shutil.rmtree(f'{von}/{x}', ignore_errors=True)
        os.makedirs(f'{von}/{x}')
    open(f'{von}/stanice/zive.js', 'w', encoding='utf-8').write(skript)
    # mena a nahradne autobusy, ked si stranka dorata dalsie vlaky sama z poriadok.js
    J = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
    vlaky = {n: q for n, v in VLAKY.items() if (q := [j for j in v if dni.mn[j.kal]])}
    open(f'{von}/stanice/data.js', 'w', encoding='utf-8').write(f'window.MENA={J(KR)};\nwindow.DLHE={J({n: v[0].meno for n, v in vlaky.items() if v[0].meno})};\nwindow.NAHRADY={J([[sorted(x.cisla), x.v["dni"], x.usek] for x in NAHRADY])};\n')
    open(f'{von}/vlaky/zoznam.js', 'w', encoding='utf-8').write('window.VLAKY=' + J([[n, KR[v[0].st[0]], KR[v[0].st[-1]]] for n, v in sorted(vlaky.items(), key=lambda x: int(re.sub(r'\D', '', x[0])))]) + ';\n')
    zmeny = json.load(open('stranky/zmeny.json', encoding='utf-8')) if os.path.exists('stranky/zmeny.json') else {}
    adresy = []

    def uloz(a, obsah, h):
        """Datum zmeny pre mapu stranok sa posunie, iba ked sa zmeni cestovny poriadok, nie kazdy den"""
        x = hashlib.sha256(J(obsah).encode()).hexdigest()[:12]
        if zmeny.get(a, [''])[0] != x:
            zmeny[a] = [x, str(dnes)]
        meta['zmena'] = zmeny[a][1]
        os.makedirs(f'{von}/{a}', exist_ok=True)
        t = h()
        open(f'{von}/{a}index.html', 'w', encoding='utf-8').write(t)
        if 'content="noindex"' not in t:
            adresy.append((a, zmeny[a][1]))
        else:
            del zmeny[a]
    # bezny pracovny den a sobota
    W0 = doprava.najblizsi(dnes + D.timedelta(1), 2)
    S0 = doprava.najblizsi(dnes + D.timedelta(1), 5)
    odch, prich = tabule(dnes)
    typ, _ = tabule(W0)
    meta['typ'] = typ
    prac, sobota = priame(W0), priame(S0)
    zhrn = lambda v: [[hm(t), j.n, k] for t, j, k, _, _ in v]
    uloz('meskania/', UZLY, lambda: stranka_meskani(meta, typ))
    uloz('stanice/', sorted(STANICE.values()), lambda: prehlad_stanic(meta, typ))
    for i, a in STANICE.items():
        uloz(f'stanice/{a}/', [MENO[i], zhrn(typ.get(i, []))], lambda: stranka_stanice(i, dnes, odch, prich, prac, sobota, najblizsie(i), meta, trate))
    uloz('vlaky/', sorted(vlaky), lambda: prehlad_vlakov(meta, vlaky, dni))
    trasy = collections.defaultdict(list)
    for v in vlaky.values():
        j = min(v, key=lambda j: min(dni.mn[j.kal]))
        trasy[j.st[0], j.st[-1], j.druh.upper() in DIALKOVE].append(j)
    for n, v in vlaky.items():
        j = min(v, key=lambda j: min(dni.mn[j.kal]))
        rad = sorted(trasy[j.st[0], j.st[-1], j.druh.upper() in DIALKOVE], key=lambda x: x.o)
        q = next(i for i, x in enumerate(rad) if x is j)
        rovnake = [x for x in rad[max(0, min(q - 4, len(rad) - 9)):][:9] if x is not j]
        uloz(f'vlaky/{j.adresa}/', [[x.id, x.o, x.st, x.a, x.d] for x in v], lambda: stranka_vlaku(n, v, dnes, dni, rovnake, meta))
    s = open(f'{von}/sitemap.xml', encoding='utf-8').read()
    s = re.sub(r'<url><loc>[^<]*/(?:stanice|vlaky|meskania)/.*?</url>\n', '', s)
    open(f'{von}/sitemap.xml', 'w', encoding='utf-8').write(s.replace('</urlset>', ''.join(f'<url><loc>{WEB}{a}</loc><lastmod>{z}</lastmod></url>\n' for a, z in adresy) + '</urlset>'))
    if von == Z.VON:
        zive = {a for a, _ in adresy}
        for k in [k for k in zmeny if re.match(r'(stanice|vlaky|meskania)/', k) and k not in zive]:
            del zmeny[k]
        json.dump(zmeny, open('stranky/zmeny.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    print('tabule', len(STANICE), 'stanic,', len(vlaky), 'vlakov,', len(adresy), 'v mape stranok')


if __name__ == '__main__':
    zloz(sys.argv[1] if len(sys.argv) > 1 else str(D.datetime.now(TZ).date()))
