import { useState, useEffect } from 'react'
import { Lines } from './charts'
import { run } from './lab'
import { Surface } from './quant'

const ENTRIES = [1, 1.25, 1.5, 1.75, 2, 2.25, 2.5, 2.75, 3], COSTS = [0, 10, 20, 30, 40, 50]
const cache = {}
export const load = s => cache[s] ||= fetch('/api/prices?symbol=' + encodeURIComponent(s)).then(r => r.json()).then(j => new Map(j.days)).catch(() => { delete cache[s]; return null })
const demo = (k, i) => { const a = 100 + i * .05 + 6 * Math.sin(i / 40 + k); return [a, a * .8 + 2.5 * Math.sin(i / 7 + k) + Math.sin(i / 3)] }
export async function evaluate(x, y, k, entry, bps) {
  const [a, b] = await Promise.all([load(x), load(y)])
  let dates = a && b ? [...a.keys()].filter(d => b.has(d)) : [], real = dates.length >= 100
  const px = real ? dates.map(d => [a.get(d), b.get(d)]) : Array.from({ length: 500 }, (_, i) => demo(k, i))
  if (!real) dates = px.map((_, i) => 'day ' + (i + 1))
  const text = px.map(p => p.join(',')).join('\n'), r = run(text, entry, bps)
  return r && { ...r, text, x, y, real, last: px.at(-1), kf: kalman(px), dates: dates.slice(-r.z.length), now: r.z.at(-1) }
}
function kalman(px) {
  let a = Math.log(px[0][0]) - Math.log(px[0][1]), b = 1, p = 1, q = 0, s = 1
  return px.map(([A, B]) => {
    const x = Math.log(B); p += 1e-5; s += 1e-5
    const h0 = p + x * q, h1 = q + x * s, S = h0 + x * h1 + 1e-3, v = Math.log(A) - a - b * x, k0 = h0 / S, k1 = h1 / S
    a += k0 * v; b += k1 * v; p -= k0 * h0; q -= k0 * h1; s -= k1 * h1
    return b
  }).slice(30)
}
const action = r => r.pos > 0 ? `Buy ${r.x}, sell ${r.y}` : r.pos < 0 ? `Sell ${r.x}, buy ${r.y}` : 'Wait'
const pct = v => ((v - 1) * 100).toFixed(1) + '%'

export default function Desk({ pairs, symbols }) {
  const list = [...new Map(pairs.map(p => [p.x + p.y, p])).values()]
  const [entry, setE] = useState(2), [bps, setB] = useState(10), [money, setM] = useState(100000)
  const [rows, setRows] = useState([]), [pick, setPick] = useState(null), [cur, setCur] = useState(null), [shown, setShown] = useState(2)
  useEffect(() => { let live = true; Promise.all(list.map((p, k) => evaluate(p.x, p.y, k, entry, bps))).then(r => live && setRows(r.filter(Boolean).sort((a, b) => Math.abs(b.now) - Math.abs(a.now)))); return () => { live = false } }, [entry, bps])
  const chosen = pick || (rows[0] && [rows[0].x, rows[0].y])
  useEffect(() => { if (!chosen) return; let live = true; evaluate(chosen[0], chosen[1], 0, entry, bps).then(r => live && setCur(r)); return () => { live = false } }, [chosen?.join(), entry, bps])
  useEffect(() => { if (!cur) return; setShown(2); const t = setInterval(() => setShown(v => { if (v >= cur.z.length) clearInterval(t); return Math.min(v + 3, cur.z.length) }), 30); return () => clearInterval(t) }, [cur])
  const legA = cur ? money / (1 + Math.abs(cur.beta)) : 0
  const choose = (i, v) => setPick(chosen.map((s, j) => j === i ? v : s))
  return <section id="desk"><h2>Pair trading desk</h2>
    {!rows.length ? <p>Loading prices and scanning {list.length} pairs…</p> : <>
      <p className={rows[0].real ? 'note' : 'warn'}>{rows[0].real ? 'Daily NSE closes from Yahoo Finance, which may be delayed.' : 'Live prices could not load, so this is a synthetic demo. These are not real signals.'} Research only: no confirmed edge, so paper trade first.</p>
      <div className="tabs"><label>Entry z {entry}<input type="range" min="1" max="3" step=".25" value={entry} onChange={e => setE(+e.target.value)} /></label>
        <label>Cost, {bps} bps<input type="range" min="0" max="50" value={bps} onChange={e => setB(+e.target.value)} /></label>
        <label>Paper capital, ₹<input type="number" min="0" step="10000" value={money} onChange={e => setM(+e.target.value)} /></label></div>
      <div className="desk"><div className="scroll tall"><table><thead><tr><th>Pair</th><th>z</th><th>Paper position</th><th>Test return</th></tr></thead>
        <tbody>{rows.map(r => <tr key={r.x + r.y} className={chosen?.join() === [r.x, r.y].join() ? 'on' : ''} onClick={() => setPick([r.x, r.y])}><th><button>{r.x} / {r.y}</button></th><td>{r.now.toFixed(2)}</td><td>{action(r)}</td><td style={{ color: r.curve.at(-1) < 1 ? '#c4262b' : '#0b7a6b' }}>{pct(r.curve.at(-1))}</td></tr>)}</tbody></table></div>
        <div><div className="tabs">{[0, 1].map(i => <select key={i} aria-label={'Stock ' + (i + 1)} value={chosen[i]} onChange={e => choose(i, e.target.value)}>{symbols.map(s => <option key={s}>{s}</option>)}</select>)}</div>
          {cur && <><div className="stats"><div><b>{action(cur)}</b>paper position</div><div><b>{pct(cur.curve.at(-1))}</b>test return, {cur.trades} trades</div></div>
            <p>With ₹{money.toLocaleString('en-IN')}: about {Math.floor(legA / cur.last[0])} shares of {cur.x} and {Math.floor((money - legA) / cur.last[1])} of {cur.y}, on opposite sides{cur.beta < 0 ? ' (negative hedge ratio: avoid this pair)' : ''}. Holding a short overnight in India needs futures, which trade in fixed lots.</p>
            <h3>Gap (z-score)</h3><Lines series={[{ n: 'z', c: '#0070f3', d: cur.z.slice(0, shown) }]} x={cur.dates} guides={[-entry, 0, entry]} />
            <h3>Paper profit and loss after costs</h3><Lines series={[{ n: 'equity', c: '#000', d: cur.curve.slice(0, shown) }]} x={cur.dates} guides={[1]} />
            <h3>Which settings would have worked on this pair?</h3><Surface xs={ENTRIES} ys={COSTS} z={COSTS.map(c => ENTRIES.map(e => (run(cur.text, e, c).curve.at(-1) - 1) * 100))} xName="entry z" yName="cost in bps" format={v => v.toFixed(1) + '%'} />
            <h3>Kalman filter hedge ratio, updated day by day</h3><Lines series={[{ n: 'beta', c: '#8e4ec6', d: cur.kf }]} /></>}</div></div></>}
  </section>
}
