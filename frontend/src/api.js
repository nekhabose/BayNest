// Thin API client. In dev, Vite proxies /api to the Flask server on :5001.
const BASE = ''

export async function fetchListings(params = {}) {
  const qs = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v !== '' && v !== null && v !== undefined) qs.append(k, v)
  })
  const res = await fetch(`${BASE}/api/listings?${qs.toString()}`)
  if (!res.ok) throw new Error(`listings ${res.status}`)
  return res.json()
}

export async function fetchStats() {
  const res = await fetch(`${BASE}/api/stats`)
  if (!res.ok) throw new Error(`stats ${res.status}`)
  return res.json()
}

export function exportUrl() {
  return `${BASE}/api/export`
}
