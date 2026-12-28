import { useState, useMemo } from 'react'
import { Lines, Bars, nice } from './charts'
import { parse, sharpe, deflated, pbo, walkForward, bootstrap } from './audit'

const COSTS = [0, 2, 5, 10, 20]
export default function Check({ sample }) {
  const example = useMemo(() => ({ names: Object.keys(sample), cols: Object.values(sample) }), [])
  const [data, setData] = useState(null), [col, setCol] = useState(0), [extra, setExtra] = useState(15), [error, setError] = useState('')
  const d = data || example, r = d.cols[col] || d.cols[0], trials = Math.max(extra, d.cols.length)
  const load = async file => { const p = parse(await file.text()); setError(p.error || ''); if (!p.error) { setData(p); setCol(0); setExtra(p.cols.length) } }
  const out = useMemo(() => {
    const ci = bootstrap(r), ds = deflated(r, trials, d.cols.length > 1 ? d.cols.map(sharpe) : null)
    return { ...ds, ci, year: sharpe(r) * Math.sqrt(252), over: d.cols.length > 1 ? pbo(d.cols) : null, walk: walkForward(d.cols.length > 1 ? d.cols : [r]), costs: COSTS.map(c => [`${c} bps`, sharpe(r.map(v => v ? v - c / 1e4 : 0)) * Math.sqrt(252)]) }
  }, [data, col, trials])
  const checks = [
    ['Deflated Sharpe', out.dsr.toFixed(2), out.dsr >= .95, `Chance the result beats the best you would expect from ${trials} lucky tries. The bar is 0.95.`],
    ['Bootstrap range', `${out.ci[0].toFixed(2)} to ${out.ci[1].toFixed(2)}`, out.ci[0] > 0, 'Yearly Sharpe across reshuffled histories. A range that includes zero means luck is still possible.'],
    ...(out.over === null ? [] : [['Overfitting probability', out.over.toFixed(2), out.over < .5, 'How often the best version on one half ranks in the bottom half on the other. Lower is better.']]),
    ['Unseen blocks', `${out.walk.filter(w => w.sharpe > 0).length} of ${out.walk.length} positive`, out.walk.filter(w => w.sharpe > 0).length > out.walk.length / 2, d.cols.length > 1 ? 'The best version so far, scored on the next block it had not seen.' : 'Sharpe in later time blocks. With one version this checks stability only.'],
    ['Cost stress, 10 bps', out.costs[3][1].toFixed(2), out.costs[3][1] > 0, 'Yearly Sharpe after taking 10 basis points off every day with a return.']]
  const passed = checks.filter(c => c[2]).length
  const download = () => {
    const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
    const html = `<!doctype html><meta charset="utf-8"><title>Backtest audit</title><body style="font:16px/1.5 system-ui;max-width:700px;margin:40px auto"><h1>Backtest audit: ${esc(d.names[col])}</h1><p>${r.length} days, ${trials} versions tried. ${passed} of ${checks.length} checks passed.</p>${checks.map(c => `<h3>${c[2] ? 'Pass' : 'Fail'}: ${c[0]} ${c[1]}</h3><p>${c[3]}</p>`).join('')}<p>This audits past returns only. It is not investment advice and does not predict profit.</p>`
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([html], { type: 'text/html' })); a.download = 'backtest-audit.html'; a.click(); URL.revokeObjectURL(a.href)
  }
  return <section id="check"><h2>Is your strategy skill or luck?</h2>
    <p>Upload a CSV of daily returns as decimals. Add one column for each version you tried to also measure overfitting. Your file stays in your browser. {data ? '' : 'Showing the six methods from this study.'}</p>
    <div className="tabs"><input type="file" accept=".csv,.txt" onChange={e => e.target.files[0] && load(e.target.files[0])} />{data && <button onClick={() => { setData(null); setCol(0); setExtra(15); setError('') }}>Back to the example</button>}<button onClick={download}>Download report</button></div>
    {error && <p className="warn">{error}</p>}
    <div className="tabs">{d.names.map((n, i) => <button key={i} aria-pressed={i === col} onClick={() => setCol(i)}>{nice(n)}</button>)}</div>
    <label>Total versions you tried, including dropped ones: {trials}<input type="range" min={d.cols.length} max="500" value={trials} onChange={e => setExtra(+e.target.value)} /></label>
    <p className={passed === checks.length ? 'note' : 'warn'}><b>{passed} of {checks.length} checks passed.</b> Yearly Sharpe {out.year.toFixed(2)} over {r.length} days.{passed < checks.length && ' Do not treat this as a proven edge.'}</p>
    <div className="stats">{checks.map(c => <div key={c[0]}><b style={{ color: c[2] ? '#0f9d7a' : '#d9363e' }}>{c[1]}</b>{c[0]}<p className="note">{c[3]}</p></div>)}</div>
    <div className="two"><div><h3>Sharpe in unseen blocks</h3><Bars items={out.walk.map((w, i) => [`block ${i + 2}`, w.sharpe])} /></div><div><h3>Sharpe as costs rise</h3><Bars items={out.costs} /></div></div>
    <h3>Growth of 1 unit</h3><Lines series={[{ n: 'growth', c: '#000', d: r.reduce((a, v) => [...a, (a.at(-1) ?? 1) * (1 + v)], []) }]} guides={[1]} /></section>
}
