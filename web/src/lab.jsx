import { useState } from 'react'
import { Lines } from './charts'
const sample = Array.from({ length: 500 }, (_, i) => { const a = 100 + i * .05 + 6 * Math.sin(i / 40); return `${a.toFixed(2)},${(a * .8 + 2.5 * Math.sin(i / 7) + Math.sin(i / 3)).toFixed(2)}` }).join('\n')
const avg = a => a.reduce((s, v) => s + v, 0) / a.length
export function run(text, entry, bps) {
  const p = text.split('\n').map(l => l.split(/[,\t;]+/).slice(-2).map(Number)).filter(r => r.length === 2 && r.every(v => v > 0))
  if (p.length < 100) return null
  const y = p.map(r => Math.log(r[0])), x = p.map(r => Math.log(r[1])), cut = Math.floor(p.length * .6)
  const mx = avg(x.slice(0, cut)), my = avg(y.slice(0, cut))
  let xy = 0, xx = 0
  for (let i = 0; i < cut; i++) { xy += (x[i] - mx) * (y[i] - my); xx += (x[i] - mx) ** 2 }
  if (!xx) return null
  const beta = xy / xx, res = y.map((v, i) => v - my - beta * (x[i] - mx)), sd = Math.sqrt(avg(res.slice(0, cut).map(v => v * v)))
  if (sd < 1e-9) return null
  const z = res.map(v => v / sd)
  let pos = 0, eq = 1, trades = 0
  const curve = [], log = []
  for (let i = cut; i < p.length; i++) {
    if (i > cut) eq *= 1 + pos * (y[i] - y[i - 1] - beta * (x[i] - x[i - 1])) / (1 + Math.abs(beta))
    let next = pos
    if (!pos && Math.abs(z[i]) > entry && Math.abs(z[i]) < entry + 2) next = -Math.sign(z[i])
    else if (pos && (pos * z[i] >= 0 || Math.abs(z[i]) > entry + 2)) next = 0
    const before = eq
    if (next !== pos) { eq *= 1 - Math.abs(next - pos) * bps / 1e4; if (next) trades++; log.push({ day: i - cut, pos: next, z: z[i], before, after: eq }); pos = next }
    curve.push(eq)
  }
  return { z: z.slice(cut), curve, trades, pos, beta, log, mx, my, sd }
}
export default function Lab() {
  const [text, set] = useState(sample), [entry, setE] = useState(2), [bps, setB] = useState(10)
  const r = run(text, entry, bps)
  return <section id="lab"><h2>Pair lab: backtest your own stocks</h2>
    <p>Upload a CSV of closing prices (stock A, stock B; oldest first), at least 100 rows. The first 60% fits the model, the last 40% tests it. It starts with a synthetic example, and your file stays in your browser.</p>
    <div className="tabs"><input type="file" accept=".csv,.txt" onChange={async e => e.target.files[0] && set(await e.target.files[0].text())} /><button onClick={() => set(sample)}>Synthetic example</button></div>
    <label>Entry z {entry}<input type="range" min="1" max="3" step=".25" value={entry} onChange={e => setE(+e.target.value)} /></label>
    <label>Cost per position change, {bps} bps<input type="range" min="0" max="50" value={bps} onChange={e => setB(+e.target.value)} /></label>
    {r ? <><div className="stats"><div><b>{((r.curve.at(-1) - 1) * 100).toFixed(1)}%</b>test return</div><div><b>{r.trades}</b>trades</div><div><b>{r.beta.toFixed(2)}</b>hedge ratio</div>
      <div><b>{r.pos > 0 ? 'Long A, short B' : r.pos < 0 ? 'Short A, long B' : 'No position'}</b>paper position at last row</div></div>
      <h3>Gap (z-score)</h3><Lines series={[{ n: 'z', c: '#0070f3', d: r.z }]} guides={[-entry, 0, entry]} />
      <h3>Paper profit and loss after costs</h3><Lines series={[{ n: 'equity', c: '#000', d: r.curve }]} guides={[1]} />
      <p className="note">Paper test only. It ignores slippage, borrow and futures lot sizes, and is not advice to trade.</p></> : <p>That file needs 100 or more rows with two positive, varying prices.</p>}</section>
}
