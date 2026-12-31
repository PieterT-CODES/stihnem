# Uvod webu a spolocne menu: mobil aj pocitac, prechod do appky a spat
import threading,http.server,functools
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8141),functools.partial(H,directory='docs'));threading.Thread(target=srv.serve_forever,daemon=True).start()
U='http://localhost:8141/';chyby=[]
def ok(x,t):
    print('ok ' if x else 'ZLE',t)
    if not x:chyby.append(t)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    def nova(w,h,mob,adr='',geo=True):
        c=b.new_context(viewport={'width':w,'height':h},has_touch=mob,is_mobile=mob,device_scale_factor=2 if mob else 1,service_workers='block',permissions=['geolocation'] if geo else [],geolocation={'latitude':48.3775,'longitude':17.5872})
        c.route('**/*',lambda r:r.continue_() if 'localhost' in r.request.url else r.abort());g=c.new_page();g.on('pageerror',lambda e:ok(False,'JS '+str(e)));g.goto(U+adr);g.wait_for_timeout(500);return g
    KON='''()=>{const o=[];if(document.documentElement.scrollWidth>innerWidth)o.push("sirka "+document.documentElement.scrollWidth);for(const e of document.querySelectorAll("#web a:not(p a),#web button,.hlava a")){const q=e.getBoundingClientRect();if(q.height&&q.height<44)o.push("maly "+e.textContent)}for(const e of document.querySelectorAll("#web *")){if(e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType==3&&n.data.trim())&&e.offsetHeight&&parseFloat(getComputedStyle(e).fontSize)<15)o.push("male pismo "+e.textContent)}return o}'''
    for w,h,m in((320,640,True),(360,740,True),(412,870,True),(768,1024,True),(960,700,False),(1366,768,False),(1920,1000,False)):
        g=nova(w,h,m);x=g.evaluate(KON);ok(not x,f'uvod {w} {x}');ok(g.is_visible('#web h1') and not g.is_visible('#kam'),f'uvod vidno {w}')
        g.evaluate('window.scrollTo(0,9e9)');g.wait_for_timeout(250);g.evaluate('window.scrollTo(0,0)')
        if w in(360,768,1366):g.screenshot(path=f'test/u{w}.png',full_page=True)
        if g.is_visible('.ponuka'):
            g.click('.ponuka');ok(g.is_visible('#menu >> text=Výluky') and not g.evaluate(KON),f'menu {w}')
            if w==360:g.screenshot(path='test/u-menu.png')
            g.click('#menu >> text=Stiahnuť appku');g.wait_for_timeout(200);ok(not g.is_visible('#menu') and g.is_visible('#stiahnut') and g.evaluate('scrollY')>200,f'menu na stiahnutie {w}');g.go_back()
        else:ok(g.is_visible('#menu >> text=Kde je vlak'),f'menu {w}')
        g.close()
    g=nova(412,870,True);g.click('.w-prvy .tlacidlo');g.wait_for_timeout(200)
    ok(g.is_visible('#kam') and not g.is_visible('#web') and g.evaluate('document.activeElement.id')=='kam','otvori appku a pise sa hned')
    g.screenshot(path='test/u-appka.png')
    g.fill('#kam','zilina');g.press('#kam','Enter');g.wait_for_timeout(1500);ok(g.is_visible('#vysledky') and g.locator('.spoj').count()>2,'spojenia');g.go_back();g.wait_for_timeout(200);ok(g.is_visible('#kam'),'spat do appky')
    g.go_back();g.wait_for_timeout(200);ok(g.is_visible('#web h1') and not g.is_visible('#kam'),'spat na uvod');g.go_forward();g.wait_for_timeout(200);ok(g.is_visible('#kam'),'dopredu')
    g.click('.uvodna');g.wait_for_timeout(500);ok(g.is_visible('#web h1'),'odkaz Uvod')
    g=nova(412,870,True,'?kam=5617915&od=5613676');g.wait_for_timeout(1200);ok(g.is_visible('#vysledky') and not g.is_visible('#web') and 'kam=' not in g.url,'odkaz so spojenim '+g.url);g.click('#spat');g.wait_for_timeout(300);ok(g.is_visible('#kam'),'z odkazu spat do appky')
    g=nova(412,870,True,'?od=5613676');ok(g.is_visible('#zo'),'odkaz zo stanice')
    g=nova(412,870,True,'#appka');ok(g.is_visible('#kam'),'priamy odkaz do appky')
    for a in('stanice/','stanice/trnava/','vlaky/r-735/','meskania/','vyluky/','vyluky/kuty-skalica/'):
        for w,m in((360,True),(800,True),(1366,False)):
            g=nova(w,760,m,a);x=g.evaluate(KON);ok(not x,f'{a} {w} {x}')
            if a in('stanice/trnava/','vyluky/'):g.screenshot(path=f'test/u-{a.split("/")[-2]}{w}.png')
            if m:g.click('.ponuka');ok(g.is_visible('#menu') and not g.evaluate(KON),'menu otvorene')
            g.click('#menu >> text=Otvoriť appku');g.wait_for_timeout(500);ok(g.is_visible('#kam'),'zo stranky do appky');g.close()
    b.close()
print('CHYBY',chyby)
