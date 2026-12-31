# Stranky o vylukach do docs/vyluky z dat v stranky/ a web/. Spusta sa po web.py a kazdy den na GitHube.
# Pouzitie: python3 stranky.py [2027-01-17]   (datum iba na skusky)
import datetime as D, hashlib, heapq, html, json, os, re, shutil, sys, time
from math import asin, cos, radians, sin, sqrt
from vyluky import Stanice, nacitaj_stanice, slova

WEB = open('domena.txt', encoding='utf-8').read().strip()
VON = 'docs'
E = html.escape
NB = '\u00a0'
MES1 = 'január február marec apríl máj jún júl august september október november december'.split()
MES2 = 'januára februára marca apríla mája júna júla augusta septembra októbra novembra decembra'.split()
MES6 = 'januári februári marci apríli máji júni júli auguste septembri októbri novembri decembri'.split()
DNI = 'pondelok utorok streda štvrtok piatok sobota nedeľa'.split()
DNI4 = ['v pondelok', 'v utorok', 'v stredu', 'vo štvrtok', 'v piatok', 'v sobotu', 'v nedeľu']
BUS = '<svg class="ik" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 16.5V7a2 2 0 0 1 2-2h12.5A3.5 3.5 0 0 1 21 8.5v8zM3 11h18M9 5v6M15 5v6"/><circle cx="7.5" cy="17.5" r="1.8"/><circle cx="16.5" cy="17.5" r="1.8"/></svg>'


# ---------- data ----------
def js(subor, meno):
    s = open(subor, encoding='utf-8').read()
    return json.loads(re.search(r'window\.' + meno + r'=(.*?);\n', s, re.S)[1])


S = Stanice(nacitaj_stanice())
KOD = {s[0]: s for s in S.zoznam}
PODLA = {s[1]: s[0] for s in reversed(S.zoznam)}
TRATE = json.loads(re.sub(r'([{,])(\d+):', r'\1"\2":', re.search(r'window\.TRATE=(\{.*?\});', open('web/stanice.js', encoding='utf-8').read(), re.S)[1]))


def km(a, b):
    q = sin(radians(b[2] - a[2]) / 2) ** 2 + cos(radians(a[2])) * cos(radians(b[2])) * sin(radians(b[3] - a[3]) / 2) ** 2
    return 12742 * asin(sqrt(q))


SUSEDIA = {s[0]: [] for s in S.zoznam}
for x, v in TRATE.items():
    for y in v:
        a, b = S.zoznam[int(x)], S.zoznam[y]
        w = max(.05, km(a, b)) ** 1.25  # rovnako ako v appke: kratke useky pred rychlikovym skokom
        SUSEDIA[a[0]].append((b[0], w))
        SUSEDIA[b[0]].append((a[0], w))


def cesta(a, b):
    d, z, h, hot = {a: 0}, {}, [(0, a)], set()
    while h:
        x, u = heapq.heappop(h)
        if u in hot:
            continue
        hot.add(u)
        if u == b:
            break
        for v, w in SUSEDIA[u]:
            if x + w < d.get(v, 1e18):
                d[v], z[v] = x + w, u
                heapq.heappush(h, (x + w, v))
    if b not in d:
        return []
    p = [b]
    while p[0] != a:
        p.insert(0, z[p[0]])
    return p


def cele(n):
    """Holíč n.Moravou -> Holíč nad Moravou"""
    for a, b in ((r'\bhl\. ?n\.$', 'hlavní nádraží'), (r'\bn\.Rim\.-', 'nad Rimavicou-'), (r'\bn\.L\.', 'nad Labem '), (r'\bn\.Mor\.-', 'nad Moravou-'), (r'\bp\.Sv\.', 'pod Svatým '), (r'\bn\. ?', 'nad '), (r'\bp\. ?', 'pod '), (r'\bb\. ?', 'bei '),  (r'\bhl\. ?st\.', 'hlavná stanica'), (r'\bosob\. ?st\.', 'osobná stanica'), (r'\bN\. ?Mesto', 'Nové Mesto'), (r'\bN\. ?Ves', 'Nová Ves'),
                 (r'\bpredm\.', 'predmestie'), (r'\bzast\.', 'zastávka'), (r'^Wien Hbf$', 'Viedeň'), (r'\bz\.(?=$| \()', 'zastávka'), (r'\bnákl\. ?st\.', 'nákladná stanica'), (r'Spiš\.', 'Spišská '), (r'Bohuslav\.$', 'Bohuslavice'), (r' Jas\.$', ' Jaskyňa'),
                 (r'Uh\.Hrad\.', 'Uherského Hradiště'), (r'Č\.Těš\.', 'Českého Těšína'), (r'-zariečie', '-Záriečie')):
        n = re.sub(a, b, n)
    return n


def adresa(n):
    """Nové Mesto nad Váhom -> nove-mesto-nad-vahom"""
    return '-'.join(slova(n))


def kratko(n):
    return n.replace('hlavná stanica', f'hl.{NB}st.').replace('osobná stanica', f'os.{NB}st.').replace('hlavní nádraží', f'hl.{NB}n.').replace(' na Slovensku', '')


# ---------- cestina datumov ----------
def d_(x):
    return D.date.fromisoformat(x)


def den(x, rok=False):
    x = d_(x) if isinstance(x, str) else x
    return f'{x.day}.{NB}{MES2[x.month - 1]}' + (f'{NB}{x.year}' if rok or x.year != ROK else '')


def spoj(c):
    return ' a '.join([', '.join(c[:-1]), c[-1]]) if len(c) > 1 else c[0]


def useky(dni):
    o = []
    for x in sorted(dni):
        if o and (d_(x) - d_(o[-1][1])).days == 1:
            o[-1][1] = x
        else:
            o.append([x, x])
    return o


def rozsah(a, b):
    x, y = d_(a), d_(b)
    if a == b:
        return den(x)
    if (x.year, x.month) == (y.year, y.month):
        return f'{x.day}.{NB}– {den(y)}'
    return f'{den(x)} – {den(y)}'


def dni_text(dni, od='', velke=True):
    """streda 20. januára; sobota 23. a nedeľa 24. januára; 9. – 31. januára"""
    dni = sorted(d for d in dni if d >= od)
    u, mesiace = useky(dni), {d[:7] for d in dni}
    if len(dni) <= 4 and len(mesiace) == 1 and not (len(u) == 1 and len(dni) > 2):
        c = [f'{DNI[d_(x).weekday()]}{NB}{d_(x).day}.' for x in dni]
        return spoj(c) + den(dni[-1])[len(str(d_(dni[-1]).day)) + 1:]
    if len(mesiace) == 1:
        return dni_kratko(dni)
    return spoj([rozsah(a, b) for a, b in u])


