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

type Role = 'pharmacy' | 'user'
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
  { name: 'ClearCare Pharmacy', area: 'Community pharmacy', hours: 'Open today · 8:00 AM–9:00 PM' },
  { name: 'Northstar Wellness', area: 'Independent pharmacy', hours: 'Open today · 9:00 AM–8:00 PM' },
  { name: 'Harbor Health Pharmacy', area: 'Community pharmacy', hours: 'Open today · 8:30 AM–7:00 PM' },
]

function Brand() {
  return <a className="cd-brand" href="#home" aria-label="Cleardose home"><span className="cd-brand-mark">+</span><span>cleardose<span className="cd-brand-dot">.</span></span></a>
}

function App() {
  const [role, setRole] = useState<Role | null>(null)
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('All categories')
  const [stock, setStock] = useState('Any availability')
  const [sortBy, setSortBy] = useState('expiry')
  const [location, setLocation] = useState<{ latitude: number; longitude: number } | null>(null)
  const [locationMessage, setLocationMessage] = useState('Enable location to see your position on the map.')
  const [locationLoading, setLocationLoading] = useState(false)
  const [loginMessage, setLoginMessage] = useState('')

  const filteredMedicines = useMemo(() => medicines
    .filter((medicine) => category === 'All categories' || medicine.category === category)
    .filter((medicine) => stock === 'Any availability' || medicine.status === stock)
    .filter((medicine) => `${medicine.name} ${medicine.category} ${medicine.batch} ${medicine.pharmacy}`.toLowerCase().includes(search.toLowerCase()))
    .sort((first, second) => sortBy === 'name'
      ? first.name.localeCompare(second.name)
      : new Date(first.expiry).getTime() - new Date(second.expiry).getTime()),
  [category, search, sortBy, stock])

  async function signIn(event: FormEvent<HTMLFormElement>, selectedRole: Role) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const email = String(form.get('email') || form.get('pharmacy-email') || form.get('pharmacy-id') || form.get('user-email') || '')
    const password = String(form.get('password') || form.get('pharmacy-password') || form.get('user-password') || '')

    try {
      const user = await login(email, password)
      const requiredRole = selectedRole === 'pharmacy' ? 'pharmacy_admin' : 'user'
      if (user.role !== requiredRole) {
        logout()
        setLoginMessage(`This account cannot open the ${selectedRole} workspace.`)
        return
      }

      setRole(selectedRole)
      setLoginMessage('Signed in securely.')

      if (selectedRole === 'pharmacy') {
        const owned = await getMyPharmacies()
        if (owned.length > 0) {
          await getPharmacyStock(owned[0].id)
        }
      } else {
        await getPublicPharmacies()
      }
    } catch (error) {
      setLoginMessage(error instanceof Error ? error.message : 'Sign-in failed.')
    }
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
        setLocationMessage('Your device location is shown on the map.')
        setLocationLoading(false)
      },
      (error) => {
        setLocationMessage(error.code === error.PERMISSION_DENIED
          ? 'Location permission was declined. Allow access in your browser settings to view the map.'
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

  if (role) {
    const isPharmacy = role === 'pharmacy'
    return (
      <div className="cleardose-app">
        <header className="cd-header">
          <Brand />
          <div className="cd-header-right"><span className="cd-demo-label"><span /> Connected workspace</span><button className="cd-text-button" onClick={() => { logout(); setRole(null); setLoginMessage(''); setLocation(null); setLocationMessage('Enable location to see your position on the map.'); setLocationLoading(false); resetFilters() }}>Sign out</button></div>
        </header>
        <main className="cd-dashboard">
          <div className="cd-dashboard-heading">
            <div><p className="cd-overline">{isPharmacy ? 'PHARMACY WORKSPACE' : 'PERSONAL HEALTH SPACE'}</p><h1>{isPharmacy ? 'Inventory overview' : 'Medicine explorer'}</h1><p className="cd-subtitle">{isPharmacy ? 'Keep stock details and expiry dates clear at a glance.' : 'Explore medicine details and find a pharmacy near you.'}</p></div>
            <span className="cd-date-label">{new Intl.DateTimeFormat('en', { dateStyle: 'full' }).format(new Date())}</span>
          </div>
          {loginMessage && <p className="cd-demo-notice" role="status">{loginMessage}</p>}
          {isPharmacy ? (
            <div className="cd-workspace cd-pharmacy-layout">
              <aside className="cd-filter-panel">
                <div className="cd-panel-title"><span className="cd-panel-icon">≡</span><div><h2>Filters</h2><p>Refine your inventory</p></div></div>
                <label className="cd-field-label" htmlFor="pharmacy-search">Search inventory</label>
                <div className="cd-search-wrap"><span aria-hidden="true">⌕</span><input id="pharmacy-search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Medicine, batch, pharmacy" /></div>
                <label className="cd-field-label" htmlFor="pharmacy-category">Medicine category</label>
                <select id="pharmacy-category" value={category} onChange={(event) => setCategory(event.target.value)}><option>All categories</option>{Array.from(new Set(medicines.map((medicine) => medicine.category))).map((item) => <option key={item}>{item}</option>)}</select>
                <label className="cd-field-label" htmlFor="pharmacy-stock">Availability</label>
                <select id="pharmacy-stock" value={stock} onChange={(event) => setStock(event.target.value)}><option>Any availability</option><option>In stock</option><option>Low stock</option></select>
                <label className="cd-field-label" htmlFor="pharmacy-sort">Sort inventory by</label>
                <select id="pharmacy-sort" value={sortBy} onChange={(event) => setSortBy(event.target.value)}><option value="expiry">Soonest expiry</option><option value="name">Medicine name</option></select>
                <button className="cd-reset-button" onClick={resetFilters}>Reset filters</button>
                <div className="cd-filter-note"><span>i</span><p>Track batch dates and stock levels. Sample records are for preview only.</p></div>
              </aside>
              <section className="cd-results-panel" aria-label="Pharmacy inventory">
                <div className="cd-results-heading"><div><p className="cd-overline">CLEARCARE PHARMACY</p><h2>Medicine inventory</h2></div><span className="cd-count">{filteredMedicines.length} items</span></div>
                <div className="cd-stat-row"><div><span>Listed medicines</span><strong>{medicines.length}</strong></div><div><span>Low stock</span><strong className="cd-stat-warn">{medicines.filter((medicine) => medicine.status === 'Low stock').length}</strong></div><div><span>Expiry dates tracked</span><strong>{medicines.length}</strong></div></div>
                <div className="cd-table-wrap"><table className="cd-inventory-table"><thead><tr><th>Medicine</th><th>Batch / stock</th><th>Manufactured</th><th>Expiry date</th></tr></thead><tbody>{filteredMedicines.map((medicine) => <tr key={medicine.id}><td><div className="cd-medicine-name"><span className="cd-medicine-icon">✚</span><div><strong>{medicine.name}</strong><small>{medicine.category} · {medicine.strength}</small></div></div></td><td><strong>{medicine.batch}</strong><small className={medicine.status === 'Low stock' ? 'cd-stock-low' : 'cd-stock-good'}>{medicine.quantity} units · {medicine.status}</small></td><td>{new Date(`${medicine.manufactured}T00:00:00`).toLocaleDateString('en', { month: 'short', day: 'numeric', year: 'numeric' })}</td><td><strong>{new Date(`${medicine.expiry}T00:00:00`).toLocaleDateString('en', { month: 'short', day: 'numeric', year: 'numeric' })}</strong><small>{medicine.pharmacy}</small></td></tr>)}</tbody></table>{filteredMedicines.length === 0 && <div className="cd-empty-state"><span>⌕</span><h3>No matching medicines</h3><p>Try a different search or clear the filters.</p></div>}</div>
              </section>
            </div>
          ) : (
            <div className="cd-workspace cd-user-layout">
              <aside className="cd-filter-panel">
                <div className="cd-panel-title"><span className="cd-panel-icon">≡</span><div><h2>Find medicine</h2><p>Filter available details</p></div></div>
                <label className="cd-field-label" htmlFor="user-search">Search</label>
                <div className="cd-search-wrap"><span aria-hidden="true">⌕</span><input id="user-search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Name or category" /></div>
                <label className="cd-field-label" htmlFor="user-category">Category</label>
                <select id="user-category" value={category} onChange={(event) => setCategory(event.target.value)}><option>All categories</option>{Array.from(new Set(medicines.map((medicine) => medicine.category))).map((item) => <option key={item}>{item}</option>)}</select>
                <label className="cd-field-label" htmlFor="user-stock">Availability</label>
                <select id="user-stock" value={stock} onChange={(event) => setStock(event.target.value)}><option>Any availability</option><option>In stock</option><option>Low stock</option></select>
                <button className="cd-reset-button" onClick={resetFilters}>Reset filters</button>
                <div className="cd-filter-note"><span>i</span><p>Medicine information is a sample listing. Always follow advice from a qualified professional.</p></div>
              </aside>
              <section className="cd-results-panel cd-user-results" aria-label="Medicine details">
                <div className="cd-results-heading"><div><p className="cd-overline">MEDICINE DIRECTORY</p><h2>Browse medicines</h2></div><span className="cd-count">{filteredMedicines.length} results</span></div>
                <div className="cd-user-medicine-list">{filteredMedicines.map((medicine) => <article className="cd-user-medicine" key={medicine.id}><div className="cd-user-medicine-top"><span className="cd-medicine-icon">✚</span><span className={medicine.status === 'In stock' ? 'cd-stock-pill' : 'cd-stock-pill cd-stock-pill-low'}>{medicine.status}</span></div><h3>{medicine.name}</h3><p className="cd-medicine-meta">{medicine.category} <span>·</span> {medicine.strength}</p><div className="cd-medicine-details"><div><span>Manufactured</span><strong>{new Date(`${medicine.manufactured}T00:00:00`).toLocaleDateString('en', { month: 'short', year: 'numeric' })}</strong></div><div><span>Expires</span><strong>{new Date(`${medicine.expiry}T00:00:00`).toLocaleDateString('en', { month: 'short', year: 'numeric' })}</strong></div><div><span>Available at</span><strong>{medicine.pharmacy}</strong></div></div></article>)}{filteredMedicines.length === 0 && <div className="cd-empty-state"><span>⌕</span><h3>No matching medicines</h3><p>Try a different search or clear the filters.</p></div>}</div>
              </section>
              <aside className="cd-location-panel" aria-label="Nearby pharmacies and map"><div className="cd-location-heading"><div><p className="cd-overline">AROUND YOU</p><h2>Nearby pharmacies</h2></div><span className="cd-pin-icon">⌖</span></div><div className="cd-map-frame">{location ? <iframe title="Map centered on your location" loading="lazy" src={`https://www.openstreetmap.org/export/embed.html?bbox=${location.longitude - 0.012}%2C${location.latitude - 0.008}%2C${location.longitude + 0.012}%2C${location.latitude + 0.008}&layer=mapnik&marker=${location.latitude}%2C${location.longitude}`} /> : <div className="cd-map-placeholder"><div className="cd-map-grid"><span className="cd-map-river" /><span className="cd-map-road cd-map-road-one" /><span className="cd-map-road cd-map-road-two" /><span className="cd-map-park">GREEN<br />SPACE</span><span className="cd-map-pin">+</span></div><p>Map preview</p></div>}</div><p className="cd-location-status" role="status">{locationMessage}</p><button className="cd-location-button" onClick={requestLocation} disabled={locationLoading}>{locationLoading ? 'Finding your location…' : location ? '↻ Refresh my location' : '⌖ Use my location'}</button><div className="cd-pharmacy-list-heading"><h3>Pharmacy directory</h3><span>Preview</span></div><div className="cd-pharmacy-list">{pharmacyDirectory.map((pharmacy) => <article className="cd-pharmacy-item" key={pharmacy.name}><span className="cd-pharmacy-marker">+</span><div><strong>{pharmacy.name}</strong><small>{pharmacy.area} · directory sample</small><small>{pharmacy.hours}</small></div></article>)}</div><p className="cd-directory-note">Live distances and stock require connected pharmacy location data.</p></aside>
            </div>
          )}
          <ScanPanel />
          <LivePanel role={role} />
          <footer className="cd-dashboard-footer"><Brand /><span>Sample workspace · Information is for demonstration only</span></footer>
        </main>
      </div>
    )
  }

  return (
    <div className="cleardose-app" id="home">
      <header className="cd-header"><Brand /><nav className="cd-main-nav"><a href="#access">Sign in</a><a href="#about">About Cleardose</a></nav><a className="cd-header-cta" href="#access">Get started <span>↗</span></a></header>
      <main>
        <section className="cd-hero">
          <div className="cd-hero-copy"><p className="cd-overline"><span className="cd-status-dot" /> MEDICINE, MADE CLEARER</p><h1>Care starts with<br /><span>knowing what’s inside.</span></h1><p className="cd-hero-text">A clearer way to explore medicine details, keep pharmacy stock in view, and discover local care.</p><a className="cd-hero-link" href="#access">Choose your workspace <span>↓</span></a><div className="cd-hero-note"><span className="cd-note-mark">+</span><span>Thoughtful tools for people and pharmacies</span></div></div>
          <div className="cd-hero-art" aria-hidden="true"><div className="cd-art-orbit cd-art-orbit-one" /><div className="cd-art-orbit cd-art-orbit-two" /><div className="cd-art-cross">+</div><div className="cd-art-capsule cd-capsule-one"><span /></div><div className="cd-art-capsule cd-capsule-two"><span /></div><div className="cd-art-capsule cd-capsule-three"><span /></div><div className="cd-art-card"><span className="cd-art-card-icon">✚</span><div><small>YOUR HEALTH, IN FOCUS</small><strong>Clear information.<br />Confident choices.</strong></div><span className="cd-art-card-arrow">↗</span></div><div className="cd-art-caption">A LITTLE MORE CLARITY, EVERY DAY</div></div>
        </section>
        <section className="cd-access-section" id="access"><div className="cd-section-intro"><div><p className="cd-overline">WELCOME TO CLEArdose</p><h2>Where would you like to begin?</h2></div><p>Choose the workspace that fits you.</p></div><div className="cd-access-grid">
          <article className="cd-access-card cd-role-card"><div className="cd-access-card-top"><span className="cd-access-icon cd-pharmacy-icon">⌂</span><span className="cd-card-index">01 / PHARMACY</span></div><h3>Pharmacy sign in</h3><p>Review stock, batch details, and upcoming expiry dates.</p><form onSubmit={(event) => signIn(event, 'pharmacy')}><label htmlFor="pharmacy-email">Email address</label><input id="pharmacy-email" name="pharmacy-email" type="email" placeholder="owner@example.com" required /><label htmlFor="pharmacy-password">Password</label><input id="pharmacy-password" name="pharmacy-password" type="password" placeholder="Enter password" required /><button type="submit" className="cd-card-button">Open pharmacy dashboard <span>→</span></button></form></article>
          <article className="cd-access-card cd-role-card cd-user-card"><div className="cd-access-card-top"><span className="cd-access-icon cd-user-icon">◎</span><span className="cd-card-index">02 / PERSONAL</span></div><h3>User sign in</h3><p>Explore medicine information and see the nearby-pharmacy map.</p><form onSubmit={(event) => signIn(event, 'user')}><label htmlFor="user-email">Email address</label><input id="user-email" name="user-email" type="email" placeholder="you@example.com" required /><label htmlFor="user-password">Password</label><input id="user-password" name="user-password" type="password" placeholder="Enter password" required /><button type="submit" className="cd-card-button">Open user dashboard <span>→</span></button></form></article>
          <article className="cd-access-card cd-about-card" id="about"><div className="cd-access-card-top"><span className="cd-access-icon cd-about-icon">✳</span><span className="cd-card-index">03 / ABOUT</span></div><h3>Medicine, with more clarity.</h3><p>Cleardose brings medicine details and pharmacy discovery into one calm, easy-to-use place.</p><div className="cd-about-points"><div><span>01</span><p><strong>Understand</strong><small>See essential medicine details in one view.</small></p></div><div><span>02</span><p><strong>Keep track</strong><small>Help pharmacies review stock and expiry dates.</small></p></div><div><span>03</span><p><strong>Find local care</strong><small>Use your location to explore nearby pharmacies.</small></p></div></div><span className="cd-about-footnote">A MedicineAI project prototype</span></article>
        </div><p className="cd-signin-footnote">Prototype sign-in opens a sample workspace. Authentication and live pharmacy data are not connected.</p><RegisterPanel /></section>
      </main>
      <footer className="cd-home-footer"><Brand /><span>MedicineAI · A clearer view of everyday medicine</span><a href="#home">Back to top ↑</a></footer>
    </div>
  )
}

export default App

