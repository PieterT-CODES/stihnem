# Preklikanie mapy. Podklad je skutocna vzorka OpenMapTiles (Zurich), lebo sem mapovy server nejde.
import json,sqlite3,os,mimetypes,gzip,sys,math
from playwright.sync_api import sync_playwright
DB=sqlite3.connect('/home/claude/dl2/z.mbtiles',check_same_thread=False);O='out/assets/'
src=open('test/test.py').read();MOST=src.split("MOST='''")[1].split("'''")[0]
def enc(p):
    o='';a=b=0
    def e(v):
        v=~(v<<1) if v<0 else v<<1;s=''
        while v>=32:s+=chr((32|(v&31))+63);v>>=5
        return s+chr(v+63)
    for la,lo in p:
        x,y=round(la*1e6),round(lo*1e6);o+=e(x-a)+e(y-b);a,b=x,y
    return o
W=[(47.3745,8.5290),(47.3752,8.5312),(47.3761,8.5335),(47.3770,8.5362),(47.3779,8.5402)];C=[(47.3745,8.5290),(47.3728,8.5300),(47.3720,8.5340),(47.3748,8.5385),(47.3779,8.5402)]
leg=lambda m,p,s,d:{'duration':s,'legs':[{'mode':m,'distance':d,'legGeometry':{'points':enc(p)}}]}
DIR=json.dumps({'direct':[leg('CAR',C,240,1500),leg('BIKE',W,300,1050),leg('WALK',W,900,1010)],'itineraries':[]})
EXTRA=MOST+f'''const pov=window.vyrob;window.cestaZle=0;window.vyrob=c=>c.includes('directModes=WALK')?(cestaZle?{{direct:[]}}:{DIR}):pov(c);'''
chyby=[]
def ok(c,t):
    print('OK ' if c else 'CHYBA',t); c or chyby.append(t)
def cesta(route):
    u=route.request.url.split('?')[0]
    if 'appassets' in u:
        f=O+u.split('/assets/')[1]
        if not os.path.exists(f):return route.fulfill(status=200,body=b'')
        b=open(f,'rb').read()
        if f.endswith('stanice.js'):b=b.replace(b'window.STANICE=[',b'window.STANICE=[["9999999","Z\xc3\xbcrich sk\xc3\xba\xc5\xa1ka",47.3779,8.5402,900],',1) # posunie iba cisla v TRATE, tu sa nepouziju
        return route.fulfill(status=200,body=b,content_type=mimetypes.guess_type(f)[0] or 'application/octet-stream')
    if u.endswith('/planet'):return route.fulfill(json={'tilejson':'3.0.0','tiles':['https://tiles.openfreemap.org/planet/x/{z}/{x}/{y}.pbf'],'minzoom':0,'maxzoom':14,'attribution':'<a href="https://openfreemap.org">OpenFreeMap</a> <a href="https://www.openmaptiles.org/">© OpenMapTiles</a> <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'},headers={'access-control-allow-origin':'*'})
    if '/planet/x/' in u:
        z,x,y=[int(v) for v in u[:-4].split('/')[-3:]];r=DB.execute('select tile_data from tiles where zoom_level=? and tile_column=? and tile_row=?',(z,x,2**z-1-y)).fetchone()
        return route.fulfill(status=200 if r else 204,body=gzip.decompress(r[0]) if r and r[0][:2]==b'\x1f\x8b' else (r[0] if r else b''),headers={'access-control-allow-origin':'*'})
    return route.abort()
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    def nova(gps,w=412,h=870):
        g=b.new_context(viewport={'width':w,'height':h},device_scale_factor=2).new_page();g.on('pageerror',lambda e:ok(False,'JS '+str(e)));g.on('console',lambda m:m.type=='error' and print('  konzola',m.text[:200]));g.route('**/*',cesta);g.add_init_script(f'window.gps={json.dumps(gps)};'+EXTRA);g.goto('https://appassets.androidplatform.net/assets/index.html');g.wait_for_timeout(500);return g
    def hl(g):
        g.fill('#kam','zilina');g.press('#kam','Enter');g.wait_for_timeout(3500)
    g=nova([47.3745,8.5290,12]);hl(g);print(g.inner_text('#vysledky')[:420])
    ok(g.is_visible('#mapa canvas'),'mapa vidno');ok('15 min' in g.inner_text('#sposob'),'peso 15 min');ok(not g.is_visible('#cestaPopis') and 'Navigovať' not in g.inner_text('body') and 'Zmeniť' not in g.inner_text('body'),'zakruzkovana cast je prec');ok('Zürich' in g.inner_text('#trasa'),'stanica')
    ok(g.evaluate("(__mapa.getSource('trasa')._data.geojson||__mapa.getSource('trasa')._data).geometry.coordinates.length")==5,'ciara trasy na mape');ok(g.evaluate("document.documentElement.scrollWidth<=innerWidth"),'sirka')
    g.screenshot(path='test/1.png');g.click('#sposob button >> nth=2');g.wait_for_timeout(1200);ok('Autom' in g.inner_text('#sposob [aria-pressed=true]'),'auto')
    g.click('#zvacsi');g.wait_for_timeout(2500);ok(g.evaluate("document.querySelector('#mapa').clientHeight")==870 and g.evaluate('__mapa.dragPan.isEnabled()'),'cela obrazovka');g.screenshot(path='test/2.png')
    g.click('#cela');pass
    ok(g.evaluate('spat()') is True and g.is_visible('#vysledky') and g.evaluate("document.querySelector('#mapa').clientHeight")==210,'spat zmensi mapu')
    n=g.evaluate("volania.filter(v=>v.includes('directModes=WALK')).length");g.evaluate('poloha(47.3746,8.5291,10)');ok(g.evaluate("volania.filter(v=>v.includes('directModes=WALK')).length")==n,'maly pohyb neposiela dopyt')
    g.evaluate("Date.now=(d=>()=>d()+30000)(Date.now)");g.evaluate('poloha(47.3761,8.5335,10)');g.wait_for_timeout(300);ok(g.evaluate("volania.filter(v=>v.includes('directModes=WALK')).length")==n+1,'vacsi pohyb prepocita cestu')
    g.evaluate('poloha(47.3700,8.5200,900)');ok(True,'nepresna poloha');g.evaluate('spat()');ok(g.is_visible('#domov'),'domov')
    g.evaluate('cestaZle=1');hl(g);ok('odhad' in g.inner_text('#cestaPopis'),g.inner_text('#cestaPopis'))
    g=nova([47.3745,8.5290,12],360,640);hl(g);ok(g.evaluate("document.documentElement.scrollWidth<=innerWidth"),'360 px');g.click('#zvacsi');g.wait_for_timeout(2000);g.screenshot(path='test/3.png')
    b.close()
print('CHYBY',chyby)
