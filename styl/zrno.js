/* ZRNO, verzia 6. Vloz pred koniec <body>. Vytvori zrnite pasy pre CSS a kresli <canvas data-zrno>.
   Po zmene --farba alebo --podklad zavolaj Zrno.obnov(). Zmena data-hodnota sa prekresli sama. */
(()=>{const D=document,Q=D.documentElement,dpr=Math.min(3,Math.max(1,devicePixelRatio||1)),px=Math.max(1,Math.round(dpr/2));
const obm=v=>Math.max(0,Math.min(1,v)),hl=(a,b,x)=>{x=obm((x-a)/(b-a));return x*x*(3-2*x)};
const nah=(x,y)=>{let a=Math.imul(x+17,374761393)+Math.imul(y+91,668265263)|0;a=Math.imul(a^a>>>13,1274126177);return((a^a>>>16)>>>0)/4294967296};
// 1. pasy na okraje: hustota = k * (1 - 2*vzdialenost/270)^m
const pas=(k,m,vpravo)=>{const c=D.createElement("canvas"),w=c.width=Math.round(44*dpr),h=c.height=Math.round(240*dpr),g=c.getContext("2d");for(let y=0,j=0;y<h;y+=px,j++)for(let x=0,i=0;x<w;x+=px,i++)if(nah(i+(vpravo?300:0)+k*900,j)<k*Math.pow(1-2*(x+px/2)/dpr/270,m))g.fillRect(vpravo?w-x-px:x,y,px,px);return`url(${c.toDataURL()})`};
for(const[n,k,m]of[["jemne",.56,15],["silne",.8,15],["hotove",.95,30],["male",.6,44],["male-silne",.8,44]]){Q.style.setProperty(`--z-${n}-l`,pas(k,m,0));Q.style.setProperty(`--z-${n}-p`,pas(k,m,1))}
// 2. farby
let F={};const cg=Object.assign(D.createElement("canvas"),{width:1,height:1}).getContext("2d",{willReadFrequently:true});
const farby=()=>{const s=D.createElement("i");D.body.append(s);const f=v=>{s.style.color=v;cg.clearRect(0,0,1,1);cg.fillStyle=getComputedStyle(s).color;cg.fillRect(0,0,1,1);return[...cg.getImageData(0,0,1,1).data]};const mix=p=>`color-mix(in srgb,var(--ink) ${p}%,var(--podklad))`;F={farba:f("var(--farba)"),siva:f(mix(42)),tmava:f(mix(46)),karta:f("var(--karta)"),btn:f("var(--btn)"),svetla:f("var(--svetla)"),ink:f("var(--ink)"),nabtn:f("var(--nabtn)")};s.remove()};
// 3. kresby: funkcia vrati [hustota, farba zrna, farba podkladu] alebo nic
const cisla=c=>(c.dataset.hodnota||"0").split(",").map(Number);
const K={
kruh(c){const v=obm(cisla(c)[0]);return(x,y,w)=>{const s=202/w,X=x*s-101,Y=y*s-101,r=Math.hypot(X,Y);if(r<88||r>100)return;return Math.abs(Math.atan2(X,Y))<=Math.PI*v&&v>0?[.35+.65*hl(88,100,r),"farba"]:[.2,"siva"]}},
stlpce(c){const v=cisla(c),z=+(c.dataset.vybrany??-1),M=Math.max(...v,1e-9);return(x,y,w,h)=>{const k=w/v.length,i=Math.floor(x/k),q=x-i*k,b=Math.min(28,k*.66),l=(k-b)/2;if(q<l||q>l+b)return;const d=y-h+Math.max(3,v[i]/M*(h-4));if(d>=0)return[.16+.84*Math.exp(-d/26),i==z?"farba":"tmava"]}},
pas(c){const v=obm(cisla(c)[0]);return(x,y,w)=>x>v*w?[.13,"siva"]:[.22+.78*Math.exp(-(v*w-x)/30),"farba"]},
krivka(c){const v=cisla(c),M=Math.max(...v,1e-9)*1.12;return(x,y,w,h)=>{const u=x/w*(v.length-1),i=Math.min(v.length-2,Math.floor(u)),t=u-i,d=y-h+(v[i]+(v[i+1]-v[i])*t*t*(3-2*t))/M*h;if(d>=0)return d<2.6?[1,"farba"]:[.7*Math.exp(-d/24),"farba"]}},
bunka(c){const v=obm(cisla(c)[0]);return(x,y,w,h)=>[v*(.55+.45*hl(.45,0,Math.min(x,w-x,y,h-y)/w)),"farba","karta"]},
ikona(c){const t=c.dataset.variant!="svetla";return(x,y,w)=>[.95*Math.pow(1-2*Math.min(x,w-x)/w,3.2),t?"svetla":"farba",t?"btn":"karta"]}};
const kresli=c=>{const w=c.clientWidth,h=c.clientHeight,druh=c.dataset.zrno;if(!w||!h||!K[druh])return;const f=K[druh](c),W=c.width=Math.round(w*dpr),H=c.height=Math.round(h*dpr),g=c.getContext("2d"),o=g.createImageData(W,H),A=o.data;
for(let j=0,J=0;j<H;j+=px,J++)for(let i=0,I=0;i<W;i+=px,I++){const r=f((i+px/2)/dpr,(j+px/2)/dpr,w,h),q=r&&F[nah(I+7,J+3)<r[0]?r[1]:r[2]];if(q)for(let y=j;y<Math.min(H,j+px);y++)for(let x=i;x<Math.min(W,i+px);x++){const n=(y*W+x)*4;A[n]=q[0];A[n+1]=q[1];A[n+2]=q[2];A[n+3]=255}}g.putImageData(o,0,0);
if(druh=="ikona"){g.scale(dpr,dpr);g.fillStyle=`rgb(${F[c.dataset.variant!="svetla"?"nabtn":"ink"].slice(0,3)})`;g.textAlign="center";g.font=`600 ${w*.62}px "Zilla Slab",Georgia,serif`;g.fillText(c.dataset.pismeno||"",w/2,w*.7)}};
const ro=new ResizeObserver(e=>e.forEach(x=>kresli(x.target))),vid=new WeakSet,najdi=k=>k.querySelectorAll?.("canvas[data-zrno]").forEach(c=>{if(!vid.has(c)){vid.add(c);ro.observe(c)}});
const obnov=()=>{farby();D.querySelectorAll("canvas[data-zrno]").forEach(kresli)};
farby();najdi(D);new MutationObserver(m=>m.forEach(z=>{if(z.type=="attributes")z.target.matches("canvas[data-zrno]")&&kresli(z.target);else z.addedNodes.forEach(n=>n.nodeType==1&&najdi(n.parentNode||n))})).observe(D.body,{childList:true,subtree:true,attributes:true,attributeFilter:["data-hodnota","data-vybrany","data-pismeno","data-variant"]});
D.fonts?.load('600 40px "Zilla Slab"').then(()=>D.querySelectorAll('canvas[data-zrno=ikona]').forEach(kresli)).catch(()=>{});
window.Zrno={obnov}})();
