# Vyrobi popisky mapy z pisma Hanken Grotesk (format MapLibre glyph PBF)
import base64,os
from playwright.sync_api import sync_playwright
J=r'''async()=>{const ff=new FontFace('HG','url(data:font/ttf;base64,'+F+')');await ff.load();document.fonts.add(ff);
const FS=24,B=3,R=8,CUT=.25,N=48,INF=1e20;const c=document.createElement('canvas');c.width=c.height=N;const g=c.getContext('2d',{willReadFrequently:true});g.font=FS+'px HG';g.textBaseline='alphabetic';g.fillStyle='#000';
const edt1=(f,o,s,n)=>{const v=new Uint16Array(n),z=new Float64Array(n+1),h=new Float64Array(n);v[0]=0;z[0]=-INF;z[1]=INF;h[0]=f[o];for(let q=1,k=0,a=0;q<n;q++){h[q]=f[o+q*s];const q2=q*q;do{const r=v[k];a=(h[q]-h[r]+q2-r*r)/(q-r)/2}while(a<=z[k]&&--k>-1);k++;v[k]=q;z[k]=a;z[k+1]=INF}for(let q=0,k=0;q<n;q++){while(z[k+1]<q)k++;const r=v[k],d=q-r;f[o+q*s]=h[r]+d*d}};
const edt=(d,w,h)=>{for(let x=0;x<w;x++)edt1(d,x,w,h);for(let y=0;y<h;y++)edt1(d,y*w,1,w)};
const vi=n=>{const o=[];n>>>=0;while(n>127){o.push(n&127|128);n>>>=7}o.push(n);return o},zz=n=>n<<1^n>>31;
const out={};for(const st of[0,256,8192]){let body=[];for(let id=st;id<st+256;id++){if(id<32||id>126&&id<160)continue;const ch=String.fromCharCode(id);if(!ff||!document.fonts.check('24px HG',ch))continue;const m=g.measureText(ch),top=Math.ceil(m.actualBoundingBoxAscent),l=Math.floor(-m.actualBoundingBoxLeft),w=Math.max(0,Math.ceil(m.actualBoundingBoxRight)-l),h=Math.max(0,top+Math.ceil(m.actualBoundingBoxDescent));if(!m.width)continue;
let gl=[8,...vi(id)];if(w&&h){const W=w+2*B,H=h+2*B;g.clearRect(0,0,N,N);g.fillText(ch,B-l,B+top);const im=g.getImageData(0,0,W,H).data,a=new Float64Array(W*H),b=new Float64Array(W*H);for(let i=0;i<W*H;i++){const q=im[i*4+3]/255;if(q==0){a[i]=INF;b[i]=0}else if(q==1){a[i]=0;b[i]=INF}else{const d=.5-q;a[i]=d>0?d*d:0;b[i]=d<0?d*d:0}}edt(a,W,H);edt(b,W,H);const bm=[];for(let i=0;i<W*H;i++)bm.push(Math.max(0,Math.min(255,Math.round(255-255*((Math.sqrt(a[i])-Math.sqrt(b[i]))/R+CUT)))));gl.push(18,...vi(bm.length),...bm)}
gl.push(24,...vi(w),32,...vi(h),40,...vi(zz(l)),48,...vi(zz(top-27)),56,...vi(Math.round(m.width)));body.push(26,...vi(gl.length),...gl)}
const nm=[...new TextEncoder().encode('Hanken')],rg=[...new TextEncoder().encode(st+'-'+(st+255))];const fs=[10,...vi(nm.length),...nm,18,...vi(rg.length),...rg].concat(body);const all=Uint8Array.from([10,...vi(fs.length)].concat(fs));let s='';all.forEach(x=>s+=String.fromCharCode(x));out[st+'-'+(st+255)]=btoa(s)}return out}'''
os.makedirs('mapa/pismo',exist_ok=True)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);g=b.new_page()
    g.evaluate('f=>{window.F=f}',base64.b64encode(open('styl/HankenGrotesk_600SemiBold.ttf','rb').read()).decode())
    for k,v in g.evaluate(J).items():
        d=base64.b64decode(v);open(f'mapa/pismo/{k}.pbf','wb').write(d);print(k,len(d))
