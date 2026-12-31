# Stranky o vylukach: zlozi ich pre kazdy den roka a skontroluje text, odkazy a mapu stranok, potom vzhlad v prehliadaci.
import datetime as D, html, json, os, re, sys, tempfile
sys.path.insert(0, os.getcwd())
import stranky as S
chyby = []
def ok(c, t):
    if not c:
        print('CHYBA', t); chyby.append(t)
text = lambda h: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<(script|style|svg)\b.*?</\1>|<head.*?</head>|</?(?:a|strong)\b[^>]*>', '', h)))).replace('\u00a0', ' ')
def skontroluj(von, den):
    str_ = [os.path.join(a, f) for a, _, b in os.walk(von + '/vyluky') for f in b if f == 'index.html']
    ok(len(str_) == 11, f'{den}: pocet stranok {len(str_)}')
    tituly = set()
    for f in str_:
        h = open(f, encoding='utf-8').read(); t = text(h); k = f'{den} {f[len(von) + 8:-11] or "prehlad"}'
        ok(h.count('<h1') == 1, k + ': H1'); ok(not re.search(r'\bNone\b|\bnan\b|undefined|[{}]|\[\]|  ', t), k + ': zvysok kodu ' + str(re.findall(r'.{20}(?:None|nan|undefined|[{}]).{20}', t)[:2]))
        ok(not re.search(r' [,.;:]|,,|\.\.(?!\.)|\( | \)|: \.|, \.', t.replace(' …', '')), k + ': interpunkcia ' + str(re.findall(r'.{25}(?: [,.;:]|,,|\.\.|: \.|, \.).{15}', t)[:2]))
        ti, po = html.unescape(re.search(r'<title>(.*?)</title>', h)[1]), html.unescape(re.search(r'name="description" content="(.*?)"', h)[1])
        ok(20 <= len(ti) <= 80 and ti not in tituly, k + ': titulok ' + ti); tituly.add(ti); ok(10 <= len(po) <= 160, k + f': popis {len(po)} {po}')
        ok(all(x >= den for x in re.findall(r'data-do="([\d-]+)"', h)), k + ': termin, ktory uz presiel')
        ok(re.search(r'rel="canonical" href="(.*?)"', h)[1] == S.WEB + f[len(von) + 1:-10], k + ': canonical')
        json.loads(re.search(r'(?s)<script type="application/ld\+json">(.*?)</script>', h)[1])
        for a in re.findall(r'(?:href|src)="([^"]+)"', h):
            if re.match(r'https?:', a): continue
            c = os.path.normpath(os.path.join(os.path.dirname(f), re.split(r'[?#]', a)[0]))
            if a.startswith(('../../?', '../?')) or c == os.path.normpath(von):
                m = re.search(r'kam=(\d+)&od=(\d+)', a.replace('&amp;', '&')); ok('kam=' not in a or m and m[1] in S.KOD and m[2] in S.KOD and m[1] != m[2], k + ': ciel v appke ' + a); continue
            ok(os.path.exists(c) or os.path.exists('docs/' + os.path.relpath(c, von)), k + ': odkaz ' + a)
    m = re.findall(r'<loc>(.*?)</loc>', open(von + '/sitemap.xml', encoding='utf-8').read())
    ok(len(m) == 12 and all(os.path.exists(f'{von}/{x[len(S.WEB):]}index.html') for x in m if x != S.WEB), f'{den}: mapa stranok {len(m)}')
stare = sys.stdout
with tempfile.TemporaryDirectory() as v:
    den = D.date.today()
    for i in range(366):
        d = str(den + D.timedelta(i))
        sys.stdout = open(os.devnull, 'w')
        try:
            S.zloz(d, v, cerstve=i % 50 != 49)  # obcas skusi aj stare zdroje
        except Exception as e:
            sys.stdout = stare; ok(False, f'{d}: {type(e).__name__} {e}'); continue
        sys.stdout = stare
        skontroluj(v, d)
        if len(chyby) > 25: break
