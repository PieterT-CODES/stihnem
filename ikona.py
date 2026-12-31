# Ikona: vlak spredu, zrno na lavom a pravom kraji podla stylu Zrno
from PIL import Image,ImageDraw
import random
random.seed(6);N=432
bg=Image.new('RGB',(N,N),(236,237,234));p=bg.load();px=3
for y in range(0,N,px):
    for x in range(0,N,px):
        u=(x-66)/300; d=max(0,1-2*min(u,1-u)) if 0<=u<=1 else 1
        if random.random()<.95*d**3.2:
            for a in range(px):
                for b in range(px):p[x+a,y+b]=(69,77,79)
bg.save('res/drawable-nodpi/ikona_pozadie.png')
k=4;f=Image.new('RGBA',(N*k,N*k));d=ImageDraw.Draw(f);W=(36,41,40,255);T=(241,242,238,255);r=lambda b,q,c:d.rounded_rectangle([v*k for v in b],q*k,fill=c)
r((152,120,280,282),34,W);r((170,146,262,204),12,T);r((213,146,219,204),0,W)
for x in(184,248):d.ellipse([(x-11)*k,(238-11)*k,(x+11)*k,(238+11)*k],fill=T)
for a,b in(((178,290),(154,322)),((254,290),(278,322))):d.line([tuple(v*k for v in a),tuple(v*k for v in b)],fill=W,width=13*k)
for c in((178,290),(154,322),(254,290),(278,322)):d.ellipse([(c[0]-6.5)*k,(c[1]-6.5)*k,(c[0]+6.5)*k,(c[1]+6.5)*k],fill=W)
f=f.resize((N,N),Image.LANCZOS);f.save('res/drawable-nodpi/ikona_vlak.png')
q=bg.convert('RGBA');q.alpha_composite(f);q=q.crop((66,66,366,366));m=Image.new('L',(300,300));ImageDraw.Draw(m).rounded_rectangle((0,0,299,299),70,fill=255);q.putalpha(m);q.save('test/ikona.png')
