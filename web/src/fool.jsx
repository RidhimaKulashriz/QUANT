import { useState, useMemo } from 'react'
import { Lines } from './charts'

const curve = r => { let v = 1; return r.map(x => (v *= 1 + x)) }
// a luck twin: same daily moves, but each 10-day block gets a coin-flip direction
const twin = r => { let s = 1; return r.map((x, i) => { if (i % 10 === 0) s = Math.random() < .5 ? -1 : 1; return s * x }) }
const choose = (n, k) => k ? n / k * choose(n - 1, k - 1) : 1
const chance = (n, k) => { let p = 0; for (let i = k; i <= n; i++) p += choose(n, i) * (1 / 6) ** i * (5 / 6) ** (n - i); return p }

export default function Fool({ returns }) {
  const [round, setRound] = useState(1), [pick, setPick] = useState(null), [score, setScore] = useState([0, 0])
  const cards = useMemo(() => {
    const c = Array.from({ length: 6 }, () => curve(twin(returns)))
    const real = Math.floor(Math.random() * 6)
    c[real] = curve(returns)
    return { c, real }
  }, [round])
  const beaten = useMemo(() => { const end = curve(returns).at(-1); let k = 0; for (let i = 0; i < 2000; i++) if (curve(twin(returns)).at(-1) < end) k++; return k / 20 }, [])
  const guess = i => { if (pick !== null) return; setPick(i); setScore(([h, n]) => [h + (i === cards.real), n + 1]) }
  return <section id="fool"><h2>Skill or luck?</h2>
    <p>One of these six is the distance strategy. The other five reuse its daily moves with coin-flip directions. Tap the one you think is real.</p>
    <div className="six">{cards.c.map((d, i) => <div key={round + '-' + i} className={pick === null ? '' : i === cards.real ? 'right' : i === pick ? 'wrong' : 'dim'} onClick={() => guess(i)}>
      <button disabled={pick !== null}>Strategy {i + 1}{pick !== null && i === cards.real ? ': the real one' : ''}</button><Lines series={[{ n: 'value', c: '#000', d }]} guides={[1]} /></div>)}</div>
    {pick !== null && <><p><b>{pick === cards.real ? 'You found it.' : `It was strategy ${cards.real + 1}.`}</b> The real curve ends above {beaten.toFixed(0)}% of 2,000 coin-flip twins. This quick check differs from the random-timing test in the study.</p>
      <p>You have {score[0]} right out of {score[1]}. Pure guessing does at least this well {(chance(score[1], score[0]) * 100).toFixed(0)}% of the time.</p>
      <div className="tabs"><button onClick={() => { setPick(null); setRound(round + 1) }}>Next round</button></div></>}</section>
}
