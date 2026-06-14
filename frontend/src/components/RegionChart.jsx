// Lightweight CSS bar chart: average rent per region for the current result set.
export default function RegionChart({ listings }) {
  const groups = {}
  listings.forEach((l) => {
    if (!l.price) return
    const r = l.region || 'Other'
    groups[r] = groups[r] || { sum: 0, n: 0 }
    groups[r].sum += l.price
    groups[r].n += 1
  })
  const rows = Object.entries(groups)
    .map(([region, { sum, n }]) => ({ region, avg: Math.round(sum / n), n }))
    .sort((a, b) => b.avg - a.avg)
  if (!rows.length) return null
  const max = Math.max(...rows.map((r) => r.avg))

  return (
    <div className="card chart">
      <h3>Avg rent by region</h3>
      {rows.map((r) => (
        <div className="bar-row" key={r.region}>
          <span className="bar-label">{r.region} <em>({r.n})</em></span>
          <div className="bar-track">
            <div className="bar-fill" style={{ width: `${(r.avg / max) * 100}%` }} />
          </div>
          <span className="bar-value">${r.avg.toLocaleString()}</span>
        </div>
      ))}
    </div>
  )
}
