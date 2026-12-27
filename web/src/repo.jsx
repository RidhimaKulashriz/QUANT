import { useState, useEffect, useRef } from 'react'
import wasm from '../../engine/wasm/order_book.wasm?url'
const code = import.meta.glob(['../../{src,scripts,tests}/**/*.py', '../../engine/**/*.{cpp,hpp,sh}', '../../hw/**/*.{v,sh}', '../../{app,verify}.py', '../../config.yaml'], { query: '?raw', import: 'default', eager: true })
const docs = import.meta.glob(['../../*.md', '../../docs/*.md', '../../results/*.md'], { query: '?raw', import: 'default', eager: true })
const pdf = import.meta.glob('../../docs/paper/*.pdf', { query: '?url', import: 'default', eager: true })
const short = f => f.replace('../../', '')
const lines = t => t.split('\n').length
export const paths = Object.keys(code)
const total = paths.reduce((s, f) => s + lines(code[f]), 0)
const groups = [['Python research package', 'src/'], ['Tests', 'tests/'], ['C++ order book', 'engine/'], ['Verilog hardware', 'hw/'], ['Scripts', 'scripts/']]
  .map(([n, d]) => { const f = paths.filter(p => short(p).startsWith(d)); return [n, d, f.length, f.reduce((s, p) => s + lines(code[p]), 0)] })

export function Code() {
  const [f, set] = useState(paths.find(p => p.endsWith('book.hpp')) || paths[0]), [q, find] = useState('')
  useEffect(() => { const on = e => code[e.detail] && (set(e.detail), find('')); addEventListener('pick', on); return () => removeEventListener('pick', on) }, [])
  const hits = paths.filter(p => !q || (short(p) + code[p]).toLowerCase().includes(q.toLowerCase()))
  return <section id="code"><h2>{total.toLocaleString()} lines of code, all readable here</h2>
    <div className="stats">{groups.map(([n, d, c, l]) => <button key={d} className="card" onClick={() => find(d)}><b>{l.toLocaleString()}</b>{n}, {c} files</button>)}</div>
    <input value={q} onChange={e => find(e.target.value)} placeholder="Search file names and code" />
    <div className="ide"><ul>{hits.map(p => <li key={p}><button aria-pressed={p === f} onClick={() => set(p)}>{short(p)} <small>{lines(code[p])}</small></button></li>)}</ul>
      <pre>{code[f].split('\n').map((l, i) => <div key={i}><i>{i + 1}</i>{l || ' '}</div>)}</pre></div></section>
}

export function Docs() {
  const names = Object.keys(docs), [f, set] = useState(names.find(n => n.endsWith('README.md')) || names[0])
  return <section id="docs"><h2>Paper, decisions and reports</h2>
    <div className="tabs">{names.map(n => <button key={n} aria-pressed={n === f} onClick={() => set(n)}>{short(n)}</button>)}{Object.values(pdf).map(u => <a key={u} className="card" href={u} target="_blank">Open the research paper (PDF)</a>)}</div>
    <article>{docs[f].split('\n').filter(l => !l.startsWith('![')).map((l, i) => l.startsWith('#') ? <h4 key={i}>{l.replace(/^#+ */, '')}</h4> : <div key={i}>{l.replace(/\*\*|`/g, '') || ' '}</div>)}</article></section>
}

export function Book() {
  const api = useRef(), id = useRef(1), [, tick] = useState(0), [log, setLog] = useState([]), [price, setP] = useState(100), [qty, setQ] = useState(10), [err, setErr] = useState('')
  const [live, setLive] = useState(false)
  useEffect(() => { if (!live) return; const t = setInterval(() => { const side = Math.random() < .5 ? 0 : 1; add(side, 100 + Math.round((Math.random() - .5) * 10) + (side ? 1 : -1), 1 + Math.floor(Math.random() * 12)) }, 250); return () => clearInterval(t) }, [live])
  const add = (side, p, q) => {
    const a = api.current, me = id.current++, n = a.book_add(BigInt(me), side, BigInt(p), BigInt(q))
    const fills = Array.from({ length: n }, (_, i) => `Order ${me} filled ${a.book_fill_qty(i)} at ${a.book_fill_price(i)} against order ${a.book_fill_maker(i)}`)
    setLog(l => [...fills, ...l].slice(0, 8)); tick(t => t + 1)
  }
  const reset = () => { api.current.book_reset(); setLog([]); for (let i = 1; i <= 8; i++) { add(0, 100 - i, 5 + i * 3); add(1, 100 + i, 5 + i * 3) } }
  useEffect(() => { (async () => {
    try {
      const mod = await WebAssembly.compile(await (await fetch(wasm)).arrayBuffer()), imp = {}
      WebAssembly.Module.imports(mod).forEach(i => (imp[i.module] ||= {})[i.name] = () => 0)
      const x = (await WebAssembly.instantiate(mod, imp)).exports
      x._initialize?.(); api.current = x; reset()
    } catch (e) { setErr('The order book could not load: ' + e.message) }
  })() }, [])
  const levels = api.current ? Array.from({ length: 25 }, (_, i) => 112 - i).map(p => [p, Number(api.current.book_qty_at(0, BigInt(p))), Number(api.current.book_qty_at(1, BigInt(p)))]).filter(l => l[1] || l[2]) : []
  return <section id="book"><h2>Trade on the C++ order book</h2><p>This is the engine from engine/, compiled to WebAssembly. Prices are whole ticks and the orders are simulated.</p>
    <p>{err}</p><div className="tabs"><label>Price<input type="number" value={price} onChange={e => setP(+e.target.value)} /></label><label>Quantity<input type="number" value={qty} onChange={e => setQ(+e.target.value)} /></label>
      {['Buy', 'Sell'].map((s, i) => <button key={s} disabled={!api.current || !(price > 0 && qty > 0)} onClick={() => add(i, Math.round(price), Math.round(qty))}>{s}</button>)}<button disabled={!api.current} onClick={reset}>Reset</button><button disabled={!api.current} aria-pressed={live} onClick={() => setLive(!live)}>{live ? 'Stop live orders' : 'Start live orders'}</button></div>
    <div className="two"><div>{levels.map(([p, b, a]) => <div className="level" key={p} onClick={() => setP(p)}><span><b style={{ width: Math.min(b * 3, 100) + '%' }}>{b || ''}</b></span><em>{p}</em><span><s style={{ width: Math.min(a * 3, 100) + '%' }}>{a || ''}</s></span></div>)}</div>
      <div><h3>Fills</h3>{log.length ? log.map((l, i) => <div key={i}>{l}</div>) : <p>Send a buy at 101 or higher to get a fill.</p>}</div></div></section>
}
