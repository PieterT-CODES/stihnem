# Napodobena sluzba Transitous nad skutocnym cestovnym poriadkom (web/poriadok.js). Meskania a zrusene vlaky urci skuska.
import json, re, base64, math, mimetypes, os, urllib.parse, datetime as D
from zoneinfo import ZoneInfo
TZ = ZoneInfo('Europe/Bratislava')
W = 'https://skuska.stihnem/'
data = lambda f, n: json.loads(re.search(r'window\.' + n + r'=(.*?);\s*(?:\n|$)', open(f, encoding='utf-8').read(), re.S)[1])
P = data('web/poriadok.js', 'PORIADOK')
ST = {s[0]: s for s in data('web/stanice.js', 'STANICE')}
ID = {s[1]: i for i, s in ST.items()}
KAL = [base64.b64decode(k + '=' * (-len(k) % 4)) for k in P['kal']]
OD = D.date(int(P['od'][:4]), int(P['od'][4:6]), int(P['od'][6:]))
iso = lambda t: t.astimezone(D.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def body(j):
    """minuty prichodu a odchodu na zastavkach od odchodu z prvej stanice"""
    a, d, t = [0], [0], 0; b = P['pr'][j[1]]
    for i in range(0, len(b), 2):
        t += b[i]; a.append(t); t += b[i + 1] if i + 1 < len(b) else 0; d.append(t)
    return a, d
def zaciatok(den): # poludnie minus 12 hodin, ako v GTFS
    return D.datetime.combine(den, D.time(12), TZ) - D.timedelta(hours=12)
def ide(j, den):
    i = (den - OD).days; return 0 <= i < P['dni'] and KAL[j[2]][i >> 3] >> (i & 7) & 1
def lomena(body): # polyline s presnostou 6 miest
    o = ''; a = b = 0
    def e(v):
        v = ~(v << 1) if v < 0 else v << 1; s = ''
        while v >= 32: s += chr((32 | (v & 31)) + 63); v >>= 5
        return s + chr(v + 63)
    for la, lo in body:
        x, y = round(la * 1e6), round(lo * 1e6); o += e(x - a) + e(y - b); a, b = x, y
    return o
class Sluzba:
    def __init__(s, meska=None, zrusene=(), spoje=()):
        s.nezmysel = set(); s.meska = meska or {}; s.zrusene = set(zrusene); s.spoje = list(spoje); s.kod = 200; s.trasa = True; s.dopyty = []
    def vlaky(s, den):
        for j in P['ja']:
            if ide(j, den): yield j
    def tid(s, j, den): return f"{den:%Y%m%d}_{j[3] // 60:02d}:{j[3] % 60:02d}_sk-zsr_{j[5]}"
    def zast(s, j, den, q, mes):
        a, d = body(j); z = zaciatok(den) + D.timedelta(minutes=j[3]); i = P['st'][P['vz'][j[0]][q]]; m = D.timedelta(minutes=mes)
        return {'name': ST.get(i, [0, i])[1], 'stopId': 'sk-zsr_' + i, 'arrival': iso(z + D.timedelta(minutes=a[q]) + m), 'scheduledArrival': iso(z + D.timedelta(minutes=a[q])),
                'departure': iso(z + D.timedelta(minutes=d[q]) + m), 'scheduledDeparture': iso(z + D.timedelta(minutes=d[q])), 'cancelled': False}
    def stoptimes(s, q):
        i = P['st'].index(q['stopId'].replace('sk-zsr_', '')); od = D.datetime.fromisoformat(q['time'].replace('Z', '+00:00')); v = []; pr = q.get('arriveBy') == 'true'; k0 = 'arrival' if pr else 'departure'
        if pr and q.get('direction') != 'LATER': return {'stopTimes': []}
        for k in range(-1, 3):
            den = od.astimezone(TZ).date() + D.timedelta(days=k)
            for j in s.vlaky(den):
                vz = P['vz'][j[0]]
                if i not in (vz[1:] if pr else vz[:-1]): continue
                n = j[4]; m = s.meska.get(n, 0); p = s.zast(j, den, vz.index(i), m)
                if p[k0] >= iso(od): v.append({'place': {**p, 'cancelled': n in s.zrusene}, 'mode': 'REGIONAL_RAIL', 'realTime': n in s.meska or n in s.zrusene, 'tripId': s.tid(j, den), 'displayName': n, 'cancelled': n in s.zrusene, 'tripCancelled': n in s.zrusene, 'tripFrom': {'stopId': 'sk-zsr_' + P['st'][vz[0]]}, 'tripTo': {'stopId': 'sk-zsr_' + P['st'][vz[-1]]}})
        v.sort(key=lambda x: x['place'][k0]); return {'stopTimes': v[:int(q['n'])]}
    def trip(s, q):
        d, _, t = q['tripId'].split('_', 2); den = D.date(int(d[:4]), int(d[4:6]), int(d[6:])); t = t.replace('sk-zsr_', '')
        for j in s.vlaky(den):
            if str(j[5]) == t and s.tid(j, den) == q['tripId']:
                m = s.meska.get(j[4], 0); z = [s.zast(j, den, k, m) for k in range(len(P['vz'][j[0]]))]
                if j[4] in s.nezmysel:
                    for x in z[1:]: x['arrival'], x['departure'] = [max(z[0]['departure'], x['scheduled' + k]) for k in ('Arrival', 'Departure')]  # meskanie iba v prvej stanici
                return {'legs': [{'mode': 'REGIONAL_RAIL', 'from': z[0], 'to': z[-1], 'intermediateStops': z[1:-1], 'realTime': j[4] in s.meska or j[4] in s.zrusene, 'cancelled': j[4] in s.zrusene, 'displayName': j[4], 'tripId': q['tripId']}]}
    def cesta(s, q):
        a, b = [tuple(map(float, q[k].split(',')))[:2] for k in ('fromPlace', 'toPlace')]; m = math.hypot((a[0] - b[0]) * 111200, (a[1] - b[1]) * 111200 * math.cos(math.radians(a[0]))) * 1.25; o = []
        c = [a, (a[0] + (b[0] - a[0]) * .5, a[1] + (b[1] - a[1]) * .2), b]
        for k, v in (('WALK', 1.25), ('BIKE', 4), ('CAR', 8)):
            if m / v <= float(q.get('maxDirectTime', 7200)): o.append({'duration': round(m / v), 'legs': [{'mode': k, 'distance': round(m), 'legGeometry': {'points': lomena(c), 'precision': 6}}]})
        return {'direct': o if s.trasa else [], 'itineraries': []}
    def odpovedz(s, cesta):
        """(kod, objekt) na cestu /api/v5/..."""
        u = urllib.parse.urlparse(cesta); q = dict(urllib.parse.parse_qsl(u.query)); druh = u.path.split('/')[-1]; s.dopyty.append((druh, q))
        if s.kod != 200: return s.kod, {}
        if druh == 'plan': return 200, s.cesta(q) if q.get('directModes') else {'itineraries': [{'legs': x} for x in s.spoje], 'nextPageCursor': 'x'}
        r = getattr(s, druh)(q); return (200, r) if r else (404, {'error': 'nepoznam'})
    def pocet(s, druh): return sum(d == druh for d, _ in s.dopyty)
def web(kontext, sluzba, subory=None):
    """docs na vymyslenej adrese, namiesto Transitous odpoveda skuska; subory = {nazov: obsah alebo None}"""
    subory = subory or {}
    def cesta(r):
        u = r.request.url
        if u.startswith('https://api.transitous.org'):
            if sluzba.kod == -1: return r.abort()
            k, o = sluzba.odpovedz(u[len('https://api.transitous.org'):]); return r.fulfill(status=k, json=o, headers={'access-control-allow-origin': '*'})
        if u.startswith(W):
            f = u[len(W):].split('?')[0] or 'index.html'; f += 'index.html' if f.endswith('/') else ''
            if f in subory: return r.fulfill(status=404) if subory[f] is None else r.fulfill(body=subory[f], content_type='text/javascript')
            return r.fulfill(path='docs/' + f, content_type=mimetypes.guess_type(f)[0] or 'application/octet-stream') if os.path.isfile('docs/' + f) else r.fulfill(status=404)
        return r.abort()
    kontext.route('**/*', cesta)
