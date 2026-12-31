# Zlozi appku do out/assets: styl Zrno a pisma idu dovnutra, funguje bez internetu
import sys,glob,os,shutil,base64,re
o=sys.argv[1];os.makedirs(o,exist_ok=True);S='styl/'
css=re.sub(r'@import[^;]*;(?:[^;"]*"\);)?','',open(S+'zrno.css').read(),1) if False else open(S+'zrno.css').read()
css='\n'.join(l for l in css.split('\n') if not l.startswith('@import'))
P=''
for t,v,n in(('Hanken Grotesk',500,'HankenGrotesk_500Medium'),('Hanken Grotesk',600,'HankenGrotesk_600SemiBold'),('Zilla Slab',600,'ZillaSlab_600SemiBold')):
    shutil.copy(f'styl/{n}.ttf',o);P+=f'@font-face{{font-family:"{t}";font-weight:{v};src:url({n}.ttf)}}\n'
h=open('web/appka.html').read().replace('/*STYL*/',P+open(S+'zrno-cisla.css').read()+css).replace('/*ZRNO*/',open(S+'zrno.js').read())
open(o+'/index.html','w').write(h)
for f in('stanice.js','vyluky.js','poriadok.js','spojenia.js','appka.js','mapa.js'):shutil.copy('web/'+f,o)
for f in('maplibre-gl.js','maplibre-gl.css'):shutil.copy('mapa/'+f,o)
a=open('adresa.txt').read().strip() if os.path.exists('adresa.txt') else ''
open(o+'/adresa.js','w').write('/* adresa projektu na GitHube; na webe sa odvodi aj sama */\nwindow.ADRESA='+repr(a)+'||(/^([^.]+)\\.github\\.io$/.test(location.hostname)?"https://github.com/"+location.hostname.split(".")[0]+"/"+(location.pathname.split("/")[1]||location.hostname):"");\n')
shutil.copytree('mapa/pismo',o+'/pismo',dirs_exist_ok=True)
