import { useState, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import { Lines, Bars, Heat, charts, nice, INK } from './charts'
import Lab from './lab'
import Desk from './desk'
import Quant from './quant'
import More from './more'
import Money from './money'
import Fool from './fool'
import Check from './check'
import Pitch from './pitch'
import { Search } from './search'
import Tape from './tape'
import { Replay, Mixer } from './play'
import { Code, Docs, Book, paths } from './repo'
import './index.css'
const files = import.meta.glob('../../results/**/*.{json,csv,md}', { query: '?raw', import: 'default', eager: true })
const pngs = import.meta.glob('../../docs/charts/*.png', { eager: true, query: '?url', import: 'default' })
const parse = t => JSON.parse(t.replace(/\b(NaN|-?Infinity)\b/g, 'null'))
const get = n => parse(files[`../../results/${n}.json`])
const study = get('study'), atlas = get('symbol_atlas'), spectrum = get('spectrum')
const [head, ...rows] = files['../../results/dev_returns.csv'].trim().split('\n').map(l => l.split(','))
const methods = head.slice(1), dates = rows.map(r => r[0].slice(0, 10))
const rets = Object.fromEntries(methods.map((m, i) => [m, rows.map(r => +r[i + 1] || 0)]))
const equity = m => { let v = 1; return rets[m].map(r => v *= 1 + r) }
const drawdown = m => { let p = 1; return equity(m).map(v => (v / (p = Math.max(p, v)) - 1) * 100) }
const years = [...new Set(dates.map(d => d.slice(0, 4)))]
const yearly = (m, y) => rets[m].reduce((v, r, i) => dates[i].startsWith(y) ? v * (1 + r) : v, 1) - 1
const grid = Object.entries(study.eg_grid_sharpe).map(([k, v]) => [...k.match(/[\d.]+/g), v])

function Compare() {
  const [on, set] = useState(['distance', 'engle_granger']), [cost, setCost] = useState('1.0')
  const series = f => on.map(m => ({ n: m, c: INK[methods.indexOf(m) % 6], d: f(m) }))
  return <section id="methods"><h2>Compare the methods</h2>
    <div className="tabs">{methods.map((m, i) => <button key={m} aria-pressed={on.includes(m)} style={{ borderColor: INK[i % 6] }} onClick={() => set(on.includes(m) ? (on.length > 1 ? on.filter(k => k !== m) : on) : [...on, m])}>{nice(m)}</button>)}</div>
    <h3>Growth of 1 unit</h3><Lines series={series(equity)} x={dates} guides={[1]} />
    <h3>Drawdown, %</h3><Lines series={series(drawdown)} x={dates} guides={[0]} />
    <div className="two"><div><h3>Sharpe ratio</h3><Bars items={methods.map(m => [m, study.dev_summary[m]?.sharpe ?? 0])} /></div>
      <div><h3>Total return at cost multiple {cost}</h3><div className="tabs">{['0.0', '1.0', '2.0', '3.0'].map(c => <button key={c} aria-pressed={c === cost} onClick={() => setCost(c)}>{c}×</button>)}</div>
        <Bars items={methods.map(m => [m, study.cost_sweep[m]?.[cost] ?? 0])} /></div></div>
    <h3>Return by year, %</h3><Heat rows={methods} cols={years} get={yearly} scale={.1} />
    <h3>Engle-Granger Sharpe by entry (rows) and stop (columns)</h3>
    <Heat rows={[...new Set(grid.map(g => g[0]))]} cols={[...new Set(grid.map(g => g[1]))]} get={(a, b) => grid.find(g => g[0] === a && g[1] === b)?.[2]} scale={1} /></section>
}

function Network() {
  const names = [...new Set(spectrum.pairs.flatMap(p => [p.x, p.y]))], [sel, set] = useState(null)
  const at = n => { const a = names.indexOf(n) / names.length * 2 * Math.PI; return [400 + 300 * Math.cos(a), 400 + 300 * Math.sin(a), a] }
  const hit = spectrum.pairs.filter(p => p.x === sel || p.y === sel)
  return <section id="network"><h2>Which stocks moved together</h2><p>Each line is a pair accepted in a development window. Tap a name.</p>
    <svg className="net" viewBox="0 0 800 800">{spectrum.pairs.map((p, i) => { const a = at(p.x), b = at(p.y), live = !sel || p.x === sel || p.y === sel; return <path key={i} d={`M${a[0]} ${a[1]}Q400 400 ${b[0]} ${b[1]}`} stroke={live ? '#0070f3' : '#ddd'} fill="none" /> })}
      {names.map(n => { const [x, y] = at(n); return <g key={n} onClick={() => set(n === sel ? null : n)}><circle cx={x} cy={y} r={n === sel ? 12 : 7} /><text x={x} y={y - 14} textAnchor="middle">{n}</text></g> })}</svg>
    {sel && <table><tbody>{hit.map((p, i) => <tr key={i}><th>{p.x} and {p.y}</th><td>{p.window}</td><td>half-life {p.half_life} days</td><td>p = {p.eg_p}</td></tr>)}</tbody></table>}</section>
}

function Stocks() {
  const [q, set] = useState(''), [sel, setSel] = useState(atlas.rows[0])
  useEffect(() => { const on = e => { const f = atlas.rows.find(r => r.symbol === e.detail); f && setSel(f) }; addEventListener('pick', on); return () => removeEventListener('pick', on) }, [])
  const R = atlas.rows, mv = Math.max(...R.map(r => r.vol_ann)), lo = Math.min(...R.map(r => r.vol_ann))
  const match = r => r.symbol.includes(q.toUpperCase())
  return <section id="stocks"><h2>{R.length} stocks: risk map</h2>
    <input value={q} onChange={e => { set(e.target.value); const f = R.find(r => r.symbol.includes(e.target.value.toUpperCase())); f && setSel(f) }} placeholder="Search a symbol" />
    <svg className="map" viewBox="0 0 800 400">{R.map(r => <circle key={r.symbol} onClick={() => setSel(r)} cx={20 + (r.vol_ann - lo) / (mv - lo) * 760} cy={20 - r.max_drawdown * 360} r={r === sel ? 12 : 6} opacity={match(r) ? 1 : .1}><title>{r.symbol}</title></circle>)}</svg>
    <p>Right means more volatile; lower means a deeper fall.</p>
    <div className="stats"><div><b>{sel.symbol}</b>selected</div><div><b>{(sel.vol_ann * 100).toFixed(1)}%</b>yearly volatility</div><div><b>{(sel.max_drawdown * 100).toFixed(1)}%</b>worst fall</div></div></section>
}

const visuals = { ...pngs, ...import.meta.glob('../../docs/visual/**/*.svg', { eager: true, query: '?url', import: 'default' }) }
function Result({ f, start }) {
  const [open, set] = useState(start)
  let body = null
  if (open && f.endsWith('.json')) body = charts(parse(files[f])).map(([t, items]) => <div key={t}><h3>{nice(t)}</h3><Bars items={items} /></div>)
  else if (open) {
    const [h, ...r] = files[f].trim().split('\n').map(l => l.split(','))
    body = h.map((c, i) => [c, r.map(x => Number(x[i]))]).filter(([, d]) => d.every(Number.isFinite)).map(([c, d]) => <div key={c}><h3>{nice(c)}</h3><Lines series={[{ n: c, c: '#0070f3', d }]} /></div>)
  }
  return <details open={open} onToggle={e => set(e.currentTarget.open)}><summary>{nice(f.replace('../../results/', ''))}</summary>
    {open && <div className="two">{body.length ? body : <p>Text only. <a href={'https://github.com/RidhimaKulashriz/QUANT/blob/main/' + f.slice(6)}>Open on GitHub</a></p>}</div>}</details>
}
function Explorer() {
  const names = Object.keys(files).filter(f => !f.endsWith('.md'))
  return <section id="research"><h2>All {names.length} result files, charted</h2>
    {names.map((f, i) => <Result key={f} f={f} start={i < 4} />)}
    <h2>Study visuals</h2><div className="two">{Object.entries(visuals).map(([k, u]) => <img key={k} src={u} loading="lazy" alt={nice(k.split('/').pop())} />)}</div></section>
}

const nav = [['summary', 'Summary'], ['check', 'Check yours'], ['fool', 'Skill or luck'], ['money', 'P&L 3D'], ['desk', 'Desk'], ['replay', 'Replay'], ['mix', 'Mixer'], ['quant', 'Analytics'], ['deep', 'Deep dive'], ['methods', 'Methods'], ['lab', 'Pair lab'], ['book', 'Order book'], ['code', 'Code'], ['docs', 'Reports'], ['network', 'Pairs'], ['stocks', 'Stocks'], ['research', 'Research']]
function App() {
  const [short, setShort] = useState(false)
  return <><Search items={[...nav.map(([i, l]) => [l, i]), ...atlas.rows.map(r => [r.symbol, 'stocks', r.symbol]), ...paths.map(p => [p.replace('../../', ''), 'code', p])]} />
    <header><h1>A research lab for stocks that move together.</h1>
    <p>JodiCheck tests six pairs-trading methods on Indian listed companies, with costs, luck checks and a C++ order book behind it. The distance method beat random timing; its edge is not yet confirmed.</p>
    <Tape />
    <div className="tabs"><button aria-pressed={short} onClick={() => setShort(!short)}>{short ? 'Show the full project' : 'Short view for reviewers'}</button></div>
    <div className="index">{nav.map(([i, l]) => <a key={i} href={'#' + i}><b>{l}</b>{{ summary: 'Results, speed and mistakes', check: 'Audit your own backtest', fool: 'Can you spot the real strategy?', money: '3D profit and loss with proofs', desk: 'Scan pairs on NSE prices', deep: 'Calendar, fan chart, tails', quant: '3D surfaces, risk, correlation', replay: 'Watch history unfold', mix: 'Blend methods, test luck', methods: 'Equity, drawdown, costs, heatmaps', lab: 'Upload prices, paper backtest', book: 'Live C++ engine in your browser', code: 'Python, C++, Verilog and tests', docs: 'Paper, decisions, Q&A', network: 'Interactive pair network', stocks: 'Risk map and search', research: 'Every data file, charted' }[i]}</a>)}</div>
    <dl>{[['Project', 'JodiCheck'], ['Researcher', 'Ridhima Kulashri'], ['Data', 'Indian listed companies, development period'], ['Deflated Sharpe', '0.37 (bar 0.95)']].map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl></header>
    <main className={short ? 'short' : ''}><Pitch /><Check sample={rets.distance} /><Fool returns={rets.distance} /><Money pairs={spectrum.pairs} /><Desk pairs={spectrum.pairs} symbols={atlas.rows.map(r => r.symbol).sort()} /><Replay rets={rets} dates={dates} /><Mixer rets={rets} dates={dates} /><Quant rets={rets} dates={dates} terrain={get('parameter_terrain')} symbols={[...new Set(spectrum.pairs.flatMap(p => [p.x, p.y]))].sort()} /><More rets={rets} dates={dates} spectrum={spectrum} /><Compare /><Lab /><Book /><Code /><Network /><Stocks /><Explorer /><Docs /></main>
    <footer><a href="https://github.com/RidhimaKulashriz/QUANT">Source code</a>. Historical research, not trading advice.</footer>
    <nav>{nav.map(([i, l]) => <a key={i} href={'#' + i}>{l}</a>)}</nav></>
}
createRoot(document.getElementById('root')).render(<App />)
