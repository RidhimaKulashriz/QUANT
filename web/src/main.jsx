import { useState } from 'react'
import { createRoot } from 'react-dom/client'
import raw from '../../results/study.json?raw'
import atlas from '../../results/symbol_atlas.json'
const study = JSON.parse(raw.replace(/\b(NaN|-?Infinity)\b/g, 'null'))
import csv from '../../results/dev_returns.csv?raw'
import './index.css'
const files = import.meta.glob('../../results/**/*.{json,csv,md}', { query: '?raw', import: 'default' })
const charts = import.meta.glob('../../docs/charts/*.png', { eager: true, query: '?url', import: 'default' })
const [head, ...rows] = csv.trim().split('\n').map(l => l.split(','))
const methods = head.slice(1)
const curves = Object.fromEntries(methods.map((m, i) => { let v = 1; return [m, rows.map(r => (v *= 1 + (+r[i + 1] || 0)))] }))
const nice = s => s.replace(/_/g, ' ')
const pct = v => (v * 100).toFixed(1) + '%'

function Line({ data, guides = [] }) {
  const all = [...data, ...guides], lo = Math.min(...all), span = Math.max(...all) - lo || 1
  const y = v => 190 - (v - lo) / span * 180
  return <svg viewBox="0 0 600 200" preserveAspectRatio="none" role="img" aria-label="line chart">
    {guides.map(g => <line key={g} x1="0" x2="600" y1={y(g)} y2={y(g)} className="guide" />)}
    <polyline points={data.map((v, i) => `${i / (data.length - 1) * 600},${y(v)}`).join(' ')} /></svg>
}

function Methods() {
  const [m, set] = useState('distance')
  const s = study.dev_summary[m], sweep = study.cost_sweep[m] || {}
  return <section id="results"><h2>Six methods, tested after costs</h2>
    <div className="tabs">{methods.map(k => <button key={k} aria-pressed={k === m} onClick={() => set(k)}>{nice(k)}</button>)}</div>
    <Line data={curves[m]} guides={[1]} />
    <p>Growth of 1 unit, {rows[0][0]} to {rows.at(-1)[0]}. Sharpe {s.sharpe.toFixed(2)}, annual return {pct(s.return_ann)}, volatility {pct(s.vol_ann)}.</p>
    <table><tbody>{Object.entries(sweep).map(([k, v]) => <tr key={k}><th>{k === 'gross_sharpe' ? 'Gross Sharpe' : `Cost multiple ${k}`}</th><td>{k === 'gross_sharpe' ? v.toFixed(2) : pct(v)}</td></tr>)}</tbody></table></section>
}

