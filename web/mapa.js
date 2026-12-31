/* Mapa v style Zrno: matne neutralne tony, bez obrazkov. Podklad OpenFreeMap (OpenStreetMap). */
{
const T={podklad:"#D3D5D1",plocha:"#CBCEC9",zelen:"#C6CCC3",voda:"#B4BDC1",dom:"#C1C5C0",cesta:"#F1F2EE",okraj:"#B9BDB8",kolaj:"#7D8483",text:"#3A4040",ink:"#242928"};
const sirka=(a,b,c)=>["interpolate",["exponential",1.5],["zoom"],8,a,14,b,18,c],sk=["coalesce",["get","name:sk"],["get","name"]];
const cesty=[["chodnik",["path","track","pedestrian"],[.1,1.2,5],13],["ulica",["minor","service"],[.2,2.6,13],12],["okresna",["tertiary","secondary"],[.6,4.2,18],9],["hlavna",["primary","trunk","motorway"],[1.2,5.6,22],5]];
const je=v=>["match",["get","class"],v,true,false],ciara={"line-cap":"round","line-join":"round"};
const styl=()=>({version:8,glyphs:(window.WEB?"pismo://":location.origin+"/assets/pismo/")+"{range}.pbf?{fontstack}",sources:{m:{type:"vector",url:"https://tiles.openfreemap.org/planet"},trasa:{type:"geojson",data:{type:"FeatureCollection",features:[]}}},
layers:[{id:"podklad",type:"background",paint:{"background-color":T.podklad}},
{id:"zastavba",type:"fill",source:"m","source-layer":"landuse",filter:je(["residential","commercial","industrial","railway"]),paint:{"fill-color":T.plocha}},
{id:"zelen",type:"fill",source:"m","source-layer":"landcover",filter:je(["wood","grass"]),paint:{"fill-color":T.zelen}},
{id:"voda",type:"fill",source:"m","source-layer":"water",paint:{"fill-color":T.voda}},
{id:"potok",type:"line",source:"m","source-layer":"waterway",paint:{"line-color":T.voda,"line-width":sirka(.4,1.4,5)}},
{id:"domy",type:"fill",source:"m","source-layer":"building",minzoom:14,paint:{"fill-color":T.dom}},
...cesty.slice(1).map(([id,v,s,z])=>({id:id+"-okraj",type:"line",source:"m","source-layer":"transportation",minzoom:z,filter:je(v),layout:ciara,paint:{"line-color":T.okraj,"line-width":sirka(s[0]+.4,s[1]+1.4,s[2]+2)}})),
...cesty.map(([id,v,s,z])=>({id,type:"line",source:"m","source-layer":"transportation",minzoom:z,filter:je(v),layout:ciara,paint:{"line-color":T.cesta,"line-width":sirka(...s),"line-opacity":id=="chodnik"?.7:1}})),
{id:"kolaj",type:"line",source:"m","source-layer":"transportation",minzoom:8,filter:je(["rail"]),paint:{"line-color":T.kolaj,"line-width":sirka(.7,1.5,3)}},
{id:"podvaly",type:"line",source:"m","source-layer":"transportation",minzoom:13,filter:je(["rail"]),paint:{"line-color":T.kolaj,"line-width":sirka(2,5,9),"line-dasharray":[.25,2.2]}},
{id:"trasa-okraj",type:"line",source:"trasa",layout:ciara,paint:{"line-color":"#F1F2EE","line-width":10}},
{id:"trasa",type:"line",source:"trasa",layout:ciara,paint:{"line-color":T.ink,"line-width":5.5}},
{id:"ulice",type:"symbol",source:"m","source-layer":"transportation_name",minzoom:14,layout:{"symbol-placement":"line","text-field":sk,"text-font":["Hanken"],"text-size":13},paint:{"text-color":T.text,"text-halo-color":T.cesta,"text-halo-width":1.4}},
{id:"casti",type:"symbol",source:"m","source-layer":"place",minzoom:11,maxzoom:15.5,filter:je(["suburb","quarter","neighbourhood"]),layout:{"text-field":sk,"text-font":["Hanken"],"text-size":14,"text-max-width":7},paint:{"text-color":"#59605F","text-halo-color":T.podklad,"text-halo-width":1.6}},
{id:"sidla",type:"symbol",source:"m","source-layer":"place",maxzoom:15,filter:je(["city","town","village"]),layout:{"text-field":sk,"text-font":["Hanken"],"text-size":["match",["get","class"],"city",20,"town",17,15],"text-max-width":8},paint:{"text-color":T.ink,"text-halo-color":T.podklad,"text-halo-width":2}}]});
let m=null,ja=null,ciel=null,hotova=false,cakaju=null,ram=null;
const znacka=(t,h)=>{const d=document.createElement("div");d.className=t;d.innerHTML=h;return d};
const okraje=()=>{const c=m.getContainer(),v=c.clientHeight>400;return v?{top:90,left:50,right:50,bottom:Math.min(320,c.clientHeight*.42)}:{top:58,left:42,right:66,bottom:40}};
const zarovnaj=(anim)=>{if(!m||!ram)return;const s=matchMedia("(prefers-reduced-motion:reduce)").matches;m.fitBounds(ram,{padding:okraje(),maxZoom:16.5,duration:anim&&!s?400:0})};
const kresliTrasu=t=>{m.getSource("trasa").setData({type:"Feature",properties:{},geometry:{type:"LineString",coordinates:t.length>1?t:[t[0]||[0,0],t[0]||[0,0]]}})};
window.Mapa={
 priprav(prvok){if(m)return true;try{m=new maplibregl.Map({container:prvok,style:styl(),interactive:true,attributionControl:false,dragRotate:false,pitchWithRotate:false,touchPitch:false,center:[19.5,48.7],zoom:6,fadeDuration:0});
   m.touchZoomRotate.disableRotation();m.addControl(new maplibregl.AttributionControl({compact:false}),"top-left");this.pohyb(false);
   m.on("load",()=>{hotova=true;if(cakaju){kresliTrasu(cakaju);cakaju=null}zarovnaj()});m.on("error",()=>{});window.__mapa=m;return true}catch(e){m=null;return false}},
 pohyb(ano){if(!m)return;for(const k of["dragPan","scrollZoom","touchZoomRotate","doubleClickZoom","keyboard"])m[k][ano?"enable":"disable"]();if(ano)m.touchZoomRotate.disableRotation()},
 stanica(s,ikona){if(!m)return;ciel??=new maplibregl.Marker({element:znacka("zn-stanica","")}).setLngLat([s.lon,s.lat]).addTo(m);ciel.getElement().innerHTML=ikona||'<svg viewBox="0 0 24 24"><rect x="6" y="3.5" width="12" height="13" rx="3"/><path d="M6 11h12M9 20l1.5-3.5M15 20l-1.5-3.5"/></svg>';ciel.setLngLat([s.lon,s.lat])},
 ja(p){if(!m)return;if(!p){ja?.remove();ja=null;return}ja??=new maplibregl.Marker({element:znacka("zn-ja","")}).setLngLat([p.lon,p.lat]).addTo(m);ja.setLngLat([p.lon,p.lat])},
 trasa(body,p,s,zarovnat){if(!m)return;if(hotova)kresliTrasu(body);else cakaju=body;const b=new maplibregl.LngLatBounds();[...body,...(p?[[p.lon,p.lat]]:[]),[s.lon,s.lat]].forEach(x=>b.extend(x));ram=b;if(zarovnat)zarovnaj()},
 velkost(){if(m){m.resize();zarovnaj()}},ukaz(){zarovnaj(true)},
 rozbal(t){const o=[];let i=0,a=0,b=0;const d=()=>{let r=0,s=0,c;do{c=t.charCodeAt(i++)-63;r+=(c&31)*2**s;s+=5}while(c>=32);return r%2?-(r+1)/2:r/2};while(i<t.length){a+=d();b+=d();o.push([b/1e6,a/1e6])}return o}
};
}
