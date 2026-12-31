# Bezna premavka na tratiach zo stranky/trate.json podla grafikonu ZSR (GTFS) do stranky/doprava.json.
# Pouzitie: python3 doprava.py cesta/zsr.zip
import collections, csv, datetime as D, io, json, sys, zipfile

SVIATKY = {(1, 1), (1, 6), (5, 1), (5, 8), (7, 5), (8, 29), (9, 1), (9, 15), (11, 1), (11, 17), (12, 24), (12, 25), (12, 26)}


def velka_noc(r):
    a, b, c = r % 19, r // 100, r % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    l = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * l) // 451
    return D.date(r, (h + l - 7 * m + 114) // 31, (h + l - 7 * m + 114) % 31 + 1)


def volno(d):
    v = velka_noc(d.year)
    return (d.month, d.day) in SVIATKY or d in (v - D.timedelta(2), v + D.timedelta(1)) or (d.month, d.day) >= (12, 23) or (d.month, d.day) <= (1, 7)


def najblizsi(od, den):
    while od.weekday() != den or volno(od):
        od += D.timedelta(1)
    return od


def citaj(zdroj):
    z = zipfile.ZipFile(zdroj)
    R = lambda n: csv.DictReader(io.TextIOWrapper(z.open(n), 'utf-8-sig')) if n in z.namelist() else iter(())
    nazvy = {x['stop_id']: x['stop_name'] for x in R('stops.txt')}
    linky = {x['route_id']: x for x in R('routes.txt')}
    spoje = {x['trip_id']: x for x in R('trips.txt')}
    dni = collections.defaultdict(set)
    kal = {x['service_id']: x for x in R('calendar.txt')}
    vyn = collections.defaultdict(dict)
    for x in R('calendar_dates.txt'):
        vyn[x['service_id']][x['date']] = x['exception_type']
    casy = collections.defaultdict(list)
    for x in R('stop_times.txt'):
        casy[x['trip_id']].append((int(x['stop_sequence']), x['stop_id'], x['arrival_time'], x['departure_time'], x.get('pickup_type') or '0', x.get('drop_off_type') or '0'))

    def ide(sid, d):
        k = d.strftime('%Y%m%d')
        v = vyn.get(sid, {}).get(k)
        if v:
            return v == '1'
        c = kal.get(sid)
        return bool(c) and c['start_date'] <= k <= c['end_date'] and c[('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')[d.weekday()]] == '1'
    return nazvy, linky, spoje, {k: sorted(v) for k, v in casy.items()}, ide


def cas(t):
    h, m = t.split(':')[:2]
    return f'{int(h) % 24}:{m}'


def min_(t):
    h, m = t.split(':')[:2]
    return int(h) * 60 + int(m)


def zloz(zdroj, dnes):
    nazvy, linky, spoje, casy, ide = citaj(zdroj)
    kody = collections.defaultdict(list)
    for k, n in nazvy.items():
        kody[n].append(k)
    dni = {'praca': najblizsi(dnes, 2), 'sobota': najblizsi(dnes, 5), 'nedela': najblizsi(dnes, 6)}
    v = {'dni': {k: str(d) for k, d in dni.items()}, 'trate': {}}
    for t in json.load(open('stranky/trate.json', encoding='utf-8')):
        o, prejdene = [], collections.Counter()
        for s in t['smery']:
            z, do = [k for n in s['z'] for k in kody[n]], [k for n in s['do'] for k in kody[n]]
            assert z and do, f"nezname stanice {s} na trati {t['slug']}"
            smer = {'z': s['z'], 'do': s['do']}
            for druh, d in dni.items():
                r = {}
                for tid, st in casy.items():
                    a = next((x for x in st if x[1] in z and x[4] != '1'), None)
                    b = next((x for x in reversed(st) if x[1] in do and x[5] != '1'), None)
                    if not a or not b or a[0] >= b[0]:
                        continue
                    l = linky[spoje[tid]['route_id']]
                    meno = l['route_short_name'] or spoje[tid].get('trip_short_name', '')
                    for posun in (-1, 0, 1):  # den cestujuceho trva od 3:00 do 2:59
                        t = min_(a[3]) + posun * 1440
                        if 180 <= t < 1620 and ide(spoje[tid]['service_id'], d + D.timedelta(posun)):
                            r[(t, meno)] = [cas(a[3]), cas(b[2]), min_(b[2]) - min_(a[3]), meno]
                            if druh == 'praca':
                                for x in st:
                                    if a[0] <= x[0] <= b[0]:
                                        prejdene[x[1]] += 1
                smer[druh] = [r[k] for k in sorted(r)]
            o.append(smer)
        v['trate'][t['slug']] = {'smery': o, 'stanice': {nazvy[k]: n for k, n in prejdene.most_common()}}
    return v


if __name__ == '__main__':
    v = zloz(sys.argv[1], D.date.today())
    with open('stranky/doprava.json', 'w', encoding='utf-8') as f:
        f.write(json.dumps(v, ensure_ascii=False, separators=(',', ':')).replace('{"z":', '\n{"z":') + '\n')
    for k, t in v['trate'].items():
        print(k, [(s['z'][0], s['do'][0], len(s['praca']), len(s['sobota']), len(s['nedela'])) for s in t['smery']])
