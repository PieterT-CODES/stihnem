# Stranky stanic, vlakov a meskani: zlozi ich na rozne dni a skontroluje obsah, potom ich preklika so sluzbou z sluzba.py.
import collections, html, json, os, random, re, sys, tempfile
sys.path[:0] = [os.getcwd(), 'test']
import tabule as T, stranky as Z
from sluzba import *
from playwright.sync_api import sync_playwright
chyby = []
def ok(c, t, ticho=False):
    if not (c and ticho): print('OK ' if c else 'CHYBA', t)
    c or chyby.append(t)
text = lambda h: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<(script|style|svg|template)\b.*?</\1>|<head.*?</head>|</?(?:a|strong|b)\b[^>]*>', '', h)))).replace('\xa0', ' ')

# ---- obsah na rozne dni ----
def ocakavane(stanica, den, prichody):
    """odchody z cestovneho poriadku, nezavisle od tabule.py"""
    i = P['st'].index(stanica); v = []
    for d in (den - D.timedelta(1), den):
        for j in P['ja']:
            z = P['vz'][j[0]]
            if ide(j, d) and i in (z[1:] if prichody else z[:-1]):
                a, o = body(j); t = D.datetime.combine(d, D.time(12), TZ).astimezone(D.timezone.utc) - D.timedelta(hours=12) + D.timedelta(minutes=j[3] + (a if prichody else o)[z.index(i)])
                m = t.astimezone(TZ)
                if m.date() == den: v.append((f'{m.hour}:{m.minute:02d}', j[4]))
    return sorted(v)
random.seed(11); posledny = OD + D.timedelta(P['dni'] - 1)
for den in ('2026-12-31', '2027-01-17', '2027-03-28', '2027-07-05', '2027-10-31', str(posledny)):
    if den < str(D.date.today()): continue
    von = tempfile.mkdtemp(); Z.zloz(den, von, True); T.zloz(den, von)
    str_ = [os.path.join(a, 'index.html') for x in ('stanice', 'vlaky', 'meskania') for a, _, f in os.walk(f'{von}/{x}') if 'index.html' in f]; tituly = collections.Counter(); chybne = collections.Counter(); mapa = open(von + '/sitemap.xml', encoding='utf-8').read()
    for f in str_:
        h = open(f, encoding='utf-8').read(); t = text(h); ti = html.unescape(re.search(r'<title>(.*?)</title>', h)[1]); po = html.unescape(re.search(r'name="description" content="(.*?)"', h)[1]); a = f[len(von) + 1:-10]; tituly[ti] += 1
        for co, zle in (('zvysok kodu', re.search(r'\bNone\b|\bnan\b|undefined|[{}]|\[\]', t)), ('skratka stanice', re.search(r'\w (n|p)\.\w|hl\.st|osob\.|\bN\.[A-ZÁ-Ž]|predm\.|zast\.', t + ti)), ('H1', h.count('<h1') != 1), ('popis', not 60 <= len(po) <= 160), ('interpunkcia', re.search(r' [,;]|,,|\.\.(?!\.)|\( ', t)),
                        ('mapa stranok', ('content="noindex"' in h) == (f'{Z.WEB}{a}<' in mapa))):
            if zle: chybne[co] += 1; chybne[co] < 4 and print('   ', co, a, zle if isinstance(zle, bool) else zle[0], '|', po if co == 'popis' else ti)
        if random.random() < .06:
            for u in re.findall(r'href="((?!https?:|#)[^"?#]*)', h):
                c = os.path.normpath(os.path.join(os.path.dirname(f), u)); c = os.path.join(c, 'index.html') if u.endswith('/') else c
                if not os.path.exists(c) and not os.path.exists('docs/' + os.path.relpath(c, von)): chybne['odkaz'] += 1; print('    zly odkaz', a, u)
    ok(not chybne and len(str_) > 900, f'{den}: {len(str_)} stránok, chyby {dict(chybne)}'); ok(max(tituly.values()) == 1, f'{den}: titulky sú jedinečné {[k for k, v in tituly.items() if v > 1][:3]}')
    zl = 0
    for s in [ID['Bratislava hl.st.'], ID['Trnava'], ID['Kúty'], ID['Skalica na Slovensku']] + random.sample(sorted(T.STANICE), 25):
        h = open(f'{von}/stanice/{T.STANICE[s]}/index.html', encoding='utf-8').read()
        for druh in ('odchody', 'prichody'):
            r = re.search(rf'<ol class="tab" id="{druh}".*?</ol>', h, re.S)[0]; mam = sorted((x, html.unescape(re.match(r'[^<,]*', y)[0])) for x, y in re.findall(r'<b>([\d:]+)</b><span>[^<]*<small>([^<]*)', r)); cak = ocakavane(s, D.date.fromisoformat(den), druh == 'prichody')
            if len(mam) != len(cak) or any(m[0] != c[0] or not m[1].startswith(c[1]) for m, c in zip(mam, cak)): zl += 1; print('    ', T.MENO[s], druh, len(mam), len(cak))
    ok(not zl, f'{den}: tabule sedia s cestovným poriadkom')

