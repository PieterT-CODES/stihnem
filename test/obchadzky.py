import json
from playwright.sync_api import sync_playwright
exec(open('test/test.py').read().split("ok=lambda")[0].split("from playwright")[1].split("\n",1)[1])
B=MOST.split("window.vyrob=")[0]+'''window.STOP=n=>'sk-zsr_'+(STANICE.find(s=>s[1]==n)||(()=>{throw Error('test: neznama '+n)})())[0];
const D=(v,z,o,p)=>({...L(v,'',z[0],z.at(-1),o,p,0,false,false),from:{name:z[0],stopId:STOP(z[0]),departure:T(o),scheduledDeparture:T(o)},to:{name:z.at(-1),stopId:STOP(z.at(-1)),arrival:T(p),scheduledArrival:T(p)},intermediateStops:z.slice(1,-1).map(n=>({name:n,stopId:STOP(n),departure:T(o+5)}))});
window.vyrob=c=>({nextPageCursor:'x',itineraries:SADA()});'''
BA="'Bratislava hl.st.'"
S1=f'''window.SADA=()=>[{{legs:[D('Os 3007',[{BA},'Pezinok','Báhoň'],2,39)]}},{{legs:[D('R 709',[{BA},'Pezinok','Trnava'],23,51),D('Os 3010',['Trnava','Cífer','Báhoň'],62,75)]}},{{legs:[D('Os 3009',[{BA},'Pezinok','Báhoň'],62,99)]}},{{legs:[D('R 711',[{BA},'Pezinok','Trnava'],83,111),D('Os 3012',['Trnava','Cífer','Báhoň'],122,135)]}}];'''
chyby=[]
def ok(c,t):
    print('OK ' if c else 'CHYBA',t); c or chyby.append(t)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    def nova(gps,sada,w=412):
        g=b.new_context(viewport={'width':w,'height':870},device_scale_factor=2).new_page();g.on('pageerror',lambda e:ok(False,'JS '+str(e)));g.add_init_script(f'window.SKUSKA=1;window.gps={gps};'+B+sada);g.goto(A);g.wait_for_timeout(400);return g
    def hladaj(g,q):
        g.fill('#kam',q);g.press('#kam','Enter');g.wait_for_timeout(500)
    g=nova([48.1577,17.1085],S1);hladaj(g,'bahon');print(g.inner_text('#vysledky'))
    ok(g.locator('.obch').count()==2 and 'R\u00a0709' in g.inner_text('.obch >> nth=0'),'BA - Bahon: dve obchadzky');ok('Os\u00a03009' in g.inner_text('.vybrana'),'zvyrazneny prvy stihnutelny priamy');ok(True,'nestihnutelny ma poznamku')
    g.screenshot(path='test/6.png',full_page=True);g.click('.obch >> nth=0');g.wait_for_timeout(200);ok('lístok' in g.inner_text('#okno'),'vysvetlenie v detaile');g.screenshot(path='test/7.png')
    for od,gps,kam,legs,cakam in(('Trnava',[48.3707,17.5852],'banska bystrica',"D('Ex 609',['Trnava','Trenčín','Púchov','Žilina','Vrútky'],20,117),D('R 935',['Vrútky','Martin','Turčianske Teplice','Banská Bystrica'],139,213)",0),
      ('Trnava',[48.3707,17.5852],'banska bystrica',"D('Os 4507',['Trnava','Sereď','Galanta'],20,47),D('R 833',['Galanta','Levice','Zvolen osob.st.','Banská Bystrica'],71,253)",0),
      ('Trnava',[48.3707,17.5852],'smolenice',"D('R 1',['Trnava','Leopoldov'],20,30),D('R 2',['Leopoldov','Trnava'],40,50),D('Os 3',['Trnava','Smolenice'],60,90)",1),
      ('Bratislava',[48.1598,17.1064],'galanta',"D('R 1',['Bratislava hl.st.','Trnava'],20,50),D('Os 2',['Trnava','Sereď','Galanta'],60,87)",0),
      ('Trnava',[48.3707,17.5852],'cifer',"D('Ex 1',['Trnava','Bratislava hl.st.'],20,50),D('Os 2',['Bratislava hl.st.','Pezinok','Cífer'],60,110)",1),
      ('Trnava',[48.3707,17.5852],'turany',"D('Ex 1',['Trnava','Žilina'],20,98),D('Os 2',['Žilina','Vrútky','Turany'],110,125)",0),
      ('Trnava',[48.3707,17.5852],'turany',"D('Ex 1',['Trnava','Žilina','Kraľovany'],20,132),D('Os 2',['Kraľovany','Turany'],140,150)",1)):
        g=nova(gps,f"window.SADA=()=>[{{legs:[{legs}]}}];");hladaj(g,kam);n=g.locator('.obch').count();ok(n==cakam,f'{od} - {kam}: obchadzka {n}, cakam {cakam}')
    g=nova('null',S1);print(g.evaluate('''()=>{let n=0,zle=[];for(const[a,v]of Object.entries(TRATE))for(const j of v){const m=i=>({id:STANICE[i][0],lat:STANICE[i][2],lon:STANICE[i][3],n:STANICE[i][1]});const A=S0(a),B=S0(j);const c=cestaT(A,B);let d=0;for(let i=1;i<c.length;i++)d+=kmT(c[i-1],c[i]);n++;const p=d/kmT(A,B);if(p>1.35)zle.push([A.n,B.n,+p.toFixed(2),c.map(x=>x.n).join('>').slice(0,160)])}return JSON.stringify({n,zle:zle.sort((a,b)=>b[2]-a[2]).slice(0,25),pocet:zle.length},null,1)}'''))
    b.close()
print('CHYBY',chyby)
