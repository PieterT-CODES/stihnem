/* Most pre prehliadac: to iste, co v Androide robi Hlavna.java. V appke pre Android sa tento subor nepouziva. */
if(!window.Most){
const SLUZBA="https://api.transitous.org";
let watch=null,chce=false;
const nasla=p=>window.poloha?.(p.coords.latitude,p.coords.longitude,Math.round(p.coords.accuracy)),zle=x=>window.polohaChyba?.(x.code==1?"zakazana":"neznama");
const stop=()=>{if(watch!=null)navigator.geolocation.clearWatch(watch);watch=null};
const pocuvaj=()=>{chce=true;if(inde.length==2&&inde.every(Number.isFinite))return void setTimeout(()=>window.poloha?.(inde[0],inde[1],10),50);if(!navigator.geolocation)return window.polohaChyba?.("neznama");stop();watch=navigator.geolocation.watchPosition(nasla,zle,{enableHighAccuracy:true,maximumAge:15000,timeout:20000})};
window.WEB=true;
/* ?poloha=48.37,17.58 ukaze appku z ineho miesta, na skusky a ukazky */
const inde=(new URLSearchParams(location.search).get("poloha")||"").split(",").map(Number);
/* chybajuci rozsah pisma je prazdny subor, nie chyba */
maplibregl.addProtocol("pismo",async p=>{const r=await fetch(new URL("pismo/"+p.url.slice(8),document.baseURI));return{data:r.ok?await r.arrayBuffer():new ArrayBuffer(0)}});
window.Most={
 /* pri otvoreni sa na polohu nepytame, iba ak je uz povolena; otazka pride az po zadani ciela */
 async poloha(){if(chce)return pocuvaj();try{if((await navigator.permissions.query({name:"geolocation"})).state=="granted")pocuvaj()}catch{}},
 potrebujePolohu(){pocuvaj()},
 async stiahni(id,cesta){let kod=0,telo="";const ac=new AbortController,t=setTimeout(()=>ac.abort(),25000);
  try{if(!cesta.startsWith("/api/v5/plan?"))throw 0;const r=await fetch(SLUZBA+cesta,{signal:ac.signal,credentials:"omit",referrerPolicy:"strict-origin-when-cross-origin"});kod=r.status;if(r.ok)telo=await r.text()}
  catch{kod=navigator.onLine?0:-1}clearTimeout(t);window.odpoved(id,kod,telo)},
 otvor(u){if(/^https:\/\//.test(u))window.open(u,"_blank","noopener")},
 overene(){return String(window.GRAFIKON?.overene||0)}
};
document.addEventListener("visibilitychange",()=>{if(document.hidden){stop();window.prec?.()}else{if(chce)pocuvaj();window.navrat?.()}});
if("serviceWorker"in navigator&&location.protocol.startsWith("http"))addEventListener("load",()=>navigator.serviceWorker.register("sw.js").catch(()=>{}));
}
