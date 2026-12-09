const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

export type AuthUser = {
  id: number
  name: string
  email: string
  role: 'user' | 'pharmacy_admin'
  is_active: boolean
}

export type Pharmacy = {
  id: number
  name: string
  address: string
  city: string
  phone?: string | null
  registration_number?: string | null
  latitude?: number | null
  longitude?: number | null
  is_active: boolean
  is_verified: boolean
}

export type InventoryItem = {
  id: number
  pharmacy_id: number
  medicine_id: string
  quantity: number
  is_available: boolean
}

function tokenHeaders(includeJson = false): HeadersInit {
  const token = localStorage.getItem('medicineai_token')
  return {
    ...(includeJson ? { 'Content-Type': 'application/json' } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: { ...tokenHeaders(Boolean(options.body)), ...options.headers },
  })

  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const body = await response.json()
      message = body.detail || message
    } catch {
      // Keep the status-based message.
    }
    throw new Error(message)
  }

  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export async function login(email: string, password: string) {
  const token = await apiRequest<{ access_token: string }>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
  localStorage.setItem('medicineai_token', token.access_token)
  return apiRequest<AuthUser>('/auth/me')
}

export function logout() {
  localStorage.removeItem('medicineai_token')
}

export function getPublicPharmacies(city?: string) {
  const query = city ? `?city=${encodeURIComponent(city)}` : ''
  return apiRequest<Pharmacy[]>(`/inventory/pharmacies${query}`)
}

export function getMyPharmacies() {
  return apiRequest<Pharmacy[]>('/inventory/pharmacies/mine')
}

export function getPharmacyStock(pharmacyId: number) {
  return apiRequest<InventoryItem[]>(`/inventory/pharmacies/${pharmacyId}/stock`)
}

export function upsertStock(pharmacyId: number, medicineId: string, quantity: number) {
  return apiRequest<InventoryItem>(`/inventory/pharmacies/${pharmacyId}/stock`, {
    method: 'PUT',
    body: JSON.stringify({ medicine_id: medicineId, quantity, is_available: quantity > 0 }),
  })
}

export function changeStock(
  pharmacyId: number,
  medicineId: string,
  quantityChange: number,
  reason: 'restock' | 'sale' | 'removal' | 'correction',
  note?: string,
) {
  return apiRequest<InventoryItem>(`/inventory/pharmacies/${pharmacyId}/stock/${encodeURIComponent(medicineId)}/change`, {
    method: 'POST',
    body: JSON.stringify({ quantity_change: quantityChange, reason, note }),
  })
}
