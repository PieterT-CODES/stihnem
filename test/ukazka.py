# Obrazky do README zo skutocnych spojeni (Transitous, 31. 12. 2026)
import json,datetime
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw
D='2026-12-31T%s:00Z'
def L(v,m,n1,i1,n2,i2,o,p,ziv,st):return {'mode':'REGIONAL_RAIL','from':{'name':n1,'stopId':'sk-zsr_'+i1,'departure':D%o,'scheduledDeparture':D%o},'to':{'name':n2,'stopId':'sk-zsr_'+i2,'arrival':D%p,'scheduledArrival':D%p},'startTime':D%o,'endTime':D%p,'scheduledStartTime':D%o,'scheduledEndTime':D%p,'realTime':ziv,'cancelled':False,'displayName':v,'routeLongName':m,'agencyName':'Železničná spoločnosť Slovensko, a.s.','headsign':n2,'intermediateStops':[{'name':n,'stopId':'sk-zsr_'+i,'departure':D%t} for n,i,t in st]}
T,Z,V,B,K=('Trnava','5613676'),('Žilina','5617915'),('Vrútky','5617895'),('Banská Bystrica','5613363'),('Košice','5613600')
KE=[{'legs':[L(v,'TATRAN',*T,*K,o,p,z,[])]} for v,o,p,z in(('Ex 613','09:12','13:53',True),('Ex 615','10:12','14:53',False),('Ex 617','11:12','15:53',False))]
BB=[{'legs':[L(a,'TATRAN',*T,*x,o,p,z,[]),L(b,'FATRAN',*x,*B,o2,p2,False,[])]} for a,b,x,o,p,o2,p2,z in(('Ex 613','R 937',Z,'09:12','10:30','10:50','12:25',True),('Ex 617','R 939',V,'11:12','12:49','13:11','14:25',False),('Ex 621','R 941',V,'13:12','14:49','15:11','16:25',False))]
def cesta(r):
    u=r.request.url
    if 'transitous' in u:return r.fulfill(json={'itineraries':KE if K[1] in u else BB,'nextPageCursor':'LATER|1'},headers={'access-control-allow-origin':'*'})
    if 'pietert-codes.github.io/stihnem/' in u:return r.fulfill(path='docs/'+(u.split('/stihnem/')[1].split('?')[0] or 'index.html'))
    r.abort()
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    def nova():
        c=b.new_context(viewport={'width':390,'height':760},device_scale_factor=2,service_workers='block',timezone_id='Europe/Bratislava',user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36');c.route('**/*',cesta);g=c.new_page();g.clock.install(time=datetime.datetime(2026,12,31,8,48,tzinfo=datetime.timezone.utc));g.goto('https://pietert-codes.github.io/stihnem/');g.clock.run_for(600);return g
    O=[];
    def foto(g):f=f'test/u{len(O)}.png';g.screenshot(path=f);O.append(f)
    def hl(g,t):
        g.fill('#kam',t);g.press('#kam','Enter');g.wait_for_timeout(150);g.clock.run_for(300)
        if g.locator('#odk').count()==0:g.click('#trasa')
        g.fill('#odk','trnava');g.click('#odkZ .riadok');g.wait_for_timeout(400);g.clock.run_for(5000);g.wait_for_timeout(300);g.mouse.move(1,1)
    g=nova();foto(g);g.fill('#kam','ko');g.wait_for_timeout(200);foto(g)
    g=nova();hl(g,'košice');foto(g);g=nova();hl(g,'banska bystrica');foto(g);b.close()
I=[Image.open(f).convert('RGB') for f in O];w,h=I[0].size;m=40;q=Image.new('RGBA',(4*w+3*m,h),(0,0,0,0))
for n,i in enumerate(I):
    k=Image.new('L',(w*2,h*2),0);ImageDraw.Draw(k).rounded_rectangle((0,0,w*2-1,h*2-1),96,fill=255);q.paste(i,(n*(w+m),0),k.resize((w,h)))
q=q.resize((q.width*3//4,h*3//4),Image.LANCZOS);q.save('obrazky/ukazka.png',optimize=True)
