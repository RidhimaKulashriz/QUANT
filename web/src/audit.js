// Backtest checks. deflated() and pbo() follow src/jodicheck/luck.py.
const sum = a => a.reduce((s, v) => s + v, 0)
export const mean = a => sum(a) / a.length
const variance = a => { const m = mean(a); return sum(a.map(v => (v - m) ** 2)) / (a.length - 1) }
export const sharpe = r => { const s = Math.sqrt(variance(r)); return s > 1e-12 ? mean(r) / s : 0 }
export const normal = p => { const t = Math.sqrt(-2 * Math.log(Math.min(p, 1 - p))), x = t - (2.515517 + .802853 * t + .010328 * t * t) / (1 + 1.432788 * t + .189269 * t * t + .001308 * t ** 3); return p < .5 ? -x : x }
const cdf = x => { const t = 1 / (1 + .2316419 * Math.abs(x)), p = 1 - .3989423 * Math.exp(-x * x / 2) * t * (.3193815 + t * (-.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return x > 0 ? p : 1 - p }

export function deflated(r, trials, trialSharpes) {
  const T = r.length, sr = sharpe(r), m = mean(r), sd = Math.sqrt(mean(r.map(v => (v - m) ** 2)))
  const skew = mean(r.map(v => ((v - m) / sd) ** 3)), kurt = mean(r.map(v => ((v - m) / sd) ** 4))
  const v = trialSharpes?.length > 1 ? variance(trialSharpes) : 1 / T
  const bar = trials > 1 ? Math.sqrt(v) * (.4227843351 * normal(1 - 1 / trials) + .5772156649 * normal(1 - 1 / (trials * Math.E))) : 0
  return { dsr: cdf((sr - bar) * Math.sqrt(T - 1) / Math.sqrt(Math.max(1e-12, 1 - skew * sr + (kurt - 1) / 4 * sr * sr))), skew, kurt }
}

const split = (n, k) => { let at = 0; return Array.from({ length: k }, (_, i) => { const len = Math.floor(n / k) + (i < n % k ? 1 : 0); return Array.from({ length: len }, () => at++) }) }
const combos = (n, k, from = 0) => k === 0 ? [[]] : Array.from({ length: n - from - k + 1 }, (_, i) => from + i).flatMap(f => combos(n, k - 1, f + 1).map(c => [f, ...c]))

export function pbo(cols, S = 10) {
  const blocks = split(cols[0].length, S)
  const all = combos(S, S / 2).map(c => {
    const pick = inside => blocks.flatMap((b, i) => c.includes(i) === inside ? b : [])
    const train = pick(true), test = pick(false)
    const a = cols.map(col => sharpe(train.map(i => col[i]))), b = cols.map(col => sharpe(test.map(i => col[i])))
    const best = a.indexOf(Math.max(...a))
    const rank = b.filter(v => v < b[best]).length + (b.filter(v => v === b[best]).length + 1) / 2
    return rank / (cols.length + 1) <= .5 ? 1 : 0
  })
  return mean(all)
}

// pick the best version on the past only, then score it on the next unseen block
export function walkForward(cols, k = 6) {
  const blocks = split(cols[0].length, k)
  return blocks.slice(1).map((test, f) => {
    const past = blocks.slice(0, f + 1).flat(), s = cols.map(c => sharpe(past.map(i => c[i]))), best = s.indexOf(Math.max(...s))
    return { best, sharpe: sharpe(test.map(i => cols[best][i])) * Math.sqrt(252) }
  })
}

export function bootstrap(r, paths = 500, block = 21) {
  const n = r.length, out = Array.from({ length: paths }, () => { let at = 0; const x = Array.from({ length: n }, (_, t) => { at = t === 0 || Math.random() < 1 / block ? Math.floor(Math.random() * n) : (at + 1) % n; return r[at] }); return sharpe(x) * Math.sqrt(252) }).sort((a, b) => a - b)
  return [out[Math.floor(paths * .025)], out[Math.floor(paths * .975)]]
}

export function parse(text) {
  const rows = text.trim().split(/\r?\n/).map(l => l.split(/[,;\t]/).map(c => c.trim()))
  const numeric = c => c !== '' && Number.isFinite(+c)
  const header = rows[0].some(numeric) ? null : rows.shift()
  if (rows.length < 60) return { error: `Need at least 60 rows of returns; found ${rows.length}.` }
  const use = rows[0].map((_, i) => i).filter(i => numeric(rows[0][i]))
  if (!use.length) return { error: 'No numeric column found.' }
  const badRow = rows.findIndex(r => use.some(i => !numeric(r[i] ?? '')))
  if (badRow >= 0) return { error: `Data row ${badRow + 1} has an empty or non-numeric value.` }
  const cols = use.map(i => rows.map(r => +r[i]))
  if (cols.some(c => c.some(v => Math.abs(v) > 1))) return { error: 'Values above 1 found. Use decimal returns (0.01 means 1%), not percentages or prices.' }
  if (cols.some(c => variance(c) === 0)) return { error: 'A column has the same value in every row.' }
  return { names: use.map((i, k) => header?.[i] || `version ${k + 1}`), cols }
}
