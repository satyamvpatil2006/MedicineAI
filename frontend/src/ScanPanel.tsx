import { useEffect, useState, type FormEvent } from 'react'
import './Connected.css'
import {
  getPipelineStatus,
  scanMedicine,
  searchMedicines,
  type Candidate,
  type PipelineStage,
  type ScanResponse,
  type StageResult,
} from './pipeline'

const NOT_YET_DONE = 'NOT YET DONE'

function stageLabel(state: string) {
  if (state === 'ready' || state === 'done') return 'Ready'
  if (state === 'not_yet_done') return NOT_YET_DONE
  if (state === 'skipped') return 'Skipped'
  return 'Unavailable'
}

function CandidateList({ items }: { items: Candidate[] }) {
  if (items.length === 0) return <p className="cdx-note">No matching medicines found.</p>
  return (
    <ul className="cdx-candidates">
      {items.map((item, index) => (
        <li key={`${item.product_id ?? index}`}>
          <strong>{item.brand_name ?? item.primary_ingredient ?? 'Unnamed medicine'}</strong>
          <span>
            {[item.active_ingredients ?? item.primary_ingredient, item.dosage_form, item.manufacturer]
              .filter(Boolean)
              .join(' · ')}
          </span>
          <small>
            {item.match_status ? `${item.match_status.replace(/_/g, ' ')} · ` : ''}
            {item.price_inr ? `₹${item.price_inr} · ` : ''}
            similarity {item.similarity_score ?? '–'}
            {item.conflicts && item.conflicts.length > 0 ? ` · ${item.conflicts.join(', ')}` : ''}
          </small>
        </li>
      ))}
    </ul>
  )
}

function PendingStage({ title, result }: { title: string; result: StageResult }) {
  return (
    <div className="cdx-stage cdx-stage-pending">
      <h4>{title}</h4>
      <strong>{result.state === 'not_yet_done' ? NOT_YET_DONE : result.detail}</strong>
    </div>
  )
}

