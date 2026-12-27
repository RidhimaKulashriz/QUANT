import { useEffect, useRef, useState } from 'react'
import { loadBook } from './engine'

export default function Tape() {
  const ref = useRef(), ctl = useRef({ on: true, rate: 20 })
  const [s, set] = useState(null), [on, setOn] = useState(true), [rate, setRate] = useState(20), [bench, setBench] = useState('')
  useEffect(() => {
    let timer, dead = false
    loadBook().then(b => {
      if (dead) return
      const c = ref.current, g = c.getContext('2d'), ids = []
      let id = 1, fair = 1000, filled = 0
      g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height)
      const y = p => (1030 - p) * 7
      const tick = () => {
        g.drawImage(c, -4, 0)
        g.fillStyle = '#fff'; g.fillRect(c.width - 4, 0, 4, c.height)
        const trades = []
        for (let i = 0; i < ctl.current.rate; i++) {
          fair += (Math.random() - .5) * .7 + (1000 - fair) * .002
          const side = Math.random() < .5 ? 0 : 1, price = Math.round(fair + (side ? 1 : -1) * (Math.random() * 14 - 1.5))
          const n = b.book_add(BigInt(id), side, BigInt(price), BigInt(1 + Math.floor(Math.random() * 9)))
          for (let k = 0; k < n; k++) { const q = Number(b.book_fill_qty(k)); filled += q; trades.push([Number(b.book_fill_price(k)), q, side]) }
          ids.push(id++)
          if (ids.length > 500) b.book_cancel(BigInt(ids.splice(Math.floor(Math.random() * 200), 1)[0]))
        }
        for (let p = 970; p <= 1030; p++) {
          const bid = Number(b.book_qty_at(0, BigInt(p))), ask = Number(b.book_qty_at(1, BigInt(p)))
          if (bid + ask) { g.fillStyle = `rgba(${bid ? '18,165,148' : '229,72,77'},${Math.min((bid + ask) / 90, 1)})`; g.fillRect(c.width - 4, y(p) - 3, 4, 7) }
        }
        g.fillStyle = '#000'
        trades.slice(-3).forEach(([p, q]) => { g.beginPath(); g.arc(c.width - 3, y(p), 1 + Math.sqrt(q) / 2, 0, 7); g.fill() })
        const bb = Number(b.book_best_bid()), ba = Number(b.book_best_ask())
        return { bb, ba, spread: ba - bb, resting: b.book_resting(), filled }
      }
      let last
      for (let i = 0; i < 300; i++) last = tick()
      set(last)
      timer = setInterval(() => ctl.current.on && set(tick()), 60)
    })
    return () => { dead = true; clearInterval(timer) }
  }, [])
  const measure = () => {
    setBench('Running…')
    const w = new Worker(new URL('./bench.worker.js', import.meta.url), { type: 'module' })
    w.onmessage = e => { setBench(`${(e.data / 1e6).toFixed(2)}M orders a second on this device`); w.terminate() }
    w.onerror = () => { setBench('The benchmark could not run.'); w.terminate() }
    w.postMessage(1)
  }
  return <div className="tape">
    <canvas ref={ref} width="1200" height="420" aria-label="Order book liquidity heatmap over time" />
    <p className="note">Your C++ book running as WebAssembly on simulated orders. Green is resting bids, red is asks, dots are trades.</p>
    {s && <div className="stats">{[['best bid', s.bb], ['best ask', s.ba], ['spread, ticks', s.spread], ['resting orders', s.resting], ['quantity traded', s.filled.toLocaleString()]].map(([l, v]) => <div key={l}><b>{v}</b>{l}</div>)}</div>}
    <div className="tabs"><button onClick={() => { ctl.current.on = !on; setOn(!on) }}>{on ? 'Pause' : 'Play'}</button><button onClick={measure} disabled={bench === 'Running…'}>Benchmark my device</button><span>{bench}</span></div>
    <label>Orders per frame: {rate}<input type="range" min="2" max="200" value={rate} onChange={e => { ctl.current.rate = +e.target.value; setRate(+e.target.value) }} /></label></div>
}
