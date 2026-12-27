import { useEffect, useState } from 'react'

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
