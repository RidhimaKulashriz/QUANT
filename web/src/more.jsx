import { useState, useMemo } from 'react'
import { Lines, Bars, Heat, nice } from './charts'

const months = ['01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12']
const mean = a => a.reduce((s, v) => s + v, 0) / a.length
// inverse of the normal CDF (Abramowitz and Stegun 26.2.23)
export const normal = p => { const t = Math.sqrt(-2 * Math.log(Math.min(p, 1 - p))), x = t - (2.515517 + .802853 * t + .010328 * t * t) / (1 + 1.432788 * t + .189269 * t * t + .001308 * t ** 3); return p < .5 ? -x : x }

export default function More({ rets, dates, spectrum }) {
  const names = Object.keys(rets), [m, set] = useState('distance'), r = rets[m]
  const years = [...new Set(dates.map(d => d.slice(0, 4)))]
  const month = (y, mo) => { const k = `${y}-${mo}`, v = r.filter((_, i) => dates[i].startsWith(k)); return v.length ? v.reduce((a, x) => a * (1 + x), 1) - 1 : null }
  const fan = useMemo(() => {
    const live = r.length - 21
    const paths = Array.from({ length: 300 }, () => { let v = 1, a = 0; return Array.from({ length: 252 }, (_, d) => { if (d % 21 === 0) a = Math.floor(Math.random() * live); return (v *= 1 + r[a + d % 21]) }) })
    const at = Array.from({ length: 252 }, (_, d) => paths.map(p => p[d]).sort((a, b) => a - b))
    return [['worst 5%', '#e5484d', 15], ['lower quarter', '#f5a623', 75], ['median', '#000', 150], ['upper quarter', '#0070f3', 225], ['best 5%', '#12a594', 285]].map(([n, c, k]) => ({ n, c, d: at.map(x => x[k]) }))
  }, [m])
  const live = r.filter(v => v), mu = mean(live), sd = Math.sqrt(mean(live.map(v => (v - mu) ** 2)))
  const qq = [...live].sort((a, b) => a - b).map((v, i) => [normal((i + .5) / live.length), (v - mu) / sd])
  const reach = Math.max(...qq.map(p => Math.abs(p[1])), 4)
  const acf = Array.from({ length: 20 }, (_, k) => [`lag ${k + 1}`, r.slice(k + 1).reduce((s, v, i) => s + (v - mean(r)) * (r[i] - mean(r)), 0) / r.reduce((s, v) => s + (v - mean(r)) ** 2, 0)])
  return <section id="deep"><h2>Deep dive</h2>
    <div className="tabs">{names.map(n => <button key={n} aria-pressed={n === m} onClick={() => set(n)}>{nice(n)}</button>)}</div>
    <h3>Month by month, %</h3><Heat rows={years} cols={months} get={month} scale={.04} />
    <h3>One year ahead: 300 resampled paths</h3><p>Built by reshuffling past 21-day blocks. It shows the spread of luck, not a forecast.</p><Lines series={fan} guides={[1]} />
    <div className="two"><div><h3>Are the tails fatter than normal?</h3><svg className="qq" viewBox="0 0 400 400"><line x1={200 - 4 * 50} y1={200 + 4 * 190 / reach} x2={200 + 4 * 50} y2={200 - 4 * 190 / reach} className="guide" />{qq.map(([x, y], i) => <circle key={i} cx={200 + x * 50} cy={200 - y * 190 / reach} r="2.5" />)}</svg><p className="note">Dots bending away from the dashed line mean extreme days happen more often than a normal curve expects.</p></div>
      <div><h3>Does one day predict the next?</h3><Bars items={acf} /></div>
      <div><h3>How fast do accepted gaps close? Half-life, days</h3><Bars items={spectrum.view2_spectrum_of_spreads.bins.map(b => [`${b.from} to ${b.to}`, b.count])} /></div>
      <div><h3>Which sectors gave pairs?</h3><Bars items={spectrum.view3_sector_spectrum.map(s => [s.sector, s.pair_windows])} /></div></div></section>
}
