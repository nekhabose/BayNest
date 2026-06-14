const COLUMNS = [
  { key: 'city', label: 'City' },
  { key: 'region', label: 'Region' },
  { key: 'address', label: 'Address / Title' },
  { key: 'price', label: 'Rent', fmt: (v) => (v ? `$${v.toLocaleString()}` : '—') },
  { key: 'square_feet', label: 'Sq Ft', fmt: (v) => (v ? v.toLocaleString() : '—') },
  { key: 'price_per_sqft', label: '$/sqft', fmt: (v) => (v ? `$${v}` : '—') },
  { key: 'income_requirement', label: 'Income', fmt: (v) => v || '—' },
  { key: 'source', label: 'Source' },
]

export default function ListingTable({ listings, sort, desc, onSort }) {
  if (!listings.length) return <div className="empty">No listings match these filters.</div>
  return (
    <div className="table-wrap card">
      <table>
        <thead>
          <tr>
            {COLUMNS.map((c) => (
              <th key={c.key} onClick={() => onSort(c.key)} className="sortable">
                {c.label}
                {sort === c.key ? (desc ? ' ▼' : ' ▲') : ''}
              </th>
            ))}
            <th>Link</th>
          </tr>
        </thead>
        <tbody>
          {listings.map((l) => (
            <tr key={`${l.source}-${l.id}`}>
              {COLUMNS.map((c) => (
                <td key={c.key} className={c.key === 'price' ? 'price' : ''}>
                  {c.fmt ? c.fmt(l[c.key]) : l[c.key] || '—'}
                </td>
              ))}
              <td>
                {l.url ? (
                  <a href={l.url} target="_blank" rel="noreferrer" className="view">View ↗</a>
                ) : '—'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
