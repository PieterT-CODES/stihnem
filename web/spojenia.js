/* Spojenia sa pocitaju priamo v telefone z cestovneho poriadku (poriadok.js), aj bez internetu.
   Vysledok ma tvar odpovede sluzby Transitous, preto ho zvysok appky spracuje rovnako. */
{
const PRESTUP=4,MAX=3,DEN=864e5,NIKDY=1e9; // najmenej minut na prestup, najviac prestupov
let P=null,por,zac,kal,beh,vaha,peso,posledny=null;
const pasmo=new Intl.DateTimeFormat("sv-SE",{timeZone:"Europe/Bratislava",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit"});
const miestny=t=>pasmo.format(t).replace(" ","T"),posun=t=>Date.parse(miestny(t)+"Z")-Math.floor(t/1e3)*1e3;
/* zaciatok i-teho dna poriadku: poludnie minus 12 hodin, ako v GTFS, sedi aj pri zmene casu */
const den=i=>{const p=zac+i*DEN;return p-posun(p+432e5)};
const iso=t=>new Date(t).toISOString();

function nacitaj(p,stanice){if(p?.v!=1||!p.ja?.length)return false;P=p;posledny=null;por=new Map(p.st.map((s,i)=>[s,i]));
  zac=Date.UTC(+p.od.slice(0,4),p.od.slice(4,6)-1,+p.od.slice(6));kal=p.kal.map(k=>Uint8Array.from(atob(k),c=>c.charCodeAt(0)));
  beh=p.pr.map(b=>{const a=[0],d=[0];let t=0;for(let i=0;i<b.length;i+=2){t+=b[i];a.push(t);t+=b[i+1]||0;d.push(t)}return{a,d}});
  vaha=p.st.map(()=>0);peso=[];const g=[];for(const s of stanice||[]){const i=por.get(s.id);if(i!=null){vaha[i]=s.p;g.push([i,s.lat,s.lon])}}
  // zastavky do 500 m od seba: prestup aj pesi
  for(const[i,a,b]of g)for(const[j,c,d]of g)if(i<j&&Math.abs(a-c)<.0046){const m=Math.hypot((a-c)*111200,(b-d)*111200*Math.cos(a*Math.PI/180));if(m<500){const t=Math.ceil(m*1.3/70)+PRESTUP-1;(peso[i]||=[]).push([j,t]);(peso[j]||=[]).push([i,t])}}
  return true}

/* Prehladavanie odzadu: od poslednych vlakov k prvym si kazda stanica pamata, kedy najskor budes v cieli, ak z nej odides v danom case.
   Jeden prechod da odpoved pre vsetky stanice naraz. */
function prejdi(c,od,hod){const m0=Math.floor(od/6e4);if(posledny&&posledny.p==P&&posledny.c==c&&posledny.m0==m0&&posledny.hod>=hod)return posledny;
  const i0=Math.floor((od+posun(od)-zac)/DEN)-1,n=hod*60,vedra=new Array(n+1),jj=[],jb=[],jd=[];
  for(let i=Math.max(0,i0);i<=i0+Math.ceil(hod/24)+1&&i<P.dni;i++){const b=Math.round(den(i)/6e4)-m0;
    for(let j=0;j<P.ja.length;j++){const x=P.ja[j],z=b+x[3];if(z>n)break;if(!(kal[x[2]][i>>3]>>(i&7)&1))continue;const o=beh[x[1]].d,m=o.length-1;if(z+o[m-1]<0)continue;
      const v=jj.push(j)-1;jb.push(z);jd.push(i);for(let p=0;p<m;p++){const t=z+o[p];if(t>=0&&t<=n)(vedra[t]||=[]).push(v*128+p)}}}
  const prof=[],T=[],s={p:P,c,m0,hod,prof,jj,jb,jd};
  for(let t=n;t>=0;t--){const q=vedra[t];if(q)for(let x=q.length;x--;){const v=Math.floor(q[x]/128),p=q[x]&127,j=P.ja[jj[v]],st=P.vz[j[0]],w=st[p+1],a=jb[v]+beh[j[1]].a[p+1];
    const r=T[v]||=Array.from({length:MAX+1},()=>({a:NIKDY,x:0,n:null}));
    if(w==c)for(let k=0;k<=MAX;k++)r[k]={a,x:p+1,n:null};
    else for(let k=1;k<=MAX;k++){let e=naj(prof,w,k-1,a+PRESTUP);if(peso[w])for(const[u,m]of peso[w]){const f=naj(prof,u,k-1,a+m);if(f&&(!e||f.a<e.a))e=f}
      if(e&&e.v!=v&&(e.a<r[k].a||e.a==r[k].a&&r[k].n&&vaha[w]>vaha[st[r[k].x]]))r[k]={a:e.a,x:p+1,n:e};
      if(r[k-1].a<=r[k].a)r[k]=r[k-1]}
    const u=prof[st[p]]||=Array.from({length:MAX+1},()=>[]);
    for(let k=0;k<=MAX;k++){const b=r[k];if(b.a==NIKDY)continue;const L=u[k],l=L[L.length-1];if(!l||b.a<l.a)L.push({d:t,a:b.a,v,p,x:b.x,n:b.n})}}}
  return posledny=s}
/* najskorsi prichod do ciela pri odchode zo stanice w o t alebo neskor */
function naj(prof,w,k,t){const L=prof[w]?.[k];if(L)for(let i=L.length;i--;)if(L[i].d>=t)return L[i];return null}
const prestupov=e=>{let n=0;while(e=e.n)n++;return n};

function vyberSpojenia(s,z,od){const u=s.prof[z];if(!u)return[];const v=[];
  for(const L of u)for(const e of L)if(e.d>=od)v.push({e,d:e.d,a:e.a,n:prestupov(e)});
  // o prestup viac sa oplati, len ak usetri aspon 5 minut
  return v.filter(x=>!v.some(y=>y!=x&&y.d>=x.d&&y.n<=x.n&&y.a<=x.a+5*(x.n-y.n)&&(y.d>x.d||y.n<x.n||y.a<x.a||v.indexOf(y)<v.indexOf(x)))).sort((a,b)=>a.d-b.d||a.a-b.a)}

/* usek cesty v tvare sluzby Transitous */
function usek(s,v,p,x){const j=P.ja[s.jj[v]],st=P.vz[j[0]],b=beh[j[1]],z=s.m0+s.jb[v],i=s.jd[v],cas=m=>iso((z+m)*6e4),zast=q=>({name:P.st[st[q]],stopId:"sk-zsr_"+P.st[st[q]],arrival:cas(b.a[q]),scheduledArrival:cas(b.a[q]),departure:cas(b.d[q]),scheduledDeparture:cas(b.d[q])});
  const d=new Date(zac+i*DEN).toISOString().slice(0,10).replace(/-/g,""),h=String(Math.floor(j[3]/60)).padStart(2,0)+":"+String(j[3]%60).padStart(2,0),q=[];for(let y=p+1;y<x;y++)q.push(zast(y));
  return{mode:"RAIL",displayName:j[4],routeLongName:j[6]||"",agencyName:P.dop[j[7]||0]||"",smer:P.st[st[st.length-1]],from:zast(p),to:zast(x),intermediateStops:q,realTime:false,tripId:`${d}_${h}_sk-zsr_${j[5]}`}}
function cestaZ(s,e){const legs=[];for(let x=e;x;x=x.n)legs.push(usek(s,x.v,x.p,x.x));return{legs,s,e}}

/* n najblizsich spojeni zo stanice z do ciela c od casu od; kurzor je zaciatok dalsej strany */
function hladaj(z,c,od,n=5){const a=por?.get(z),b=por?.get(c);if(a==null||b==null||a==b)return null;const konec=zac+P.dni*DEN;let v=[],s;
  for(const hod of[30,78,174]){s=prejdi(b,od,hod);v=vyberSpojenia(s,a,0);if(v.length>n||od+hod*36e5>konec)break}
  // spojenia s koncom za hranicou vypoctu nie su spolahlive, preto o jedno menej
  const x=v.slice(0,n);return{itineraries:x.map(y=>cestaZ(s,y.e)),nextPageCursor:v.length>n?(s.m0+x[x.length-1].d+1)*6e4:null}}

/* ktora zo stanic v okoli je najlepsia: k = [{id,min}], min je cesta na stanicu */
function vyber(k,c,od){const b=por?.get(c);if(b==null)return null;let naj1=null;
  for(const hod of[30,78]){const s=prejdi(b,od,hod);for(const x of k){const a=por.get(x.id);if(a==null||a==b)continue;let m=null;for(let i=0;i<=MAX;i++){const e=naj(s.prof,a,i,Math.ceil(x.min));if(!e)continue;const h=e.a+5*prestupov(e)+x.min/4;if(!m||h<m.h)m={h,e}}
      if(m&&(!naj1||m.h<naj1.h-.01))naj1={...x,h:m.h,s,e:m.e}}if(naj1)break}
  return naj1&&{id:naj1.id,min:naj1.min,spojenie:cestaZ(naj1.s,naj1.e)}}

/* kolko vlakov odchadza zo stanice medzi dvoma casmi, podla toho sa pyta na meskania */
function pocetOdchodov(z,od,po){const a=por?.get(z);if(a==null)return 0;const i0=Math.floor((od+posun(od)-zac)/DEN)-1;let n=0;
  for(let i=Math.max(0,i0);i<=i0+2&&i<P.dni;i++){const b=den(i);for(const x of P.ja){if(!(kal[x[2]][i>>3]>>(i&7)&1))continue;const q=P.vz[x[0]].indexOf(a);if(q<0||q==P.vz[x[0]].length-1)continue;const t=b+(x[3]+beh[x[1]].d[q])*6e4;if(t>=od&&t<=po)n++}}return n}

/* zive udaje: m = Map(tripId -> {zast:Map(stopId -> zastavka sluzby)} alebo {posun,zive,zrusene}) */
function ozivUsek(l,m){const r=m.get(l.tripId);if(!r)return l;const o={...l,realTime:!!r.zive,cancelled:!!r.zrusene};
  const z=(x,kde)=>{const y=r.zast?.get(x.stopId);if(y)return{...x,arrival:y.arrival||x.arrival,departure:y.departure||x.departure,cancelled:!!y.cancelled};
    const d=Math.max(0,r.posun||0);return d?{...x,arrival:iso(Date.parse(x.arrival)+d),departure:iso(Date.parse(x.departure)+d)}:x};
  o.from=z(l.from);o.to=z(l.to);o.intermediateStops=l.intermediateStops.map(x=>z(x));return o}
/* doplni meskania a ak meskajuci vlak nestihne pripoj, najde nahradny */
function oziv(it,m){let legs=it.legs.map(l=>ozivUsek(l,m)),e=it.e;if(!e||!it.s)return{...it,legs};
  for(let i=0,x=e;x?.n&&i<4;i++,x=x.n){const a=Date.parse(legs[i].to.arrival),dalsi=legs[i+1];if(legs[i].cancelled||Date.parse(dalsi.from.departure)-a>=12e4||a==Date.parse(legs[i].to.scheduledArrival)&&!dalsi.realTime)continue;
    const w=P.vz[P.ja[it.s.jj[x.v]][0]][x.x],t=Math.ceil(a/6e4)-it.s.m0+PRESTUP;let f=null;for(let k=0;k<MAX;k++){const g=naj(it.s.prof,w,k,t);if(g&&(!f||g.a<f.a-4))f=g}
    if(!f)return{...it,legs,ujde:true};legs=[...legs.slice(0,i+1),...cestaZ(it.s,f).legs.map(l=>ozivUsek(l,m))];x={...x,n:f};
    if(i>8)break}
  return{...it,legs}}

window.Spojenia={nacitaj,hladaj,vyber,pocetOdchodov,oziv,pripravene:()=>!!P,pozna:id=>!!por?.has(id),kedy:()=>P?.kedy||0,platiDo:()=>P?zac+P.dni*DEN:0};
}
