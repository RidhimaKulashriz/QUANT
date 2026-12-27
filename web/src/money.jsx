import { useState, useEffect, useRef } from 'react'
import { evaluate } from './desk'

const rs = v => `${v < 0 ? '−' : '+'}₹${Math.abs(Math.round(v)).toLocaleString('en-IN')}`
const GREEN = ['#2dd4a7', '#0f9d7a', '#08745a'], RED = ['#ff6b6f', '#d9363e', '#a3232a']

export default function Money({ pairs }) {
  const list = [...new Map(pairs.map(p => [p.x + p.y, p])).values()]
  const [data, set] = useState(null), [cap, setCap] = useState(100000), [sel, setSel] = useState(0), [turn, setTurn] = useState(32), [n, setN] = useState(1), [play, setPlay] = useState(true)
  const drag = useRef(null)
  useEffect(() => { Promise.all(list.map((p, k) => evaluate(p.x, p.y, k, 2, 10))).then(r => set(r.filter(Boolean).sort((a, b) => b.curve.at(-1) - a.curve.at(-1)))) }, [])
  const key = (r, i) => r.real ? r.dates[i].slice(0, 7) : 'month ' + String(Math.floor(i / 21) + 1).padStart(2, '0')
  const months = data ? [...new Set(data.flatMap(r => r.dates.map((_, i) => key(r, i))))].sort() : []
  useEffect(() => { if (!play || !months.length) return; const t = setInterval(() => setN(v => v >= months.length ? v : v + 1), 450); return () => clearInterval(t) }, [play, months.length])
  if (!data) return <section id="money"><h2>Profit and loss city</h2><p>Loading prices and replaying every trade…</p></section>
  if (!data.length) return null
  const cells = data.map(r => { let prev = 1; return months.map(m => { let end = null; r.curve.forEach((v, i) => key(r, i) === m && (end = v)); if (end === null) return 0; const d = (end - prev) * cap; prev = end; return d }) })
  const top = Math.max(...cells.flat().map(Math.abs)) || 1, a = turn * Math.PI / 180
  const P = (u, v, h) => [600 + (u * Math.cos(a) - v * Math.sin(a)) * 760, 330 + (u * Math.sin(a) + v * Math.cos(a)) * 380 - h]
  const poly = q => q.map(p => p.join(',')).join(' ')
  const du = 1 / months.length, dv = 1 / data.length
  const bars = data.flatMap((r, j) => months.slice(0, n).map((m, i) => {
    const u = i * du - .5, v = j * dv - .5, h = cells[j][i] / top * 150
    const c = [[u, v], [u + du * .7, v], [u + du * .7, v + dv * .7], [u, v + dv * .7]]
    return { c, h, j, key: j + '-' + i, depth: (u * Math.sin(a) + v * Math.cos(a)), t: `${r.x} / ${r.y}, ${m}: ${rs(cells[j][i])}` }
  })).sort((x, y) => x.depth - y.depth)
  const totals = data.map(r => (r.curve.at(-1) - 1) * cap), gain = totals.filter(v => v > 0).reduce((s, v) => s + v, 0), loss = totals.filter(v => v < 0).reduce((s, v) => s + v, 0)
  const r = data[sel], trades = []
  let open = null
  r.log.forEach(e => { if (open) { trades.push({ ...open, out: e, pnl: (e.after - open.in.before) * cap }); open = null } else if (e.pos) open = { in: e } })
  if (open) trades.push({ ...open, out: null, pnl: (r.curve.at(-1) - open.in.before) * cap })
  return <section id="money"><h2>Profit and loss city</h2>
    <p className={data[0].real ? 'note' : 'warn'}>{data[0].real ? 'Paper backtest on NSE daily closes: fitted on the first 60%, traded on the last 40%, 10 bps cost.' : 'SYNTHETIC demo: live prices could not load, so none of this money is real market data.'}</p>
    <div className="stats"><div><b style={{ color: '#0f9d7a' }}>{rs(gain)}</b>from winning pairs</div><div><b style={{ color: '#d9363e' }}>{rs(loss)}</b>from losing pairs</div><div><b>{rs(gain + loss)}</b>net, ₹{cap.toLocaleString('en-IN')} on each pair</div></div>
    <div className="tabs"><button onClick={() => { if (n >= months.length) setN(1); setPlay(n >= months.length || !play) }}>{play && n < months.length ? 'Pause' : 'Replay months'}</button><label>Capital per pair, ₹<input type="number" min="0" step="10000" value={cap} onChange={e => setCap(Math.max(0, +e.target.value))} /></label></div>
    <svg className="city" viewBox="0 0 1200 660" onPointerDown={e => (drag.current = e.clientX)} onPointerUp={() => (drag.current = null)} onPointerLeave={() => (drag.current = null)}
      onPointerMove={e => { if (drag.current === null) return; const d = e.clientX - drag.current; drag.current = e.clientX; setTurn(t => Math.max(-70, Math.min(70, t + d * .3))) }}>
      {bars.map(b => { const col = b.h < 0 ? RED : GREEN, base = b.c.map(([u, v]) => P(u, v, 0)), lid = b.c.map(([u, v]) => P(u, v, b.h)), side = a >= 0 ? 1 : 3
        return <g key={b.key} onClick={() => setSel(b.j)} opacity={b.j === sel ? 1 : .72}><title>{b.t}</title>
          <polygon points={poly([base[3], base[2], lid[2], lid[3]])} fill={col[1]} />
          <polygon points={poly([base[side], base[side === 1 ? 2 : 0], lid[side === 1 ? 2 : 0], lid[side]])} fill={col[2]} />
          <polygon points={poly(lid)} fill={col[0]} /></g> })}
      <text x="24" y="640">{months[n - 1]}: drag to rotate, tap a bar for its proof</text></svg>
    <h3>Proof for {r.x} / {r.y}</h3>
    <select value={sel} onChange={e => setSel(+e.target.value)}>{data.map((d, i) => <option key={d.x + d.y} value={i}>{d.x} / {d.y}: {rs(totals[i])}</option>)}</select>
    <pre className="math">{`z = [ln A − ${r.my.toFixed(4)} − ${r.beta.toFixed(4)} × (ln B − ${r.mx.toFixed(4)})] / ${r.sd.toFixed(4)}
latest: A = ${r.last[0].toFixed(2)}, B = ${r.last[1].toFixed(2)}, z = ${r.now.toFixed(2)}`}</pre>
    <div className="scroll tall"><table><thead><tr><th>Opened</th><th>z</th><th>Position</th><th>Closed</th><th>z</th><th>Profit or loss</th></tr></thead>
      <tbody>{trades.map((t, i) => <tr key={i}><td>{r.dates[t.in.day]}</td><td>{t.in.z.toFixed(2)}</td><td>{t.in.pos > 0 ? 'long A, short B' : 'short A, long B'}</td><td>{t.out ? r.dates[t.out.day] : 'still open'}</td><td>{t.out ? t.out.z.toFixed(2) : r.now.toFixed(2)}</td><td style={{ color: t.pnl < 0 ? '#d9363e' : '#0f9d7a' }}>{rs(t.pnl)}</td></tr>)}</tbody></table></div>
    <p><b>Check:</b> the {trades.length} trade rows add to {rs(trades.reduce((s, t) => s + t.pnl, 0))}, and the equity curve shows {rs(totals[sel])}.{!trades.length && ' This pair never crossed the entry level in the test period.'}</p></section>
}
