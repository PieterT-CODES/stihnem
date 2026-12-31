import json,time,datetime,sys
from playwright.sync_api import sync_playwright
A='file:///home/claude/vlaky-web/out/assets/index.html'
MOST='''window.PORIADOK={v:0};window.volania=[];window.rezim='ok';window.Most={poloha(){volania.push('poloha');if(window.gps)setTimeout(()=>window.poloha(...window.gps),30)},otvor(u){volania.push(u)},klavesnica(){volania.push('klav')},zavriKlavesnicu(){},
stiahni(id,c,k){volania.push(c);setTimeout(()=>{if(rezim!='ok')return odpoved(id,rezim,'');odpoved(id,200,JSON.stringify(vyrob(c)))},60)}};
const T=m=>new Date(Math.floor(Date.now()/6e4)*6e4+m*6e4).toISOString().replace('.000','');
const L=(v,n,a,b,o,p,m,zive,zr,st)=>({mode:'REGIONAL_RAIL',from:{name:a,departure:T(o+m),scheduledDeparture:T(o)},to:{name:b,arrival:T(p+m),scheduledArrival:T(p)},startTime:T(o+m),endTime:T(p+m),realTime:zive,cancelled:zr,displayName:v,routeLongName:n,agencyName:'Železničná spoločnosť Slovensko, a.s.',headsign:b,intermediateStops:(st||[]).map(([n,t])=>({name:n,departure:T(t+m)}))});
const W=(a,b,o,p)=>({mode:'WALK',from:{name:a},to:{name:b},startTime:T(o),endTime:T(p)});
window.vyrob=c=>{if(c.includes('pageCursor'))return{itineraries:[{legs:[L('Ex 617','TATRAN','Trnava','Banská Bystrica',200,390,0,false,false)]}],nextPageCursor:null};
return{nextPageCursor:'LATER|1',itineraries:[
{legs:[L('R 700','ZRUŠENÝ','Trnava','Banská Bystrica',6,190,0,true,true)]},
{legs:[L('REX 1754','','Trnava','Vrútky',21,118,2,true,false,[['Trenčín',58],['Púchov',75],['Žilina',101]]),W('Vrútky','Vrútky',118,120),L('R 935','FATRAN','Vrútky','Banská Bystrica',140,214,0,false,false,[['Martin',148],['Turčianske Teplice',166]])]},
{legs:[L('Ex 611','TATRAN','Trnava','Bratislava predm.',81,178,0,true,false),W('a','b',178,182),L('Os 4730','','Bratislava-Vinohrady','Banská Bystrica',200,274,0,false,false)]},
{legs:[L('Ex 611','TATRAN','Trnava','Bratislava predm.',81,178,0,true,false),L('Os 4730','','Bratislava-Vinohrady','Banská Bystrica',200,274,0,false,false)]}]}};'''
ok=lambda c,t:(print('OK ' if c else 'CHYBA',t),c or chyby.append(t))
chyby=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    def nova(gps,w=412,h=870,extra=''):
        c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,color_scheme='dark',timezone_id='America/New_York');g=c.new_page();g.on('pageerror',lambda e:ok(False,'JS '+str(e)));g.add_init_script(f'window.gps={json.dumps(gps)};'+MOST+extra);g.goto(A);g.wait_for_timeout(400);return g
    pret=lambda g:g.evaluate('document.documentElement.scrollWidth<=innerWidth')
    g=nova([48.3775,17.5872]);ok(g.evaluate('document.activeElement.id')=='kam' and g.evaluate("volania.includes('klav')"),'kurzor v poli a klavesnica');ok(g.locator('#domov button:visible').count()==0 and g.locator('#domov input').count()==1,'na uvode iba jedno pole');ok(g.is_visible('#navod'),'navod')
    g.screenshot(path='test/1.png')
    for q,x in(('zil','Žilina'),('brat hl','Bratislava hl.\u00a0st.'),('nove mesto nad vah','Nové Mesto nad Váhom'),('nove mesto n.vahom','Nové Mesto nad Váhom'),('vieden','Wien Hbf'),('zvolen osobna','Zvolen os.\u00a0st.'),('banska b','Banská Bystrica'),('KOSICE','Košice')):
        g.fill('#kam',q);ok(g.inner_text('#navrhy .riadok >> nth=0')==x,q)
    ok(not g.is_visible('#navod'),'navod sa pri pisani skryje');g.fill('#kam','xxqq');ok('nepoznám' in g.inner_text('#navrhy'),'neznama stanica')
    g.evaluate("new MutationObserver(()=>{if(document.querySelectorAll('.kostra').length==3&&document.querySelector('#obnov.toci'))window.kostry=1}).observe(document.body,{subtree:true,childList:true,attributes:true})");g.fill('#kam','banska bys');g.press('#kam','Enter');g.wait_for_timeout(500);ok(g.evaluate('window.kostry')==1,'nacitavanie')
    ok('práve teraz' in g.inner_text('#stav'),g.inner_text('#stav'));ok('cp.sk' not in g.inner_text('body') and 'vyraz' not in g.inner_text('body') and g.locator('#odpocet').count()==0,'bez uvodu a bez cp.sk')
    ok(g.locator('.spoj').count()==3 and g.locator('.sprestupom').count()==2,'prestupy oznacene');ok('REX' in g.inner_text('.vybrana') and '1 prestup: Vrútky' in g.inner_text('.vybrana') and '20 min' in g.inner_text('.vybrana .pas'),'pas s cakanim')
    ok(pret(g),'sirka');g.wait_for_timeout(200);g.screenshot(path='test/2.png',full_page=True);print(g.inner_text('#spoje'))
    g.wait_for_timeout(4000);ok(g.inner_text('#stav').startswith('Aktualizované o'),g.inner_text('#stav'))
    g.click('#obnov');g.wait_for_timeout(150);ok(g.inner_text('#stav')=='Obnovujem…' and 'obnovuje' in g.get_attribute('#spoje','class'),'obnovenie vidno');g.screenshot(path='test/3.png');g.wait_for_timeout(900);ok('práve teraz' in g.inner_text('#stav') and 'obnovuje' not in (g.get_attribute('#spoje','class')),'obnovene')
    g.evaluate('rezim=-1');g.click('#obnov');g.wait_for_timeout(1000);ok('Nie je internet' in g.inner_text('#stav') and g.locator('.spoj').count()==3 and g.is_enabled('#obnov'),'vypadok');g.evaluate("rezim='ok'")
    g.click('#dalsie');g.wait_for_timeout(300);ok(g.locator('.spoj').count()==4 and 'už nie sú' in g.inner_text('#dalsie'),'neskorsie')
    g.click('.spoj.vybrana');ok('Prestup 20 min' in g.inner_text('#okno'),'detail');g.evaluate('spat()')
    g.click('#trasa');g.fill('#odk','piest');g.click('#odkZ .riadok');g.wait_for_timeout(400);ok(g.inner_text('#trasa').startswith('Piešťany'),'zmena stanice '+g.inner_text('#trasa'))
    n=g.evaluate("volania.filter(v=>v=='klav').length");ok(g.evaluate('spat()') is True and g.is_visible('#domov') and g.evaluate("volania.filter(v=>v=='klav').length")==n+1 and g.evaluate('document.activeElement.id')=='kam','spat: znova klavesnica');ok(g.evaluate('spat()') is False,'spat von')
    g.fill('#kam','zilina');g.press('#kam','Enter');g.wait_for_timeout(300);ok(g.inner_text('#trasa')=='Trnava – Žilina','po navrate zase podla polohy');g.click('#info');ok('neoficiálna' in g.inner_text('#okno'),'o appke');g.evaluate('spat()');g.evaluate('spat()')
    g.fill('#kam','trnava');g.press('#kam','Enter');ok('práve Trnava' in g.inner_text('#okno'),'ciel je najblizsia stanica')
    g=nova(None,360,640);g.fill('#kam','zilina');g.press('#kam','Enter');ok('Zisťujem' in g.inner_text('#popis'),'caka na polohu');g.evaluate('poloha(48.3775,17.5872,10)');g.wait_for_timeout(300);ok(g.inner_text('#trasa')=='Trnava – Žilina' and g.locator('.spoj').count()==3 and pret(g),'poloha dorazi neskor, 360 px')
    g=nova(None,360,640);g.fill('#kam','zilina');g.press('#kam','Enter');g.evaluate("polohaChyba('zakazana')");ok('povolenú' in g.inner_text('#okno'),'zakazana poloha');g.fill('#odk','trnava');g.click('#odkZ .riadok');g.wait_for_timeout(300);ok(g.locator('.spoj').count()==3 and not g.is_visible('#cesta'),'rucna stanica')
    g=nova([40,2]);g.fill('#kam','zilina');g.press('#kam','Enter');g.wait_for_timeout(100);ok('nie je žiadna' in g.inner_text('#okno'),'daleko od SR')
    g=nova([48.3775,17.5872],360,400);g.screenshot(path='test/4.png');ok(pret(g),'male s klavesnicou');b.close()
print('CHYBY',chyby)
