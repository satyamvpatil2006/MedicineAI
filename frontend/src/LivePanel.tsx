import { useCallback, useEffect, useState, type FormEvent } from 'react'
import './Connected.css'
import {
  changeStock,
  getMyPharmacies,
  getPharmacyStock,
  getPublicPharmacies,
  upsertStock,
  type InventoryItem,
  type Pharmacy,
} from './api'
import { createPharmacy, listTransfers, requestTransfer, resolveTransfer, type Transfer } from './pipeline'

const NOT_YET_DONE = 'NOT YET DONE'

function errText(e: unknown) {
  return e instanceof Error ? e.message : 'Something went wrong.'
}

function PharmacyLive() {
  const [mine, setMine] = useState<Pharmacy[]>([])
  const [others, setOthers] = useState<Pharmacy[]>([])
  const [selected, setSelected] = useState<number | null>(null)
  const [stock, setStock] = useState<InventoryItem[]>([])
  const [transfers, setTransfers] = useState<Transfer[]>([])
  const [message, setMessage] = useState('')

  const [version, setVersion] = useState(0)
  const reload = useCallback(() => setVersion((v) => v + 1), [])

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const owned = await getMyPharmacies()
        const id = selected ?? owned[0]?.id ?? null
        const [items, pub, trs] = await Promise.all([
          id ? getPharmacyStock(id) : Promise.resolve([] as InventoryItem[]),
          getPublicPharmacies(),
          listTransfers(),
        ])
        if (cancelled) return
        setMine(owned)
        if (selected === null) setSelected(id)
        setStock(items)
        setOthers(pub)
        setTransfers(trs)
      } catch (e) {
        if (!cancelled) setMessage(errText(e))
      }
    })()
    return () => { cancelled = true }
  }, [selected, version])

  async function run(action: () => Promise<unknown>, ok: string) {
    try {
      await action()
      setMessage(ok)
      reload()
    } catch (e) {
      setMessage(errText(e))
    }
  }

  function onCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const d = new FormData(form)
    void run(
      () => createPharmacy({ name: String(d.get('name')), address: String(d.get('address')), city: String(d.get('city')), phone: String(d.get('phone') || '') }),
      'Pharmacy created.',
    ).then(() => form.reset())
  }

  function onUpsert(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!selected) return
    const form = event.currentTarget
    const d = new FormData(form)
    void run(() => upsertStock(selected, String(d.get('medicine')).trim(), Number(d.get('qty'))), 'Stock saved.').then(() => form.reset())
  }

  function onTransfer(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!selected) return
    const form = event.currentTarget
    const d = new FormData(form)
    void run(
      () => requestTransfer(selected, Number(d.get('to')), String(d.get('medicine')).trim(), Number(d.get('qty'))),
      'Transfer requested.',
    ).then(() => form.reset())
  }

  const myIds = new Set(mine.map((p) => p.id))

  return (
    <section className="cdx-panel" aria-label="Live pharmacy data">
      <div className="cdx-heading"><div><p className="cd-overline">LIVE DATA</p><h2>Your pharmacy (connected to database)</h2></div></div>
      {message && <p className="cdx-note" role="status">{message}</p>}

      {mine.length === 0 ? (
        <form onSubmit={onCreate} className="cdx-card">
          <h3>Register your pharmacy</h3>
          <div className="cdx-row">
            <input name="name" placeholder="Pharmacy name" required minLength={2} />
            <input name="address" placeholder="Address" required minLength={3} />
            <input name="city" placeholder="City" required minLength={2} />
            <input name="phone" placeholder="Phone (optional)" />
            <button type="submit">Create pharmacy</button>
          </div>
        </form>
      ) : (
        <>
          <div className="cdx-row">
            <label>Pharmacy
              <select value={selected ?? ''} onChange={(e) => setSelected(Number(e.target.value))}>
                {mine.map((p) => <option key={p.id} value={p.id}>{p.name} · {p.city}{p.is_verified ? ' ✓' : ''}</option>)}
              </select>
            </label>
          </div>
          <p className="cdx-note">Pharmacy verification workflow: <strong>{NOT_YET_DONE}</strong>. Batch / expiry tracking in the database: <strong>{NOT_YET_DONE}</strong> (the table above is a sample).</p>

          <div className="cdx-grid">
            <div className="cdx-card">
              <h3>Live stock</h3>
              {stock.length === 0 ? <p className="cdx-note">No stock recorded yet.</p> : (
                <table className="cdx-table"><thead><tr><th>Medicine ID</th><th>Qty</th><th></th></tr></thead><tbody>
                  {stock.map((item) => (
                    <tr key={item.id}>
                      <td>{item.medicine_id}</td>
                      <td>{item.quantity}{item.is_available ? '' : ' (out)'}</td>
                      <td className="cdx-actions">
                        <button onClick={() => void run(() => changeStock(item.pharmacy_id, item.medicine_id, 1, 'restock'), 'Restocked 1.')}>+1</button>
                        <button disabled={item.quantity < 1} onClick={() => void run(() => changeStock(item.pharmacy_id, item.medicine_id, -1, 'sale'), 'Sale recorded.')}>Sell 1</button>
                      </td>
                    </tr>
                  ))}
                </tbody></table>
              )}
              <form onSubmit={onUpsert} className="cdx-row">
                <input name="medicine" placeholder="Medicine ID" required />
                <input name="qty" type="number" min={0} placeholder="Quantity" required />
                <button type="submit">Save stock</button>
              </form>
            </div>

            <div className="cdx-card">
              <h3>Network transfers</h3>
              <form onSubmit={onTransfer} className="cdx-row">
                <select name="to" required defaultValue="">
                  <option value="" disabled>Send to…</option>
                  {others.filter((p) => p.id !== selected).map((p) => <option key={p.id} value={p.id}>{p.name} · {p.city}</option>)}
                </select>
                <input name="medicine" placeholder="Medicine ID" required />
                <input name="qty" type="number" min={1} placeholder="Qty" required />
                <button type="submit">Request transfer</button>
              </form>
              {transfers.length === 0 ? <p className="cdx-note">No transfers yet.</p> : (
                <ul className="cdx-candidates">
                  {transfers.map((t) => (
                    <li key={t.id}>
                      <strong>#{t.id} · {t.medicine_id} × {t.quantity}</strong>
                      <span>Pharmacy {t.from_pharmacy_id} → {t.to_pharmacy_id} · {t.status}</span>
                      {t.status === 'pending' && myIds.has(t.to_pharmacy_id) && (
                        <span className="cdx-actions">
                          <button onClick={() => void run(() => resolveTransfer(t.id, 'approve'), 'Transfer approved.')}>Approve</button>
                          <button onClick={() => void run(() => resolveTransfer(t.id, 'reject'), 'Transfer rejected.')}>Reject</button>
                        </span>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </>
      )}
    </section>
  )
}

function UserLive() {
  const [city, setCity] = useState('')
  const [pharmacies, setPharmacies] = useState<Pharmacy[]>([])
  const [open, setOpen] = useState<number | null>(null)
  const [stock, setStock] = useState<InventoryItem[]>([])
  const [message, setMessage] = useState('')

  const [query, setQuery] = useState<string | undefined>(undefined)

  useEffect(() => {
    let cancelled = false
    getPublicPharmacies(query)
      .then((list) => { if (!cancelled) { setPharmacies(list); setMessage('') } })
      .catch((e) => { if (!cancelled) setMessage(errText(e)) })
    return () => { cancelled = true }
  }, [query])

  async function toggle(id: number) {
    if (open === id) { setOpen(null); return }
    try {
      setStock(await getPharmacyStock(id))
      setOpen(id)
    } catch (e) {
      setMessage(errText(e))
    }
  }

  return (
    <section className="cdx-panel" aria-label="Live pharmacies">
      <div className="cdx-heading"><div><p className="cd-overline">LIVE DATA</p><h2>Registered pharmacies (connected to database)</h2></div></div>
      <form className="cdx-row" onSubmit={(e) => { e.preventDefault(); setQuery(city.trim() || undefined) }}>
        <input value={city} onChange={(e) => setCity(e.target.value)} placeholder="Filter by city" minLength={2} />
        <button type="submit">Search</button>
      </form>
      {message && <p className="cdx-error" role="alert">{message}</p>}
      {pharmacies.length === 0 ? <p className="cdx-note">No registered pharmacies found.</p> : (
        <ul className="cdx-candidates">
          {pharmacies.map((p) => (
            <li key={p.id}>
              <strong>{p.name}</strong>
              <span>{p.address}, {p.city}{p.phone ? ` · ${p.phone}` : ''}</span>
              <span className="cdx-actions"><button onClick={() => void toggle(p.id)}>{open === p.id ? 'Hide stock' : 'View stock'}</button></span>
              {open === p.id && (stock.length === 0 ? <small>No stock listed.</small> : <small>{stock.map((s) => `${s.medicine_id}: ${s.is_available ? s.quantity : 'out of stock'}`).join(' · ')}</small>)}
            </li>
          ))}
        </ul>
      )}
      <p className="cdx-note">Live distance sorting and map pins for registered pharmacies: <strong>{NOT_YET_DONE}</strong>.</p>
    </section>
  )
}

export default function LivePanel({ role }: { role: 'pharmacy' | 'user' }) {
  return role === 'pharmacy' ? <PharmacyLive /> : <UserLive />
}
