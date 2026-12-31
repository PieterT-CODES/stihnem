# Cely cestovny poriadok vlakov v jednom malom subore pre appku: web/poriadok.js z grafikonu ZSR (GTFS).
# Pouzitie: python3 poriadok.py cesta/zsr.zip
import base64, csv, datetime as D, io, json, sys, time, zipfile

import doprava


def min_(t):
    h, m = t.strip().split(':')[:2]
    return int(h) * 60 + int(m)


def zloz(zdroj, dnes=None):
    nazvy, linky, spoje, casy, ide = doprava.citaj(zdroj)
    z = zipfile.ZipFile(zdroj)
    R = lambda n: list(csv.DictReader(io.TextIOWrapper(z.open(n), 'utf-8-sig'))) if n in z.namelist() else []
    dop = {x.get('agency_id') or '0': x['agency_name'] for x in R('agency.txt')}
    f = (R('feed_info.txt') or [{}])[0]
    datum = lambda s: D.datetime.strptime(s, '%Y%m%d').date()
    dnes = dnes or D.date.today()
    od = max(datum(f['feed_start_date']) if f.get('feed_start_date') else dnes, dnes - D.timedelta(2))
    do = datum(f['feed_end_date']) if f.get('feed_end_date') else dnes + D.timedelta(60)
    dni = (do - od).days + 1
    kal, vz, pr, dp, ja = {}, {}, {}, {}, []
    cis = lambda m, k: m.setdefault(k, len(m))
    st = {}
    maska = {}

    def mapa_dni(sid):
        if sid not in maska:
            b = bytearray((dni + 7) // 8)
            for i in range(dni):
                if ide(sid, od + D.timedelta(i)):
                    b[i >> 3] |= 1 << (i & 7)
            maska[sid] = base64.b64encode(bytes(b)).decode().rstrip('=') if any(b) else ''
        return maska[sid]

    for tid, zast in casy.items():
        t = spoje.get(tid)
        if not t or len(zast) < 2:
            continue
        m = mapa_dni(t['service_id'])
        if not m:
            continue
        l = linky.get(t['route_id'], {})
        c = [(cis(st, s), min_(a or d), min_(d or a), (p == '1') + 2 * (q == '1')) for _, s, a, d, p, q in zast]
        zac = c[0][2]
        # kladne cislo stanice; priznaky: 1 = nenastupuje sa, 2 = nevystupuje sa
        vzor = tuple(x if not pz else -(x * 4 + pz) for x, _, _, pz in c)
        beh = []
        for (_, _, d1, _), (_, a2, d2, _) in zip(c, c[1:]):
            beh += [a2 - d1, d2 - a2]
        if min(beh) < 0:
            print('preskocene, cas ide dozadu', tid, beh)
            continue
        ja.append([cis(vz, vzor), cis(pr, tuple(beh[:-1])), cis(kal, m), zac, l.get('route_short_name') or t.get('trip_short_name') or '', tid, l.get('route_long_name') or '', cis(dp, dop.get(l.get('agency_id') or '0', ''))])
    ja.sort(key=lambda x: (x[3], x[4]))
    for x in ja:  # prazdny nazov a najcastejsi dopravca sa nezapisuju
        while x and x[-1] in ('', 0) and len(x) > 6:
            x.pop()
    return {'v': 1, 'od': od.strftime('%Y%m%d'), 'dni': dni, 'kedy': int(time.time() * 1000), 'st': list(st), 'dop': list(dp), 'kal': list(kal), 'vz': [list(x) for x in vz], 'pr': [list(x) for x in pr], 'ja': ja}


if __name__ == '__main__':
    p = zloz(sys.argv[1])
    assert len(p['ja']) >= 1500 and len(p['st']) >= 500, 'neuplny poriadok'
    s = '/* Cestovny poriadok vlakov z otvorenych dat ZSR, obnovuje sa raz denne. Tvori ho poriadok.py, cita spojenia.js. */\nwindow.PORIADOK=' + json.dumps(p, ensure_ascii=False, separators=(',', ':')) + ';\n'
    open('web/poriadok.js', 'w', encoding='utf-8').write(s)
    import zlib
    zp = sum(1 for v in p['vz'] for x in v if x < 0)
    print('poriadok', p['od'], p['dni'], 'dni,', len(p['ja']), 'jazd,', len(p['vz']), 'vzorov,', len(p['pr']), 'behov,', len(p['kal']), 'kalendarov,', p['dop'], ', priznaky', zp, ',', len(s) // 1024, 'KB, zbalene', len(zlib.compress(s.encode(), 9)) // 1024, 'KB')
