import { useState, useEffect } from 'react'
import { Lines, Bars, Heat, INK, nice } from './charts'
import { load } from './desk'

const mean = a => a.reduce((s, v) => s + v, 0) / a.length
const corr = (a, b) => { const x = mean(a), y = mean(b); let p = 0, q = 0, r = 0; a.forEach((v, i) => { p += (v - x) * (b[i] - y); q += (v - x) ** 2; r += (b[i] - y) ** 2 }); return q && r ? p / Math.sqrt(q * r) : 0 }
const colour = v => v < 0 ? `rgb(229,${Math.round(225 - Math.min(-v, 1) * 150)},${Math.round(225 - Math.min(-v, 1) * 145)})` : `rgb(${Math.round(230 - Math.min(v, 1) * 212)},${Math.round(240 - Math.min(v, 1) * 75)},${Math.round(236 - Math.min(v, 1) * 90)})`

export function Surface({ xs, ys, z, xName, yName, format }) {
  const [turn, set] = useState(35)
  const top = Math.max(...z.flat().map(Math.abs)) || 1, a = turn * Math.PI / 180
  const point = (i, j) => { const u = i / (xs.length - 1) - .5, v = j / (ys.length - 1) - .5, x = u * Math.cos(a) - v * Math.sin(a), d = u * Math.sin(a) + v * Math.cos(a); return [400 + x * 500, 240 + d * 230 - z[j][i] / top * 110, d] }
  const tiles = ys.slice(1).flatMap((_, j) => xs.slice(1).map((_, i) => { const q = [point(i, j), point(i + 1, j), point(i + 1, j + 1), point(i, j + 1)], v = mean([z[j][i], z[j][i + 1], z[j + 1][i + 1], z[j + 1][i]]); return { q, v, d: mean(q.map(p => p[2])), t: `${xName} ${xs[i]}, ${yName} ${ys[j]}: ${format(z[j][i])}` } })).sort((m, n) => m.d - n.d)
  return <figure><svg className="surface" viewBox="0 0 800 480">{tiles.map(t => <polygon key={t.t} points={t.q.map(p => `${p[0]},${p[1]}`).join(' ')} fill={colour(t.v / top)} stroke="#000" strokeWidth=".6"><title>{t.t}</title></polygon>)}</svg>
    <label>Rotate<input type="range" min="-180" max="180" value={turn} onChange={e => set(+e.target.value)} /></label>
    <figcaption>{xName} against {yName}. Height and green mean better, red means a loss. Range {format(Math.min(...z.flat()))} to {format(Math.max(...z.flat()))}.</figcaption></figure>
}

function StockCorr({ symbols }) {
  const [m, set] = useState(null)
  useEffect(() => { let live = true; Promise.all(symbols.map(load)).then(all => {
    const ok = symbols.map((s, i) => [s, all[i]]).filter(p => p[1]?.size > 100)
    if (!live) return
    if (ok.length < 2) return set(false)
    const days = [...ok[0][1].keys()].filter(d => ok.every(p => p[1].has(d)))
    const r = ok.map(([, c]) => days.slice(1).map((d, i) => c.get(d) / c.get(days[i]) - 1))
    set({ names: ok.map(p => p[0]), c: r.map(a => r.map(b => corr(a, b))) })
  }); return () => { live = false } }, [])
  if (!m) return <p>{m === false ? 'Live prices are unavailable, so this matrix is hidden.' : 'Loading prices…'}</p>
  return <div className="scroll"><div className="matrix" style={{ gridTemplateColumns: `110px repeat(${m.names.length},1fr)` }}>{m.names.flatMap((n, i) => [<span key={n}>{n}</span>, ...m.c[i].map((v, j) => <i key={n + j} style={{ background: colour(v) }} title={`${n} and ${m.names[j]}: ${v.toFixed(2)}`} />)])}</div></div>
}

export default function Quant({ rets, dates, terrain, symbols }) {
  const names = Object.keys(rets), [on, set] = useState('distance')
  const rolling = names.map((n, k) => ({ n, c: INK[k % 6], d: rets[n].slice(251).map((_, i) => { const w = rets[n].slice(i, i + 252), m = mean(w), sd = Math.sqrt(mean(w.map(v => (v - m) ** 2))); return sd ? m / sd * Math.sqrt(252) : 0 }) }))
  const live = rets[on].filter(v => v).sort((a, b) => a - b), cut = Math.max(1, Math.floor(live.length * .05))
  const lo = live[0], size = (live.at(-1) - lo) / 24, bins = Array(24).fill(0)
  live.forEach(v => bins[Math.min(23, Math.floor((v - lo) / size))]++)
  return <section id="quant"><h2>Quant analytics</h2>
    <h3>When did each method work? One-year rolling Sharpe</h3><Lines series={rolling} x={dates.slice(251)} guides={[0]} />
    <div className="two"><div><h3>How bad is a bad day?</h3><div className="tabs">{names.map(n => <button key={n} aria-pressed={n === on} onClick={() => set(n)}>{nice(n)}</button>)}</div>
      <Bars items={bins.map((c, i) => [`${((lo + i * size) * 100).toFixed(2)}%`, c])} />
      <p>Days with a return: {live.length}. 95% value at risk {(-live[cut] * 100).toFixed(2)}%, expected shortfall {(-mean(live.slice(0, cut)) * 100).toFixed(2)}%.</p></div>
      <div><h3>Is Engle-Granger robust to its settings?</h3><Surface xs={terrain.entries} ys={terrain.stops} z={terrain.stops.map(s => terrain.entries.map(e => terrain.cells.find(c => c.entry === e && c.stop === s).sharpe))} xName="entry" yName="stop" format={v => v.toFixed(2)} />
        <h3>Are the six methods really different?</h3><Heat rows={names} cols={names.map(nice)} get={(a, b) => corr(rets[a], rets[names.find(n => nice(n) === b)])} scale={1} /></div></div>
    <h3>Which stocks move together now? Daily return correlation</h3><StockCorr symbols={symbols} /></section>
}
