# Zoznam stanic z otvoreneho grafikonu ZSR (data.slovensko.sk): [id, nazov, sirka, dlzka, pocet vlakov v rozvrhu]
import zipfile,csv,io,json,collections,sys
z=zipfile.ZipFile(sys.argv[1]);R=lambda n:list(csv.DictReader(io.TextIOWrapper(z.open(n),'utf-8-sig')))
c=collections.Counter(x['stop_id'] for x in R('stop_times.txt'))
o=[[x['stop_id'],x['stop_name'],round(float(x['stop_lat']),5),round(float(x['stop_lon']),5),c[x['stop_id']]] for x in R('stops.txt') if c[x['stop_id']]]
o.sort(key=lambda x:-x[4]);open('web/stanice.js','w').write('window.STANICE='+json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('],[','],\n[')+';\n');
# Mapa trati: susedne zastavky vo vsetkych vlakoch, ako poradove cisla do STANICE
por={x[0]:i for i,x in enumerate(o)};t=collections.defaultdict(list)
for x in R('stop_times.txt'):t[x['trip_id']].append((int(x['stop_sequence']),x['stop_id']))
h=set()
for v in t.values():
    v.sort()
    for (_,a),(_,b) in zip(v,v[1:]):
        if a!=b:h.add(tuple(sorted((por[a],por[b]))))
g=collections.defaultdict(list)
for a,b in sorted(h):g[a].append(b)
open('web/stanice.js','a').write('window.TRATE='+json.dumps(g,separators=(',',':'))+';\n');print(len(o),'stanic',len(h),'usekov')

# platnost grafikonu; druhy argument "stiahnuty" pouziva denna obnova na GitHube
import time
f=R('feed_info.txt')[0] if 'feed_info.txt' in z.namelist() else {}
u=len(sys.argv)>2 and sys.argv[2]=='stiahnuty'
g2={'stiahnuty':u,'od':f.get('feed_start_date',''),'do':f.get('feed_end_date','')}
if u:g2['overene']=int(time.time()*1000)
open('web/stanice.js','a').write('window.GRAFIKON='+json.dumps(g2)+';\n')
assert len(o)>=500 and len(h)>=len(o)*.9 and any(x[1]=='Bratislava hl.st.' for x in o),'neuplny grafikon'
print('platnost',g2)
