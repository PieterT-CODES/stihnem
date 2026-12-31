# Obrazky do README zo zivych dat: skutocne vlaky, trasa aj mapa. Spusta .github/workflows/ukazka.yml
import os,sys,threading,http.server,functools
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8124),functools.partial(H,directory='docs'));threading.Thread(target=srv.serve_forever,daemon=True).start()
os.makedirs('obrazky',exist_ok=True);AN='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36'
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    def nova(w,h,ua=None):
        c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,service_workers='block',timezone_id='Europe/Bratislava',locale='sk-SK',geolocation={'latitude':48.3802,'longitude':17.5946},permissions=['geolocation'],**({'user_agent':ua} if ua else {}))
        g=c.new_page();g.on('console',lambda m:m.type=='error' and print('konzola',m.text[:200]));g.on('pageerror',lambda e:print('JS',e));g.on('requestfailed',lambda r:print('zlyhalo',r.url[:120]));g.goto('http://localhost:8124/');g.wait_for_timeout(900);return g
    def hl(g,t):
        g.fill('#kam',t);g.press('#kam','Enter');g.wait_for_selector('.spoj',timeout=30000);g.wait_for_selector('#cesta:not([hidden])',timeout=30000);g.wait_for_timeout(9000);g.mouse.move(1,1);print(t,'|',g.inner_text('#vysledky')[:400].replace('\n',' '),'| mapa',g.is_visible('#ramik'))
    M=(390,844,AN);O=[]
    def foto(g):f=f'/tmp/u{len(O)}.png';g.screenshot(path=f);O.append(f)
    g=nova(*M);foto(g);hl(g,'košice');foto(g);g.click('#zvacsi');g.wait_for_timeout(6000);foto(g)
    g=nova(*M);hl(g,'banska bystrica');foto(g)
    g=nova(1280,760);hl(g,'košice');g.screenshot(path='obrazky/pocitac.png');b.close()
def zaobli(i,r):
    w,h=i.size;k=Image.new('L',(w*2,h*2),0);ImageDraw.Draw(k).rounded_rectangle((0,0,w*2-1,h*2-1),r*2,fill=255);i=i.convert('RGBA');i.putalpha(k.resize((w,h)));return i
I=[zaobli(Image.open(f).convert('RGB'),48) for f in O];w,h=I[0].size;m=40;q=Image.new('RGBA',(len(I)*w+(len(I)-1)*m,h),(0,0,0,0))
for n,i in enumerate(I):q.paste(i,(n*(w+m),0),i)
q.resize((q.width*3//4,h*3//4),Image.LANCZOS).save('obrazky/ukazka.png',optimize=True)
i=Image.open('obrazky/pocitac.png').convert('RGB');zaobli(i,28).resize((1600,950),Image.LANCZOS).save('obrazky/pocitac.png',optimize=True)
# posledna zmena: cas autom
