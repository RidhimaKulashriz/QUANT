// Daily NSE closes from Yahoo Finance, the data source the research uses.
module.exports = async (req, res) => {
  const s = String(req.query.symbol || '')
  if (!/^[A-Z0-9&-]{1,20}$/.test(s)) return res.status(400).json({ error: 'Unknown symbol' })
  try {
    const r = await fetch(`https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(s)}.NS?range=2y&interval=1d`, { headers: { 'user-agent': 'Mozilla/5.0' } })
    if (!r.ok) throw new Error()
    const d = (await r.json()).chart.result[0]
    const close = d.indicators.adjclose?.[0].adjclose || d.indicators.quote[0].close
    res.setHeader('cache-control', 's-maxage=3600, stale-while-revalidate=86400')
    res.json({ days: d.timestamp.map((t, i) => [new Date(t * 1000).toISOString().slice(0, 10), close[i]]).filter(x => x[1] > 0) })
  } catch {
    res.status(502).json({ error: 'Price source unavailable' })
  }
}
