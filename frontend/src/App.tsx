import { useMemo, useState, type FormEvent } from 'react'
import './App.css'
import {
  getMyPharmacies,
  getPharmacyStock,
  getPublicPharmacies,
  login,
  logout,
} from './api'
import LivePanel from './LivePanel'
import RegisterPanel from './RegisterPanel'
import ScanPanel from './ScanPanel'
import { searchMedicines, type Candidate } from './pipeline'

type Role = 'pharmacy' | 'user'
type DashboardSection = 'scan' | 'medicine-search' | 'pharmacies' | 'directory' | 'registered' | 'inventory' | 'live'
type Medicine = {
  id: number
  name: string
  category: string
  strength: string
  batch: string
  quantity: number
  manufactured: string
  expiry: string
  pharmacy: string
  status: 'In stock' | 'Low stock'
}

const medicines: Medicine[] = [
  { id: 1, name: 'Paracetamol', category: 'Pain relief', strength: '500 mg', batch: 'PCM-24108', quantity: 128, manufactured: '2025-01-12', expiry: '2027-01-11', pharmacy: 'ClearCare Pharmacy', status: 'In stock' },
  { id: 2, name: 'Cetirizine', category: 'Allergy', strength: '10 mg', batch: 'CTZ-24076', quantity: 42, manufactured: '2024-11-08', expiry: '2026-11-07', pharmacy: 'ClearCare Pharmacy', status: 'In stock' },
  { id: 3, name: 'Vitamin C', category: 'Supplements', strength: '500 mg', batch: 'VTC-25111', quantity: 8, manufactured: '2025-03-20', expiry: '2026-09-19', pharmacy: 'ClearCare Pharmacy', status: 'Low stock' },
  { id: 4, name: 'Ibuprofen', category: 'Pain relief', strength: '200 mg', batch: 'IBU-24143', quantity: 64, manufactured: '2024-12-02', expiry: '2026-12-01', pharmacy: 'ClearCare Pharmacy', status: 'In stock' },
  { id: 5, name: 'Omeprazole', category: 'Digestive health', strength: '20 mg', batch: 'OMP-25032', quantity: 23, manufactured: '2025-02-14', expiry: '2027-02-13', pharmacy: 'ClearCare Pharmacy', status: 'In stock' },
  { id: 6, name: 'Loratadine', category: 'Allergy', strength: '10 mg', batch: 'LOR-25061', quantity: 6, manufactured: '2025-01-30', expiry: '2026-07-29', pharmacy: 'ClearCare Pharmacy', status: 'Low stock' },
]

const pharmacyDirectory = [
  { name: 'ClearCare Pharmacy', area: 'Community pharmacy', city: 'Bengaluru', hours: 'Open today · 8:00 AM–9:00 PM', x: 30, y: 40 },
  { name: 'Northstar Wellness', area: 'Independent pharmacy', city: 'Bengaluru', hours: 'Open today · 9:00 AM–8:00 PM', x: 62, y: 30 },
  { name: 'Harbor Health Pharmacy', area: 'Community pharmacy', city: 'Mysuru', hours: 'Open today · 8:30 AM–7:00 PM', x: 72, y: 68 },
  { name: 'Riverside Pharmacy', area: 'Community pharmacy', city: 'Mysuru', hours: 'Open today · 8:30 AM–8:00 PM', x: 22, y: 72 },
]

const iconPaths: Record<string, string> = {
  search: 'M11 3a8 8 0 1 0 0 16 8 8 0 0 0 0-16M17 17l4 4',
  scan: 'M4 8V4h4m8 0h4v4m0 8v4h-4m-8 0H4v-4M4 12h16',
  pill: 'm10 14 4-4m-6.5 6.5a4 4 0 0 1 0-5.7l3.3-3.3a4 4 0 0 1 5.7 5.7l-3.3 3.3a4 4 0 0 1-5.7 0',
  pin: 'M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0M12 10h.01',
  list: 'M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01',
  store: 'M3 10h18l-2-6H5l-2 6Zm2 0v10h14V10M9 20v-6h6v6',
  box: 'm3 7 9-4 9 4v10l-9 4-9-4V7Zm0 0 9 4 9-4M12 11v10',
  swap: 'M4 8h15l-4-4m5 12H5l4 4',
  user: 'M20 21a8 8 0 0 0-16 0m8-10a4 4 0 1 0 0-8 4 4 0 0 0 0 8',
  arrow: 'M5 12h14m-6-6 6 6-6 6',
}

