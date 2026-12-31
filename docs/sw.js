/* Appka sa otvori aj bez internetu. Verziu a zoznam suborov doplni web.py. */
const V="stihnem-e94e5b45f5",SUBORY=["HankenGrotesk_500Medium.ttf","HankenGrotesk_600SemiBold.ttf","ZillaSlab_600SemiBold.ttf","adresa.js","appka.js","ikona-180.png","ikona-192.png","ikona-512.png","index.html","manifest.webmanifest","mapa.js","maplibre-gl.css","maplibre-gl.js","most-web.js","pismo/0-255.pbf","pismo/256-511.pbf","pismo/8192-8447.pbf","poriadok.js","qrcode.js","spojenia.js","stanice.js","sukromie.html","ukazka.webp","vyluky.js","web.js"];
addEventListener("install",e=>e.waitUntil(caches.open(V).then(c=>c.addAll(SUBORY.map(u=>new Request(u,{cache:"reload"})))).then(()=>skipWaiting())));
addEventListener("activate",e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith("stihnem-")&&x!=V).map(x=>caches.delete(x)))).then(()=>clients.claim())));
addEventListener("fetch",e=>{const u=new URL(e.request.url),koren=new URL("./",location).pathname;if(e.request.method!="GET"||u.origin!=location.origin||!u.pathname.startsWith(koren))return;
 let n=u.pathname.slice(koren.length)||"index.html";if(!SUBORY.includes(n))return;
 if(n=="stanice.js"||n=="vyluky.js"||n=="poriadok.js")return e.respondWith((async()=>{const c=await caches.open(V),siet=fetch(e.request,{cache:"no-cache"}).then(r=>{if(!r.ok)throw 0;c.put(n,r.clone());return r}),m=await c.match(n);if(!m)return siet;siet.catch(()=>{});return Promise.race([siet,new Promise((_,x)=>setTimeout(x,2500))]).catch(()=>m)})());
 e.respondWith(caches.open(V).then(c=>c.match(n,{ignoreSearch:true})).then(r=>r||fetch(e.request)))});