def dni_kratko(dni):
    """18. a 19. januára (jeden mesiac)"""
    c = [f'{d_(a).day}.' if a == b else f'{d_(a).day}.{NB}– {d_(b).day}.' for a, b in useky(dni)]
    return spoj(c) + den(dni[-1])[len(str(d_(dni[-1]).day)) + 1:]


def terminy_text(p, dnes):
    t = [x for x in p['terminy'] if x[1] >= dnes]
    if p['presne']:
        if t[0][0] < dnes:
            return 'do ' + den(t[0][1]) + (' a ' + spoj([rozsah(*x) for x in t[1:]]) if t[1:] else '')
        if len({x[0][:7] for x in t} | {x[1][:7] for x in t}) == 1 and len(t) > 1:
            return spoj([f'{d_(a).day}.{NB}– {d_(b).day}.' for a, b in t]) + NB + MES2[d_(t[0][0]).month - 1]
        return spoj([rozsah(*x) for x in t])
    a, b = d_(t[0][0]).month, d_(t[-1][1]).month
    return MES1[a - 1] if a == b else f'{MES1[a - 1]} a {MES1[b - 1]}' if b - a == 1 else f'{MES1[a - 1]} až {MES1[b - 1]}'


def cas(t):
    return t[1:] if t[0] == '0' else t


def casy(od, do):
    return '' if od <= '00:05' and do >= '23:55' else f'{cas(od)} – {cas(do)}'


def trva(m):
    return f'{m} min' if m < 60 else f'{m // 60} h' + (f' {m % 60} min' if m % 60 else '')


def trva_od(a, b):
    return trva(a) if a == b else f'{a} až {b} min' if b < 60 else f'{trva(a)} až {trva(b)}'


# ---------- trat ----------
class Trat:
    def __init__(self, t):
        self.__dict__.update(t)
        self.cesty = []
        for c in t['trasa']:
            p = []
            for a, b in zip(c, c[1:]):
                k = cesta(PODLA[a], PODLA[b])
                assert k, f'{a} – {b}: neznama cesta'
                p += k[1:] if p else k
            self.cesty.append(p)
        self.hrany = {frozenset(x) for p in self.cesty for x in zip(p, p[1:])}
        self.navyse = {PODLA[n] for n in t.get('navyse', [])}
        self.kody = {k for p in self.cesty for k in p} | self.navyse

    def poradie(self, k):
        for p in self.cesty:
            if k in p:
                return p.index(k)
        return self.poradie(min(self.cesty[0], key=lambda x: km(KOD[x], KOD[k])))

    def koniec(self, kod, meno, druhy):
        """Kod stanice na trati; odbocky pri Bratislave cestujuci nepozna, nahradi ich stanica za nimi."""
        if kod in self.kody:
            return kod
        n = ' '.join(slova(meno))
        kand = ['Bratislava-Vajnory', 'Bratislava hl.st.'] if n == 'odb mociar' else ['Bratislava-Vinohrady'] if n == 'odb vinohrady' and PODLA['Bratislava-Rača'] in self.kody else []
        if 'odb' in n and not (n == 'odb mociar' and PODLA['Bratislava-Vajnory'] in self.kody or n == 'odb vinohrady'):
            return None
        return next((PODLA[x] for x in kand if PODLA[x] in self.kody and PODLA[x] != druhy), None)

    def miesto(self, p):
        """Usek alebo stanica na tejto trati v smere trate, inak None"""
        if not p['b']:
            return (p['ai'], None) if p['ai'] in self.kody else None
        a = self.koniec(p['ai'], p['a'], p['bi'])
        b = self.koniec(p['bi'], p['b'], a)
        if not a or not b or a == b:
            return None
        return tuple(sorted((a, b), key=self.poradie))

    def zo_zssk(self, v):
        """Aka cast trate je vo vyluke zo zoznamu ZSSK: (od, kam, cela)"""
        if not v.get('zi') or not v.get('ki'):
            return None
        c = cesta(v['zi'], v['ki'])
        h = {frozenset(x) for x in zip(c, c[1:])} & self.hrany
        if not h:
            return None
        k = sorted({x for y in h for x in y}, key=self.poradie)
        return k[0], k[-1], any(h >= {frozenset(x) for x in zip(p, p[1:])} for p in self.cesty)


def usek_text(a, b):
    return kratko(cele(KOD[a][1])) + (' – ' + kratko(cele(KOD[b][1])) if b else '')


# ---------- co sa na trati deje ----------
def zssk_trate(t, vyluky, dnes):
    o = []
    for v in vyluky:
        m = t.zo_zssk(v)
        if m and v['dni'][-1][1] >= dnes:
            o.append({**v, 'a': m[0], 'b': m[1], 'cela': m[2], 'dnes': any(x <= dnes <= y for x, y in v['dni'])})
    return o


def prace_trate(t, plan, zssk, dnes):
    """Najblizsie prace z tyzdenneho a mesacneho planu, rovnake spojene do jednej karty."""
    spolu, stanice = {}, {}
    for p in plan['prace']:
        m = t.miesto(p)
        dni = [d for d in p['dni'] if d >= dnes]
        if not m or not dni or (p['do'] <= '04:30' and not p['nad']):  # v noci vlaky nejazdia
            continue
        if not m[1]:
            stanice.setdefault((m[0], p['co'] == 'oprava nástupišťa', p['nad']), set()).update(dni)
            continue
        # kde uz jazdi autobus alebo to ZSSK zverejnila sama, tam plan nic noveho nehovori
        dni = [d for d in dni if not any(any(x <= d <= y for x, y in v['dni']) and prekryv(t, m, (v['a'], v['b'])) for v in zssk)]
        if not dni:
            continue
        k = (m, p['co'], p['od'], p['do'], p['nad'])
        q = spolu.setdefault(k, {'a': m[0], 'b': m[1], 'co': p['co'], 'od': p['od'], 'do': p['do'], 'nad': p['nad'], 'dni': set(), 'k': set()})
        q['dni'].update(dni)
        q['k'].add(p['k'])
    o = sorted(({**p, 'dni': sorted(p['dni'])} for p in spolu.values()), key=lambda p: (p['dni'][0], p['od']))
    # praca v stanici sa vynecha v dnoch, ked je rovno na prilahlej trati
    drobne = {}
    for (kod, nastupiste, nad), dni in stanice.items():
        dni = {d for d in dni if not any(d in p['dni'] and kod in (p['a'], p['b']) for p in o)}
        if dni and not nastupiste:
            drobne.setdefault(kod, set()).update(dni)
    return o, {k: sorted(v) for k, v in sorted(drobne.items(), key=lambda x: (min(x[1]), x[0]))}