export default function ScanPanel() {
  const [stages, setStages] = useState<PipelineStage[]>([])
  const [statusError, setStatusError] = useState('')
  const [front, setFront] = useState<File | null>(null)
  const [back, setBack] = useState<File | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState<ScanResponse | null>(null)

  const [query, setQuery] = useState('')
  const [searching, setSearching] = useState(false)
  const [searchResults, setSearchResults] = useState<Candidate[] | null>(null)
  const [searchError, setSearchError] = useState('')

  useEffect(() => {
    getPipelineStatus()
      .then((data) => setStages(data.stages))
      .catch((e) => setStatusError(e instanceof Error ? e.message : 'Backend unreachable.'))
  }, [])

  async function runScan(event: FormEvent) {
    event.preventDefault()
    if (!front) return
    setBusy(true)
    setError('')
    setResult(null)
    try {
      setResult(await scanMedicine(front, back))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Scan failed.')
    } finally {
      setBusy(false)
    }
  }

  async function runSearch(event: FormEvent) {
    event.preventDefault()
    setSearching(true)
    setSearchError('')
    setSearchResults(null)
    try {
      setSearchResults((await searchMedicines(query)).results)
    } catch (e) {
      setSearchError(e instanceof Error ? e.message : 'Search failed.')
    } finally {
      setSearching(false)
    }
  }

  const fields = result ? Object.entries(result.ocr.extracted_fields).filter(([, f]) => f.value !== null) : []

  return (
    <section className="cdx-panel" aria-label="Medicine scan and identification">
      <div className="cdx-heading">
        <div>
          <p className="cd-overline">LIVE PIPELINE</p>
          <h2>Scan &amp; identify a medicine</h2>
        </div>
      </div>

      <div className="cdx-stages">
        {stages.map((stage) => (
          <span key={stage.id} className={`cdx-chip cdx-chip-${stage.state}`} title={stage.detail}>
            {stage.label}: <b>{stageLabel(stage.state)}</b>
          </span>
        ))}
        {statusError && <span className="cdx-chip cdx-chip-unavailable">Backend: {statusError}</span>}
      </div>

      <div className="cdx-grid">
        <form onSubmit={runScan} className="cdx-card">
          <h3>Upload a medicine pack</h3>
          <label>Front image (required)
            <input type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setFront(e.target.files?.[0] ?? null)} required />
          </label>
          <label>Back image (optional)
            <input type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setBack(e.target.files?.[0] ?? null)} />
          </label>
          <button type="submit" disabled={busy || !front}>{busy ? 'Scanning…' : 'Scan medicine'}</button>
          {error && <p className="cdx-error" role="alert">{error}</p>}
        </form>

        <form onSubmit={runSearch} className="cdx-card">
          <h3>Search the medicine database</h3>
          <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="e.g. paracetamol 500 mg tablet" minLength={2} required />
          <button type="submit" disabled={searching}>{searching ? 'Searching…' : 'Search'}</button>
          {searchError && <p className="cdx-error" role="alert"><strong>{searchError.startsWith(NOT_YET_DONE) ? NOT_YET_DONE : 'Error'}</strong>{searchError.startsWith(NOT_YET_DONE) ? searchError.slice(NOT_YET_DONE.length) : `: ${searchError}`}</p>}
          {searchResults && <CandidateList items={searchResults} />}
        </form>
      </div>

      {result && (
        <div className="cdx-results">
          <div className="cdx-stage">
            <h4>1 · Label reading (OCR) — {result.ocr.status}</h4>
            {fields.length === 0 ? <p className="cdx-note">No fields could be read.</p> : (
              <dl className="cdx-fields">
                {fields.map(([name, f]) => (
                  <div key={name}><dt>{name.replace(/_/g, ' ')}</dt><dd>{String(f.value)} <small>({Math.round(f.confidence * 100)}%)</small></dd></div>
                ))}
              </dl>
            )}
            {(result.ocr.codes.qr_codes.length > 0 || result.ocr.codes.barcodes.length > 0) && (
              <p className="cdx-note">Codes: {[...result.ocr.codes.qr_codes, ...result.ocr.codes.barcodes].map((c) => `${c.format} ${c.data}`).join(' | ')}</p>
            )}
            {result.ocr.warnings.length > 0 && <ul className="cdx-warnings">{result.ocr.warnings.map((w, i) => <li key={i}>{w.message}</li>)}</ul>}
          </div>

          <div className="cdx-stage">
            <h4>2 · Medicine identification (RAG)</h4>
            {result.identification.state === 'done'
              ? <CandidateList items={result.identification.candidates} />
              : <strong className={result.identification.state === 'not_yet_done' ? 'cdx-nyd' : ''}>{result.identification.state === 'not_yet_done' ? NOT_YET_DONE : result.identification.detail}</strong>}
            {result.identification.state === 'not_yet_done' && <p className="cdx-note">{result.identification.detail}</p>}
            {result.identification.state === 'skipped' && null}
          </div>

          {result.vision.state === 'done' && result.vision.observations ? (
            <div className="cdx-stage">
              <h4>3 · Vision analysis</h4>
              <dl className="cdx-fields">
                {Object.entries(result.vision.observations).map(([k, v]) => (
                  <div key={k}><dt>{k.replace(/_/g, ' ')}</dt><dd>{Array.isArray(v) ? (v.length ? v.join('; ') : 'none') : String(v ?? '–')}</dd></div>
                ))}
              </dl>
            </div>
          ) : <PendingStage title="3 · Vision analysis" result={result.vision} />}

          {result.verification.state === 'done' ? (
            <div className="cdx-stage">
              <h4>4 · Verification — {(result.verification.risk_level ?? '').replace(/_/g, ' ')} ({result.verification.checks_passed}/{result.verification.checks_run} checks passed)</h4>
              <ul className="cdx-candidates">
                {(result.verification.evidence ?? []).map((e) => (
                  <li key={e.id}><strong>{e.label} — {e.outcome.replace(/_/g, ' ')}</strong><small>{e.detail}</small></li>
                ))}
              </ul>
            </div>
          ) : <PendingStage title="4 · Verification engine" result={result.verification} />}

          <PendingStage title="5 · Counterfeit / anomaly model" result={result.counterfeit} />

          {result.report.state === 'done' ? (
            <div className="cdx-stage">
              <h4>6 · Final report {result.report.source ? `(${result.report.source})` : ''}</h4>
              <p style={{ whiteSpace: 'pre-wrap', margin: 0, fontSize: 13 }}>{result.report.text}</p>
            </div>
          ) : <PendingStage title="6 · Final report" result={result.report} />}

          <p className="cdx-note">Screening aid only — this does not confirm a medicine is genuine.</p>
        </div>
      )}
    </section>
  )
}
