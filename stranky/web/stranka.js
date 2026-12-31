/* Stranka sa sklada raz denne. Ked je zo starsieho dna, prizna to a skonci s terminmi, ktore uz presli. */
(()=>{const D=document,den=D.documentElement.dataset.den,dnes=new Date().toLocaleDateString("sv-SE",{timeZone:"Europe/Bratislava"});
if(!den||dnes<=den)return;
const[,m,d]=den.split("-").map(Number),h=D.querySelector(".hlavne strong");
D.querySelectorAll("[data-do]").forEach(x=>{if(x.dataset.do<dnes)x.remove()});
if(h)h.textContent=h.textContent.replace(/^Dnes /,`Stav z ${d}. ${m}.: `);
D.querySelectorAll(".trate small").forEach(x=>{x.textContent=x.textContent.replace("dnes ","")});
if(Date.parse(dnes)-Date.parse(den)>=1728e5)D.querySelectorAll(".stare").forEach(x=>{x.hidden=false})})();
