import { useEffect, useMemo, useState } from 'react'
import { fetchListings, fetchStats, exportUrl } from './api.js'
import StatsBar from './components/StatsBar.jsx'
import Filters from './components/Filters.jsx'
import ListingTable from './components/ListingTable.jsx'
import RegionChart from './components/RegionChart.jsx'

const DEFAULT_FILTERS = {
  search: '', city: '', source: '', min_price: '', max_price: '',
  min_sqft: '', sort: 'price', desc: false,
}

export default function App() {
  const [filters, setFilters] = useState(DEFAULT_FILTERS)
  const [listings, setListings] = useState([])
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    fetchStats().then(setStats).catch((e) => setError(e.message))
  }, [])

  useEffect(() => {
    setLoading(true)
    const t = setTimeout(() => {
      fetchListings({ ...filters, limit: 2000 })
        .then((d) => { setListings(d.listings); setError(null) })
        .catch((e) => setError(e.message))
        .finally(() => setLoading(false))
    }, 250)
    return () => clearTimeout(t)
  }, [filters])

  const cities = useMemo(
    () => (stats ? Object.keys(stats.by_city).sort() : []),
    [stats],
  )

  return (
    <div className="app">
      <header className="hero">
        <div>
          <h1>🪺 BayNest</h1>
          <p className="sub">
            <strong>Bay Area 3-bedroom rentals.</strong>{' '}
            Live listings across SF, the Peninsula, South Bay, East Bay,
            Tri-Valley & North Bay — out to Livermore and the 1-hour commute ring.
          </p>
        </div>
        <a className="export-btn" href={exportUrl()}>⬇ Export Excel</a>
      </header>

      {error && <div className="error">⚠ {error} — is the Flask API running on :5001?</div>}

      <StatsBar stats={stats} shown={listings.length} />

      <div className="layout">
        <aside className="sidebar">
          <Filters
            filters={filters}
            setFilters={setFilters}
            cities={cities}
            sources={stats ? Object.keys(stats.by_source) : []}
            onReset={() => setFilters(DEFAULT_FILTERS)}
          />
          <RegionChart listings={listings} />
        </aside>

        <main className="content">
          {loading ? (
            <div className="loading">Loading listings…</div>
          ) : (
            <ListingTable
              listings={listings}
              sort={filters.sort}
              desc={filters.desc}
              onSort={(col) =>
                setFilters((f) => ({
                  ...f,
                  sort: col,
                  desc: f.sort === col ? !f.desc : false,
                }))
              }
            />
          )}
        </main>
      </div>

      <footer className="foot">
        Data scraped from Craigslist + (when configured) RentCast/Zillow/Apartments/Trulia.
        Sqft &amp; income fields are sparse where the source omits them.
      </footer>
    </div>
  )
}