def prekryv(t, x, y):
    (a, b), (c, d) = [sorted(map(t.poradie, z)) for z in (x, y)]
    return a < d and c < b


def rok_trate(t, plan, zssk, dnes):
    # prace v stanici iba ked trvaju nepretrzite, denne vyluky jednej kolaje v stanici cestujuci nezbada
    vyber = []
    for p in plan['rok']:
        m = t.miesto(p)
        if m and p['terminy'][-1][1] >= dnes and (m[1] or p['nad'] or p['nepretrzite']):
            vyber.append((m, p))
    # Zarnovica 1. - 30. aprila, 1. - 31. maja: na seba nadvazujuce etapy su jedna praca
    nadviazane = []
    for m, p in sorted(vyber, key=lambda x: x[1]['terminy'][0][0]):
        q = next((q for n, q in nadviazane if n == m and q['co'] == p['co'] and q['nad'] == p['nad'] and q['presne'] and p['presne'] and len(q['terminy']) == len(p['terminy']) == 1
                  and (d_(p['terminy'][0][0]) - d_(q['terminy'][0][1])).days == 1), None)
        if q:
            q['terminy'] = [[q['terminy'][0][0], p['terminy'][0][1]]]
        else:
            nadviazane.append((m, {**p}))
    spolu = {}
    for m, p in nadviazane:
        k = (m, terminy_text(p, dnes), p['nad'])
        if m[1] and p['nad'] and any(v['nad'] and v['dni'][-1][1] >= p['terminy'][-1][1] and prekryv(t, m, (v['a'], v['b'])) for v in zssk):
            continue
        q = spolu.setdefault(k, {**p, 'a': m[0], 'b': m[1], 'kedy': k[1], 'veci': []})
        if p['co'] not in q['veci']:
            q['veci'].append(p['co'])
    return sorted(spolu.values(), key=lambda p: (max(p['terminy'][0][0], dnes), p['terminy'][-1][1]))


# ---------- kusky stranky ----------
def karta_prace(p, dnes):
    kol = p['k'] - {''}
    pozn = 'Zatvorená má byť jedna z dvoch koľají.' if kol and all(re.fullmatch(r'[12]', x) for x in kol) and not p['nad'] else ''
    c = casy(p['od'], p['do'])
    return f'''<li class="karta praca" data-do="{p['dni'][-1]}">
<p class="kedy"><strong>{E(dni_text(p['dni'], dnes))}</strong>{f'<span>{c}</span>' if c else ''}</p>
<p>{E(usek_text(p['a'], p['b']))}</p>
{f'<p class="nad">{BUS}<strong>Má ísť náhradný autobus</strong></p>' if p['nad'] else ''}<p class="tlmene">{E(p['co'][0].upper() + p['co'][1:])}. {pozn}</p>
</li>'''


def tabulka_rok(prace, s_tratou=None):
    r = []
    for p in prace:
        nad = f'<span class="nad">{BUS}náhradný autobus</span>' if p['nad'] and not p.get('bez_znacky') else ''
        kde = E(usek_text(p['a'], p['b'])) if p.get('a') in KOD else E(p['text'])
        if s_tratou and p.get('slug'):
            kde = f'<a href="{p["slug"]}/">{kde}</a>'
        r.append(f'''<tr data-do="{p['terminy'][-1][1]}"><td>{E(p['kedy'])}</td><td>{kde}<small>{E(spoj(p['veci']))}{"" if p.get('b') or p['nad'] else " v stanici"}</small>{nad}</td></tr>''')
    return '<div class="tabulka rok"><table><thead><tr><th scope="col">Kedy</th><th scope="col">Kde</th></tr></thead><tbody>\n' + '\n'.join(r) + '\n</tbody></table></div>'


def zastavky(v):
    r = []
    kody = sorted(v['zast'], key=lambda k: cesta(v['zi'], v['ki']).index(k) if k in cesta(v['zi'], v['ki']) else 99)
    for k in kody:
        m = v['zast'][k]
        kde = 'nezastaví' if m.get('x') else f'zastávka {m["z"]}' if m.get('z') else 'pred stanicou' if m.get('p') else m.get('t', '')
        r.append(f'<tr><td>{E(kratko(cele(KOD[k][1])))}</td><td>{E(kde)}</td></tr>')
    return '<div class="tabulka"><table><thead><tr><th scope="col">Stanica</th><th scope="col">Autobus stojí</th></tr></thead><tbody>\n' + '\n'.join(r) + '\n</tbody></table></div>'


def pravidla(v):
    o = []
    if v.get('listok') == 0:
        o.append('Lístok si kúp vopred, v autobuse sa nepredáva. Kúpiš ho v appke IDeme vlakom, v e-shope ZSSK, v pokladnici a na osobný vlak aj cez SMS.')
    if v.get('bicykel') == 0:
        o.append('Bicykel autobus nevezie. Zvieratá iba v uzavretej schránke, okrem asistenčných psov.')
        o.append('Ak cestuješ na vozíku, dohodni si prepravu vopred v kontaktnom centre ZSSK na čísle 18 188.')
    return ''.join(f'<li>{E(x)}</li>' for x in o)


def smer_text(s):
    a, b = [kratko(cele(s[x][0])) for x in ('z', 'do')]
    return f'{a} → {b}'


def mnozne(n, a, b, c):
    return f'{n} {a if n == 1 else b if 2 <= n <= 4 else c}'


def male(drobne, dnes):
    if not drobne:
        return ''
    kde = [f'{usek_text(k, None)} ({dni_kratko([d for d in v if d[:7] == v[0][:7]])})' for k, v in drobne.items()]
    return f'<p class="tlmene">Menšie práce v staniciach, náhradný autobus sa neplánuje: {E(spoj(kde))}.</p>'


def odchody_nazivo(t):
    return '<p>Odchody naživo: ' + spoj([f'<a href="../../stanice/{adresa(cele(s))}/">{E(kratko(cele(s)))}</a>' for _, s in t.ciele if PODLA[s].startswith('56')]) + '</p>'