# ---- vzhlad: sirky, velkost pisma a dotykovych prvkov, starsia stranka, odkaz do appky ----
import functools, http.server, threading
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory='docs')); threading.Thread(target=srv.serve_forever, daemon=True).start()
Z = f'http://127.0.0.1:{srv.server_port}/'; den = re.search(r'data-den="([\d-]+)"', open('docs/vyluky/index.html', encoding='utf-8').read())[1]
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    def nova(sirka, posun=0):
        c = b.new_context(viewport={'width': sirka, 'height': 800}, locale='sk-SK', timezone_id='America/New_York', service_workers='block', geolocation={'latitude': 48.3775, 'longitude': 17.5872}, permissions=['geolocation'])
        c.route('**/*', lambda r: r.continue_() if r.request.url.startswith(Z) else r.abort()); p = c.new_page(); p.on('pageerror', lambda e: ok(False, 'JS ' + str(e)))
        p.clock.set_fixed_time(D.datetime.fromisoformat(den + 'T11:00:00+00:00') + D.timedelta(posun)); return p
    adresy = [''] + [t['slug'] + '/' for t in json.load(open('stranky/trate.json', encoding='utf-8'))]
    for sirka in (320, 360, 768, 1280):
        p = nova(sirka)
        for a in adresy:
            p.goto(Z + 'vyluky/' + a); p.wait_for_function('getComputedStyle(document.documentElement).getPropertyValue("--z-jemne-l")')
            p.evaluate('document.querySelectorAll("details").forEach(d=>d.open=true)')
            r = p.evaluate("""()=>{const o=[];if(document.documentElement.scrollWidth>innerWidth)o.push("preteka "+document.documentElement.scrollWidth);
              for(const e of document.querySelectorAll("body *")){const c=getComputedStyle(e);if(e.checkVisibility()&&[...e.childNodes].some(n=>n.nodeType==3&&n.textContent.trim())){if(parseFloat(c.fontSize)<15)o.push("male pismo "+e.textContent.slice(0,30));if(e.scrollWidth>e.clientWidth+1&&c.display!="inline")o.push("orezane "+e.textContent.slice(0,30))}}
              for(const e of document.querySelectorAll("a.tlacidlo,a.riadok,summary,header a")){const q=e.getBoundingClientRect();if(q.height&&q.height<44)o.push("maly prvok "+e.textContent)}
              return o}""")
            ok(not r, f'{sirka} {a}: {r[:3]}')
    p = nova(390); p.goto(Z + 'vyluky/trnava-bratislava/'); ok(p.is_hidden('.stare') and p.inner_text('.hlavne').startswith(('Dnes', 'Na', 'Namiesto', 'Výlu')), 'cerstva stranka')
    p.click('main .tlacidlo >> nth=0'); p.wait_for_selector('#vysledky:not([hidden])'); p.wait_for_function('document.getElementById("trasa").textContent.includes("–")'); ok(p.inner_text('#trasa') == 'Trnava – Bratislava hl.\xa0st.', 'tlacidlo otvori appku s cielom: ' + p.inner_text('#trasa'))
    p = nova(390); p.goto(Z); p.click('.w-karty >> text=Výluky'); p.wait_for_url('**/vyluky/'); ok(p.locator('.trate a').count() == 10, 'odkaz z appky na vyluky')
    p = nova(390, 1); p.goto(Z + 'vyluky/trnava-bratislava/'); ok(not p.inner_text('.hlavne').startswith('Dnes') and p.is_hidden('.stare'), 'vcerajsia stranka netvrdi dnes: ' + p.inner_text('.hlavne'))
    p = nova(390, 25); p.goto(Z + 'vyluky/trnava-bratislava/'); ok(p.is_visible('.stare'), 'stara stranka varuje'); konce = p.eval_on_selector_all('[data-do]', 'e=>e.map(x=>x.dataset.do)'); ok(all(x >= str(D.date.fromisoformat(den) + D.timedelta(25)) for x in konce), 'stara stranka skryje minule terminy')
    b.close()
print('CHYBY', chyby[:5]); sys.exit(bool(chyby))
