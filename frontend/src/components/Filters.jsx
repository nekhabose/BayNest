const SORT_OPTIONS = [
  { value: 'price', label: 'Rent' },
  { value: 'square_feet', label: 'Square feet' },
  { value: 'price_per_sqft', label: '$ / sq ft' },
  { value: 'bedrooms', label: 'Bedrooms' },
  { value: 'region', label: 'Region' },
  { value: 'city', label: 'City' },
  { value: 'scraped_at', label: 'Date added' },
]

export default function Filters({ filters, setFilters, cities, sources, onReset }) {
  const set = (k) => (e) =>
    setFilters((f) => ({ ...f, [k]: e.target.value }))

  return (
    <div className="filters card">
      <h3>Filters</h3>

      <label>Search</label>
      <input
        type="text"
        placeholder="address, city, keyword…"
        value={filters.search}
        onChange={set('search')}
      />

      <label>City</label>
      <select value={filters.city} onChange={set('city')}>
        <option value="">All cities</option>
        {cities.map((c) => (
          <option key={c} value={c}>{c}</option>
        ))}
      </select>

      <label>Source</label>
      <select value={filters.source} onChange={set('source')}>
        <option value="">All sources</option>
        {sources.map((s) => (
          <option key={s} value={s}>{s}</option>
        ))}
      </select>

      <div className="row">
        <div>
          <label>Min $</label>
          <input type="number" value={filters.min_price} onChange={set('min_price')} />
        </div>
        <div>
          <label>Max $</label>
          <input type="number" value={filters.max_price} onChange={set('max_price')} />
        </div>
      </div>

      <label>Min sq ft</label>
      <input type="number" value={filters.min_sqft} onChange={set('min_sqft')} />

      <label>Sort by</label>
      <div className="row">
        <select value={filters.sort} onChange={set('sort')}>
          {SORT_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>{o.label}</option>
          ))}
        </select>
        <select
          value={filters.desc ? 'desc' : 'asc'}
          onChange={(e) => setFilters((f) => ({ ...f, desc: e.target.value === 'desc' }))}
        >
          <option value="asc">Low → High</option>
          <option value="desc">High → Low</option>
        </select>
      </div>

      <button className="reset" onClick={onReset}>Reset filters</button>
    </div>
  )
}