def premavka(t, dop, autobus):
    d = [{**a, **b} for a, b in zip(t.smery, dop['trate'][t.slug]['smery'])]
    if autobus:
        o = []
        for s in d:
            pr, vk = [[x[0] for x in s[k]] for k in ('praca', 'sobota')]
            ned = [x[0] for x in s['nedela']]
            r = f'<tr><td>Pracovný deň</td><td>{", ".join(pr)}</td></tr>' if pr != vk else ''
            r += f'<tr><td>{"Denne" if pr == vk == ned else "Víkend" if vk == ned else "Sobota"}</td><td>{", ".join(vk)}</td></tr>' + (f'<tr><td>Nedeľa</td><td>{", ".join(ned)}</td></tr>' if ned != vk else '')
            o.append(f'<h3>{E(smer_text(s))}</h3>\n<div class="tabulka odchody"><table><tbody>{r}</tbody></table></div>')
        tr = sorted({x[2] for s in d for x in s['praca']})
        return f'<section id="odchody"><h2>Odchody náhradného autobusu</h2>\n' + '\n'.join(o) + f'\n<p class="tlmene">Cesta trvá {trva_od(tr[0], tr[-1])}. Platí mimo sviatkov, na konkrétny deň si čas over v appke.</p>{odchody_nazivo(t)}</section>'
    r = []
    for s in d:
        p, vk = s['praca'], sorted({len(s['sobota']), len(s['nedela'])})
        if not p:
            continue
        r.append(f'<tr><td>{E(smer_text(s))}{"<small>" + E(s["cez"]) + "</small>" if s.get("cez") else ""}</td><td class="cislo">{p[0][0]}</td><td class="cislo">{p[-1][0]}</td><td class="cislo">{len(p)}{"<small>víkend " + str(vk[0]) + "</small>" if vk != [len(p)] else ""}</td></tr>')
    f = min(x[2] for x in d[0]['praca'])
    veta = f'Najrýchlejší {smer_text(d[0])} ide {trva(f)}.'
    return f'''<section id="premavka"><h2>Bežná premávka</h2>
<div class="tabulka premavka"><table><thead><tr><th scope="col">Smer</th><th scope="col" class="cislo">Prvý</th><th scope="col" class="cislo">Posledný</th><th scope="col" class="cislo">Vlakov</th></tr></thead><tbody>
{chr(10).join(r)}
</tbody></table></div>
<p class="tlmene">Priame vlaky v pracovný deň mimo sviatkov. {E(veta)}</p>
{odchody_nazivo(t)}</section>'''


def stav(t, zssk, prace, rok, plan, dnes):
    """Hlavna veta stranky: (druh, nadpis, vety)"""
    dt = f'{DNI4[d_(dnes).weekday()]} {den(dnes, True)}'
    nad = [v for v in zssk if v['dnes'] and v['nad']]
    ine = [v for v in zssk if v['dnes'] and not v['nad']]
    dnes_p = [p for p in prace if dnes in p['dni']]
    # rocny plan rozhoduje iba v dnoch, ktore tyzdenny ani mesacny nepokryva
    v_plane = any(a <= dnes <= b for a, b in plan['rozsah']['tyzdne'] + plan['rozsah']['mesiace'])
    mozno = next((p for p in rok if p['nad'] and p['presne'] and not v_plane and any(a <= dnes <= b for a, b in p['terminy'])), None)
    skoncene = next((v for v in ZDROJE if v['dni'][-1][1] < dnes and t.zo_zssk(v)), None)
    vety = []
    if STARE:
        druh, nadpis = 'pozor', 'Výluku si dnes over'
        vety.append(f'Zoznam výluk ZSSK sa nám naposledy podarilo načítať {den(STARE, True)}.')
    elif nad:
        v = max(nad, key=lambda v: (v['cela'], v['dni'][-1][1]))
        kon = next(y for x, y in v['dni'] if x <= dnes <= y)
        c = casy(v['od'], v['do'])
        if v['cela']:
            druh, nadpis = 'autobus', 'Namiesto vlakov ide autobus'
            vety.append(f'Platí {dt} a potrvá do {den(kon, True)}.' if kon != dnes else f'Platí {dt}, podľa plánu posledný deň.')
        else:
            druh, nadpis = 'autobus', 'Na časti trate ide autobus'
            vety.append(f'{usek_text(v["a"], v["b"])}, {dt}{", " + c if c else ""}. Namiesto vlakov ide náhradný autobus' + (f' do {den(kon, True)}.' if kon != dnes else '.'))
    elif any(p['nad'] for p in dnes_p):
        p = next(p for p in dnes_p if p['nad'])
        druh, nadpis = 'autobus', 'Na časti trate má ísť autobus'
        vety.append(f'{usek_text(p["a"], p["b"])}, {dt}, {casy(p["od"], p["do"]) or "celý deň"}. Je to v pláne ŽSR, zoznam ZSSK náhradný autobus na tento deň neuvádza.')
    elif mozno:
        druh, nadpis = 'pozor', 'Na časti trate môže ísť autobus'
        vety.append(f'Ročný plán ŽSR tu {mozno["kedy"]} počíta s náhradným autobusom, {usek_text(mozno["a"], mozno["b"])}. ZSSK {dt} výluku nehlási, pred cestou si to over.')
    elif skoncene:
        druh, nadpis = 'pozor', 'Výluka už mala skončiť'
        vety.append(f'Podľa {skoncene["podla"]} mala trvať do {den(skoncene["dni"][-1][1], True)}. Či vlaky už naozaj jazdia, si pred cestou over.')
    elif ine:
        druh, nadpis = 'zmena', 'Dnes platí zmena'
        for v in ine[:3]:
            c = casy(v['od'], v['do'])
            vety.append(f'{usek_text(v["a"], v["b"])}, {dt}{", " + c if c else ""}: {v["typ"][0].lower() + v["typ"][1:]}.')
    else:
        druh, nadpis = 'volno', 'Dnes bez výluky'
        vety.append(f'ZSSK {dt} na tejto trati výluku nehlási.')
        for p in dnes_p[:1]:
            vety.append(f'ŽSR má v pláne práce {usek_text(p["a"], p["b"])}, {casy(p["od"], p["do"]) or "celý deň"}, bez náhradného autobusu.')
    if not (nad and vety and any(v['cela'] for v in nad)):
        dalsie = [p for p in prace if p['dni'][-1] > dnes]
        bus = next((p for p in dalsie if p['nad']), None)
        bus_rok = next((p for p in rok if p['nad'] and p['terminy'][0][0] > dnes), None)
        if bus:
            d = [x for x in bus['dni'] if x > dnes]
            vety.append(f'Najbližší náhradný autobus: {dni_text(d)}, {usek_text(bus["a"], bus["b"])}.')
        elif dalsie:
            d = [x for x in dalsie[0]['dni'] if x > dnes]
            vety.append(f'Najbližšie práce: {dni_text(d)}, {usek_text(dalsie[0]["a"], dalsie[0]["b"])}, bez náhradného autobusu.')
        elif bus_rok:
            vety.append(f'Najbližší náhradný autobus: {bus_rok["kedy"]}, {usek_text(bus_rok["a"], bus_rok["b"])}.')
    return druh, nadpis, vety


