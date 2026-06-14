export default function StatsBar({ stats, shown }) {
  if (!stats) return null
  const cards = [
    { label: 'Total listings', value: stats.total.toLocaleString() },
    { label: 'Showing', value: shown.toLocaleString() },
    { label: 'Avg rent', value: `$${stats.avg_price.toLocaleString()}` },
    { label: 'Rent range', value: `$${stats.min_price.toLocaleString()}–$${stats.max_price.toLocaleString()}` },
    { label: 'Avg sq ft', value: stats.avg_sqft ? stats.avg_sqft.toLocaleString() : '—' },
  ]
  return (
    <div className="stats-bar">
      {cards.map((c) => (
        <div className="stat-card" key={c.label}>
          <div className="stat-value">{c.value}</div>
          <div className="stat-label">{c.label}</div>
        </div>
      ))}
    </div>
  )
}
