/* Len pre web: tlacidlo Spat v prehliadaci a ponuka stiahnutia appky */
if(window.WEB){
const $=i=>document.getElementById(i),v=$("vysledky"),okno=$("okno");
new MutationObserver(()=>{if(!v.hidden){if(!history.state?.v)history.pushState({v:1},"")}else if(history.state?.v)history.back()}).observe(v,{attributes:true,attributeFilter:["hidden"]});
addEventListener("popstate",()=>{if(v.hidden)return;window.spat();if(!v.hidden)history.pushState({v:1},"")});
if(history.state?.v)history.replaceState(null,"");
/* uvod webu a appka su na jednej stranke, prepina ich #appka */
addEventListener("popstate",()=>{const bola=document.documentElement.classList.contains("appka");prepni();if(!bola&&document.documentElement.classList.contains("appka")){scrollTo(0,0);window.zaostri?.()}});
document.addEventListener("click",e=>{if(!e.target.closest('a[href="#appka"]')||e.ctrlKey||e.metaKey||e.shiftKey)return;e.preventDefault();history.pushState(null,"","#appka");prepni();scrollTo(0,0);window.zaostri?.()});
const nainstalovana=()=>matchMedia("(display-mode: standalone)").matches||navigator.standalone===true;
const ios=/iPhone|iPad|iPod/.test(navigator.userAgent)||navigator.platform=="MacIntel"&&navigator.maxTouchPoints>1,android=/Android/.test(navigator.userAgent);
let vyzva=null;addEventListener("beforeinstallprompt",e=>{e.preventDefault();vyzva=e});
const b=$("stiahnut");b.hidden=nainstalovana();addEventListener("appinstalled",()=>{b.hidden=true;okno.close()});
const adresa=()=>location.origin+location.pathname.replace(/index\.html$/,"");
b.onclick=()=>{const pwa=vyzva?`<button class="tlacidlo" id="pwa">Nainštalovať z prehliadača</button>`:"";let h;
 if(ios)h=`<p>Na iPhone sa appka pridáva z prehliadača Safari:</p><ol class="kroky"><li>Dole ťukni na ikonu zdieľania.</li><li>Vyber „Pridať na plochu“.</li><li>Potvrď „Pridať“.</li></ol>`;
 else if(android)h=`${pwa}<p class="tlmene stred">${vyzva?"Najjednoduchšie, bez povoľovania inštalácie.":"V ponuke prehliadača (tri bodky) vyber „Pridať na plochu“ alebo „Inštalovať“."}</p><a class="tlacidlo druhe" href="stihnem.apk" download>Stiahnuť súbor APK</a><p class="tlmene stred">Samostatná appka pre Android 8 a novší. Telefón sa opýta na povolenie inštalácie z prehliadača.</p>`;
 else{const q=qrcode(0,"M");q.addData(adresa());q.make();const n=q.getModuleCount();let d="";for(let y=0;y<n;y++)for(let x=0;x<n;x++)if(q.isDark(y,x))d+=`M${x} ${y}h1v1h-1z`;
  h=`<p class="stred">Do mobilu: namier fotoaparát na kód a otvor stránku v telefóne.</p><svg class="qr" viewBox="-2 -2 ${n+4} ${n+4}" role="img" aria-label="QR kód s adresou appky"><path d="${d}"/></svg><p class="stred adresa"></p>${pwa?`<p class="tlmene stred">Alebo ako okno na tomto počítači:</p>${pwa}`:""}`}
 okno.innerHTML=`<h2>Stiahnuť appku</h2>${h}<button class="tlacidlo druhe" data-zavri>Zavrieť</button>`;const a=okno.querySelector(".adresa");if(a)a.textContent=adresa();okno.showModal();okno.scrollTop=0;
 const p=$("pwa");if(p)p.onclick=async()=>{const x=vyzva;vyzva=null;okno.close();x?.prompt()}};
}
