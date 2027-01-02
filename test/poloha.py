# Android hlasi polohu kazde 4 sekundy, sluzba odpoveda pomaly: cesta a mapa sa aj tak musia ukazat
import json,sys
from playwright.sync_api import sync_playwright
A='file://'+(sys.argv[1] if len(sys.argv)>1 else '/home/claude/stihnem/out/assets')+'/index.html'
M=open('/home/claude/stihnem/test/test.py').read().split("MOST='''")[1].split("'''")[0].replace('window.PORIADOK={v:0};','')
M=M.replace("if(window.gps)setTimeout(()=>window.poloha(...window.gps),30)","if(!window.ide){window.ide=1;let i=0;const f=()=>window.poloha(48.3775+(i++%2)*1e-5,17.5872,12);setTimeout(f,30);setInterval(f,4000)}").replace("},60)}","},c.includes('directModes=WALK%2CBIKE')?6000:300)}")
M=M.replace("window.vyrob=c=>{","window.vyrob=c=>{if(c.includes('directModes=WALK%2CBIKE'))return{direct:[['WALK',900],['BIKE',300],['CAR',240]].map(([m,s])=>({duration:s,legs:[{mode:m,distance:1000,legGeometry:{points:'gavg{A{|lp`@nEaB'}}]}))};if(c.includes('stoptimes'))return{stopTimes:[]};")
chyby=[]
def ok(x,t):
    print('OK ' if x else 'CHYBA',t)
    if not x:chyby.append(t)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    g=b.new_context(viewport={'width':412,'height':870},device_scale_factor=2).new_page();g.on('pageerror',lambda e:ok(False,'JS '+str(e)));g.add_init_script(M);g.goto(A);g.wait_for_timeout(400)
    g.fill('#kam','zilina');g.press('#kam','Enter')
    g.wait_for_timeout(1500);print('po 1,5 s cesta:',g.is_visible('#cesta'),g.inner_text('#sposob').replace('\n',' '));a=g.is_visible('#cesta')
    g.wait_for_timeout(12000);print('po 13 s:',g.is_visible('#cesta'),g.is_visible('#mapa canvas'),g.inner_text('#sposob').replace('\n',' '));n=g.evaluate("volania.filter(c=>c.includes('directModes=WALK%2CBIKE')).length");print('dopytov na cestu',n)
    g.screenshot(path='/home/claude/stihnem/test/poloha.png',full_page=True)
    ok(a,'odhad hned');ok(g.is_visible('#mapa canvas') and '15 min' in g.inner_text('#sposob') and 'asi' not in g.inner_text('#sposob'),'presna cesta aj s mapou');ok(n<=2,'bez zbytocnych dopytov')
    x=g.evaluate("[...document.querySelectorAll('.spoj')].map(e=>{const r=e.getBoundingClientRect();return[r.left,r.right]})");ok(len({tuple(i) for i in x})==1,'vysledky zarovnane '+str(x))
    b.close()
print('CHYBY',chyby)
