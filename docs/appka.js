/* Stihnem: cas a poloha sa zistia same, clovek povie iba kam. Spojenia rata spojenia.js v telefone, meskania dava Transitous. */
{
const $=i=>document.getElementById(i),e=s=>String(s??"").replace(/[&<>"']/g,c=>`&#${c.charCodeAt(0)};`);
/* nazvy z grafikonu su skratene: Nové Mesto n.Váhom -> Nové Mesto nad Váhom */
const pekne=n=>[[/ n\.Rim\.-/," nad Rimavicou-"],[/ n\.L\./," nad Labem "],[/ n\.Mor\.-/," nad Moravou-"],[/ p\.Sv\./," pod Svatým "],[/ n\. ?(?=\S)/," nad "],[/ p\. ?(?=\S)/," pod "],[/ b\. ?(?=\S)/," bei "],[/ ?hl\. ?st\./," hl.\u00a0st."],[/ ?hl\. ?n\./," hl.\u00a0n."],[/ osob\. ?st\./," os.\u00a0st."],[/ nákl\. ?st\./," nákladná stanica"],[/N\. ?Mesto/,"Nové Mesto"],[/N\. ?Ves/,"Nová Ves"],[/ predm\./," predmestie"],[/ (zast|z)\./," zastávka"],[/Spiš\./,"Spišská "],[/Bohuslav\.$/,"Bohuslavice"],[/ Jas\.$/," Jaskyňa"],[/Uh\.Hrad\./,"Uherského Hradiště"],[/Č\.Těš\./,"Českého Těšína"],[/-zariečie/,"-Záriečie"]].reduce((t,[a,b])=>t.replace(a,b),n);
/* ine mena, pod ktorymi ludia stanicu hladaju */
const INAK=[[/ hl\.\sst\./,"hlavna stanica"],[/ hl\.\sn\./,"hlavni nadrazi hlavna stanica"],[/ os\.\sst\./,"osobna stanica"],[/^Wien/,"Vieden"],[/^Praha/,"Prague"],[/^Budapest/,"Budapest"],[/^Berlin/,"Berlin"],[/^Dresden/,"Drazdany"],[/^Kraków/,"Krakov"],[/^Zürich/,"Curych"],[/^München/,"Mnichov"],[/^Warszawa/,"Varsava"],[/^Flughafen Wien/,"letisko Vieden Schwechat"]];
const S=STANICE.map(([id,n,lat,lon,p])=>({id,n:pekne(n),sk:n,lat,lon,p})),podlaId=new Map(S.map(s=>[s.id,s]));
const bez=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[^a-z0-9]+/g," ").trim();
S.forEach(s=>{s.b=bez(s.n);s.w=[...new Set([s.n,s.sk,...INAK.filter(x=>x[0].test(s.n)).map(x=>x[1])].flatMap(x=>bez(x).split(" ")))]});
const pam={get(k,d){try{return JSON.parse(localStorage.getItem(k))??d}catch{return d}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch{}}};
const cas=t=>new Date(t).toLocaleTimeString("sk-SK",{hour:"numeric",minute:"2-digit",timeZone:"Europe/Bratislava"});
const den=t=>new Date(t).toLocaleDateString("sk-SK",{day:"numeric",month:"numeric",timeZone:"Europe/Bratislava"});
const trva=m=>m<60?`${m} min`:`${Math.floor(m/60)} h${m%60?` ${m%60} min`:""}`;
const min=ms=>Math.round(ms/6e4),DEN=864e5;
const km=(a,b)=>{const r=Math.PI/180,q=Math.sin((b.lat-a.lat)*r/2)**2+Math.cos(a.lat*r)*Math.cos(b.lat*r)*Math.sin((b.lon-a.lon)*r/2)**2;return 12742*Math.asin(Math.sqrt(q))};
const dlzka=k=>k<1?`${Math.max(10,Math.round(k*100)*10)} m`:`${k.toFixed(k<10?1:0).replace(".",",")} km`;

let ja=null,z=null,rucne=false,ciel=null,spoje=[],kurzor=null,cislo=0,nacitane=0,nacitavam=false,odchod=0,cakaCiel=null,zistujem=false,blizsia=null,pocet=5,zrusene=[],vyber=null;

/* cestovny poriadok (168 KB) sa nacita az po zobrazeni, aby appka nabehla hned */
const poriadok=new Promise(f=>{const h=()=>{try{Spojenia.nacitaj(window.PORIADOK,S)}catch{}f();if(!$("domov").hidden)navrhy()};if(window.PORIADOK)return void setTimeout(h);
  const x=document.createElement("script");x.src="poriadok.js";x.onload=h;x.onerror=()=>f();document.head.append(x)});
const doma=()=>Spojenia.pripravene()&&Date.now()<Spojenia.platiDo()-DEN&&Spojenia.pozna(z?.id)&&Spojenia.pozna(ciel?.id);

/* most do Androidu */
const cakaju=new Map;let mc=0;
window.odpoved=(id,kod,telo)=>{const f=cakaju.get(id);cakaju.delete(id);f?.(kod,telo)};
const stiahni=cesta=>new Promise((ok,zle)=>{const id=++mc;cakaju.set(id,(kod,telo)=>{if(kod!=200)return zle(Object.assign(new Error,{kod}));try{ok(JSON.parse(telo))}catch{zle(Object.assign(new Error,{kod:-2}))}});Most.stiahni(id,cesta,pam.get("kontakt",""))});

const okno=$("okno"),STRANKY=window.WEB?new URL("./",document.baseURI).href:"https://pietert-codes.github.io/stihnem/";
/* odkial */
const okolo=()=>S.map(s=>({s,d:km(ja,s)})).sort((a,b)=>a.d-b.d);
function najblizsia(){const o=okolo(),n=o[0];
  // ak je o kusok dalej ovela rusnejsia stanica, je to lepsi zaciatok nez zastavka s par vlakmi
  return(o.find(x=>x.d<=n.d+1.5&&x.s.p>=n.s.p*8)||n).s}
/* z ktorej stanice v okoli budes v cieli najskor; do 30 minut pesi sa rata chodza, dalej auto. Rucne vybrana stanica plati. */
function najlepsia(c,t){if(!Spojenia.pripravene())return null;if(rucne)return z&&z!=c?Spojenia.vyber([{id:z.id,min:1}],c.id,t-6e4):null;if(!ja)return null;const o=okolo().filter(x=>x.s!=c),d=o[0]?.d;if(!(d<60))return null;
  const pesi=odhad(o[0].s).WALK.s<=1800,k=o.slice(0,9).filter(x=>x.d<=Math.max(d+3,d*1.5)&&Spojenia.pozna(x.s.id)).map(x=>({id:x.s.id,min:odhad(x.s)[pesi?"WALK":"CAR"].s/60+1})).filter(x=>!pesi||x.min<=50);
  return Spojenia.vyber(k,c.id,t-6e4)}
let bez0="";const chybaPolohy=t=>{bez0=t};
window.poloha=(lat,lon,acc)=>{ja={lat,lon,acc:acc||0};chybaPolohy("");
  if(!$("vysledky").hidden&&!cakaCiel){
    // prva poloha byva hruba: ak ju presnejsia opravi a lepsia je ina stanica, vyberie sa znova
    if(vyber&&!rucne&&vyber.ciel==ciel&&Date.now()-vyber.kedy<6e4&&!okno.open&&km(ja,vyber)*1e3>Math.max(300,ja.acc)){vyber={...ja,ciel,kedy:vyber.kedy};const x=najlepsia(ciel,Date.now());if(x&&x.id!=z.id)return chod(ciel)}
    Mapa.ja(ja);const d=trasa&&km(ja,trasa.odkial)*1e3;if(!trasa||d>Math.max(60,Math.min(ja.acc,300)*.6)&&Date.now()-trasa.kedy>2e4)hladajCestu();return}
  if(!rucne){const n=najblizsia();if(km(ja,n)>60){z=null;chybaPolohy("V okolí nie je žiadna stanica zo zoznamu. Vyber ju ručne.")}else z=n}
  if(!$("domov").hidden&&!$("kam").value)navrhy();
  if(cakaCiel){const c=cakaCiel;cakaCiel=null;chod(c)}};
window.polohaChyba=d=>{if(ja||z)return;chybaPolohy(d=="zakazana" ?window.WEB?"Stránka nemá povolenú polohu. Povoľ ju v nastaveniach prehliadača alebo vyber stanicu.":"Appka nemá povolenú polohu. Povoľ ju v nastaveniach telefónu alebo vyber stanicu.":d=="vypnuta"?"Poloha je v telefóne vypnutá. Zapni ju alebo vyber stanicu.":"Polohu sa nepodarilo zistiť. Vyber stanicu.");if(cakaCiel){const c=cakaCiel;cakaCiel=null;chod(c)}};

/* platnost cestovneho poriadku */
const G=window.GRAFIKON||{},dnes=()=>new Date().toLocaleDateString("sv-SE",{timeZone:"Europe/Bratislava"}).replace(/-/g,"");
const datum=s=>`${+s.slice(6)}. ${+s.slice(4,6)}. ${s.slice(0,4)}`;
const stary=()=>!!(G.stiahnuty&&G.do&&dnes()>G.do);
const vystraha=()=>stary()?`Pozor, služba má ešte starý cestovný poriadok, platil do ${datum(G.do)}. Časy si over u dopravcu.`:"";
function oDatach(){const t=+(Most.overene?.()||0);if(!G.stiahnuty)return window.WEB?"Zoznam staníc sa ešte neobnovil.":"Zoznam staníc sa ešte neobnovil, stiahne sa sám po pripojení na internet.";
  return`${G.do?`Cestovný poriadok platí do ${datum(G.do)}. `:""}${t?`Naposledy overený ${den(t)} o ${cas(t)}.`:""}`}
let cakaObnova=false;
window.noveStanice=()=>{if(!$("domov").hidden&&!$("kam").value&&!okno.open)location.reload();else cakaObnova=true};

/* hladanie stanice bez diakritiky, casti slov v lubovolnom poradi */
function najdi(q){const c=bez(q).split(" ").filter(Boolean);if(!c.length)return[];const p=c.join(" ");
  return S.map(s=>{if(!c.every(x=>s.w.some(y=>y.startsWith(x))))return;return{s,v:(s.b==p?1e6:0)+(s.b.startsWith(p)?1e4:0)+s.p}}).filter(Boolean).sort((a,b)=>b.v-a.v).slice(0,7).map(x=>x.s)}
const riadok=(s,v,pod)=>`<button class="riadok" data-s="${s.id}"><span>${e(s.n)}${pod?`<small>${e(pod)}</small>`:""}</span>${v?`<span>${v}</span>`:""}</button>`;
/* posledne ciele: namiesto navodu, aj s najblizsim vlakom, ak je znama poloha */
const naposledy=()=>pam.get("ciele",[]).map(i=>podlaId.get(i)).filter(Boolean);
const zapamataj=s=>pam.set("ciele",[s.id,...pam.get("ciele",[]).filter(i=>i!=s.id)].slice(0,4));
let posK="",posH="";
function posledne(){const v=naposledy(),t=Date.now(),b=!v.length||!Spojenia.pripravene()?null:rucne?z:ja&&okolo()[0].d<=60?ja:null,tu=s=>b&&km(b,s)<1.5,k=[v.map(s=>s.id),b&&[Math.floor(t/6e4),rucne,b.lat.toFixed(3),b.lon.toFixed(3)]].join();if(k==posK)return posH;posK=k;
  const o=v.filter(s=>v.length<2||!tu(s)).slice(0,3).map(s=>{const x=b&&!tu(s)?najlepsia(s,t):null;if(!x)return riadok(s);
    const st=podlaId.get(x.id),u=uprav(x.spojenie,st,s)?.useky[0];return u?riadok(s,`<b>${cas(u.o)}</b><small>${den(u.o)!=den(t)?den(u.o):`o ${trva(Math.max(0,min(u.o-t)))}`}</small>`,`${u.nad?"náhradný autobus ":""}zo stanice ${st.n}`):riadok(s)});
  return posH=o.length?`<h2 class="naposledy">Naposledy</h2>`+o.join(""):""}
let navrhyH="";
function navrhy(){const q=$("kam").value;let h="";
  if(bez(q)){const n=najdi(q);h=n.length?n.map(s=>riadok(s)).join(""):`<p class="popis">Takú vlakovú stanicu nepoznám. Skús iba začiatok názvu.</p>`}
  else h=posledne();
  $("zo").hidden=!(rucne&&z);if(rucne&&z)$("zoStanice").textContent=`Zo stanice ${z.n}`;
  if(h!=navrhyH)$("navrhy").innerHTML=navrhyH=h;$("navod").hidden=!!h||!!(rucne&&z)} // bez zmeny sa neprekresluje, inak by poloha prerusila tuknutie
$("kam").addEventListener("input",navrhy);
$("kam").addEventListener("keydown",v=>{if(v.key=="Enter"){const n=najdi($("kam").value)[0];if(n)chod(n)}});
$("navrhy").addEventListener("click",v=>{const b=v.target.closest("[data-s]");if(b)chod(podlaId.get(b.dataset.s))});

/* okno zdola */
let volba=null;
function otvor(h){okno.innerHTML=h+`<button class="tlacidlo druhe" data-zavri>Zavrieť</button>`;if(!okno.open)okno.showModal();okno.scrollTop=0}
okno.addEventListener("click",v=>{if(v.target==okno||v.target.closest("[data-zavri]"))return okno.close();const b=v.target.closest("[data-s]");if(b&&volba){const f=volba;okno.close();f(podlaId.get(b.dataset.s))}});
function vyberOdkial(potom,sprava){const zoznam=q=>bez(q)?najdi(q).map(s=>riadok(s,ja?dlzka(km(ja,s)):"")).join(""):ja?okolo().slice(0,6).map(x=>riadok(x.s,dlzka(x.d))).join(""):"";
  otvor(`<h2>Odkiaľ ideš?</h2>${sprava?`<p class="stred">${e(sprava)}</p>`:""}<label class="pole"><small>Východzia stanica</small><input id="odk" autocomplete="off" spellcheck="false"></label><div class="zoznam" id="odkZ">${zoznam("")}</div>${rucne?`<button class="tlacidlo" id="gps">Použiť moju polohu</button>`:""}`);
  volba=s=>{z=s;rucne=true;chybaPolohy("");potom?.()};
  $("odk").oninput=()=>$("odkZ").innerHTML=zoznam($("odk").value);
  if($("gps"))$("gps").onclick=()=>{const c=ciel;okno.close();rucne=false;z=null;if(ja)window.poloha(ja.lat,ja.lon,ja.acc);Most.poloha();chod(c)}}
okno.addEventListener("close",()=>{volba=null;if($("vysledky").hidden)zaostri()});

/* mapa trati: kadial vlak naozaj ide, aj ked cestou nestoji */
const susedia=new Map(S.map(s=>[s,[]])),trasy=new Map;
for(const[a,v]of Object.entries(TRATE))for(const b of v){const x=S[a],y=S[b],w=Math.max(.05,km(x,y))**1.25;susedia.get(x).push([y,w]);susedia.get(y).push([x,w])} // mocnina uprednostni kratke useky pred rychlikovym skokom
function cesta(a,b){const k=a.id+b.id;if(trasy.has(k))return trasy.get(k);const d=new Map([[a,0]]),z0=new Map,hot=new Set;let v=[a,b];
  for(;;){let u=null;for(const[x,h]of d)if(!hot.has(x)&&(u==null||h<d.get(u)))u=x;if(!u)break;if(u==b){v=[b];while(z0.has(v[0]))v.unshift(z0.get(v[0]));break}hot.add(u);for(const[x,w]of susedia.get(u)){const h=d.get(u)+w;if(!(h>=d.get(x))){d.set(x,h);z0.set(x,u)}}}
  trasy.set(k,v);return v}
const stanica=x=>podlaId.get(String(x.stopId||"").replace("sk-zsr_",""));
/* obchadzka: cestou prejdes ciel alebo sa vratis cez vychodziu stanicu */
const trat=st=>st.flatMap((x,i)=>!i?[x]:x==st[i-1]?[]:cesta(st[i-1],x).slice(1));
function jeObchadzka(useky,od,kam){const c=trat(useky.flatMap(u=>u.body).filter(Boolean));return c.slice(0,-1).includes(kam)?kam.n:c.slice(1).includes(od)?od.n:""}

/* nahradne autobusy: grafikon ZSR ich vedie ako vlaky, prezradi ich az zoznam vyluk ZSSK (vyluky.js) */
const NAD=(window.VYLUKY?.zoznam||[]).filter(v=>v.nad).map(v=>({...v,cisla:new Set(v.vlaky.map(x=>x.replace(/\D/g,"")))}));
const kdeStoji=(u,s)=>u.nad?.zast[s?.id]||{};
function nahrada(vlak,body,o){const c=(vlak.match(/\d+/)||[])[0],d=new Date(o).toLocaleDateString("sv-SE",{timeZone:"Europe/Bratislava"});
  for(const v of NAD){if(!v.cisla.has(c)||!v.dni.some(([a,b])=>a<=d&&d<=b))continue;
    const t=trat(body),a=podlaId.get(v.zi),b=podlaId.get(v.ki);let i=0,j=t.length-1;if(j<1)continue;
    if(a&&b){const u=new Set(cesta(a,b)),h=t.map((x,k)=>k<t.length-1&&u.has(x)&&u.has(t[k+1]));i=h.indexOf(true);j=h.lastIndexOf(true)+1;if(i<0)continue} // autobus ide iba v useku vyluky
    return{cely:!i&&j==t.length-1,od:t[i],kam:t[j],zast:v.zast||{},miesto:i?null:v.zast?.[t[0].id]||{},listok:v.listok!==0,bicykel:v.bicykel!==0}}
  return null}
const BUS='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 16.5V7a2 2 0 0 1 2-2h12.5A3.5 3.5 0 0 1 21 8.5v8zM3 11h18M9 5v6M15 5v6"/><circle cx="7.5" cy="17.5" r="1.8"/><circle cx="16.5" cy="17.5" r="1.8"/></svg>';
/* prvy usek: kam prist; dalsie useky: medzi ktorymi stanicami autobus ide */
const oAutobuse=(u,prvy)=>{const n=u.nad,m=n.miesto;return prvy&&m?m.x?"Náhradný autobus tu nestojí":`Náhradný autobus ${m.z?`zo zastávky ${m.z}`:m.p?"spred stanice":m.t||"(zastávku si over na stanici)"}`:`${n.od.n} – ${n.kam.n}: náhradný autobus`};

/* spojenia */
function ukazVysledky(nadpis){spoje=[];kurzor=null;trasa=null;vybrany=null;pocet=5;zrusene=[];nacitane=0;Spojenia.zive();$("domov").hidden=true;$("vysledky").hidden=false;$("cesta").hidden=true;$("paticka").hidden=true;scrollTo(0,0);$("trasa").textContent=nadpis;stav("")}
async function chod(s){ciel=s;blizsia=null;$("kam").blur();Most.zavriKlavesnicu?.();
  if(!z&&!bez0){cislo++;cc++;hlada=false;nacitavam=false;cakaCiel=s;Most.potrebujePolohu?.();ukazVysledky(s.n);$("popis").innerHTML='Zisťujem, kde si…<br><button class="odkaz" id="rucne">Zadať stanicu ručne</button>';$("rucne").onclick=()=>{domov(true);ciel=s;vyberOdkial(()=>chod(s))};kostry();return}
  if(!z){domov(true);ciel=s;return vyberOdkial(()=>chod(s),bez0)}
  if(s==z){domov(true);ciel=s;return vyberOdkial(()=>chod(s),`Najbližšia stanica k tebe je práve ${s.n}. Vyber inú, z ktorej chceš ísť.`)}
  const moje=++cislo;cc++;hlada=false;nacitavam=false;zapamataj(s);
  if(!Spojenia.pripravene()){ukazVysledky(rucne?`${z.n} – ${s.n}`:s.n);$("popis").textContent="Hľadám najbližšie vlaky…";kostry();toci(true);await Promise.race([poriadok,new Promise(f=>setTimeout(f,2500))]);if(moje!=cislo)return}
  if(ja&&!rucne){vyber={...ja,ciel:s,kedy:vyber?.ciel==s?vyber.kedy:Date.now()};const x=najlepsia(s,Date.now()),n=okolo()[0].s;if(x){z=podlaId.get(x.id);if(z!=n&&n!=s)blizsia=n}}
  ukazVysledky(`${z.n} – ${s.n}`);hladaj();if(ja)hladajCestu()}
const kostry=()=>$("spoje").innerHTML=`<div class="kostra vys"></div>`.repeat(3);
/* stav obnovenia pod nadpisom: vzdy vidno, co sa deje a z kedy su udaje */
let stavCas=0;
function stav(t,druh){clearTimeout(stavCas);const s=$("stav");s.textContent=t;s.className="stav"+(druh?" "+druh:"")}
const stavBezny=()=>stav(nacitane?`Aktualizované o ${cas(nacitane)}`:"");
function toci(a,svetle){$("obnov").classList.toggle("toci",a);$("obnov").disabled=a;$("spoje").classList.toggle("obnovuje",a&&!svetle&&spoje.length>0)}
/* POVAŽAN -> Považan; znacka dopravcu ani NAD nie je meno vlaku */
const menoVlaku=m=>!m||/^(nad|regiojet|leo express|railjet xpress)$/i.test(m)?"":m.split(" ").map(w=>w!=w.toUpperCase()?w:w=="EXPRES"?"expres":w[0]+w.slice(1).toLowerCase()).join(" ");
function uprav(o,odkial=z,kam=ciel){const meno=x=>stanica(x)?.n||x.name,useky=o.legs.filter(l=>l.mode!="WALK").map(l=>{const c=x=>Date.parse(x),vlak=l.displayName||l.routeShortName||"Vlak",body=[l.from,...(l.intermediateStops||[]),l.to].map(stanica);return{
    vlak,nad:nahrada(vlak,body.filter(Boolean),c(l.from.scheduledDeparture||l.scheduledStartTime||l.startTime)),meno:menoVlaku(l.routeLongName),dopravca:l.agencyName||"",smer:l.smer?podlaId.get(l.smer)?.n||"":l.headsign||"",tripId:l.tripId,
    body,od:meno(l.from),kam:meno(l.to),o:Math.max(c(l.from.departure||l.startTime),c(l.from.scheduledDeparture||l.scheduledStartTime)||0),op:c(l.from.scheduledDeparture||l.scheduledStartTime),p:c(l.to.arrival||l.endTime),pp:c(l.to.scheduledArrival||l.scheduledEndTime),
    zive:!!l.realTime,zrusene:!!(l.cancelled||l.from.cancelled||l.to.cancelled),
    st:(l.intermediateStops||[]).filter(x=>!x.cancelled).map(x=>({n:meno(x),t:c(x.departure||x.arrival),s:stanica(x)}))}});
  if(!useky.length)return;const a=useky[0],b=useky.at(-1);
  return{sur:o,useky,obch:useky.length>1?jeObchadzka(useky,odkial,kam):"",o:a.o,op:a.op,p:b.p,pp:b.pp,zrusene:useky.some(u=>u.zrusene),k:useky.map(u=>u.op+(u.vlak.match(/\d+/)||[u.vlak])[0]).join("|")+"|"+b.pp}}
const hladaj=dalej=>doma()?hladajDoma(dalej):hladajSluzbu(dalej);
/* vysledok je hned z poriadku v telefone, s meskaniami sa prerata, ked ich sluzba posle */
function hladajDoma(dalej){const moje=++cislo;nacitavam=false;if(dalej)pocet=spoje.length+5;else if(Date.now()-nacitane>6e5)Spojenia.zive();
  zistujem=true;vypocitaj();return meskania(moje,dalej)}
function vypocitaj(){const t=Date.now(),r=Spojenia.hladaj(z.id,ciel.id,t-6e4,pocet),n=(r?.itineraries||[]).map(x=>uprav(x)).filter(Boolean),k=new Set(n.map(s=>s.k)),po=kurzor=r?.nextPageCursor||null;
  spoje=[...n,...zrusene.filter(s=>!k.has(s.k)&&s.op>t-6e4&&(!po||s.op<po))].sort((a,b)=>a.o-b.o||a.p-b.p);kresli();if(ja&&nastup()!=(trasa?.s||z))hladajCestu()}
/* Odchody zo stanice na najblizsie 3 hodiny a pri zvyraznenom spojeni kazdy vlak zvlast. Pyta sa od casu pred 10 minutami,
   lebo vlak, ktory mal uz odist a mesko, sa este da stihnut. */
let pokryte=0;
async function meskania(moje,dalej){const t=Date.now(),blizke=s=>s.op-t<108e5,b=spoje.filter(blizke),od=t-6e5,po=Math.max(...b.map(s=>s.op))+6e4,hotovo=(x,d)=>{zistujem=false;toci(false);kresli();if(x)stav(x,d)};
  if(!b.length){nacitane=t;return hotovo("Podľa cestovného poriadku")}
  if(dalej&&t-nacitane<6e4&&po<=pokryte)return hotovo();
  toci(true,true);stav("Zisťujem meškania…");const vlaky=new Map;let chyba=null,ok=0; // tripId -> co o vlaku vie sluzba
  const jeden=i=>stiahni("/api/v5/trip?"+new URLSearchParams({tripId:i,detailedLegs:"false"})).then(d=>{const zast=new Map,r={zast,zive:false,zrusene:false};for(const l of d.legs||[]){r.zive||=!!l.realTime;r.zrusene||=!!(l.cancelled||l.tripCancelled);for(const x of[l.from,...(l.intermediateStops||[]),l.to])zast.set(x.stopId,x)}vlaky.set(i,r);ok++}).catch(()=>{}),
    podrobne=()=>{const v=vyznacene();return Promise.all((v&&blizke(v)?v.useky:[]).filter(u=>!vlaky.get(u.tripId)?.zast).slice(0,3).map(u=>jeden(u.tripId)))},
    tabula=()=>stiahni("/api/v5/stoptimes?"+new URLSearchParams({stopId:"sk-zsr_"+z.id,time:new Date(od).toISOString(),arriveBy:"false",n:Math.min(90,Spojenia.odchody(z.id,od,po).length+10)})).then(d=>{for(const x of d.stopTimes||[]){const p=x.place;if(!vlaky.get(x.tripId)?.zast)vlaky.set(x.tripId,{posun:Date.parse(p.departure)-Date.parse(p.scheduledDeparture),zive:!!x.realTime,zrusene:!!(x.cancelled||x.tripCancelled||p.cancelled)})}ok++;pokryte=po}).catch(x=>{chyba=x});
  await Promise.all([podrobne(),tabula()]);await new Promise(f=>setTimeout(f,Math.max(0,500-(Date.now()-t))));if(moje!=cislo)return; // nech je vidno, ze sa nieco deje
  if(!ok){nacitane=Date.now();pokryte=0;return hotovo(chyba?.kod==-1?"Bez internetu, časy sú podľa cestovného poriadku":"Meškania teraz neviem zistiť, časy sú podľa cestovného poriadku")}
  const zr=u=>vlaky.get(u.tripId)?.zrusene,zapis=()=>{const m=new Map(zrusene.filter(s=>s.useky.some(u=>u.zrusene&&(!vlaky.has(u.tripId)||zr(u)))).map(s=>[s.k,s]));
    for(const s of spoje)if(!s.zrusene&&s.useky.some(zr))m.set(s.k,uprav({legs:s.sur.legs.map(l=>zr(l)?{...l,cancelled:true}:l)}));zrusene=[...m.values()];Spojenia.zive(vlaky);vypocitaj()};
  zapis();const n=ok;await podrobne();if(moje!=cislo)return;if(ok>n)zapis(); // meskanie mohlo zmenit pripoj, preto druhe kolo
  nacitane=Date.now();hotovo("Aktualizované práve teraz","ok");stavCas=setTimeout(stavBezny,4000)}
async function hladajSluzbu(dalej){if(nacitavam&&dalej)return;const moje=++cislo,od=Date.now();nacitavam=true;$("dalsie").disabled=true;
  if(dalej)$("dalsie").textContent="Hľadám ďalšie…";else{toci(true);if(spoje.length)stav("Obnovujem…")}
  if(!spoje.length){$("popis").textContent="Hľadám najbližšie vlaky…";kostry()}
  const p=new URLSearchParams({fromPlace:"sk-zsr_"+z.id,toPlace:"sk-zsr_"+ciel.id,transitModes:"RAIL",directModes:"",numItineraries:"5",detailedTransfers:"false",detailedLegs:"false"});
  if(dalej&&typeof kurzor=="string")p.set("pageCursor",kurzor);
  const bolo=spoje.length>0,hotovo=async()=>{if(bolo&&!dalej)await new Promise(f=>setTimeout(f,Math.max(0,700-(Date.now()-od))));return moje==cislo}; // obnovenie musi byt vidno, aj ked je bleskove
  try{const d=await stiahni("/api/v5/plan?"+p);if(!await hotovo())return;
    const nove=(d.itineraries||[]).map(x=>uprav(x)).filter(Boolean),m=new Map((dalej?spoje:[]).map(s=>[s.k,s]));nove.forEach(s=>{if(!m.has(s.k))m.set(s.k,s)});
    spoje=[...m.values()].sort((a,b)=>a.o-b.o||a.p-b.p);kurzor=d.nextPageCursor||null;if(!dalej)nacitane=Date.now();nacitavam=false;toci(false);kresli();if(ja&&nastup()!=(trasa?.s||z))hladajCestu();
    if(dalej){if(!nove.length)$("dalsie").textContent="Ďalšie vlaky už nie sú"}
    else{stav("Aktualizované práve teraz","ok");stavCas=setTimeout(stavBezny,4000)}}
  catch(x){if(!await hotovo())return;nacitavam=false;toci(false);const t=x.kod==-1?"Nie je internet. Skontroluj pripojenie a skús to znova.":x.kod==429?"Priveľa hľadaní naraz. Počkaj minútu a skús to znova.":x.kod==400||x.kod==404||x.kod==422?"Jednu zo staníc služba so spojeniami nepozná.":"Služba so spojeniami teraz neodpovedá. Skús to o chvíľu.";
    if(spoje.length){kresli();stav(`${t} Vidíš údaje z ${cas(nacitane)}.`,"zle-text")}
    else{$("spoje").innerHTML="";$("popis").innerHTML=`<span class="zle-text">${t}</span>`;$("dalsie").disabled=false;$("dalsie").textContent="Skúsiť znova"}
    $("paticka").hidden=false}}

/* cesta na stanicu: skutocne trasy po cestach a chodnikoch */
let trasa=null,vybrany=null,cc=0,hlada=false;
const SP=[["WALK","Pešo"],["BIKE","Bicyklom"],["CAR","Autom"]];
const prvy=()=>spoje.find(s=>s.o>Date.now()-3e4&&!s.zrusene)?.useky[0],inde=new Map;
const nastup=()=>{const m=prvy()?.nad?.miesto;if(!m?.g)return z;const k=z.id+m.z;if(!inde.has(k))inde.set(k,{...z,lat:m.g[0],lon:m.g[1],zastavka:m.z});return inde.get(k)};
const odhad=s=>{const d=km(ja,s)*1300;return{odhad:true,WALK:{s:d/1.3,m:d,b:[]},BIKE:{s:d/4,m:d,b:[]},CAR:{s:d/9+60,m:d,b:[]}}};
const sposob=()=>{if(!trasa)return null;if(vybrany&&trasa[vybrany])return vybrany;if(trasa.WALK&&trasa.WALK.s<=1800)return"WALK";return trasa.CAR?"CAR":trasa.BIKE?"BIKE":trasa.WALK?"WALK":null};
const chodza=()=>{const s=sposob();return s?Math.max(1,Math.ceil(trasa[s].s/60)):0};
/* odhad je hned, presna trasa ho o chvilu nahradi; strop podla vzdialenosti, inak sluzba hlada aj pol minuty */
let hladaS=null;
async function hladajCestu(){const s=nastup();if(hlada&&hladaS==s)return;const kto=++cc,od=ja&&{...ja};if(!od||km(od,s)>150){trasa=null;kresliCestu();return}
  const o=odhad(s),stara=trasa?.s==s&&!trasa.odhad?trasa:null;if(!stara){trasa={...o,s,odkial:od,kedy:0,caka:true};kresliCestu(true);if(spoje.length)kresli()}
  const strop=Math.round(Math.min(3600,Math.max(900,(o.WALK.s<=1800?o.WALK:o.CAR).s*1.7+300))),t={};hlada=true;hladaS=s;
  try{const d=await stiahni("/api/v5/plan?"+new URLSearchParams({fromPlace:od.lat.toFixed(5)+","+od.lon.toFixed(5),toPlace:s.lat+","+s.lon,transitModes:"",directModes:"WALK,BIKE,CAR_DROPOFF",maxDirectTime:strop,detailedTransfers:"false",detailedLegs:"true"}));
    for(const x of d.direct||[]){const q=x.legs.filter(l=>l.legGeometry?.points);if(!q.length)continue;const k=["CAR","BIKE"].find(k=>q.some(l=>l.mode==k))||"WALK",c={s:x.duration,m:q.reduce((a,l)=>a+(l.distance||0),0),b:q.flatMap(l=>Mapa.rozbal(l.legGeometry.points))};if(!t[k]||c.s<t[k].s)t[k]=c}
    if(!SP.some(p=>t[p[0]]))throw 0}
  catch{if(kto!=cc)return;hlada=false;if(stara){stara.kedy=Date.now();return}trasa={...o,s,odkial:od,kedy:Date.now()};kresliCestu();if(spoje.length)kresli();return}
  if(kto!=cc)return;hlada=false;for(const[k]of SP)t[k]||={...o[k],asi:true};
  trasa={...t,s,odkial:od,kedy:Date.now()};kresliCestu(!stara);if(spoje.length)kresli()}
function kresliCestu(zarovnat){const c=$("cesta");if(!trasa){c.hidden=true;return}const bola=c.hidden;c.hidden=false;const sp=sposob(),t=trasa[sp];
  $("sposob").innerHTML=SP.map(([k,n])=>`<button data-k="${k}" aria-pressed="${k==sp}" ${trasa[k]?"":"disabled"}>${n}<b>${trasa[k]?(trasa.odhad||trasa[k].asi?"asi ":"")+trva(Math.max(1,Math.ceil(trasa[k].s/60))):"–"}</b></button>`).join("");
  const p=ja.acc>150?` Poloha je len približná, s odchýlkou asi ${dlzka(ja.acc/1e3)}.${ja.acc>2000?" Ak stanica nesedí, ťukni na názov hore a vyber inú.":""}`:"";
  const m=prvy()?.nad?.miesto,b=trasa.s.zastavka?`Cesta vedie na zastávku ${trasa.s.zastavka}. `:m?.z||m?.t?"Cesta vedie na stanicu, autobus stojí inde. ":"";
  $("cestaPopis").textContent=((blizsia?`Bližšie je ${blizsia.n}, ale odtiaľto budeš v cieli skôr. `:"")+b+(trasa.odhad&&!trasa.caka?"Presná trasa sa nenačítala, časy sú odhad.":"")+p).trim();
  const ok=Mapa.priprav($("mapa"));$("ramik").hidden=!ok;if(ok){Mapa.stanica(trasa.s,trasa.s.zastavka&&BUS);Mapa.ja(ja);if(bola)Mapa.velkost();Mapa.trasa(t.b.length?t.b:[[ja.lon,ja.lat]],ja,trasa.s,zarovnat||bola)}}
$("sposob").addEventListener("click",v=>{const b=v.target.closest("[data-k]");if(!b||b.disabled)return;vybrany=b.dataset.k;kresliCestu(true);if(spoje.length)kresli()});
const celaMapa=a=>{if(a==$("cesta").classList.contains("cela"))return;$("cesta").classList.toggle("cela",a);document.body.style.overflow=a?"hidden":"";Mapa.pohyb(a);Mapa.velkost()};
$("zvacsi").onclick=()=>celaMapa(true);$("zmensi").onclick=()=>celaMapa(false);$("cela").onclick=()=>Mapa.ukaz();
function meska(u){if(u.zrusene)return`<small class="zle-text">zrušený</small>`;if(!u.zive)return zistujem&&u.op-Date.now()<108e5?"<small></small>":`<small>meškanie nehlásené</small>`;const m=min(u.o-u.op);return m>0?`<small class="zle-text">mešká ${m} min</small>`:"<small>ide načas</small>"}
/* prvy vlak, ktory sa da stihnut */
const stihne=s=>{const w=chodza();return!(w&&w<=120&&s.o-Date.now()<w*6e4)};
const vyznacene=()=>{const ide=spoje.filter(s=>s.o>Date.now()-3e4&&!s.zrusene);return ide.find(s=>!s.obch&&stihne(s))||ide.find(stihne)||ide.find(s=>!s.obch)||ide[0]};
function kresli(){const t=Date.now();$("dalsie").textContent=kurzor||!spoje.length?"Neskoršie vlaky":"Ďalšie vlaky už nie sú";$("dalsie").disabled=!kurzor;
  const zive=spoje.filter(s=>s.o>t-3e4),n=vyznacene();
  $("popis").innerHTML=n?`<span class="zle-text">${vystraha()}</span>`:spoje.length?"Tieto vlaky už odišli. Obnov hľadanie.":"Žiadne vlakové spojenie sa nenašlo.";$("paticka").hidden=false;
  $("spoje").innerHTML=zive.map(s=>{const i=spoje.indexOf(s),u=s.useky,pr=u.length-1,ost=u.slice(1).find(x=>x.zrusene);
    const pz=s.zrusene||stihne(s)?"":`${SP.find(p=>p[0]==sposob())[1].toLowerCase()} asi nestihneš`,cak=u.slice(1).map((x,j)=>Math.max(0,min(x.o-u[j].p)));
    const zo=u[0].body[0],do_=u.at(-1).body.at(-1);
    const info=[zo&&zo!=z?`zo stanice ${e(zo.n)}`:"",do_&&do_!=ciel?`do stanice ${e(do_.n)}`:"",s.obch?"obchádzka, vraciaš sa späť":"",pr?"":!u[0].nad?"priamy vlak":u[0].nad.cely?"bez prestupu":"",den(s.o)!=den(t)?den(s.o):"",pz].filter(Boolean).join(", ");
    return`<button class="karta spoj${s==n?" vybrana":""}${s.obch?" obch":""}${pr?" sprestupom":""}" data-i="${i}"><div><b>${cas(s.o)} – ${cas(s.p)}</b><span>${trva(min(s.p-s.o))}</span></div>
    ${pr?`<strong class="pr"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 8h14l-4-4M20 16H6l4 4"/></svg>${pr} ${pr==1?"prestup":pr<5?"prestupy":"prestupov"}: ${u.slice(1).map(x=>e(x.od)).join(", ")}</strong>`:""}${u.map((x,j)=>x.nad?`<strong class="pr">${BUS}<span>${e(oAutobuse(x,!j))}</span></strong>`:"").join("")}
    <span class="pas">${u.map((x,j)=>`${j?`<i class="${cak[j-1]<6?"kratky":""}">${cak[j-1]} min</i>`:""}<em style="flex-grow:${Math.max(1,min(x.p-x.o))}">${x.nad?.cely?BUS:""}${e(x.vlak.replace(/ /g,"\u00a0"))}</em>`).join("")}</span>
    <div><small class="nazov">${info}</small>${ost?`<small class="zle-text">zrušený prípoj</small>`:meska(u[0])}</div></button>`}).join("")}
$("spoje").addEventListener("click",v=>{const b=v.target.closest("[data-i]");if(!b)return;const s=spoje[b.dataset.i];
  otvor(`<h2>${cas(s.o)} – ${cas(s.p)}</h2>${s.obch?`<p class="prestup">Obchádzka: vlak ide cez stanicu ${e(s.obch)} ďalej a po prestupe sa vraciaš. Over si, na akú trasu potrebuješ lístok.</p>`:""}`+s.useky.map((u,i)=>{const pred=s.useky[i-1],r=(t,n,k,s)=>{const m=kdeStoji(u,s);return`<span class="${k}">${cas(t)}</span><span class="${k}">${e(n)}${m.x?"<small>autobus tu nestojí</small>":m.z?`<small>zastávka ${e(m.z)}</small>`:m.t?`<small>${e(m.t)}</small>`:""}</span>`},n=u.nad;
    return(pred?`<p class="prestup">Prestup ${trva(Math.max(0,min(u.o-pred.p)))}${pred.kam!=u.od?`, prejdi na stanicu ${e(u.od)}`:""}</p>`:"")+`<div class="karta"><h3>${n?.cely?"Náhradný autobus":e(u.vlak)+(u.meno?` ${e(u.meno)}`:"")}</h3><a class="kde" href="${STRANKY}vlaky/${bez(u.vlak).replace(/ /g,"-")}/">Kde je vlak</a><small class="tlmene">${n?.cely?`za vlak ${e(u.vlak)}, `:""}${e(u.dopravca)}${u.smer?`, smer ${e(u.smer)}`:""}</small>${meska(u)}${n&&!n.cely?`<p>Medzi stanicami ${e(n.od.n)} a ${e(n.kam.n)} ide náhradný autobus.</p>`:""}<div class="trasa">${r(u.o,u.od,"kon",u.body[0])}${u.st.map(x=>r(x.t,x.n,"med",x.s)).join("")}${r(u.p,u.kam,"kon",u.body.at(-1))}</div>${n&&!(n.listok&&n.bicykel)?`<small class="tlmene">${n.listok?"":"Lístok si kúp vopred, v autobuse sa nepredáva. "}${n.bicykel?"":"Bicykle autobus neberie."}</small>`:""}</div>`}).join(""))});
$("dalsie").onclick=()=>spoje.length?hladaj(true):hladaj();
$("obnov").onclick=()=>{if(!z||cakaCiel)return;Most.poloha();if(ja&&trasa&&Date.now()-trasa.kedy>1e4)hladajCestu();hladaj()};
$("trasa").onclick=()=>{if(!z||cakaCiel)return;const c=ciel;vyberOdkial(()=>chod(c))};
/* pisat sa da hned: kurzor v poli a otvorena klavesnica */
function zaostri(){if($("domov").hidden||okno.open)return;$("kam").focus({preventScroll:true});Most.klavesnica?.()}
window.zaostri=zaostri;
/* rucne vybrane vychodisko po navrate ostane, iba ak polohu nepozname */
function domov(ticho){celaMapa(false);cakaCiel=null;vyber=null;toci(false);if(ticho!==true&&ja)rucne=false;if(!rucne&&ja)z=null;cc++;hlada=false;trasa=null;cislo++;nacitavam=false;$("vysledky").hidden=true;$("domov").hidden=false;$("kam").value="";ciel=null;Spojenia.zive();navrhy();scrollTo(0,0);if(ticho!==true){if(cakaObnova)return location.reload();if(ja)window.poloha(ja.lat,ja.lon,ja.acc);else if(!rucne)z=null;zaostri()}}
$("spat").onclick=()=>domov();
$("moja").onclick=()=>{rucne=false;z=null;bez0="";if(ja)window.poloha(ja.lat,ja.lon,ja.acc);else Most.potrebujePolohu?.();navrhy();zaostri()};
$("info").onclick=()=>{const a=window.ADRESA||"";otvor(`<h2>O appke</h2><p>Stihnem je neoficiálna appka, nepatrí Železniciam SR ani žiadnemu dopravcovi.</p><p>${e(oDatach())}</p><p>Spojenia počíta appka sama z otvoreného cestovného poriadku ŽSR, preto fungujú aj bez internetu. Meškania dáva služba Transitous. Appka vynecháva vlaky, ktoré predbehne neskorší a rýchlejší.</p>${window.VYLUKY?`<p>Náhradné autobusy dopĺňa zo zoznamu výluk ZSSK, naposledy ${den(VYLUKY.overene)} o ${cas(VYLUKY.overene)}.${VYLUKY.zoznam.filter(v=>v.podla).map(v=>` ${e(v.z)} – ${e(v.k)} je podľa ${e(v.podla)}.`).join("")}</p>`:""}<p>Na výpočet cesty na stanicu sa tvoja poloha posiela službe Transitous. Mapu dáva OpenFreeMap, ktorý vidí, akú oblasť si prezeráš. Čas autom je bez zápch a parkovania.</p>${naposledy().length?`<p>Posledné ciele si pamätá iba tento telefón. <button class="odkaz" id="zabudni">Zabudnúť ich</button></p>`:""}${a?"":`<label class="pole"><small>Kontakt pre Transitous (e-mail alebo web)</small><input id="kontakt" autocomplete="off" value="${e(pam.get("kontakt",""))}"></label><p class="tlmene">Služba žiada kontakt na autora appky, posiela sa s každým hľadaním.</p>`}<p class="drobne">${window.WEB?'<a href="sukromie.html">Súkromie</a>, ':""}<a href="https://transitous.org/sources/">Zdroje dát</a>, <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap</a>, <a href="https://openfreemap.org">OpenFreeMap</a>${a?`, <a href="${e(a)}">Autor a kód</a>`:""}</p>`);const k=$("kontakt");if(k)k.oninput=()=>pam.set("kontakt",k.value.trim());const v=$("zabudni");if(v)v.onclick=()=>{pam.set("ciele",[]);v.parentElement.textContent="Posledné ciele sú zabudnuté."}};
document.addEventListener("click",v=>{const a=v.target.closest("a[href^=https]");if(a){v.preventDefault();Most.otvor(a.href)}});

/* zivot appky */
window.spat=()=>{if(okno.open){okno.close();return true}if($("cesta").classList.contains("cela")){celaMapa(false);return true}if(!$("vysledky").hidden){domov();return true}return false};
window.prec=()=>{odchod=Date.now()};
window.navrat=()=>{const m=odchod?min(Date.now()-odchod):0;if(!odchod)return;odchod=0;if(m>=30&&!okno.open)domov();
  bez0="";Most.poloha();if($("vysledky").hidden)zaostri();else if(z&&!cakaCiel&&Date.now()-nacitane>6e4)hladaj()};
setInterval(()=>{if($("vysledky").hidden||document.hidden||!spoje.length||nacitavam||cakaCiel)return;if(!okno.open)kresli();if(Date.now()-nacitane>18e4&&spoje.length<=8&&!okno.open)hladaj()},15e3);
if(window.SKUSKA){window.S0=i=>S[i];window.cestaT=cesta;window.kmT=km}
navrhy();Most.poloha();
/* ?kam=5613206 alebo ?kam=Trnava: odkaz z inej stranky rovno hlada; s ?od= sa na polohu nepyta. Samotne ?od= predvyplni vychodisko. */
{const u=new URL(location),n=x=>{const k=u.searchParams.get(x);return k&&(podlaId.get(k)||najdi(k)[0])},s=n("kam"),o=n("od");if(s||o||u.searchParams.has("kam")){u.searchParams.delete("kam");u.searchParams.delete("od");history.replaceState(history.state,"",u)}
  if(o&&s!=o){z=o;rucne=true;chybaPolohy("");navrhy()}if(s)chod(s);else zaostri()}
setInterval(()=>{if(!$("domov").hidden&&!document.hidden&&!$("kam").value&&!okno.open)navrhy()},15e3);
addEventListener("online",()=>{if(!$("vysledky").hidden&&z&&!cakaCiel&&!nacitavam)hladaj()});
}
