import { apiRequest } from './api'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

export type StageState = 'ready' | 'unavailable' | 'not_yet_done' | 'done' | 'skipped'

export type PipelineStage = { id: string; label: string; state: StageState; detail: string }

export type FieldValue = { value: string | number | null; confidence: number }

export type StageResult = { state: StageState; detail: string }

export type Candidate = {
  brand_name?: string | null
  manufacturer?: string | null
  primary_ingredient?: string | null
  primary_strength?: string | null
  active_ingredients?: string | null
  dosage_form?: string | null
  price_inr?: string | null
  product_id?: string | null
  similarity_score?: number
  matching_score?: number
  match_status?: string
  conflicts?: string[]
}

export type ScanResponse = {
  request_id: string
  ocr: {
    status: 'success' | 'partial' | 'failed'
    extracted_fields: Record<string, FieldValue>
    codes: { qr_codes: { data: string; format: string }[]; barcodes: { data: string; format: string }[] }
    raw_ocr_text: string
    warnings: { code: string; message: string }[]
  }
  identification: StageResult & { candidates: Candidate[] }
  vision: StageResult & { observations?: Record<string, unknown> }
  verification: StageResult & {
    risk_level?: string
    risk_score?: number
    checks_run?: number
    checks_passed?: number
    evidence?: { id: string; label: string; outcome: string; detail: string }[]
    disclaimer?: string
  }
  counterfeit: StageResult
  report: StageResult & { text?: string; source?: string }
}

export type Transfer = {
  id: number
  from_pharmacy_id: number
  to_pharmacy_id: number
  medicine_id: string
  quantity: number
  status: string
  note?: string | null
}

export type PharmacyInput = { name: string; address: string; city: string; phone?: string }

export function getPipelineStatus() {
  return apiRequest<{ stages: PipelineStage[] }>('/api/v1/pipeline/status')
}

export function registerAccount(name: string, email: string, password: string, role: 'user' | 'pharmacy_admin') {
  return apiRequest<{ id: number }>('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ name, email, password, role }),
  })
}

export function searchMedicines(query: string, topK = 5) {
  return apiRequest<{ results: Candidate[] }>('/api/v1/medicine/search', {
    method: 'POST',
    body: JSON.stringify({ query, top_k: topK }),
  })
}

export async function scanMedicine(front: File, back?: File | null): Promise<ScanResponse> {
  const token = localStorage.getItem('medicineai_token')
  const form = new FormData()
  form.append('front_image', front)
  if (back) form.append('back_image', back)

  const response = await fetch(`${API_URL}/api/v1/pipeline/scan`, {
    method: 'POST',
    body: form,
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })

  if (!response.ok) {
    let message = `Scan failed (${response.status})`
    try {
      const body = await response.json()
      message = body.error?.message || body.detail || message
    } catch {
      // Keep the status-based message.
    }
    throw new Error(message)
  }
  return response.json() as Promise<ScanResponse>
}

export function createPharmacy(data: PharmacyInput) {
  return apiRequest<{ id: number }>('/inventory/pharmacies', {
    method: 'POST',
    body: JSON.stringify({ ...data, phone: data.phone || null }),
  })
}

export function listTransfers() {
  return apiRequest<Transfer[]>('/network/transfers')
}

export function requestTransfer(from: number, to: number, medicineId: string, quantity: number) {
  return apiRequest<Transfer>('/network/transfers/request', {
    method: 'POST',
    body: JSON.stringify({ from_pharmacy_id: from, to_pharmacy_id: to, medicine_id: medicineId, quantity }),
  })
}

export function resolveTransfer(id: number, action: 'approve' | 'reject') {
  return apiRequest<Transfer>(`/network/transfers/${id}/${action}`, { method: 'POST' })
}
