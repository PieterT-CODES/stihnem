/* Spojenia sa pocitaju priamo v telefone z cestovneho poriadku (poriadok.js), aj bez internetu.
   Ked su zname meskania, rataju sa s nimi: meskajuci vlak nestihne pripoj, zruseny sa vynecha.
   Vysledok ma tvar odpovede sluzby Transitous, preto ho zvysok appky spracuje rovnako. */
{
const PRESTUP=2,MAX=5,DEN=864e5,NIKDY=1e9,HOD=[9,30,78,174]; // najmenej minut na prestup, najviac prestupov; kolko hodin dopredu sa rata, dalej iba ak treba
let P=null,por,zac,kal,beh,vaha,peso,cisla,ziv=new Map,posledny=null;
const pasmo=new Intl.DateTimeFormat("sv-SE",{timeZone:"Europe/Bratislava",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit"});
const miestny=t=>pasmo.format(t).replace(" ","T"),posun=t=>Date.parse(miestny(t)+"Z")-Math.floor(t/1e3)*1e3;
/* zaciatok i-teho dna poriadku: poludnie minus 12 hodin, ako v GTFS, sedi aj pri zmene casu */
const den=i=>{const p=zac+i*DEN;return p-posun(p+432e5)};
const iso=t=>new Date(t).toISOString();

function nacitaj(p,stanice){if(p?.v!=1||!p.ja?.length)return false;P=p;posledny=null;ziv=new Map;por=new Map(p.st.map((s,i)=>[s,i]));cisla=new Map(p.ja.map((x,j)=>[String(x[5]),j]));
  zac=Date.UTC(+p.od.slice(0,4),p.od.slice(4,6)-1,+p.od.slice(6));kal=p.kal.map(k=>Uint8Array.from(atob(k),c=>c.charCodeAt(0)));
  beh=p.pr.map(b=>{const a=[0],d=[0];let t=0;for(let i=0;i<b.length;i+=2){t+=b[i];a.push(t);t+=b[i+1]||0;d.push(t)}return{a,d}});
  vaha=p.st.map(()=>0);peso=[];const g=[];for(const s of stanice||[]){const i=por.get(s.id);if(i!=null){vaha[i]=s.p;g.push([i,s.lat,s.lon])}}
  // stanice do 500 m od seba, napriklad Bratislava-Vinohrady a Bratislava predmestie: prejst sa da aj pesi
  for(const[i,a,b]of g)for(const[j,c,d]of g)if(i<j&&Math.abs(a-c)<.0046){const m=Math.hypot((a-c)*111200,(b-d)*111200*Math.cos(a*Math.PI/180));if(m<500){const t=Math.ceil(m*1.3/70)+1;(peso[i]||=[]).push([j,t]);(peso[j]||=[]).push([i,t])}}
  return true}

/* Prehladavanie odzadu: od poslednych vlakov k prvym si kazda stanica pamata, kedy najskor budes v cieli, ak z nej odides v danom case.
   Jeden prechod da odpoved pre vsetky stanice naraz. */
function prejdi(c,od,hod){const m0=Math.floor(od/6e4);if(posledny&&posledny.p==P&&posledny.c==c&&posledny.m0==m0&&posledny.hod>=hod)return posledny;
  const i0=Math.floor((od+posun(od)-zac)/DEN)-1,n=hod*60,vedra=new Array(n+1),jj=[],jb=[],jd=[],jr=[];
  for(let i=Math.max(0,i0);i<=i0+Math.ceil(hod/24)+1&&i<P.dni;i++){const b=Math.round(den(i)/6e4)-m0;
    for(let j=0;j<P.ja.length;j++){const x=P.ja[j],z=b+x[3];if(z>n)break;if(!(kal[x[2]][i>>3]>>(i&7)&1))continue;const l=ziv.size&&ziv.get(i*1e5+j)||beh[x[1]],o=l.d,m=o.length-1;if(l.zrusene||z+o[m-1]<0)continue;
      const v=jj.push(j)-1;jb.push(z);jd.push(i);jr.push(l);for(let p=0;p<m;p++){const t=z+o[p];if(t>=0&&t<=n)(vedra[t]||=[]).push(v*128+p)}}}
  const prof=[],T=[],s={p:P,c,m0,hod,prof,jj,jb,jd,jr},kon=new Map([[c,0],...(peso[c]||[])]);
  for(let t=n;t>=0;t--){const q=vedra[t];if(q)for(let x=q.length;x--;){const v=Math.floor(q[x]/128),p=q[x]&127,j=P.ja[jj[v]],st=P.vz[j[0]],w=st[p+1],a=jb[v]+jr[v].a[p+1];
    const r=T[v]||=Array.from({length:MAX+1},()=>({a:NIKDY,x:0,n:null}));
    if(kon.has(w))for(let k=0,z=a+kon.get(w);k<=MAX;k++)if(z<r[k].a)r[k]={a:z,x:p+1,n:null};
    if(w!=c)for(let k=1;k<=MAX;k++){let e=naj(prof,w,k-1,a+PRESTUP);if(peso[w])for(const[u,m]of peso[w]){const f=naj(prof,u,k-1,a+m);if(f&&(!e||f.a<e.a))e=f}
      if(e&&e.v!=v&&(e.a<r[k].a||e.a==r[k].a&&r[k].n&&vaha[w]>vaha[st[r[k].x]]))r[k]={a:e.a,x:p+1,n:e};
      if(r[k-1].a<=r[k].a)r[k]=r[k-1]}
    const u=prof[st[p]]||=Array.from({length:MAX+1},()=>[]);
    for(let k=0;k<=MAX;k++){const b=r[k];if(b.a==NIKDY)continue;const L=u[k],l=L[L.length-1];if(!l||b.a<l.a)L.push({d:t,a:b.a,v,p,x:b.x,n:b.n})}}}
  return posledny=s}
/* najskorsi prichod do ciela pri odchode zo stanice w o t alebo neskor */
function naj(prof,w,k,t){const L=prof[w]?.[k];if(L)for(let i=L.length;i--;)if(L[i].d>=t)return L[i];return null}
const prestupov=e=>{let n=0;while(e=e.n)n++;return n};

function vyberSpojenia(s,z,od){const v=[];
  for(const[u,m]of[[z,0],...(peso[z]||[])])for(const L of s.prof[u]||[])for(const e of L)if(e.d-m>=od)v.push({e,d:e.d-m,a:e.a,n:prestupov(e)});
  // o prestup viac sa oplati, len ak usetri aspon 5 minut; o prestup menej, len ak trva najviac o hodinu dlhsie
  return v.filter(x=>!v.some(y=>y!=x&&y.d>=x.d&&y.a<=x.a+(y.n>x.n?60:5)*(x.n-y.n)&&(y.d>x.d||y.n!=x.n||y.a<x.a||v.indexOf(y)<v.indexOf(x)))).sort((a,b)=>a.d-b.d||a.a-b.a)}

/* oznacenie vlaku, pod akym ho pozna sluzba Transitous: den a cas odchodu z prvej stanice, cislo z grafikonu */
const idVlaku=(d,j)=>`${d}_${String(Math.floor(j[3]/60)).padStart(2,0)}:${String(j[3]%60).padStart(2,0)}_sk-zsr_${j[5]}`;
/* usek cesty v tvare sluzby Transitous */
function usek(s,v,p,x){const j=P.ja[s.jj[v]],st=P.vz[j[0]],b=beh[j[1]],l=s.jr[v],z=s.m0+s.jb[v],i=s.jd[v],cas=m=>iso((z+m)*6e4),zast=q=>({name:P.st[st[q]],stopId:"sk-zsr_"+P.st[st[q]],arrival:cas(l.a[q]),scheduledArrival:cas(b.a[q]),departure:cas(l.d[q]),scheduledDeparture:cas(b.d[q])});
  const d=new Date(zac+i*DEN).toISOString().slice(0,10).replace(/-/g,""),q=[];for(let y=p+1;y<x;y++)q.push(zast(y));
  return{mode:"RAIL",displayName:j[4],routeLongName:j[6]||"",agencyName:P.dop[j[7]||0]||"",smer:P.st[st[st.length-1]],from:zast(p),to:zast(x),intermediateStops:q,realTime:!!l.zive,tripId:idVlaku(d,j)}}
function cestaZ(s,e){const legs=[];for(let x=e;x;x=x.n)legs.push(usek(s,x.v,x.p,x.x));return{legs}}

/* n najblizsich spojeni zo stanice z do ciela c od casu od; kurzor je zaciatok dalsej strany */
function hladaj(z,c,od,n=5){const a=por?.get(z),b=por?.get(c);if(a==null||b==null||a==b)return null;const konec=zac+P.dni*DEN;let v=[],s;
  // spojenie s prichodom za hranicou vypoctu nemusi byt to najlepsie, vtedy sa rata dalej
  for(const h of HOD){s=prejdi(b,od,h);v=vyberSpojenia(s,a,0);if(v.length>n&&v[n-1].a<=h*60||od+h*36e5>konec)break}
  const x=v.slice(0,n);return{itineraries:x.map(y=>cestaZ(s,y.e)),nextPageCursor:v.length>n?(s.m0+x[x.length-1].d+1)*6e4:null}}

/* ktora zo stanic v okoli je najlepsia: k = [{id,min}], min je cesta na stanicu */
function vyber(k,c,od){const b=por?.get(c);if(b==null)return null;
  for(const h of HOD){const s=prejdi(b,od,h);let r=null;
    for(const x of k){const a=por.get(x.id);if(a==null||a==b)continue;for(let i=0;i<=MAX;i++){const e=naj(s.prof,a,i,Math.ceil(x.min));if(!e)continue;const cena=e.a+5*prestupov(e)+x.min/4;if(!r||cena<r.cena-.01)r={...x,cena,e}}}
    if(r&&r.e.a<=h*60)return{id:r.id,min:r.min,spojenie:cestaZ(s,r.e)}}
  return null}

/* vlaky, ktore zo stanice odchadzaju (alebo do nej prichadzaju) medzi dvoma casmi; smer je ciel alebo vychodisko, vedla susedna zastavka */
function odchody(z,od,po,prichody){const a=por?.get(z),v=[];if(a==null)return v;const i0=Math.floor((od+posun(od)-zac)/DEN)-1;
  for(let i=Math.max(0,i0);i<=i0+1+Math.ceil((po-od)/DEN)&&i<P.dni;i++){const b=den(i),d=new Date(zac+i*DEN).toISOString().slice(0,10).replace(/-/g,"");
    for(const x of P.ja){if(!(kal[x[2]][i>>3]>>(i&7)&1))continue;const st=P.vz[x[0]],q=st.indexOf(a),kon=st.length-1;if(q<0||q==(prichody?0:kon))continue;const t=b+(x[3]+beh[x[1]][prichody?"a":"d"][q])*6e4;if(t>=od&&t<=po)v.push({t,vlak:x[4],smer:P.st[st[prichody?0:kon]],vedla:P.st[st[q+(prichody?-1:1)]],tripId:idVlaku(d,x)})}}
  return v.sort((x,y)=>x.t-y.t)}

/* Skutocne casy vlakov: m = Map(tripId -> {zive, zrusene, posun v ms} alebo {zive, zrusene, zast: Map(stopId -> zastavka zo sluzby)}).
   Bez zoznamu sa zabudnu. Vlak neodide skor, nez ma v poriadku, aj ked to sluzba predpoveda. */
function zive(m){ziv=new Map;posledny=null;if(P)for(const[id,r]of m||[]){const d=id.slice(0,8),c=cisla.get(id.slice(id.indexOf("sk-zsr_")+7)),i=(Date.UTC(+d.slice(0,4),d.slice(4,6)-1,+d.slice(6))-zac)/DEN;
    if(c==null||!(i>=0&&i<P.dni)||!r.zive&&!r.zrusene)continue;const j=P.ja[c],st=P.vz[j[0]],b=beh[j[1]],z=Math.round(den(i)/6e4)+j[3],a=[],o=[];let mes=Math.round((r.posun||0)/6e4);
    for(let q=0;q<st.length;q++){const y=r.zast?.get("sk-zsr_"+P.st[st[q]]),kedy=(x,pl)=>x?mes=Math.round(Date.parse(x)/6e4)-z-pl:mes;a[q]=b.a[q]+kedy(y?.arrival,b.a[q]);
      // sluzba niekedy da dalsie zastavky meskajuceho vlaku naraz v tej istej minute; skor, nez trva cesta, tam nemoze byt
      if(q){const jazda=b.a[q]-b.d[q-1];if(a[q]-o[q-1]<.6*jazda)a[q]=o[q-1]+jazda}o[q]=Math.max(b.d[q]+kedy(y?.departure,b.d[q]),b.d[q],a[q])}
    ziv.set(i*1e5+c,{a,d:o,zive:!!r.zive,zrusene:!!r.zrusene})}}

window.Spojenia={nacitaj,hladaj,vyber,odchody,zive,pripravene:()=>!!P,pozna:id=>!!por?.has(id),platiDo:()=>P?zac+P.dni*DEN:0};
}
