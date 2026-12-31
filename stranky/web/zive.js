/* Zive udaje na strankach stanic a vlakov. Dnesne vlaky su v stranke uz hotove, tu sa skryju tie, co odisli,
   a doplnia sa meskania zo sluzby Transitous. Pyta sa najviac raz za minutu a iba kym je stranka na ociach. */
(()=>{
const D=document,$=i=>D.getElementById(i),MIN=6e4,DEN=864e5,TZ={timeZone:"Europe/Bratislava"};
const cas=t=>new Date(t).toLocaleTimeString("sk-SK",{hour:"numeric",minute:"2-digit",...TZ}),den=t=>new Date(t).toLocaleDateString("sv-SE",TZ),datum=t=>new Date(t).toLocaleDateString("sk-SK",{day:"numeric",month:"numeric",...TZ});
const trva=m=>m<60?`${m} min`:`${Math.floor(m/60)} h${m%60?` ${m%60} min`:""}`,min=ms=>Math.round(ms/MIN);
const e=s=>String(s??"").replace(/[&<>"']/g,c=>`&#${c.charCodeAt(0)};`),bez=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[^a-z0-9]+/g," ").trim();
const sluzba=async(co,q)=>{const r=await fetch(`https://api.transitous.org/api/v5/${co}?${new URLSearchParams(q)}`,{credentials:"omit",referrerPolicy:"strict-origin-when-cross-origin",signal:AbortSignal.timeout?.(2e4)});if(!r.ok)throw r.status;return r.json()};
const nejde=x=>x==429?"Priveľa otázok naraz, meškania doplním o chvíľu.":navigator.onLine?"Meškania teraz neviem zistiť, časy sú podľa cestovného poriadku.":"Bez internetu, časy sú podľa cestovného poriadku.";
const pravidelne=(f,ako=MIN)=>{let n=0;const g=()=>{if(D.hidden||Date.now()-n<ako)return;n=Date.now();f()};g();setInterval(g,5e3);D.addEventListener("visibilitychange",g);addEventListener("online",()=>{n=0;g()});return()=>{n=0;g()}};
const skript=u=>new Promise((f,z)=>{const s=D.createElement("script");s.src=u;s.onload=f;s.onerror=z;D.head.append(s)});

/* ---- tabula stanice ---- */
if($("tabula")){const ID=$("tabula").dataset.id,H="../../",ziv={odchody:new Map,prichody:new Map},pocet={odchody:10,prichody:10},cele={};let druh=location.hash=="#prichody"?"prichody":"odchody",data=null;
 const vlaky=()=>[...$(druh).querySelectorAll("[data-t]")],kedy=x=>x.dataset.t*MIN+Math.max(0,ziv[druh].get(x.dataset.i)?.mes||0)*MIN;
 const ide=()=>{const t=Date.now()-3e4;return vlaky().filter(x=>kedy(x)>=t).sort((a,b)=>a.dataset.t-b.dataset.t)};
 function ukaz(){const v=ide(),vidno=new Set(v.slice(0,pocet[druh]));
  for(const x of vlaky()){x.hidden=!vidno.has(x);const z=ziv[druh].get(x.dataset.i),m=x.querySelector(".m");m.className="m"+(z&&(z.zrus||z.mes>0)?" zle":"");m.textContent=!z?"":z.zrus?"zrušený":z.mes>0?`mešká ${trva(z.mes)}`:z.zive?"ide načas":""}
  $("dalsie").hidden=!v.length||v.length<=pocet[druh]&&!!cele[druh];
  if(v.length<pocet[druh]&&!cele[druh])dorataj()}
 /* zoznam v stranke je iba na dnes; na vecer, zajtra a pre starsiu stranku sa vlaky dorataju z cestovneho poriadku */
 function dorataj(){const d=druh;cele[d]=true;(data||=Promise.all(["poriadok.js","spojenia.js","stanice/data.js"].map(u=>skript(H+u))).then(()=>{if(!Spojenia.nacitaj(PORIADOK,[]))throw 0})).then(()=>{const t=Date.now();let v=[];
   for(const h of[30,78,400,4e3]){v=Spojenia.odchody(ID,t-72e5,t+h*36e5,d=="prichody");if(v.length>=60)break}
   if(!v.length)return;$(d).innerHTML=v.slice(0,120).map(x=>{const c=(x.vlak.match(/\d+/)||[])[0],o=den(x.t),bus=NAHRADY.some(([n,r,u])=>n.includes(c)&&r.some(([a,b])=>a<=o&&o<=b)&&u.includes(ID)&&u.includes(x.vedla)),m=DLHE[x.vlak];
    return`<li data-t="${x.t/MIN}" data-i="${x.tripId}" hidden><a class="riadok" href="${H}vlaky/${bez(x.vlak).replace(/ /g,"-")}/" rel="nofollow"><b>${cas(x.t)}${o!=den(t)?`<small>${datum(x.t)}</small>`:""}</b><span>${e(MENA[x.smer]||"")}<small>${e(x.vlak)}${m?" "+e(m):""}${bus?", náhradný autobus":""}</small></span><span class="m"></span></a></li>`}).join("");ukaz()}).catch(()=>{cele[d]=false;data=null})}
 async function meskania(){const d=druh,t=Date.now(),v=ide().slice(0,pocet[d]),blizke=v.filter(x=>x.dataset.t*MIN-t<108e5),p=d=="prichody";$("aktual").textContent||="Zisťujem meškania…";
  const po=Math.max(t+36e5,...blizke.map(x=>x.dataset.t*MIN)),n=Math.min(80,vlaky().filter(x=>x.dataset.t*MIN>t-6e5&&x.dataset.t*MIN<=po).length+12);
  try{const r=await sluzba("stoptimes",{stopId:"sk-zsr_"+ID,time:new Date(t-6e5).toISOString(),arriveBy:p,direction:"LATER",n}),m=new Map;
   for(const x of r.stopTimes||[]){const q=x.place,s=Date.parse(p?q.scheduledArrival:q.scheduledDeparture),k=Date.parse(p?q.arrival:q.departure);if(s&&k&&(x.realTime||x.cancelled||x.tripCancelled||q.cancelled))m.set(x.tripId,{mes:min(k-s),zive:x.realTime,zrus:!!(x.cancelled||x.tripCancelled||q.cancelled)})}
   ziv[d]=m;$("aktual").textContent=`Aktualizované o ${cas(Date.now())}`}
  catch(x){$("aktual").textContent=nejde(x)}
  if(d==druh)ukaz()}
 function prepni(d){druh=d;$("odchody").hidden=d!="odchody";$("prichody").hidden=d!="prichody";$("druh").textContent=d=="odchody"?"Odchody vlakov":"Príchody vlakov";$("dalsie").textContent=d=="odchody"?"Ďalšie odchody":"Ďalšie príchody";D.querySelectorAll("[data-druh]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.druh==d));$("aktual").textContent="";ukaz()}
 prepni(druh);const hned=pravidelne(meskania);
 D.querySelectorAll("[data-druh]").forEach(b=>b.onclick=()=>{if(b.dataset.druh==druh)return;prepni(b.dataset.druh);history.replaceState(null,"",druh=="prichody"?"#prichody":location.pathname+location.search);hned()});
 $("dalsie").onclick=()=>{pocet[druh]+=15;if(ide().length<=pocet[druh]&&!cele[druh])dorataj();ukaz();hned()};
 setInterval(()=>{if(!D.hidden)ukaz()},15e3)}

/* ---- poloha vlaku ---- */
if($("vlak")){
 const pas=t=>Date.parse(new Date(t).toLocaleString("sv-SE",TZ).replace(" ","T")+"Z")-Math.floor(t/1e3)*1e3;
 const zoz=[...D.querySelectorAll("ol.trasa")],od=Date.parse(D.documentElement.dataset.den)-DEN; // prvy den v data-dni je den pred zlozenim stranky
 const zac=i=>{const p=od+i*DEN;return p-pas(p+432e5)}; // poludnie minus 12 hodin
 const jazdy=[];for(const l of zoz){const li=[...l.children],k=+li.at(-1).dataset.a;[...l.dataset.dni].forEach((x,i)=>{if(x=="1"){const z=zac(i)+l.dataset.o*MIN;jazdy.push({l,z,k:z+k*MIN,d:new Date(od+i*DEN).toISOString().slice(0,10)})}})}
 jazdy.sort((a,b)=>a.z-b.z);
 const meno=li=>(li.querySelector("a")||li.querySelector("span").firstChild).textContent;
 const kedy=j=>{const r=Math.round((Date.parse(j.d)-Date.parse(den(Date.now())))/DEN),w=["v nedeľu","v pondelok","v utorok","v stredu","vo štvrtok","v piatok","v sobotu"][new Date(j.d).getUTCDay()];return r==0?"dnes":r==1?"zajtra":`${w} ${datum(Date.parse(j.d)+432e5)}`};
 const napis=(a,b)=>{$("stav").querySelector("strong").textContent=a;$("kde").textContent=b};
 let zive=null,vsetky=false,cakam=true;
 /* jazda, o ktoru ide: ta, co je na ceste alebo docestovala pred menej nez 3 hodinami, inak najblizsia dalsia */
 function vyber(){const t=Date.now();return jazdy.filter(j=>j.z<=t&&j.k+(zive?.j==j.z?zive.mes:0)*MIN+108e5>t).at(-1)||jazdy.find(j=>j.z>t)}
 function kresli(j){const t=Date.now(),li=[...j.l.children].filter(x=>x.dataset.a),dalsia=jazdy.find(x=>x.z>Math.max(t,j.z)),z=zive&&zive.j==j.z?zive:null,n=li.length-1;zoz.forEach(l=>l.hidden=l!=j.l);
  const s=li.map((x,i)=>{const a=j.z+x.dataset.a*MIN,d=j.z+x.dataset.d*MIN,y=z?.zast?.[i],ra=y?.a||a,rd=Math.max(d,y?.d||d);return{x,pl:i<n?d:a,a:i?ra:rd,d:i<n?rd:ra}});
  s.forEach(({x,pl,a,d},i)=>{const k=i<n?d:a,mes=!!z?.zive&&min(k-pl)>0;x.classList.toggle("bol",k<t);x.classList.toggle("mes",mes);x.querySelector("b").innerHTML=cas(mes?k:pl)+(mes?`<small>${cas(pl)}</small>`:"");
   const p=x.querySelector("small.pr");if(p)p.textContent=`príchod ${cas(z?.zive?Math.max(a,j.z+x.dataset.a*MIN):j.z+x.dataset.a*MIN)}`});
  D.querySelectorAll("li.tu,li.skryte").forEach(x=>x.remove());li.forEach(x=>x.hidden=false);
  const potom=dalsia?` Najbližšie ide ${kedy(dalsia)} o ${cas(dalsia.z)}.`:"",mes=i=>Math.max(0,min((i<n?s[i].d:s[i].a)-s[i].pl)),nadpis=m=>m>0?`Mešká ${trva(m)}`:"Ide načas",ciel=`Do cieľa príde o ${cas(s[n].a)}.`;
  if(cakam&&t>=s[0].d)return napis("Zisťujem, kde je vlak","O chvíľu ukážem jeho polohu a meškanie."); // kym sluzba neodpovie, netvrdi, ze uz dosiel
  if(z?.zrus)return napis("Vlak je zrušený",`${kedy(j)=="dnes"?"Dnes":"Tentoraz"} nejde.${potom}`);
  const doCiela=` Do stanice ${meno(li[n])} má prísť o ${cas(s[n].a)}.`;
  if(t<s[0].d){const o=min(s[0].d-t),dn=kedy(j),zo=`Zo stanice ${meno(li[0])}`;if(z?.zive&&mes(0)>0)return napis(nadpis(mes(0)),`${zo} vyrazí o ${cas(s[0].d)}, nie o ${cas(s[0].pl)}.${doCiela}`);
   return napis(`${dn=="dnes"?"Vyráža":"Najbližšie ide "+dn} o ${cas(s[0].pl)}`,`${zo}${o<1?", práve teraz":o<=600?`, o ${trva(o)}`:""}.${z?.zive?" Ide načas.":""}${doCiela}`)}
  if(t>=s[n].a)return napis("Už je v cieli",`Do stanice ${meno(li[n])} ${z?.zive?`prišiel o ${cas(s[n].a)}${mes(n)>0?`, meškal ${trva(mes(n))}`:", načas"}`:`mal prísť o ${cas(s[n].pl)}`}.${potom}`);
  let i=0;while(i<n&&s[i+1].a<=t)i++;const stoji=t<s[i].d&&i>0;li[i].after($("tu").content.firstElementChild.cloneNode(true));if(stoji)li[i].classList.remove("bol");
  if(i>3&&!vsetky){li.slice(0,i).forEach(x=>x.hidden=true);const x=D.createElement("li"),b=D.createElement("button");x.className="skryte";b.textContent=`Ukázať ${i} ${i<5?"predošlé zastávky":"predošlých zastávok"}`;b.onclick=()=>{vsetky=true;kresli(j)};x.append(b);li[0].before(x)}
  napis(z?.zive?nadpis(mes(stoji?i:i+1)):"Meškanie nehlásené",`${z?.zive?"Práve":"Podľa cestovného poriadku"} ${stoji?`stojí v stanici ${meno(li[i])}, odchádza o ${cas(s[i].d)}`:`ide medzi stanicami ${meno(li[i])} a ${meno(li[i+1])}, kam príde o ${cas(s[i+1].a)}`}.${i+1<n||stoji?" "+ciel:""}`)}
 let akt=vyber();if(akt)kresli(akt);
 pravidelne(async()=>{const j=vyber();if(!j)return;if(j.z-Date.now()>108e5){zive=null;cakam=false;kresli(j);return void($("aktual").textContent="Meškanie sa ukáže pred odchodom.")}
  $("aktual").textContent||="Zisťujem meškanie…";
  try{const o=+j.l.dataset.o,r=await sluzba("trip",{tripId:`${j.d.replace(/-/g,"")}_${String(Math.floor(o/60)).padStart(2,0)}:${String(o%60).padStart(2,0)}_sk-zsr_${j.l.dataset.id}`,detailedLegs:false}),l=r.legs[0],c=x=>x?Date.parse(x):0,zast=[l.from,...(l.intermediateStops||[]),l.to].map(x=>({a:c(x.arrival),d:c(x.departure)})),p=l.to;
   // sluzba niekedy pozna meskanie iba v prvej stanici a dalsie zastavky da naraz v tej istej minute; vlak tam nemoze byt skor, nez trva cesta
   const li=[...j.l.children].filter(x=>x.dataset.a).map(x=>[+x.dataset.a,+x.dataset.d]);if(zast.length==li.length)for(let i=1;i<li.length;i++){const z=zast[i],q=Math.max(zast[i-1].d,j.z+li[i-1][1]*MIN),r=(li[i][0]-li[i-1][1])*MIN;if(z.a-q<.6*r)z.a=q+r;if(z.d)z.d=Math.max(z.d,z.a)}
   zive={j:j.z,zive:!!l.realTime,zrus:!!(l.cancelled||l.tripCancelled),zast:zast.length==li.length?zast:null,mes:Math.max(0,min(zast.at(-1).a-c(p.scheduledArrival)))};$("aktual").textContent=`Aktualizované o ${cas(Date.now())}`}
  catch(x){$("aktual").textContent=x==404?"Živé údaje o tomto vlaku služba nemá.":nejde(x)}
  cakam=false;kresli(j)});
 setInterval(()=>{const j=vyber();if(j&&!D.hidden)kresli(j)},2e4)}

/* ---- co prave mesko ---- */
if($("meskania")){const ST=$("meskania").dataset.stanice.split(" ");
 pravidelne(async()=>{$("aktual").textContent||="Zisťujem meškania…";const m=new Map;let ok=0,zle=0;
  await Promise.all([window.MENA||skript("../stanice/data.js"),...ST.map(id=>sluzba("stoptimes",{stopId:"sk-zsr_"+id,time:new Date(Date.now()-3e5).toISOString(),arriveBy:true,direction:"LATER",n:40}).then(r=>{ok++;
   for(const x of r.stopTimes||[]){const p=x.place,a=Date.parse(p.arrival),o=min(a-Date.parse(p.scheduledArrival)),c=id=>String(id||"").replace("sk-zsr_","");if(!x.tripId.includes("_sk-zsr_")||!x.realTime)continue;if(o>=3&&!x.cancelled&&!(m.get(x.tripId)?.a<=a))m.set(x.tripId,{a,o,v:x.displayName,z:c(x.tripFrom?.stopId),k:c(x.tripTo?.stopId),s:id})}}).catch(x=>{zle=x}))]);
  if(!ok)return void($("aktual").textContent=nejde(zle));const v=[...m.values()].sort((a,b)=>b.o-a.o),M=i=>e(MENA[i]||"");
  $("aktual").textContent=`Aktualizované o ${cas(Date.now())}`;
  $("meskaju").innerHTML=v.map(x=>`<li><a class="riadok" href="../vlaky/${bez(x.v).replace(/ /g,"-")}/" rel="nofollow"><b class="zle">${x.o<60?x.o:trva(x.o)}${x.o<60?"<small>min</small>":""}</b><span>${e(x.v)}${DLHE[x.v]?" "+e(DLHE[x.v]):""}<small>${M(x.z)} – ${M(x.k)}</small><small>v stanici ${M(x.s)} o ${cas(x.a)}</small></span></a></li>`).join("")||'<li class="stred">Žiadny zo sledovaných vlakov teraz nemešká viac ako 2 minúty.</li>'},3*MIN)}

/* ---- hladanie v prehlade stanic a vlakov ---- */
if($("hladaj")){const I=$("hladaj"),st=I.dataset.druh=="stanice",KOREN=D.querySelector(".znacka").getAttribute("href");let v=null;
 const zoznam=async()=>v||=st?[...D.querySelectorAll("#vsetky .odkazy a")].map(a=>({n:a.textContent,b:bez(a.textContent),h:a.getAttribute("href"),p:""})):(await skript(KOREN+"vlaky/zoznam.js"),VLAKY.map(([n,a,b])=>({n,b:bez(n),h:KOREN+"vlaky/"+bez(n).replace(/ /g,"-")+"/",p:`${a} – ${b}`})));
 const najdi=async()=>{const q=bez(I.value).split(" ").filter(Boolean);if(!q.length)return[];const s=(await zoznam()).filter(x=>q.every(k=>x.b.split(" ").some(w=>w.startsWith(k)))),c=q.join(" ");return s.map(x=>[x,(x.b==c||x.b.split(" ").includes(c)?0:x.b.startsWith(c)?1:2)*1e3+x.b.length]).sort((a,b)=>a[1]-b[1]).slice(0,8).map(x=>x[0])};
 I.oninput=async()=>{const q=I.value,s=await najdi();if(q!=I.value)return;$("najdene").innerHTML=s.map(x=>`<li><a class="riadok" href="${x.h}"><span>${e(x.n)}</span>${x.p?`<small>${e(x.p)}</small>`:""}</a></li>`).join("")||(bez(q)?`<li class="tlmene stred">${st?"Takú stanicu nepoznám. Skús iba začiatok názvu.":"Taký vlak v cestovnom poriadku nie je. Skús iba číslo."}</li>`:"")};
 I.onkeydown=async v=>{if(v.key=="Enter"){const s=(await najdi())[0];if(s)location.href=s.h}};if(I.value)I.oninput()}
})();