function Icon({ name }: { name: string }) {
  return <svg className="ms-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={iconPaths[name] ?? iconPaths.pill} /></svg>
}

function Brand() {
  return <a className="ms-brand" href="#home" aria-label="MediSure home"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" aria-hidden="true"><path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z" /><path d="M12 9v6M9 12h6" /></svg><span>MediSure</span></a>
}

function MedicineSearch() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<Candidate[] | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setResults(null)
    try {
      setResults((await searchMedicines(query)).results)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Medicine search failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="ms-panel ms-panel-pad">
      <h2>Search medicine</h2>
      <p className="ms-muted">Searches the connected medicine reference database.</p>
      <form className="ms-search-form" onSubmit={submit}>
        <label className="ms-field"><Icon name="search" /><input value={query} onChange={(event) => setQuery(event.target.value)} minLength={2} maxLength={500} required placeholder="Brand, ingredient, or manufacturer" /></label>
        <button className="ms-button" type="submit" disabled={busy}>{busy ? 'Searching…' : 'Search'} <Icon name="arrow" /></button>
      </form>
      {error && <p className="ms-message ms-error" role="alert">{error}</p>}
      {results && (results.length ? <div className="ms-candidate-grid">{results.map((item, index) => <article className="ms-panel ms-result-card" key={item.product_id ?? index}><div className="ms-result-title"><strong>{item.brand_name ?? item.primary_ingredient ?? 'Medicine candidate'}</strong>{item.match_status && <span className="ms-pill ms-pill-accent">{item.match_status.replace(/_/g, ' ')}</span>}</div><p>{[item.active_ingredients ?? item.primary_ingredient, item.primary_strength, item.dosage_form].filter(Boolean).join(' · ') || 'No additional details returned'}</p><small>{[item.manufacturer, item.price_inr ? `₹${item.price_inr}` : null, item.similarity_score != null ? `Similarity ${item.similarity_score}` : null].filter(Boolean).join(' · ')}</small></article>)}</div> : <p className="ms-muted">No matching medicines found.</p>)}
    </section>
  )
}

