# Appka so skutocnou sluzbou: ako rychlo odpovie a co ukaze. Spusta sa v GitHub Actions, sem siet Transitous nejde.
import functools, http.server, threading, time
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8125), functools.partial(H, directory='docs')); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    for kde, poloha, kam in (('Žilina, centrum', (49.2180, 18.7400), 'kosice'), ('Trnava, centrum', (48.3775, 17.5872), 'bratislava hl'), ('Bratislava, Staré Mesto', (48.1440, 17.1100), 'banska bys'), ('Poprad, sídlisko', (49.0480, 20.3100), 'bratislava hl'), ('Modra', (48.3330, 17.3090), 'trnava'), ('Skalica', (48.8450, 17.2260), 'trnava'), ('Bratislava, Ružinov', (48.1530, 17.1560), 'galanta')):
        c = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', locale='sk-SK', timezone_id='Europe/Bratislava', geolocation={'latitude': poloha[0], 'longitude': poloha[1]}, permissions=['geolocation'], user_agent='Mozilla/5.0 (Linux; Android 14) Chrome/140 Mobile Stihnem-test (+https://github.com/PieterT-CODES/stihnem)')
        g = c.new_page(); g.on('pageerror', lambda e: print('JS', e)); g.on('response', lambda r: 'transitous' in r.url and print('   ', r.status, r.url.split('/v5/')[1][:150])); g.goto('http://localhost:8125/'); g.wait_for_timeout(1200)
        t = time.time(); g.fill('#kam', kam); g.press('#kam', 'Enter'); g.wait_for_selector('.spoj'); a = time.time() - t
        try: g.wait_for_function("!document.querySelector('#stav').textContent.startsWith('Zisťujem')", timeout=30000)
        except Exception: pass
        m = time.time() - t
        try: g.wait_for_function("!document.querySelector('#sposob').textContent.includes('asi')", timeout=30000)
        except Exception: pass
        print(f'{kde} -> {kam}: spojenia {a:.2f} s, meskania {m:.1f} s, cesta {time.time() - t:.1f} s'); print('  ', g.inner_text('#vysledky').replace('\n\n', '\n').replace('\n', ' | ')[:900])
    # stranky stanic, vlakov a meskani
    def otvor(cesta):
        c = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', locale='sk-SK', timezone_id='Europe/Bratislava', user_agent='Mozilla/5.0 (Linux; Android 14) Chrome/140 Mobile Stihnem-test (+https://github.com/PieterT-CODES/stihnem)')
        g = c.new_page(); g.on('pageerror', lambda e: print('JS', e)); g.on('response', lambda r: 'transitous' in r.url and r.status != 200 and print('   ', r.status, r.url.split('/v5/')[1][:150])); t = time.time(); g.goto('http://localhost:8125/' + cesta)
        g.wait_for_function("(document.querySelector('#aktual')||{}).textContent?.match(/^(Aktual|Me|Bez|Prive|Živé)/)", timeout=30000); print(f'== {cesta} {time.time() - t:.1f} s'); return g
    vlaky = []
    for u in ('stanice/bratislava-hlavna-stanica/', 'stanice/trnava/', 'stanice/zilina/', 'stanice/kosice/#prichody', 'stanice/zvolen-osobna-stanica/', 'stanice/kuty/', 'stanice/nitra/'):
        g = otvor(u); d = 'prichody' if '#' in u else 'odchody'; print('  ', g.inner_text('#aktual'), '|', ' | '.join(x.replace('\n', ' ') for x in g.locator(f'#{d}>li:visible').all_inner_texts())); vlaky += [a.get_attribute('href').split('/')[-2] for a in g.locator(f'#{d}>li:visible a').all()[:2]]
    for v in dict.fromkeys(vlaky):
        g = otvor(f'vlaky/{v}/'); print('  ', g.inner_text('#stav').replace('\n', ' '), '|', ' / '.join(x.replace('\n', ' ') for x in g.locator('ol.trasa:visible li:visible').all_inner_texts()[:7]))
    g = otvor('meskania/'); print('  ', g.inner_text('#meskaju').replace('\n', ' '))
    b.close()