# ---- v prehliadaci ----
DEN = re.search(r'data-den="([\d-]+)"', open('docs/stanice/trnava/index.html', encoding='utf-8').read())[1]
kedy = lambda t, posun=0: (D.datetime.fromisoformat(f'{DEN}T{t}').replace(tzinfo=TZ) + D.timedelta(days=posun))
PRETEKA = """()=>{const o=[];if(document.documentElement.scrollWidth>innerWidth)o.push("preteka "+document.documentElement.scrollWidth);
  for(const e of document.querySelectorAll("body *")){const c=getComputedStyle(e);if(e.checkVisibility()&&[...e.childNodes].some(n=>n.nodeType==3&&n.textContent.trim())){if(parseFloat(c.fontSize)<15)o.push("male pismo "+e.textContent.slice(0,30));if(e.scrollWidth>e.clientWidth+1&&c.display!="inline")o.push("orezane "+e.textContent.slice(0,30))}}
  for(const e of document.querySelectorAll("a.tlacidlo,a.riadok,a.stitok,button,summary,header a")){const q=e.getBoundingClientRect();if(q.height&&q.height<44)o.push("maly prvok "+e.textContent.slice(0,30))}
  return o}"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    def nova(url, sl, cas, sirka=390, posun=0, vyska=844):
        c = b.new_context(viewport={'width': sirka, 'height': vyska}, device_scale_factor=2, service_workers='block', locale='sk-SK', timezone_id='America/New_York'); c.clock.install(time=kedy(cas, posun)); web(c, sl); g = c.new_page(); g.on('pageerror', lambda e: ok(False, 'JS ' + str(e))); g.goto(W + url); g.wait_for_timeout(900); return g
    vid = lambda g, d='odchody': [x.replace('\xa0', ' ').split('\n') for x in g.locator(f'#{d}>li:visible').all_inner_texts()]
    od = D.date.fromisoformat(DEN); tt = ocakavane(ID['Trnava'], od, False); m = lambda t: int(t.split(':')[0]) * 60 + int(t.split(':')[1])
    po = [x for x in tt if m(x[0]) >= 14 * 60]; po.sort(key=lambda x: m(x[0])); pred = [x for x in tt if m(x[0]) < 14 * 60]; pred.sort(key=lambda x: m(x[0]))
    print('--- stanica'); s = Sluzba({po[0][1]: 12, po[1][1]: 0, pred[-1][1]: 14 * 60 - m(pred[-1][0]) + 5}, {po[2][1]}); g = nova('stanice/trnava/', s, '14:00:10'); v = vid(g); print('  ', v[:4])
    ok(len(v) == 10 and v[0][0] == pred[-1][0] and 'mešká' in v[0][-1], f'vlak, ktorý mal odísť a mešká, ostáva: {v[0]}'); ok(v[1][0] == po[0][0] and v[1][-1] == 'mešká 12 min' and v[2][-1] == 'ide načas' and v[3][-1] == 'zrušený', 'meškanie, načas, zrušený'); ok(s.pocet('stoptimes') == 1 and g.inner_text('#aktual') == 'Aktualizované o 14:00', 'jedna otázka na službu'); g.screenshot(path='test/s1.png', full_page=True)
    g.click('#dalsie'); g.wait_for_timeout(500); ok(len(vid(g)) == 25, 'ďalšie odchody'); s.meska[po[0][1]] = 20; g.context.clock.run_for(65000); g.wait_for_timeout(400); ok('mešká 20 min' in g.inner_text('#odchody') and s.pocet('stoptimes') == 3, f'po minúte sa obnoví {s.pocet("stoptimes")}')
    g.click('[data-druh=prichody]'); g.wait_for_timeout(500); pr = sorted((x for x in ocakavane(ID['Trnava'], od, True) if m(x[0]) >= 14 * 60 + 1), key=lambda x: m(x[0])); v = vid(g, 'prichody'); ok(g.inner_text('h1').startswith('Príchody vlakov') and g.url.endswith('#prichody') and [x[0] for x in v if ' '.join(x[2].split(' ')[:2]) not in {**s.meska, **dict.fromkeys(s.zrusene)}][:4] == [x[0] for x in pr if x[1] not in s.meska and x[1] not in s.zrusene][:4], f'príchody {[x[0] for x in v][:5]}'); ok(s.dopyty[-1][1]['arriveBy'] == 'true', 'služba dostala otázku na príchody')
    g.click('#prichody li:visible a'); g.wait_for_timeout(600); ok('/vlaky/' in g.url and g.is_visible('#stav'), 'preklik na vlak ' + g.url)
    g = nova('stanice/trnava/#prichody', Sluzba(), '14:00:10'); ok(g.is_visible('#prichody') and not g.is_visible('#odchody'), 'odkaz na príchody'); g = nova('stanice/trnava/', Sluzba(), '14:00:10'); g.click('text=Nájsť spojenie odtiaľto'); g.wait_for_timeout(900); ok(g.is_visible('#kam') and g.inner_text('#zoStanice') == 'Zo stanice Trnava', 'tlačidlo otvorí appku s východiskom')
    print('--- vecer, starsia stranka, bez siete'); g = nova('stanice/trnava/', Sluzba(), '23:20:00'); v = vid(g); z = od + D.timedelta(1); cak = sorted(ocakavane(ID['Trnava'], z, False), key=lambda x: m(x[0])); ok(len(v) == 10 and [x[0] for x in v if len(x) > 1 and x[1] == f'{z.day}. {z.month}.'] == [x[0] for x in cak][:len([x for x in v if x[1] == f'{z.day}. {z.month}.'])] and any(x[1] == f'{z.day}. {z.month}.' for x in v), f'večer aj zajtrajšie vlaky {[x[:2] for x in v][:4]}')
    g = nova('stanice/trnava/', Sluzba(), '10:00:00', posun=3); z = od + D.timedelta(3); cak = sorted((x for x in ocakavane(ID['Trnava'], z, False) if m(x[0]) >= 600), key=lambda x: m(x[0])); v = vid(g); ok([x[0] for x in v] == [x[0] for x in cak][:10] and all(not re.match(r'\d+\. \d+\.', x[1]) for x in v), f'stránka spred troch dní ukáže dnešok {[x[0] for x in v][:4]}')
    s = Sluzba(); s.kod = 500; g = nova('stanice/trnava/', s, '14:00:10'); ok(len(vid(g)) == 10 and 'Meškania teraz neviem zistiť' in g.inner_text('#aktual'), 'služba neodpovedá'); s = Sluzba(); s.kod = 429; g = nova('stanice/trnava/', s, '14:00:10'); ok('Priveľa otázok' in g.inner_text('#aktual'), 'priveľa otázok')
    g = nova('stanice/banska-stiavnica/', Sluzba(), '20:30:00'); ok(len(vid(g)) >= 5, 'stanica s občasnou premávkou ' + str(vid(g)[:2])); g = nova('stanice/kuty/', Sluzba(), '14:00:10'); ok('náhradný autobus' in g.inner_text('#odchody') and 'pred stanicou' in g.inner_text('#vyluky'), 'náhradný autobus na tabuli')

    print('--- vlak'); V = next(j for j in T.VLAKY['R 726'] if j.ide(od)); o = V.o; hm = lambda x: f'{(o + x) // 60 % 24}:{(o + x) % 60:02d}'; cas = lambda x: f'{(o + x) // 60 % 24:02d}:{(o + x) % 60:02d}:20'; K = [T.KR[x].replace('\xa0', ' ') for x in V.st]
    st = lambda g: g.inner_text('#stav').replace('\xa0', ' ').replace('\n\n', '\n')
    s = Sluzba({'R 726': 9}); g = nova('vlaky/r-726/', s, cas(V.a[5] + 9)); t = st(g); print('  ', t.replace('\n', ' ')); ok('Mešká 9 min' in t and ('medzi stanicami' in t or 'stojí v stanici' in t) and f'Do cieľa príde o {hm(V.a[-1] + 9)}' in t, 'na ceste'); ok(g.locator('li.tu:visible').count() == 1 and g.locator('#trasa li:visible').count() < len(V.st) + 1, 'poloha v zozname, prejdené zbalené'); g.screenshot(path='test/s2.png', full_page=True); g.click('.skryte button'); ok(g.locator('#trasa li:visible').count() == len(V.st) + 1, 'prejdené zastávky sa dajú ukázať')
    ok(s.dopyty[0][1]['tripId'] == V.znacka(od), 'správny vlak ' + s.dopyty[0][1]['tripId'])
    g = nova('vlaky/r-726/', Sluzba({'R 726': 0}), cas(V.a[1] + 1)); t = st(g); ok('Ide načas' in t, 'načas'); g = nova('vlaky/r-726/', Sluzba(), cas(V.a[4] + 1)); t = st(g); ok('Meškanie nehlásené' in t and 'Podľa cestovného poriadku' in t, 'bez živých údajov ' + t.replace('\n', ' '))
    g = nova('vlaky/r-726/', Sluzba({'R 726': 6}), cas(-40)); t = st(g); ok('Mešká 6 min' in t and f'vyrazí o {hm(6)}, nie o {hm(0)}' in t, 'pred odchodom ' + t.replace('\n', ' ')); g = nova('vlaky/r-726/', Sluzba(), '05:00:00'); t = st(g); ok(f'Vyráža o {hm(0)}' in t and 'pred odchodom' in t, 'ráno'); ok(g.locator('li.tu').count() == 0, 'bez polohy')
    g = nova('vlaky/r-726/', Sluzba({'R 726': 6}), cas(V.a[-1] + 30)); t = st(g); ok('Už je v cieli' in t and f'prišiel o {hm(V.a[-1] + 6)}, meškal 6 min' in t and 'zajtra' in t, 'v cieli ' + t.replace('\n', ' ')); g = nova('vlaky/r-726/', Sluzba(zrusene=['R 726']), cas(-10)); t = st(g); ok('Vlak je zrušený' in t and 'Najbližšie ide zajtra' in t, 'zrušený')
    c = b.new_context(locale='sk-SK', service_workers='block'); c.clock.install(time=kedy(cas(V.a[-1] + 30))); web(c, Sluzba()); c.route('https://api.transitous.org/**', lambda r: None); g = c.new_page(); g.goto(W + 'vlaky/r-726/'); g.wait_for_timeout(600); ok('Zisťujem, kde je vlak' in st(g) and 'cieli' not in st(g), 'kým služba neodpovie, nič netvrdí')
    g = nova('vlaky/r-726/', Sluzba({'R 726': 50}), cas(V.a[-1] + 30)); t = st(g); ok('Mešká 50 min' in t, 'po čase príchodu je ešte na ceste ' + t.replace('\n', ' ')); g = nova('vlaky/r-726/', Sluzba(), '05:00:00', posun=20); t = st(g); ok(f'Vyráža o {hm(0)}' in t, 'stránka spred 20 dní'); s = Sluzba(); s.kod = 500; g = nova('vlaky/r-726/', s, cas(V.a[4] + 1)); ok('Meškania teraz neviem' in st(g), 'služba neodpovedá')
    prvy = lambda j: next((k for k in range(-1, 90) if j.ide(od + D.timedelta(k))), 0)
    s = Sluzba({'R 726': 95}); s.nezmysel = {'R 726'}; g = nova('vlaky/r-726/', s, cas(20)); t = st(g); ok('Mešká 1 h 35 min' in t and f'vyrazí o {hm(95)}' in t, 'meškanie známe iba v prvej stanici ' + t.replace('\n', ' ')); x = g.locator('ol.trasa:visible li[data-a]').nth(3).inner_text().split('\n')[0]; ok(x >= hm(95 + V.a[3] - 15), f'ďalšie zastávky sa posunú {x}')
    nie = next(v[0] for n, v in T.VLAKY.items() if len(v) == 1 and prvy(v[0]) > 1 and v[0].st[0].startswith('56')); g = nova(f'vlaky/{nie.adresa}/', Sluzba(), '10:00:00'); t = st(g); ok('Najbližšie ide v' in t and f"{(od + D.timedelta(prvy(nie))).day}. " in t, f'{nie.n} dnes nejde: ' + t.replace('\n', ' '))
    dva = next((n, v) for n, v in T.VLAKY.items() if len(v) == 2 and v[0].st != v[1].st and len(v[0].st) != len(v[1].st) and all(sum(j.ide(od + D.timedelta(k)) for k in range(30)) > 2 for j in v)); vid_ = set()
    for k in range(30):
        j = next((j for j in dva[1] if j.ide(od + D.timedelta(k))), None)
        if j and j.id not in vid_: vid_.add(j.id); g = nova(f'vlaky/{j.adresa}/', Sluzba(), f'{j.o // 60 % 24:02d}:{j.o % 60:02d}:20', posun=k); ok(g.locator('ol.trasa:visible li[data-a]').count() == len(j.st) or g.locator('.skryte').count(), f'{dva[0]} deň {k}: zastávok {len(j.st)}')
    nocny = next(j for j in T.JAZDY if j.o + j.a[-1] > 1500 and j.o < 1380 and j.ide(od - D.timedelta(1)) and j.st[0].startswith('56') and j.st[-1].startswith('56')); x = nocny.o + nocny.a[-1] - 1440 - 20; g = nova(f'vlaky/{nocny.adresa}/', Sluzba({nocny.n: 4}), f'{x // 60:02d}:{x % 60:02d}:20'); ok('Mešká 4 min' in st(g), f'nočný vlak {nocny.n} zo včerajška: ' + st(g).replace('\n', ' '))
    g = nova('vlaky/r-726/', Sluzba(), '05:00:00'); g.click('text=Stihnem ho?'); g.wait_for_timeout(700); ok(W in g.url and 'vlaky' not in g.url, 'tlačidlo otvorí appku')

    print('--- meskania a hladanie'); M = {po[0][1]: 25, 'R 726': 7, 'Ex 621': 2}; g = nova('meskania/', Sluzba(M), '15:45:00'); t = g.inner_text('#meskaju').replace('\xa0', ' '); print('  ', t.replace('\n', ' ')[:200]); ok('R 726' in t and 'Ex 621' not in t and 'Žilina – Bratislava' in t, 'meškajúce vlaky'); g.screenshot(path='test/s3.png'); g = nova('meskania/', Sluzba(), '15:45:00'); ok('Žiadny zo sledovaných' in g.inner_text('#meskaju'), 'nič nemešká')
    g.fill('#hladaj', '614'); g.wait_for_timeout(500); ok(g.inner_text('#najdene').startswith('Ex 614'), 'hľadanie vlaku'); g.press('#hladaj', 'Enter'); g.wait_for_timeout(500); ok(g.url.endswith('/vlaky/ex-614/'), 'Enter otvorí vlak'); g = nova('vlaky/', Sluzba(), '15:45:00'); g.fill('#hladaj', '99999'); g.wait_for_timeout(500); ok('nie je' in g.inner_text('#najdene'), 'neznámy vlak')
    g = nova('stanice/', Sluzba(), '15:45:00'); g.fill('#hladaj', 'ziar'); g.wait_for_timeout(300); ok(g.inner_text('#najdene').startswith('Žiar nad Hronom'), 'hľadanie stanice'); g.fill('#hladaj', 'xyz'); g.wait_for_timeout(300); ok('nepoznám' in g.inner_text('#najdene'), 'neznáma stanica')

    print('--- velkosti')
    for sirka in (320, 360, 768, 1280):
        zl = []
        for u in ('stanice/', 'stanice/bratislava-hlavna-stanica/', 'stanice/kuty/', 'stanice/nove-mesto-nad-vahom/', 'stanice/banska-stiavnica/', 'vlaky/', 'vlaky/r-726/', 'vlaky/ec-121/', 'vlaky/os-2425/', 'meskania/'):
            g = nova(u, Sluzba({'R 726': 65, 'Ex 621': 12, 'EC 45': 125}), '15:45:00', sirka); g.evaluate('document.querySelectorAll("details").forEach(d=>d.open=true)'); zl += [f'{u}: {x}' for x in g.evaluate(PRETEKA)[:3]]; g.context.close()
        ok(not zl, f'{sirka} px {zl[:6]}')
    b.close()
print('CHYBY', chyby[:12]); sys.exit(bool(chyby))