function App() {
  const [role, setRole] = useState<Role | null>(null)
  const [accountType, setAccountType] = useState<Role>('pharmacy')
  const [section, setSection] = useState<DashboardSection>('pharmacies')
  const [search, setSearch] = useState('')
  const [city, setCity] = useState('')
  const [category, setCategory] = useState('All categories')
  const [stock, setStock] = useState('Any availability')
  const [sortBy, setSortBy] = useState('expiry')
  const [location, setLocation] = useState<{ latitude: number; longitude: number } | null>(null)
  const [locationMessage, setLocationMessage] = useState('Showing sample pharmacy positions. Use location to center the map near you.')
  const [locationLoading, setLocationLoading] = useState(false)
  const [satellite, setSatellite] = useState(false)
  const [loginMessage, setLoginMessage] = useState('')

  const filteredMedicines = useMemo(() => medicines
    .filter((medicine) => category === 'All categories' || medicine.category === category)
    .filter((medicine) => stock === 'Any availability' || medicine.status === stock)
    .filter((medicine) => `${medicine.name} ${medicine.category} ${medicine.batch} ${medicine.pharmacy}`.toLowerCase().includes(search.toLowerCase()))
    .sort((first, second) => sortBy === 'name'
      ? first.name.localeCompare(second.name)
      : new Date(first.expiry).getTime() - new Date(second.expiry).getTime()),
  [category, search, sortBy, stock])

  const filteredPharmacies = useMemo(() => pharmacyDirectory.filter((pharmacy) =>
    `${pharmacy.name} ${pharmacy.city}`.toLowerCase().includes(city.toLowerCase())), [city])

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const email = String(form.get('email') ?? '')
    const password = String(form.get('password') ?? '')
    setLoginMessage('Signing in…')

    try {
      const user = await login(email, password)
      const requiredRole = accountType === 'pharmacy' ? 'pharmacy_admin' : 'user'
      if (user.role !== requiredRole) {
        logout()
        setLoginMessage(`This account cannot open the ${accountType} workspace.`)
        return
      }

      setRole(accountType)
      setSection(accountType === 'pharmacy' ? 'inventory' : 'pharmacies')
      setLoginMessage('Signed in securely.')
      if (accountType === 'pharmacy') {
        const owned = await getMyPharmacies()
        if (owned.length > 0) await getPharmacyStock(owned[0].id)
      } else {
        await getPublicPharmacies()
      }
    } catch (error) {
      setLoginMessage(error instanceof Error ? error.message : 'Sign-in failed.')
    }
  }

  function signOut() {
    logout()
    setRole(null)
    setLoginMessage('')
    setLocation(null)
    setLocationMessage('Showing sample pharmacy positions. Use location to center the map near you.')
    setSection('pharmacies')
    setSearch('')
    setCity('')
    resetFilters()
  }

  function requestLocation() {
    if (!navigator.geolocation) {
      setLocationMessage('Location is not supported by this browser.')
      return
    }
    setLocationLoading(true)
    setLocationMessage('Requesting your location…')
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        setLocation({ latitude: coords.latitude, longitude: coords.longitude })
        setLocationMessage('Your location is shown on the map. Pharmacy pins remain sample locations.')
        setLocationLoading(false)
      },
      (error) => {
        setLocationMessage(error.code === error.PERMISSION_DENIED
          ? 'Location permission was declined. Allow access in browser settings to view your location.'
          : 'We could not get your location. Check your connection and try again.')
        setLocationLoading(false)
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 },
    )
  }

  function resetFilters() {
    setSearch('')
    setCategory('All categories')
    setStock('Any availability')
    setSortBy('expiry')
  }

  const pharmacyRole = role === 'pharmacy'
  const navItems: { id: DashboardSection; label: string; icon: string }[] = pharmacyRole
    ? [
      { id: 'inventory', label: 'Inventory overview', icon: 'list' },
      { id: 'live', label: 'Live stock & transfers', icon: 'swap' },
      { id: 'scan', label: 'Scan medicine', icon: 'scan' },
    ]
    : [
      { id: 'scan', label: 'Scan medicine', icon: 'scan' },
      { id: 'medicine-search', label: 'Search medicine', icon: 'pill' },
      { id: 'pharmacies', label: 'Search pharmacies', icon: 'pin' },
      { id: 'directory', label: 'Medicine directory', icon: 'list' },
      { id: 'registered', label: 'Registered pharmacies', icon: 'store' },
    ]

  if (!role) {
    return (
      <div className="ms-app" id="home">
        <div className="ms-scene" aria-hidden="true"><div className="ms-floor" /><span className="ms-floating ms-cap ms-cap-one" /><span className="ms-floating ms-cap ms-cap-two" /><span className="ms-floating ms-tablet ms-tablet-one" /><span className="ms-floating ms-vial ms-vial-one" /><span className="ms-floating ms-blister" /><span className="ms-floating ms-tablet ms-tablet-two" /></div>
        <header className="ms-top"><Brand /><span className="ms-spacer" /><a className="ms-top-link" href="#access">Sign in</a><a className="ms-top-link" href="#about">About</a><a className="ms-button ms-button-small" href="#access">Get started <Icon name="arrow" /></a></header>
        <main>
          <section className="ms-hero">
            <div className="ms-hero-copy"><p className="ms-overline"><span className="ms-live-dot" /> MEDICINE, MADE CLEARER</p><h1>Know what’s <span>inside.</span></h1><p>Scan a medicine pack, match it against a reference database and review the evidence behind every result.</p><a className="ms-button" href="#access">Get started <Icon name="arrow" /></a><div className="ms-hero-note"><span className="ms-outline-cross">+</span> A screening aid for people and pharmacies</div></div>
            <div className="ms-hero-visual"><div className="ms-orbit ms-orbit-one" /><div className="ms-orbit ms-orbit-two" /><div className="ms-pack" aria-hidden="true"><span className="ms-pack-brand"><Brand /></span><span className="ms-pack-line ms-pack-line-long" /><span className="ms-pack-line" /><span className="ms-pack-line ms-pack-line-short" /><span className="ms-pack-footer">MEDICINE SCREENING · LABEL CHECK</span></div>
              <div className="ms-auth-panel ms-glass ms-hero-login" id="access">
                <div className="ms-auth-intro"><p className="ms-overline">WELCOME TO MEDISURE</p><h2>Choose your workspace</h2><p className="ms-muted">Sign in to continue to your personal or pharmacy workspace.</p></div>
                <div className="ms-segment" role="group" aria-label="Account type"><button type="button" aria-pressed={accountType === 'pharmacy'} onClick={() => setAccountType('pharmacy')}>Pharmacy</button><button type="button" aria-pressed={accountType === 'user'} onClick={() => setAccountType('user')}>Personal</button></div>
                <form className="ms-auth-form" onSubmit={signIn}>
                  <label htmlFor="login-email">Email</label><div className="ms-field"><Icon name="user" /><input id="login-email" name="email" type="email" autoComplete="email" required placeholder="you@example.com" /></div>
                  <label htmlFor="login-password">Password</label><div className="ms-field"><span className="ms-lock-icon">●</span><input id="login-password" name="password" type="password" autoComplete="current-password" required placeholder="Password" /></div>
                  <button className="ms-button ms-submit" type="submit">Sign in <Icon name="arrow" /></button>
                </form>
                {loginMessage && <p className="ms-message" role="status">{loginMessage}</p>}
                <p className="ms-auth-footnote">Account authentication uses the connected MedicineAI backend.</p>
              </div>
            </div>
          </section>
          <section className="ms-below">
            <div id="register" className="ms-glass ms-below-card"><RegisterPanel /></div>
            <div id="about" className="ms-glass ms-below-card ms-about"><p className="ms-overline">ABOUT MEDISURE</p><h2>Evidence before confidence.</h2><p className="ms-muted">MediSure is a screening aid that supports, and never replaces, professional checks.</p><ul className="ms-points"><li><span>01</span><div><strong>Read the label</strong><small>OCR extracts printed fields from medicine-pack images.</small></div></li><li><span>02</span><div><strong>Match the medicine</strong><small>Extracted details can be compared against a reference database.</small></div></li><li><span>03</span><div><strong>Review the evidence</strong><small>Available checks show their outcomes and reasons.</small></div></li></ul></div>
          </section>
        </main>
        <footer className="ms-footer"><Brand /><p>MediSure is an AI screening aid. It is not laboratory authentication and does not confirm a medicine is genuine.</p><a href="#home">Back to top ↑</a></footer>
      </div>
    )
  }

  const dashboardTitle: Record<DashboardSection, string> = {
    scan: 'Scan medicine',
    'medicine-search': 'Search medicine',
    pharmacies: 'Search pharmacies',
    directory: 'Medicine directory',
    registered: 'Registered pharmacies',
    inventory: 'Inventory overview',
    live: 'Live stock and transfers',
  }

  return (
    <div className="ms-app ms-dashboard-app" id="home">
      <header className="ms-dashboard-header"><Brand /><span className="ms-spacer" /><span className="ms-pill ms-pill-accent"><span className="ms-live-dot" /> Connected workspace</span><button className="ms-button ms-button-outline ms-button-small" onClick={signOut}>Sign out</button></header>
      <div className="ms-dashboard-wrap">
        <div className="ms-dashboard-heading"><div><p className="ms-overline">{pharmacyRole ? 'PHARMACY WORKSPACE' : 'PERSONAL HEALTH SPACE'}</p><h1>{dashboardTitle[section]}</h1><p className="ms-muted">{pharmacyRole ? 'Manage inventory and review stock operations.' : 'Explore medicine details, scan packs, and find pharmacy information.'}</p></div><span className="ms-date">{new Intl.DateTimeFormat('en', { dateStyle: 'full' }).format(new Date())}</span></div>
        {loginMessage && <p className="ms-message ms-status" role="status">{loginMessage}</p>}
        <div className={`ms-shell ${pharmacyRole ? 'ms-shell-pharmacy' : ''}`}>
          <nav className="ms-menu ms-glass" aria-label="Workspace sections">
            {navItems.map((item, index) => <span key={item.id}>{index === 2 && !pharmacyRole && <span className="ms-menu-divider" />}<button type="button" aria-current={section === item.id ? 'page' : undefined} onClick={() => setSection(item.id)}><Icon name={item.icon} />{item.label}</button></span>)}
          </nav>
          <main className="ms-main">
            {section === 'scan' && <ScanPanel />}
            {section === 'medicine-search' && <MedicineSearch />}
            {section === 'pharmacies' && (
              <>
                <section className="ms-panel ms-panel-pad"><div className="ms-toolbar"><h2>Pharmacy locations</h2><label className="ms-field ms-city-field"><Icon name="search" /><input value={city} onChange={(event) => setCity(event.target.value)} placeholder="Search by name or city" aria-label="Search pharmacies by name or city" /></label></div><div className={`ms-map ${satellite ? 'ms-map-satellite' : ''}`}>
                  {location ? <iframe title="Map centered on your location" loading="lazy" src={`https://www.openstreetmap.org/export/embed.html?bbox=${location.longitude - 0.012}%2C${location.latitude - 0.008}%2C${location.longitude + 0.012}%2C${location.latitude + 0.008}&layer=mapnik&marker=${location.latitude}%2C${location.longitude}`} /> : <div className="ms-map-art"><span className="ms-map-river" /><span className="ms-map-road ms-map-road-a" /><span className="ms-map-road ms-map-road-b" /><span className="ms-map-park">GREEN<br />SPACE</span>{filteredPharmacies.map((pharmacy) => <span key={pharmacy.name} className="ms-map-pin" style={{ left: `${pharmacy.x}%`, top: `${pharmacy.y}%` }} title={`${pharmacy.name} · sample location`} />)}<span className="ms-map-label ms-map-label-one">CITY CENTRE</span><span className="ms-map-label ms-map-label-two">RIVERSIDE</span></div>}
                  <div className="ms-map-actions"><button className="ms-button ms-button-small" onClick={requestLocation} disabled={locationLoading}><Icon name="pin" />{locationLoading ? 'Locating…' : 'Use my location'}</button><button className="ms-button ms-button-outline ms-button-small" onClick={() => setSatellite(!satellite)} aria-pressed={satellite}>{satellite ? 'Default map' : 'Satellite style'}</button></div>
                </div><p className="ms-message" role="status">{locationMessage}</p><p className="ms-muted ms-small">Pharmacy pins and details shown here are sample directory entries; live pharmacy records are available in Registered pharmacies.</p></section>
                <div className="ms-card-grid">{filteredPharmacies.map((pharmacy) => <article className="ms-panel ms-pharmacy-card" key={pharmacy.name}><div className="ms-card-heading"><Icon name="pin" /><span className="ms-pill ms-pill-neutral">Sample location</span></div><h3>{pharmacy.name}</h3><p>{pharmacy.area} · {pharmacy.city}</p><small>{pharmacy.hours}</small></article>)}</div>
              </>
            )}
            {section === 'directory' && (
              <section className="ms-panel ms-panel-pad">
                <div className="ms-toolbar"><div><h2>Medicine directory</h2><p className="ms-muted">Sample listing for interface preview.</p></div><button className="ms-button ms-button-outline ms-button-small" onClick={resetFilters}>Reset filters</button></div>
                <div className="ms-filter-row"><label className="ms-field"><Icon name="search" /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Name, category, batch or pharmacy" aria-label="Search directory" /></label><label className="ms-field"><select value={category} onChange={(event) => setCategory(event.target.value)} aria-label="Medicine category"><option>All categories</option>{Array.from(new Set(medicines.map((medicine) => medicine.category))).map((item) => <option key={item}>{item}</option>)}</select></label><label className="ms-field"><select value={stock} onChange={(event) => setStock(event.target.value)} aria-label="Availability"><option>Any availability</option><option>In stock</option><option>Low stock</option></select></label></div>
                <div className="ms-card-grid">{filteredMedicines.map((medicine) => <article className="ms-panel ms-medicine-card" key={medicine.id}><div className="ms-card-heading"><Icon name="pill" /><span className={`ms-pill ${medicine.status === 'In stock' ? 'ms-pill-ok' : 'ms-pill-warn'}`}>{medicine.status}</span></div><h3>{medicine.name}</h3><p>{medicine.category} · {medicine.strength}</p><div className="ms-medicine-meta"><span>Manufactured <b>{new Date(`${medicine.manufactured}T00:00:00`).toLocaleDateString('en', { month: 'short', year: 'numeric' })}</b></span><span>Expires <b>{new Date(`${medicine.expiry}T00:00:00`).toLocaleDateString('en', { month: 'short', year: 'numeric' })}</b></span></div><small>Available at {medicine.pharmacy}</small></article>)}</div>
                {filteredMedicines.length === 0 && <p className="ms-empty">No medicines match these filters.</p>}
              </section>
            )}
            {section === 'registered' && <LivePanel role="user" />}
            {section === 'live' && <LivePanel role="pharmacy" />}
            {section === 'inventory' && (
              <section className="ms-panel ms-panel-pad">
                <div className="ms-stats"><div className="ms-panel"><span>Listed medicines</span><strong>{medicines.length}</strong></div><div className="ms-panel"><span>Low stock</span><strong>{medicines.filter((medicine) => medicine.status === 'Low stock').length}</strong></div><div className="ms-panel"><span>Expiry dates tracked</span><strong>{medicines.length}</strong></div></div>
                <div className="ms-toolbar"><div><h2>Medicine inventory</h2><p className="ms-muted">Sample records for preview. Live quantities are under Live stock &amp; transfers.</p></div><button className="ms-button ms-button-outline ms-button-small" onClick={resetFilters}>Reset</button></div>
                <div className="ms-filter-row"><label className="ms-field"><Icon name="search" /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search medicine, batch, pharmacy" aria-label="Search inventory" /></label><label className="ms-field"><select value={category} onChange={(event) => setCategory(event.target.value)} aria-label="Medicine category"><option>All categories</option>{Array.from(new Set(medicines.map((medicine) => medicine.category))).map((item) => <option key={item}>{item}</option>)}</select></label><label className="ms-field"><select value={stock} onChange={(event) => setStock(event.target.value)} aria-label="Availability"><option>Any availability</option><option>In stock</option><option>Low stock</option></select></label><label className="ms-field"><select value={sortBy} onChange={(event) => setSortBy(event.target.value)} aria-label="Sort inventory"><option value="expiry">Sort by expiry</option><option value="name">Sort by name</option></select></label></div>
                <div className="ms-table-wrap"><table className="ms-table"><thead><tr><th>Medicine</th><th>Category / strength</th><th>Batch</th><th>Stock</th><th>Manufactured</th><th>Expiry</th><th>Pharmacy</th></tr></thead><tbody>{filteredMedicines.map((medicine) => <tr key={medicine.id}><td>{medicine.name}</td><td>{medicine.category} · {medicine.strength}</td><td>{medicine.batch}</td><td><span className={`ms-pill ${medicine.status === 'In stock' ? 'ms-pill-ok' : 'ms-pill-warn'}`}>{medicine.quantity} · {medicine.status}</span></td><td>{medicine.manufactured}</td><td>{medicine.expiry}</td><td>{medicine.pharmacy}</td></tr>)}</tbody></table>{filteredMedicines.length === 0 && <p className="ms-empty">No medicines match these filters.</p>}</div>
              </section>
            )}
          </main>
          {!pharmacyRole && <aside className="ms-recent ms-glass"><h3>Quick access</h3><p className="ms-muted">Continue with a medicine lookup or scan.</p><button type="button" onClick={() => setSection('medicine-search')}><Icon name="search" />Search the medicine database</button><button type="button" onClick={() => setSection('scan')}><Icon name="scan" />Scan a medicine pack</button><p className="ms-disclaimer">AI screening only. This does not confirm a medicine is genuine.</p></aside>}
        </div>
      </div>
      <footer className="ms-footer"><Brand /><p>Sample workspace · AI screening only. This does not confirm a medicine is genuine.</p></footer>
    </div>
  )
}

export default App
