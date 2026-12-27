import { useState } from 'react'
export const INK = ['#000', '#e5484d', '#0070f3', '#12a594', '#f5a623', '#8e4ec6']
export const nice = s => String(s).replace(/_/g, ' ')
export const num = v => Math.abs(v) >= 1000 ? Math.round(v).toLocaleString() : +v.toFixed(3)

export function Lines({ series, x, guides = [] }) {
  const [at, set] = useState(null)
  const all = series.flatMap(s => s.d).concat(guides), lo = Math.min(...all), span = Math.max(...all) - lo || 1
  const n = series[0]?.d.length || 0, y = v => 290 - (v - lo) / span * 280, px = i => i / Math.max(n - 1, 1) * 1000
  return <figure><svg viewBox="0 0 1000 300" preserveAspectRatio="none" onPointerLeave={() => set(null)}
    onPointerMove={e => { const b = e.currentTarget.getBoundingClientRect(); set(Math.max(0, Math.min(n - 1, Math.round((e.clientX - b.left) / b.width * (n - 1))))) }}>
    {guides.map((g, i) => <line key={i} x1="0" x2="1000" y1={y(g)} y2={y(g)} className="guide" />)}
    {series.map(s => <polyline key={s.n} stroke={s.c} points={s.d.map((v, i) => `${px(i)},${y(v)}`).join(' ')} />)}
    {at !== null && <line x1={px(at)} x2={px(at)} y1="0" y2="300" className="guide" />}</svg>
    <figcaption>{at === null ? 'Hover or touch the chart for values' : <>{x?.[at] ?? at} {series.map(s => <span key={s.n} style={{ color: s.c }}>{nice(s.n)} {num(s.d[at])} </span>)}</>}</figcaption></figure>
}

export function Bars({ items }) {
  const max = Math.max(...items.map(i => Math.abs(i[1]))) || 1
  return <div className="bars">{items.map(([l, v], i) => <div key={i}><span>{nice(l)}</span><i><b style={{ width: Math.abs(v) / max * 100 + '%', background: v < 0 ? '#e5484d' : '#000' }} /></i><em>{num(v)}</em></div>)}</div>
}

export const Heat = ({ rows, cols, get, scale }) => <div className="scroll"><table className="heat"><thead><tr><th />{cols.map(c => <th key={c}>{c}</th>)}</tr></thead>
  <tbody>{rows.map(r => <tr key={r}><th>{nice(r)}</th>{cols.map(c => { const v = get(r, c); return <td key={c} title={`${r} ${c}`} style={v == null ? null : { background: `rgba(${v < 0 ? '229,72,77' : '18,165,148'},${Math.min(Math.abs(v) / scale, 1) * .8})` }}>{v == null ? '' : (v * (scale < 1 ? 100 : 1)).toFixed(scale < 1 ? 1 : 2)}</td> })}</tr>)}</tbody></table></div>

// turns any result file into bar charts
export function charts(node, path = '', out = []) {
  if (out.length >= 40 || !node || typeof node !== 'object') return out
  const e = Object.entries(node), nums = e.filter(([, v]) => Number.isFinite(v))
  if (Array.isArray(node) && node.length && typeof node[0] === 'object' && node[0]) {
    const label = Object.keys(node[0]).find(k => typeof node[0][k] === 'string')
    Object.keys(node[0]).filter(k => Number.isFinite(node[0][k])).slice(0, 4).forEach(k =>
      out.push([`${path} ${k}`, node.slice(0, 60).map((r, i) => [label ? r[label] : i + 1, r[k] ?? 0])]))
  } else {
    if (nums.length > 1) out.push([path || 'summary', nums.slice(0, 60)])
    e.forEach(([k, v]) => charts(v, `${path} ${k}`.trim(), out))
  }
  return out
}