FAJKA = '<svg class="ik" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12.5l5.5 5.5L20 6.5"/></svg>'
POZOR = '<svg class="ik" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7.5v5.5M12 16.5v.1"/></svg>'
SIPKA = '<svg class="ik" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg>'


PATA = '''<p>Neoficiálna stránka appky Stihnem, nepatrí ZSSK ani ŽSR. Mimoriadne udalosti, napríklad poruchy, tu nie sú. Dôležitú cestu si over u dopravcu.</p>
<p>Zdroje: <a href="https://www.zssk.sk/vyluky/">výluky ZSSK</a>, overené {zssk}, <a href="https://zsr.sk/sluzby-verejnosti/pre-cestujucich/plan-vyluk">plán výluk ŽSR</a>, overený {zsr}{navyse}, cestovný poriadok ŽSR cez <a href="https://transitous.org/sources/">Transitous</a>.</p>'''


def obal(adresa, titul, popis, obsah, hore, meta, omrvinky, vsetky=('vyluky/', 'Všetky výluky'), pata=None, skript='vyluky/stranka.js', graf=(), hlava=''):
    """adresa: 'vyluky/kuty-skalica/' ; hore: cesta ku korenu"""
    url, titul, popis = WEB + adresa, titul.replace(NB, ' '), popis.replace(NB, ' ')
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url, 'url': url, 'name': titul, 'description': popis, 'inLanguage': 'sk', 'dateModified': meta['zmena'], 'isPartOf': {'@type': 'WebSite', 'name': 'Stihnem', 'url': WEB}},
        {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': WEB + a} for i, (n, a) in enumerate(omrvinky)]}, *graf]}
    return f'''<!DOCTYPE html>
<html lang="sk" data-den="{meta['dnes']}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="only light"><title>{E(titul)}</title>
<meta name="description" content="{E(popis)}">
<link rel="canonical" href="{url}">{hlava}
<meta property="og:type" content="website"><meta property="og:locale" content="sk_SK"><meta property="og:site_name" content="Stihnem"><meta property="og:title" content="{E(titul)}"><meta property="og:description" content="{E(popis)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{WEB}ikona-512.png">
<meta name="theme-color" content="#D3D5D1"><link rel="icon" href="{hore}ikona-192.png"><link rel="apple-touch-icon" href="{hore}ikona-180.png">
<link rel="preload" href="{hore}vyluky/ZillaSlab_600SemiBold.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="{hore}vyluky/HankenGrotesk_500Medium.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{hore}vyluky/styl.css?{meta['verzia']}">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False, separators=(',', ':'))}</script>
</head><body>
<div class="web{" prehlad" if len(omrvinky) < 3 else ""}">
<header><a class="znacka" href="{hore}"><img src="{hore}ikona-192.png" width="34" height="34" alt="">Stihnem</a>{'' if len(omrvinky) < 3 else f'<a href="{hore}{vsetky[0]}">{vsetky[1]}</a>'}</header>
{obsah}
<footer>
{pata or PATA.format(zssk=meta['zssk'], zsr=meta['zsr'], navyse=meta.get('navyse', ''))}
</footer>
</div>
<script src="{hore}vyluky/zrno.js?{meta['verzia']}" defer></script><script src="{hore}{skript}?{meta['verzia']}" defer></script>
</body></html>
'''


def stranka_trate(t, vsetky, D_, dnes, meta):
    zssk, prace, drobne, rok, (druh, nadpis, vety) = D_[t.slug]
    ikona = {'volno': FAJKA, 'autobus': BUS}.get(druh, POZOR)
    nad = next((v for v in zssk if v['dnes'] and v['nad'] and v['cela']), None)
    h1 = f'Výluky vlakov {t.nazov}'
    c = [f'''<main>
<section class="uvod">
<h1>Výluky vlakov <span>{E(t.nazov)}</span></h1>
<div class="karta stav {druh}"><p class="hlavne">{ikona}<strong>{E(nadpis)}</strong></p>
{chr(10).join(f'<p>{E(x)}</p>' for x in vety)}
<p class="stare"{" hidden" if not STARE else ""}>Táto stránka sa dlhšie neaktualizovala. Pred cestou si výluku over <a href="https://www.zssk.sk/vyluky/">na webe ZSSK</a>.</p></div>
<div class="akcie">''']
    slovo = 'spoj' if nad else 'vlak'
    for i, (kam, st) in enumerate(t.ciele):  # odkaz ma aj vychodisko z druheho konca trate, aby appka nemusela cakat na polohu
        odkial = t.ciele[0 if i == 1 else 1][1]
        c.append(f'<a class="tlacidlo{"" if not i else " druhe"}" href="../../?kam={PODLA[st]}&amp;od={PODLA[odkial]}" rel="nofollow">Najbližší {slovo} {E(kam)}</a>')
    c.append('</div>\n</section>')
    if nad:
        c.append(premavka(t, meta['dop'], True))
    for v in [v for v in zssk if v['nad'] and v.get('zast')]:
        kedy = '' if v['cela'] and v['dnes'] else f'<p>{E(usek_text(v["a"], v["b"]))}, {E(spoj([rozsah(*x) for x in v["dni"] if x[1] >= dnes]))}{", " + casy(v["od"], v["do"]) if casy(v["od"], v["do"]) else ""}</p>'
        p = pravidla(v)
        c.append(f'<section id="zastavky"><h2>Kde autobus stojí</h2>\n{kedy}{zastavky(v)}\n{f"<ul>{p}</ul>" if p else ""}</section>')
    vediet = [x if isinstance(x, str) else x['t'] for x in getattr(t, 'vediet', []) if isinstance(x, str) or x['do'] >= dnes]
    if vediet:
        c.append('<section id="vediet"><h2>Dobré vedieť</h2>\n<ul>' + ''.join(f'<li>{E(x)}</li>' for x in vediet) + '</ul></section>')
    buduce = [v for v in zssk if not v['dnes']]
    medzery = f' {E(t.medzery)}' if getattr(t, 'medzery', '') else ''
    if prace or buduce:
        q = ['<section id="prace"><h2>Najbližšie práce na trati</h2>', '<ol class="zoznam">']
        for v in buduce:
            q.append(f'''<li class="karta praca" data-do="{v['dni'][-1][1]}"><p class="kedy"><strong>{E(spoj([rozsah(*x) for x in v['dni'] if x[1] >= dnes]))}</strong><span>{casy(v['od'], v['do'])}</span></p>
<p>{E(usek_text(v['a'], v['b']))}</p>{f'<p class="nad">{BUS}<strong>Ide náhradný autobus</strong></p>' if v['nad'] else ''}<p class="tlmene">{E(v['typ'])}. Potvrdené v zozname ZSSK, vlaky: {E(', '.join(v['vlaky'][:12]))}{' a ďalšie' if len(v['vlaky']) > 12 else ''}.</p></li>''')
        q += [karta_prace(p, dnes) for p in prace]
        q.append('</ol>')
        q.append(male(drobne, dnes))
        if prace:
            q.append(f'<p class="tlmene">Termíny sú z plánu ŽSR{" na " + MES1[d_(meta["do"]).month - 1] if d_(meta["do"]) - d_(dnes) < D.timedelta(45) else ""} a môžu sa zmeniť. Ktorých vlakov sa to dotkne, ZSSK v zozname výluk zatiaľ neuvádza.{medzery}</p>')
        c.append('\n'.join(q) + '</section>')
    elif not nad or medzery:
        veta = f'Do {den(meta["do"])} tu ŽSR neplánuje práce, ktoré by zatvorili trať.' if meta['do'] >= dnes else 'Plán ŽSR na najbližšie dni zatiaľ nemáme.'
        c.append(f'<section id="prace"><h2>{"Práce na slovenskej strane" if nad else "Najbližšie práce na trati"}</h2>\n<p>{veta}{medzery}</p>' + ('' if nad else male(drobne, dnes)) + '</section>')
    if rok:
        c.append(f'<section id="rok"><h2>Väčšie práce v roku {meta["rok"]}</h2>\n{tabulka_rok(rok)}\n<p class="tlmene">Z ročného plánu ŽSR, termíny sa ešte môžu posunúť.</p></section>')
    if not nad:
        c.append(premavka(t, meta['dop'], False))
    c.append('</main>\n' + dalsie(t, vsetky, D_, '../'))
    titul = f'{h1}: dnes a {MES1[d_(dnes).month - 1] if d_(dnes).day < 25 else MES1[d_(dnes).month % 12]} {d_(dnes).year if d_(dnes).day < 25 or d_(dnes).month < 12 else d_(dnes).year + 1}'
    popis = ' '.join([nadpis + '.'] + [re.sub(r'^ZSSK .*? výluku nehlási\.$', '', x) for x in vety]).replace('  ', ' ').strip()
    popis += ' Odchody a zastávky autobusu.' if nad else ''
    popis = popis if len(popis) <= 158 else popis[:157].rsplit(' ', 1)[0].rstrip(' ,.–') + '…'
    return obal(f'vyluky/{t.slug}/', titul, popis, '\n'.join(c), '../../', meta, [('Stihnem', ''), ('Výluky vlakov', 'vyluky/'), (t.nazov, f'vyluky/{t.slug}/')])


def kratky_stav(t, D_, dnes):
    zssk, prace, _, rok, (druh, _, _) = D_[t.slug]
    if druh == 'autobus':
        return 'dnes autobus'
    if druh == 'zmena':
        return 'dnes zmena'
    if druh == 'pozor':
        return 'over si'
    n = next((p for p in prace if p['nad']), None)
    if n:
        d = d_(n['dni'][0])
        return f'autobus {d.day}. {d.month}.'
    if prace:
        d = d_(min(x for x in prace[0]['dni'] if x >= dnes))
        return f'práce {d.day}. {d.month}.'
    return 'bez výluky'


def dalsie(t, vsetky, D_, hore):
    r = '\n'.join(f'<li><a class="riadok" href="{hore}{x.slug}/"><span>{E(x.nazov)}</span><small>{kratky_stav(x, D_, meta_dnes)}</small></a></li>' for x in vsetky if x is not t)
    return f'<nav class="trate" aria-label="Ďalšie trate"><h2>{"Ďalšie trate" if t else "Podľa trate"}</h2>\n<ul class="zoznam">\n{r}\n</ul></nav>'


def prehlad(vsetky, D_, vyluky, plan, dnes, meta):
    dt = f'{DNI4[d_(dnes).weekday()]} {den(dnes, True)}'
    dnesne = [v for v in vyluky if any(x <= dnes <= y for x, y in v['dni'])]
    stranka_pre = {}
    for t in vsetky:
        for v in dnesne:
            m = t.zo_zssk(v)
            if m and m[2]:
                stranka_pre[id(v)] = t.slug
    bus = [v for v in dnesne if v['nad']]
    ine = [v for v in dnesne if not v['nad']]

    def meno(v, k):
        s = KOD.get(v.get(k + 'i'))
        return kratko(cele(s[1])) if s else v[k]

    def riadok(v):
        c, kon = casy(v['od'], v['do']), next(y for x, y in v['dni'] if x <= dnes <= y)
        nazov = f'{meno(v, "z")} – {meno(v, "k")}'
        if v['nad']:
            info = f'náhradný autobus{", " + c if c else ""}' + (f' do {den(kon, True)}' if kon != dnes else '')
        else:
            info = f'{v["typ"][0].lower() + v["typ"][1:]}{", " + c if c else ""}' + (f' do {den(kon, True)}' if kon != dnes else '')
        vnutro = f'<span>{BUS if v["nad"] else ""}<strong>{E(nazov)}</strong><small>{E(info)}</small></span>'
        sl = stranka_pre.get(id(v))
        return f'<li><a class="riadok dva" href="{sl}/">{vnutro}{SIPKA}</a></li>' if sl else f'<li class="riadok dva">{vnutro}</li>'
    c = [f'''<main>
<section class="uvod">
<h1>Výluky vlakov na Slovensku</h1>
<div class="karta stav {'pozor' if STARE else 'autobus' if bus else 'volno'}"><p class="hlavne">{POZOR if STARE else BUS if bus else FAJKA}<strong>{E('Výluky si dnes over' if STARE else 'Dnes ide náhradný autobus ' + ('na jednej trati' if len(bus) == 1 else f'na {len(bus)} tratiach') if bus else 'Dnes bez náhradných autobusov')}</strong></p>
<p>{E(f'Zoznam výluk ZSSK sa nám naposledy podarilo načítať {den(STARE, True)}.' if STARE else f'Stav {dt}, ako ho hlásia ZSSK a České dráhy.')}</p>
<p class="stare"{" hidden" if not STARE else ""}>Táto stránka sa dlhšie neaktualizovala. Pred cestou si výluku over <a href="https://www.zssk.sk/vyluky/">na webe ZSSK</a>.</p></div>
<div class="akcie"><a class="tlacidlo" href="../" rel="nofollow">Nájsť najbližší vlak</a></div>
</section>''']
    if bus and not STARE:
        c.append('<section id="dnes"><h2>Kde dnes ide autobus</h2>\n<ul class="zoznam">' + '\n'.join(map(riadok, bus)) + '</ul></section>')
    if ine and not STARE:
        c.append('<section id="zmeny"><h2>Iné zmeny dnes</h2>\n<ul class="zoznam">' + '\n'.join(map(riadok, ine)) + '</ul></section>')
    # najblizsie nahradne autobusy z planu ZSR, cele Slovensko
    q = []
    trat_pre = lambda p: next((t for t in vsetky if t.miesto(p)), None)
    zssk_nad = [v for v in vyluky if v['nad'] and v.get('zi') and v.get('ki')]

    def uz_autobus(p, d):
        for v in zssk_nad:
            if any(x <= d <= y for x, y in v['dni']):
                w = cesta(v['zi'], v['ki'])
                if p['ai'] in w and p['bi'] in w:
                    return True
        return False
    for p in plan['prace']:
        dni = [d for d in p['dni'] if d >= dnes and not uz_autobus(p, d)]
        if p['nad'] and dni:
            t = trat_pre(p)
            nazov = E(f'{nazov_konca(p, "a")} – {nazov_konca(p, "b")}')
            q.append((dni[0], f'''<li class="karta praca" data-do="{dni[-1]}"><p class="kedy"><strong>{E(dni_text(dni, dnes))}</strong><span>{casy(p['od'], p['do'])}</span></p><p>{f'<a href="{t.slug}/">{nazov}</a>' if t else nazov}</p><p class="tlmene">{E(p['co'][0].upper() + p['co'][1:])}</p></li>'''))
    if q:
        c.append(f'<section id="najblizsie"><h2>Kde pôjde náhradný autobus</h2>\n<ol class="zoznam">' + '\n'.join(x for _, x in sorted(q, key=lambda x: x[0])) + f'</ol>\n<p class="tlmene">Z plánu ŽSR do {den(meta["do"])}. Termíny sa môžu zmeniť, presné spoje zverejňuje ZSSK.</p></section>')
    c.append(dalsie(None, vsetky, D_, ''))
    # rocny plan: iba useky s nahradnym autobusom
    rr = {}
    for p in plan['rok']:
        if not p['nad'] or p['terminy'][-1][1] < dnes or uz_autobus(p, p['terminy'][0][0]):
            continue
        text = f'{nazov_konca(p, "a")} – {nazov_konca(p, "b")}' if p['b'] else nazov_konca(p, 'a')
        k = (text, terminy_text(p, dnes))
        t = trat_pre(p)
        x = rr.setdefault(k, {'text': text, 'b': p['b'], 'kedy': k[1], 'terminy': p['terminy'], 'nad': 1, 'bez_znacky': 1, 'veci': [], 'slug': t.slug if t else ''})
        if p['co'] not in x['veci']:
            x['veci'].append(p['co'])
    rr = sorted(rr.values(), key=lambda p: (max(p['terminy'][0][0], dnes), p['terminy'][-1][1], p['text']))
    if rr:
        po = {}
        for x in rr:
            po.setdefault(max(x['terminy'][0][0], dnes)[:7], []).append(x)
        m = '\n'.join(f'<details><summary class="riadok"><span>{MES1[int(k[5:]) - 1]}{"" if int(k[:4]) == ROK else " " + k[:4]}</span><small>{mnozne(len(v), "úsek", "úseky", "úsekov")}{SIPKA}</small></summary>\n{tabulka_rok(v, True)}</details>' for k, v in po.items())
        c.append(f'<section id="rok"><h2>Náhradné autobusy v roku {meta["rok"]}</h2>\n<p>Väčšie práce, pri ktorých ŽSR počíta s náhradným autobusom, podľa mesiaca, v ktorom sa začnú.</p>\n<div class="zoznam">{m}</div>\n<p class="tlmene">Z ročného plánu ŽSR, termíny sa ešte môžu posunúť.</p></section>')
    v = next((v for v in bus if v.get('listok') == 0 and v.get('bicykel') == 0), None)
    if v:
        c.append(f'<section id="autobus"><h2>Keď ide náhradný autobus</h2>\n<ul><li>Zastávka nemusí byť pri stanici. Kde presne autobus stojí, nájdeš na stránke trate a ukáže ti to aj appka.</li>{pravidla(v)}</ul>\n<p class="tlmene">Takto to ZSSK uvádza pri výlukách Kúty – Skalica a Kúty – Brodské. Pri iných sa podmienky môžu líšiť.</p></section>')
    c.append('</main>')
    popis = '' if STARE else f'Dnes ide náhradný autobus: {spoj([meno(v, "z") + " – " + meno(v, "k") for v in bus])}. ' if bus else 'Dnes bez náhradných autobusov. '
    popis += f'Najbližšie výluky podľa trate a plán na rok {meta["rok"]}.'
    r = d_(dnes) + D.timedelta(7)
    return obal('vyluky/', f'Výluky vlakov dnes a v roku {r.year}: kde ide náhradný autobus', popis[:158], '\n'.join(c), '../', meta, [('Stihnem', ''), ('Výluky vlakov', 'vyluky/')])


def nazov_konca(p, k):
    kod = p[k + 'i']
    return kratko(cele(KOD[kod][1])) if kod else p[k]


def zloz(dnes, von=VON, cerstve=False):
    """cerstve: na skusky, akoby sa zdroje nacitali prave v tento den"""
    global ROK, meta_dnes, STARE
    ROK, meta_dnes = (d_(dnes) + D.timedelta(14)).year, dnes
    VY, plan, dop = js('web/vyluky.js', 'VYLUKY'), json.load(open('stranky/plan.json', encoding='utf-8')), json.load(open('stranky/doprava.json', encoding='utf-8'))
    vyluky = VY['zoznam']
    trate = [Trat(t) for t in json.load(open('stranky/trate.json', encoding='utf-8'))]
    if cerstve:
        VY['overene'], plan['overene'] = int(D.datetime.fromisoformat(dnes + 'T03:00:00+00:00').timestamp() * 1000), dnes
    ov = D.datetime.fromtimestamp(VY['overene'] / 1000, D.timezone.utc) + D.timedelta(hours=2 if letny(D.datetime.fromtimestamp(VY['overene'] / 1000, D.timezone.utc)) else 1)
    meta = {'dnes': dnes, 'zssk': f'{ov.day}. {ov.month}. {ov.year} o {ov.hour}:{ov.minute:02d}', 'zsr': '{2}. {1}. {0}'.format(*map(int, plan['overene'].split('-'))),
            'rok': plan['rozsah']['rok'], 'do': max(x[1] for x in plan['rozsah']['tyzdne'] + plan['rozsah']['mesiace']), 'dop': dop}
    STARE = ov.date() if (d_(dnes) - ov.date()).days >= 2 else None
    # styl a skripty
    css = '\n'.join(l for l in open('styl/zrno.css', encoding='utf-8').read().split('\n') if not l.startswith('@import'))
    css = open('styl/zrno-cisla.css', encoding='utf-8').read() + ''.join(f'@font-face{{font-family:"{t}";font-weight:{w};font-display:swap;src:url({f}.woff2) format("woff2")}}\n' for t, w, f in (('Hanken Grotesk', 500, 'HankenGrotesk_500Medium'), ('Hanken Grotesk', 600, 'HankenGrotesk_600SemiBold'), ('Zilla Slab', 600, 'ZillaSlab_600SemiBold'))) + css + open('stranky/web/stranka.css', encoding='utf-8').read()
    skript = open('stranky/web/stranka.js', encoding='utf-8').read()
    zrno = open('styl/zrno.js', encoding='utf-8').read()
    meta['verzia'] = hashlib.sha256((css + skript + zrno).encode()).hexdigest()[:8]
    P = f'{von}/vyluky'
    shutil.rmtree(P, ignore_errors=True)
    os.makedirs(P)
    open(P + '/styl.css', 'w', encoding='utf-8').write(css)
    open(P + '/stranka.js', 'w', encoding='utf-8').write(skript)
    open(P + '/zrno.js', 'w', encoding='utf-8').write(zrno)
    for f in os.listdir('stranky/web'):
        if f.endswith('.woff2'):
            shutil.copy('stranky/web/' + f, P)
    data = {}
    for t in trate:
        z = zssk_trate(t, vyluky, dnes)
        pr, dr = prace_trate(t, plan, z, dnes)
        rk = rok_trate(t, plan, z, dnes)
        data[t.slug] = (z, pr, dr, rk, stav(t, z, pr, rk, plan, dnes))
    # datum poslednej zmeny obsahu pre mapu stranok; cas overenia a dnesny datum sa nepocitaju
    zmeny = json.load(open('stranky/zmeny.json', encoding='utf-8')) if os.path.exists('stranky/zmeny.json') else {}

    def zmena(k, obsah):
        o = hashlib.sha256(json.dumps(obsah, ensure_ascii=False, sort_keys=True, default=sorted).encode()).hexdigest()[:12]
        if zmeny.get(k, [''])[0] != o:
            zmeny[k] = [o, dnes]
        return zmeny[k][1]
    adresy = []
    for t in trate:
        z, pr, dr, rk, s = data[t.slug]
        meta['zmena'] = zmena(t.slug, [z, pr, dr, rk, s[0], s[1], dop['trate'][t.slug]['smery'], getattr(t, 'vediet', [])])
        meta['navyse'] = ''.join(f', <a href="{E(v["zdroj"])}">{E(v["podla_meno"])}</a>' for v in ZDROJE if any(x.get('podla') and x['z'] == v['z'] and x['k'] == v['k'] for x in z))
        os.makedirs(f'{P}/{t.slug}')
        open(f'{P}/{t.slug}/index.html', 'w', encoding='utf-8').write(stranka_trate(t, trate, data, dnes, meta))
        adresy.append((f'vyluky/{t.slug}/', meta['zmena']))
    meta['zmena'] = zmena('', [vyluky, plan['prace'], plan['rok']])
    meta['navyse'] = ''.join(f', <a href="{E(v["zdroj"])}">{E(v["podla_meno"])}</a>' for v in ZDROJE)
    open(f'{P}/index.html', 'w', encoding='utf-8').write(prehlad(trate, data, vyluky, plan, dnes, meta))
    adresy = [('', ''), ('vyluky/', meta['zmena'])] + adresy
    open(f'{von}/sitemap.xml', 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{WEB}{a}</loc>{f"<lastmod>{z}</lastmod>" if z else ""}</url>\n' for a, z in adresy) + '</urlset>\n')
    open(f'{von}/robots.txt', 'w', encoding='utf-8').write(f'User-agent: *\nAllow: /\nSitemap: {WEB}sitemap.xml\n')
    if von == VON:
        json.dump(zmeny, open('stranky/zmeny.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    print('stranky', len(trate) + 1, 'k', dnes, {t.slug: data[t.slug][4][0] for t in trate})


def letny(u):
    """Letny cas v Europe: od poslednej nedele marca do poslednej nedele oktobra, 1:00 UTC"""
    k = lambda m: D.datetime(u.year, m, max(d for d in range(25, 32) if D.date(u.year, m, d).weekday() == 6), 1, tzinfo=D.timezone.utc)
    return k(3) <= u < k(10)


ZDROJE = [{**v, 'podla_meno': 'výluka Českých dráh'} for v in json.load(open('vyluky_ine.json', encoding='utf-8')) if v.get('podla') == 'Českých dráh']

if __name__ == '__main__':
    u = D.datetime.now(D.timezone.utc)
    zloz(sys.argv[1] if len(sys.argv) > 1 else str((u + D.timedelta(hours=2 if letny(u) else 1)).date()))
