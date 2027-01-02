# Preklikanie webu (docs): mobil, pocitac, iPhone, instalacia, offline
import json,re,os,mimetypes,sqlite3,gzip,threading,http.server,functools
from playwright.sync_api import sync_playwright
src=open('test/mapa.py').read().split('with sync_playwright')[0];ns={};exec(src,ns)
ok,chyby,cesta0=ns['ok'],ns['chyby'],ns['cesta'];EX=ns['EXTRA']
os.makedirs('/tmp/k',exist_ok=True);os.path.lexists('/tmp/k/stihnem') or os.symlink(os.path.abspath('docs'),'/tmp/k/stihnem')
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8123),functools.partial(H,directory='/tmp/k'));threading.Thread(target=srv.serve_forever,daemon=True).start()
api=[];rez={'v':200};U='http://localhost:8123/stihnem/'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    vz=b.new_page();vz.goto('about:blank');vz.evaluate("()=>{"+EX.replace('const ','var ').replace('window.vyrob=','window.vyrob=')+"}")
    def cesta(r):
        u=r.request.url
        if u.startswith('https://api.transitous.org'):
            api.append(r.request);return r.fulfill(status=rez['v'],json=vz.evaluate('c=>vyrob(c)',u.split('.org')[1]),headers={'access-control-allow-origin':'*'})
        if u.startswith('https://tester.github.io/stihnem/'):
            f='docs/'+(u.split('/stihnem/')[1].split('?')[0] or 'index.html');return r.fulfill(path=f,content_type=mimetypes.guess_type(f)[0] or 'application/octet-stream') if os.path.exists(f) else r.fulfill(status=404)
        return r.continue_() if 'localhost' in u else cesta0(r)
    def nova(w,h,geo=(48.3775,17.5872),pov=True,url='https://tester.github.io/stihnem/',sw='block',uvod=False,**k):
        c=b.new_context(viewport={'width':w,'height':h},service_workers=sw,color_scheme='dark',geolocation={'latitude':geo[0],'longitude':geo[1]} if geo else None,permissions=['geolocation'] if pov else [],**k);c.route('**/*',cesta);sw=='block' and c.add_init_script('window.PORIADOK={v:0}');g=c.new_page();g.on('pageerror',lambda e:ok(False,'JS '+str(e)));g.on('console',lambda m:m.type=='error' and print('  konzola',m.text[:160]));g.goto(url+('' if '#' in url or uvod else '#appka'));g.wait_for_timeout(500);return g
    pret=lambda g:g.evaluate('document.documentElement.scrollWidth<=innerWidth')
    hl=lambda g,t='banska bys':(g.fill('#kam',t),g.press('#kam','Enter'),g.wait_for_timeout(2500))
    AN=dict(user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36',has_touch=True,is_mobile=True,device_scale_factor=2)
    g=nova(412,870,**AN);ok(g.evaluate('ADRESA')=='https://github.com/PieterT-CODES/stihnem','adresa projektu');g.goto('https://tester.github.io/stihnem/');g.wait_for_timeout(400);ok(g.is_visible('#stiahnut') and pret(g),'ponuka stiahnutia');g.screenshot(path='test/w1.png')
    g.click('#stiahnut');ok(g.is_visible('a[href="stihnem.apk"]')==('stihnem.apk' in open('docs/web.js').read()),'APK v ponuke, iba ked je aktualny');g.screenshot(path='test/w2.png');g.click('[data-zavri]');g.click('.w-prvy .tlacidlo')
    hl(g);ok(g.inner_text('#trasa').startswith('Trnava') and g.locator('.spoj').count()==3,'spoje na webe '+g.inner_text('#trasa'));ok('user-agent-x' not in api[-1].headers and api[-1].headers.get('referer','').startswith('https://tester.github.io'),'referer');g.screenshot(path='test/w3.png',full_page=True)
    g.click('#info');ok(g.locator('#kontakt').count()==0 and g.locator('#okno a[href="https://github.com/PieterT-CODES/stihnem"]').count()==1 and g.locator('#okno a[href="https://transitous.org/sources/"]').count()==1,'o appke');g.screenshot(path='test/w4.png')
    g.go_back();g.wait_for_timeout(200);ok(not g.evaluate("document.getElementById('okno').open") and g.is_visible('#vysledky'),'Spat zavrie okno');g.go_back();g.wait_for_timeout(200);ok(g.is_visible('#domov'),'Spat na uvod')
    hl(g,'zilina');g.click('#spat');g.wait_for_timeout(200);ok(g.is_visible('#domov') and g.evaluate('!history.state'),'sipka spat')
    rez['v']=500;hl(g);print('  500:',g.inner_text('#stav'),g.inner_text('#spoje')[:120]);rez['v']=200
    g=nova(412,870,geo=None,pov=False,**AN);hl(g);print('  bez polohy:',g.inner_text('body')[:300].replace('\n',' | '));g.screenshot(path='test/w5.png')
    g=nova(390,844,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605 Version/18.0 Mobile/15E148 Safari/604.1',has_touch=True,is_mobile=True,device_scale_factor=2,uvod=True);g.click('#stiahnut');ok('Pridať na plochu' in g.inner_text('#okno') and 'APK' not in g.inner_text('#okno'),'iPhone')
    g=nova(1366,768,uvod=True);g.screenshot(path='test/p1.png');ok(pret(g),'pocitac uvod');g.click('#stiahnut');ok(g.is_visible('.qr'),'QR');g.screenshot(path='test/p2.png');g.click('[data-zavri]');g.click('.w-prvy .tlacidlo')
    hl(g);x=g.locator('#cesta').bounding_box();y=g.locator('#spoje').bounding_box();ok(y['x']>x['x']+x['width'] and abs(y['y']-x['y'])<30,'dva stlpce');ok(pret(g),'sirka');g.screenshot(path='test/p3.png')
    g.click('#zvacsi');g.wait_for_timeout(500);z=g.locator('#cesta').bounding_box();ok(z['width']>1300,'velka mapa');g.screenshot(path='test/p4.png')
    g=nova(1366,768,geo=(47.3745,8.5290));g.evaluate("STANICE.length")
    g=nova(820,1100);hl(g);ok(pret(g),'tablet');g.screenshot(path='test/p5.png')
    g=nova(412,870,url=U,sw='allow',**AN);g.wait_for_timeout(2500);ok(g.evaluate('!!navigator.serviceWorker.controller'),'service worker')
    ok(g.evaluate("fetch('manifest.webmanifest').then(r=>r.json()).then(m=>m.icons.length)")==4,'manifest')
    g.context.set_offline(True);g.context.unroute('**/*');srv.shutdown();g.reload();g.wait_for_timeout(900);ok(g.is_visible('#kam') and g.evaluate('STANICE.length')>800,'offline sa otvori');g.context.set_geolocation({'latitude':48.3775,'longitude':17.5872});hl(g);ok('Bez internetu, časy sú podľa cestovného poriadku' in g.inner_text('#stav') and g.locator('.spoj').count()>=4,'offline ukaze spojenia z telefonu');print(g.inner_text('#spoje').replace('\n',' ')[:200]);g.screenshot(path='test/w6.png')
    b.close()
print('CHYBY',chyby)
