import { useState, useMemo } from 'react'
import { Lines } from './charts'
import { normal } from './more'

const mean = a => a.reduce((s, v) => s + v, 0) / a.length
// standard normal CDF (Abramowitz and Stegun 26.2.17)
const cdf = x => { const t = 1 / (1 + .2316419 * Math.abs(x)), p = 1 - .3989423 * Math.exp(-x * x / 2) * t * (.3193815 + t * (-.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return x > 0 ? p : 1 - p }

export function audit(r, trials) {
  const n = r.length, m = mean(r), sd = Math.sqrt(mean(r.map(v => (v - m) ** 2)))
  if (n < 60 || !sd) return null
  const sr = m / sd, skew = mean(r.map(v => ((v - m) / sd) ** 3)), kurt = mean(r.map(v => ((v - m) / sd) ** 4))
  // best Sharpe expected from luck alone, taking the variance across trials as 1/(n-1)
  const bar = trials > 1 ? (.4228 * normal(1 - 1 / trials) + .5772 * normal(1 - 1 / (trials * Math.E))) / Math.sqrt(n - 1) : 0
  const dsr = cdf((sr - bar) * Math.sqrt(n - 1) / Math.sqrt(Math.max(1e-9, 1 - skew * sr + (kurt - 1) / 4 * sr * sr)))
  const boot = Array.from({ length: 500 }, () => { let s = 0; for (let i = 0; i < n;) { const a = Math.floor(Math.random() * (n - 21)); for (let j = 0; j < 21 && i < n; j++, i++) s += r[a + j] } return s / n / sd * Math.sqrt(252) }).sort((a, b) => a - b)
  let v = 1
  return { n, sharpe: sr * Math.sqrt(252), dsr, lo: boot[12], hi: boot[487], skew, kurt, curve: r.map(x => (v *= 1 + x)) }
}

export default function Check({ sample }) {
  const [text, set] = useState(''), [trials, setT] = useState(10)
  const own = text.split(/\r?\n/).map(l => l.split(/[,;\t]/).at(-1).trim()).filter(v => v !== '' && Number.isFinite(+v)).map(Number)
  const bad = text && (own.length < 60 || own.some(v => Math.abs(v) > 1))
  const r = useMemo(() => bad ? null : audit(text ? own : sample, trials), [text, trials])
  return <section id="check"><h2>Is your strategy skill or luck?</h2>
    <p>Upload daily returns as decimals (0.01 means 1%), one per row. The file stays in your browser. Until you upload, this shows the distance strategy.</p>
    <div className="tabs"><input type="file" accept=".csv,.txt" onChange={async e => e.target.files[0] && set(await e.target.files[0].text())} />{text && <button onClick={() => set('')}>Back to the example</button>}</div>
    <label>How many versions did you try? {trials}<input type="range" min="1" max="500" value={trials} onChange={e => setT(+e.target.value)} /></label>
    {r ? <><div className="stats"><div><b>{r.sharpe.toFixed(2)}</b>yearly Sharpe</div><div><b>{r.lo.toFixed(2)} to {r.hi.toFixed(2)}</b>95% bootstrap range</div><div><b>{r.dsr.toFixed(2)}</b>deflated Sharpe score</div><div><b>{r.skew.toFixed(1)} / {r.kurt.toFixed(1)}</b>skew / kurtosis</div></div>
      <p className={r.dsr >= .95 ? 'note' : 'warn'}><b>{r.dsr >= .95 ? 'Passes the 0.95 bar.' : 'Not proven: it does not clear the 0.95 bar.'}</b> {r.n} days checked. This approximates the deflated Sharpe ratio, so it can differ from the study's figure, and passing does not promise future profit.</p>
      <Lines series={[{ n: 'growth', c: '#000', d: r.curve }]} guides={[1]} /></> : <p>The file needs at least 60 rows of decimal returns that are not all the same.</p>}</section>
}
