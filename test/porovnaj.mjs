// Porovna vypocet v telefone so sluzbou Transitous na nahodnych dvojiciach stanic. Spusta sa iba rucne, sluzba nie je na hromadne dopyty.
import fs from 'node:fs';
globalThis.window = globalThis;
for (const f of ['stanice', 'poriadok', 'spojenia']) (0, eval)(fs.readFileSync(`web/${f}.js`, 'utf8'));
const S = STANICE.map(([id, n, lat, lon, p]) => ({ id, n, lat, lon, p })), I = Object.fromEntries(S.map(s => [s.id, s]));
Spojenia.nacitaj(PORIADOK, S);
let r = +(process.argv[3] || 7); const nah = n => { r = (r * 1103515245 + 12345) % 2147483648; return Math.floor(r / 2147483648 * n) };
// druhy raz sa da porovnat bez siete: vystup s riadkami DATA sa ulozi do suboru a ten sa zada ako treti udaj
const subor = process.argv[4], ulozene = subor ? new Map(fs.readFileSync(subor, 'utf8').split('\n').filter(x => x.includes('DATA ')).map(x => { const d = JSON.parse(x.slice(x.indexOf('DATA ') + 5)); return [d.a + d.b + d.od, d.T] })) : null;
const sk = S.filter(s => s.id.startsWith('56')), pocet = +(process.argv[2] || 40);
const h = x => new Date(x).toLocaleString('sk-SK', { day: 'numeric', hour: 'numeric', minute: '2-digit', timeZone: 'Europe/Bratislava' });
let spolu = 0, rovnake = 0, lepsie = 0, chyba = 0, navyse = 0; const pred = process.env.DEN || new Date(Date.now() + 864e5).toISOString().slice(0, 10);
for (let i = 0; i < pocet; i++) {
  const a = sk[nah(i % 2 ? 60 : sk.length)], b = sk[nah(i % 3 ? 80 : sk.length)]; if (a == b) continue;
  const od = Date.parse(`${pred}T${['04:00', '08:30', '13:00', '17:00'][i % 4]}:00Z`);
  const q = new URLSearchParams({ fromPlace: 'sk-zsr_' + a.id, toPlace: 'sk-zsr_' + b.id, transitModes: 'RAIL', directModes: '', numItineraries: '5', detailedTransfers: 'false', detailedLegs: 'false', time: new Date(od).toISOString() });
  let T = ulozene?.get(a.id + b.id + od);
  if (subor && !T) continue;
  if (!T) { const o = await fetch('https://api.transitous.org/api/v5/plan?' + q, { headers: { 'User-Agent': 'Stihnem-test/2.8 (+https://github.com/PieterT-CODES/stihnem)' } });
  if (!o.ok) { console.log('HTTP', o.status, a.n, b.n); continue }
  T = (await o.json()).itineraries.map(x => { const l = x.legs.filter(l => l.mode != 'WALK'); return { d: Date.parse(l[0].from.scheduledDeparture), a: Date.parse(l.at(-1).to.scheduledArrival), n: l.length - 1, t: l.map(l => `${l.displayName} ${l.to.name}`).join(', ') } }); console.log('DATA ' + JSON.stringify({ a: a.id, b: b.id, od, T })) }
  const M = (Spojenia.hladaj(a.id, b.id, od, 40)?.itineraries || []).map(x => ({ d: Date.parse(x.legs[0].from.departure), a: Date.parse(x.legs.at(-1).to.arrival), n: x.legs.length - 1, t: x.legs.map(l => `${l.displayName} ${I[l.to.name].n}`).join(', ') }));
  for (const t of T) { spolu++; if (M.some(m => m.d == t.d && m.a == t.a && m.n <= t.n)) rovnake++; else if (M.some(m => m.d >= t.d && m.a <= t.a + 3e5 * Math.max(0, t.n - m.n))) lepsie++; else { chyba++; console.log('NEMAME', a.n, '->', b.n, h(t.d), h(t.a), t.n, t.t, '| my:', M.slice(0, 3).map(m => h(m.d) + ' ' + h(m.a) + ' ' + m.t).join(' ; ')) } }
  const kon = Math.max(...T.map(t => t.d)); for (const m of M) if (m.d <= kon && !T.some(t => t.d >= m.d && t.a <= m.a)) { navyse++; console.log('NAVYSE', a.n, '->', b.n, h(m.d), h(m.a), m.n, m.t) }
  if (!subor) await new Promise(f => setTimeout(f, 1200));
}
console.log(JSON.stringify({ spolu, rovnake, lepsie, chyba, navyse }));
