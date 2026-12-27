import { useEffect, useRef, useState } from 'react'

export function Galaxy({ pairs, stocks }) {
  const ref = useRef(), paused = useRef(false), [stop, setStop] = useState(false)
  useEffect(() => {
    const c = ref.current, g = c.getContext('2d'), n = stocks.length
    const nodes = stocks.map((s, i) => { const y = 1 - 2 * (i + .5) / n, r = Math.sqrt(1 - y * y), a = i * 2.39996; return { s, p: [r * Math.cos(a), y, r * Math.sin(a)] } })
    const at = Object.fromEntries(nodes.map(v => [v.s.symbol, v]))
    let ax = .3, ay = 0, drag = null, mouse = null, raf, t = 0
    let last = 0
    const draw = (now = 0) => {
      const dt = Math.min(now - last, 50) / 16.7; last = now
      const w = Math.round(c.clientWidth * devicePixelRatio), h = Math.round(c.clientHeight * devicePixelRatio), R = Math.min(w, h) * .4
      if (c.width !== w || c.height !== h) { c.width = w; c.height = h } else g.clearRect(0, 0, w, h)
      if (!paused.current) { if (!drag) ay += .005 * dt; t += .008 * dt }
      for (const v of nodes) {
        const [x, y, z] = v.p, x1 = x * Math.cos(ay) - z * Math.sin(ay), z1 = x * Math.sin(ay) + z * Math.cos(ay)
        const y1 = y * Math.cos(ax) - z1 * Math.sin(ax), z2 = y * Math.sin(ax) + z1 * Math.cos(ax), k = 2.6 / (2.6 - z2)
        v.q = [w / 2 + x1 * R * k, h / 2 + y1 * R * k, k, (z2 + 1) / 2]
      }
      pairs.forEach((p, i) => {
        const a = at[p.x]?.q, b = at[p.y]?.q; if (!a || !b) return
        g.strokeStyle = `rgba(80,170,255,${.15 + (a[3] + b[3]) * .3})`; g.lineWidth = devicePixelRatio
        g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke()
        const f = (t + i * .13) % 1; g.fillStyle = '#7cf7d4'; g.beginPath(); g.arc(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, 2 * devicePixelRatio, 0, 7); g.fill()
      })
      let near = null
      for (const v of nodes) {
        const [x, y, k, d] = v.q
        g.fillStyle = `rgba(255,255,255,${.25 + d * .75})`; g.beginPath(); g.arc(x, y, (1 + v.s.vol_ann * 9) * k * devicePixelRatio, 0, 7); g.fill()
        if (mouse && Math.hypot(x - mouse[0], y - mouse[1]) < 18 * devicePixelRatio) near = v
      }
      if (near) { g.font = `${15 * devicePixelRatio}px Manrope, sans-serif`; g.fillStyle = '#7cf7d4'; g.fillText(`${near.s.symbol}, volatility ${(near.s.vol_ann * 100).toFixed(0)}%`, 16, h - 20) }
      raf = requestAnimationFrame(draw)
    }
    const pos = e => { const b = c.getBoundingClientRect(); return [(e.clientX - b.left) * devicePixelRatio, (e.clientY - b.top) * devicePixelRatio] }
    c.onpointerdown = e => { drag = pos(e); mouse = drag; c.setPointerCapture(e.pointerId) }
    c.onpointermove = e => { mouse = pos(e); if (drag) { ay -= (mouse[0] - drag[0]) * .004; ax += (mouse[1] - drag[1]) * .004; drag = mouse } }
    c.onpointerup = c.onpointercancel = () => (drag = null)
    draw(); return () => cancelAnimationFrame(raf)
  }, [])
  return <figure className={stop ? 'galaxy stopped' : 'galaxy'}><canvas ref={ref} aria-label="3D network of stocks and accepted pairs" /><figcaption><button onClick={() => { paused.current = !stop; setStop(!stop) }}>{stop ? 'Play' : 'Pause'}</button> Drag to spin. Dots are stocks, sized by volatility; lines are pairs accepted in development windows.</figcaption></figure>
}

export function Search({ items }) {
  const [open, set] = useState(false), [q, find] = useState('')
  useEffect(() => {
    const key = e => { if ((e.ctrlKey || e.metaKey) && e.key === 'k') { e.preventDefault(); set(o => !o) } if (e.key === 'Escape') set(false) }
    addEventListener('keydown', key); return () => removeEventListener('keydown', key)
  }, [])
  const hits = items.filter(i => i[0].toLowerCase().includes(q.toLowerCase())).slice(0, 9)
  const go = h => { set(false); find(''); location.hash = h[1]; h[2] && dispatchEvent(new CustomEvent('pick', { detail: h[2] })) }
  return <><button className="find" onClick={() => set(true)}>Search (Ctrl K)</button>
    {open && <div className="modal" onClick={() => set(false)}><div onClick={e => e.stopPropagation()}><input autoFocus value={q} placeholder="Stock, section or code file" onChange={e => find(e.target.value)} onKeyDown={e => e.key === 'Enter' && hits[0] && go(hits[0])} />
      {hits.map(h => <button key={h[0]} onClick={() => go(h)}>{h[0]}</button>)}</div></div>}</>
}