const sample = Array.from({ length: 200 }, (_, i) => { const a = 100 + i * .1 + 5 * Math.sin(i / 17); return `${a.toFixed(2)},${(a * .8 + 3 * Math.sin(i / 5)).toFixed(2)}` }).join('\n')
function analyse(text) {
  const p = text.split('\n').map(l => l.split(/[,\t ;]+/).filter(Boolean).slice(-2).map(Number)).filter(r => r.length === 2 && r.every(n => n > 0))
  if (p.length < 30) return null
  const x = p.map(r => Math.log(r[1])), y = p.map(r => Math.log(r[0])), avg = a => a.reduce((s, v) => s + v, 0) / a.length
  const mx = avg(x), my = avg(y), sum = f => x.reduce((s, _, i) => s + f(x[i] - mx, y[i] - my), 0)
  const sxx = sum(a => a * a), sxy = sum((a, b) => a * b), syy = sum((a, b) => b * b)
  if (!sxx || !syy) return null
  const beta = sxy / sxx, res = y.map((v, i) => v - my - beta * (x[i] - mx)), sd = Math.sqrt(avg(res.map(v => v * v)))
  if (sd < 1e-9) return null
  const lag = res.slice(0, -1), d = lag.map((v, i) => res[i + 1] - v)
  const k = lag.reduce((s, v, i) => s + v * d[i], 0) / lag.reduce((s, v) => s + v * v, 0)
  return { n: p.length, beta, corr: sxy / Math.sqrt(sxx * syy), half: k < 0 && k > -1 ? -Math.log(2) / Math.log(1 + k) : null, z: res.map(v => v / sd) }
}
function Analyser() {
  const [text, set] = useState(''), [entry, setEntry] = useState(2)
  const r = analyse(text), z = r?.z.at(-1)
  return <section id="analyse"><h2>Check your own pair</h2>
    <p>Paste at least 30 rows of closing prices: stock A, stock B. Nothing leaves your browser.</p>
    <textarea value={text} onChange={e => set(e.target.value)} placeholder="1520.5,980.2" aria-label="Price rows" />
    <div className="tabs"><button onClick={() => set(sample)}>Load synthetic example</button></div>
    <label>Entry threshold {entry}<input type="range" min="1" max="3" step=".25" value={entry} onChange={e => setEntry(+e.target.value)} /></label>
    {r ? <><Line data={r.z} guides={[-entry, 0, entry]} />
      <p><b>{Math.abs(z) < entry ? 'Gap is inside the threshold' : z > 0 ? 'A looks high against B' : 'A looks low against B'}</b> (z = {z.toFixed(2)}). Correlation {r.corr.toFixed(2)}, hedge ratio {r.beta.toFixed(2)}, half-life {r.half ? r.half.toFixed(1) + ' days' : 'not found'}, {r.n} rows.</p>
      <p className="note">This is an in-sample description, not a forecast or a trade signal.</p></> : text && <p>Need 30 or more rows of two positive, varying prices.</p>}</section>
}

function Stocks() {
  const [q, set] = useState(''), [key, setKey] = useState('vol_ann')
  const list = atlas.rows.filter(r => r.symbol.includes(q.toUpperCase())).sort((a, b) => Math.abs(b[key]) - Math.abs(a[key]))
  return <section id="stocks"><h2>{atlas.n_symbols} stocks</h2>
    <input value={q} onChange={e => set(e.target.value)} placeholder="Search symbol" aria-label="Search symbol" />
    <div className="scroll"><table><thead><tr><th>Symbol</th>{[['vol_ann', 'Volatility'], ['max_drawdown', 'Worst fall']].map(([k, l]) => <th key={k}><button onClick={() => setKey(k)}>{l}</button></th>)}</tr></thead>
    <tbody>{list.map(r => <tr key={r.symbol}><th>{r.symbol}</th><td>{pct(r.vol_ann)}</td><td>{pct(r.max_drawdown)}</td></tr>)}</tbody></table></div></section>
}

function Files() {
  const [open, set] = useState(null)
  return <section id="files"><h2>Every result file</h2>
    <div className="grid">{Object.keys(files).map(f => <button key={f} onClick={async () => set({ f, t: await files[f]() })}>{nice(f.replace('../../results/', ''))}</button>)}</div>
    {open && <pre>{open.f.replace('../../', '') + '\n\n' + open.t.slice(0, 20000)}{open.t.length > 20000 && '\n… first 20,000 characters shown'}</pre>}
    <div className="charts">{Object.entries(charts).map(([k, u]) => <img key={k} src={u} loading="lazy" alt={nice(k.split('/').pop().slice(3, -4))} />)}</div></section>
}

createRoot(document.getElementById('root')).render(<>
  <header><h1>Do stocks that move together stay together?</h1>
    <p>JodiCheck tests pairs trading on Indian listed companies. The distance method beat random timing, but its edge is not confirmed (deflated Sharpe 0.37, bar 0.95). Historical research, not trading advice.</p><div className="spectrum" /></header>
  <main><Methods /><Analyser /><Stocks /><Files /></main>
  <footer>Ridhima Kulashri · <a href="https://github.com/RidhimaKulashriz/QUANT">Source on GitHub</a></footer>
  <nav>{['results', 'analyse', 'stocks', 'files'].map(i => <a key={i} href={'#' + i}>{i}</a>)}</nav></>)
