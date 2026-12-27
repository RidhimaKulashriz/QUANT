import { useState, useEffect, useMemo } from 'react'
import { Lines, Bars, INK, nice, num } from './charts'

const stats = r => {
  let v = 1, p = 1, dd = 0
  const eq = r.map(x => { v *= 1 + x; p = Math.max(p, v); dd = Math.min(dd, v / p - 1); return v })
  const m = r.reduce((a, b) => a + b, 0) / r.length, sd = Math.sqrt(r.reduce((a, b) => a + (b - m) ** 2, 0) / r.length)
  return { eq, dd, ret: v - 1, sharpe: sd ? m / sd * Math.sqrt(252) : 0 }
}
export function Replay({ rets, dates }) {
  const names = Object.keys(rets), [i, set] = useState(dates.length), [on, run] = useState(false)
  const all = useMemo(() => Object.fromEntries(names.map(n => [n, stats(rets[n]).eq])), [])
  useEffect(() => { if (!on) return; const t = setInterval(() => set(v => Math.min(v + 8, dates.length)), 50); return () => clearInterval(t) }, [on])
  useEffect(() => { if (i >= dates.length) run(false) }, [i])
  return <section id="replay"><h2>Replay the race</h2><div className="tabs"><button onClick={() => { if (i >= dates.length) set(2); run(!on) }}>{on ? 'Pause' : 'Play history'}</button></div>
    <label>{dates[i - 1]}<input type="range" min="2" max={dates.length} value={i} onChange={e => { run(false); set(+e.target.value) }} /></label>
    <Lines series={names.map((n, k) => ({ n, c: INK[k % 6], d: all[n].slice(0, i) }))} x={dates} guides={[1]} />
    <Bars items={names.map(n => [n, (all[n][i - 1] - 1) * 100]).sort((a, b) => b[1] - a[1])} /></section>
}

export function Mixer({ rets, dates }) {
  const names = Object.keys(rets), [w, set] = useState(() => names.map((_, i) => i ? 0 : 100)), [seed, again] = useState(0)
  const total = w.reduce((a, b) => a + b, 0) || 1
  const mix = rets[names[0]].map((_, t) => names.reduce((s, n, k) => s + rets[n][t] * w[k] / total, 0)), s = stats(mix)
  const luck = useMemo(() => {
    const out = Array.from({ length: 400 }, () => { let v = 1; for (let d = 0; d < mix.length;) { const a = Math.floor(Math.random() * (mix.length - 21)); for (let j = 0; j < 21 && d < mix.length; j++, d++) v *= 1 + mix[a + j] } return (v - 1) * 100 }).sort((a, b) => a - b)
    const lo = out[0], size = (out.at(-1) - lo) / 20 || 1, bins = Array(20).fill(0)
    out.forEach(v => bins[Math.min(19, Math.floor((v - lo) / size))]++)
    return { lose: out.filter(v => v < 0).length / 4, low: out[20], high: out[379], bins: bins.map((c, i) => [`${(lo + i * size).toFixed(0)}%`, c]) }
  }, [w.join(), seed])
  return <section id="mix"><h2>Build your own strategy mix</h2><p>Move the sliders to blend the six methods. Choosing weights by looking at the past flatters the result.</p>
    <div className="two"><div>{names.map((n, k) => <label key={n}>{nice(n)} {Math.round(w[k] / total * 100)}%<input type="range" min="0" max="100" value={w[k]} onChange={e => set(w.map((v, j) => j === k ? +e.target.value : v))} /></label>)}</div>
      <div><div className="stats"><div><b>{(s.ret * 100).toFixed(1)}%</b>total return</div><div><b>{s.sharpe.toFixed(2)}</b>Sharpe</div><div><b>{(s.dd * 100).toFixed(1)}%</b>worst fall</div></div><Lines series={[{ n: 'mix', c: '#0070f3', d: s.eq }]} x={dates} guides={[1]} /></div></div>
    <h3>Was it luck? 400 reshuffled histories</h3><div className="tabs"><button onClick={() => again(seed + 1)}>Run again</button></div>
    <p><b>{luck.lose.toFixed(0)}% of histories lost money.</b> The middle 90% ran from {luck.low.toFixed(0)}% to {luck.high.toFixed(0)}%.</p><Bars items={luck.bins} /></section>
}
