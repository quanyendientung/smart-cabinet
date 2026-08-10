/**
 * Centralised API client for the Smart Cabinet Admin Dashboard.
 *
 * Wraps axios with:
 *   * Base URL from VITE_API_URL (defaults to localhost:8000)
 *   * JWT Bearer injection via the auth store
 *   * Automatic 401 -> /auth/refresh -> retry, then logout
 *   * Typed response / error shapes
 *
 * Phase A / Step 6:
 *   * The HTTP surface mirrors the FastAPI backend's /api/v1 prefixes
 *     (see smart_cabinet_backend/app/api/v1/*.py).
 *   * Several list endpoints (users, patients, audit events, dispense
 *     events, orders, inventory) now return brief projections with a
 *     server-side 200-row cap; consumers must call the per-id endpoint
 *     to fetch the full record. This wrapper makes no attempt to be
 *     clever about that - it simply exposes what the server returns.
 */

import axios, {
  AxiosError,
  type AxiosInstance,
  type AxiosRequestConfig,
  type InternalAxiosRequestConfig,
} from 'axios'
import { useAuthStore } from '../store/auth'

const BASE_URL =
  (import.meta.env.VITE_API_URL as string | undefined) || 'http://localhost:8000'

// ── Axios instance ─────────────────────────────────────────────────────────────

export const api: AxiosInstance = axios.create({
  baseURL: `${BASE_URL}/api/v1`,
  timeout: 15_000,
  headers: { 'Content-Type': 'application/json' },
})

// ── Request interceptor: inject Bearer token ─────────────────────────────────

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = useAuthStore.getState().accessToken
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// ── Response interceptor: 401 -> refresh -> retry ────────────────────────────

let refreshInFlight: Promise<string | null> | null = null

async function attemptRefresh(): Promise<string | null> {
  const { refreshToken, updateTokens, logout } = useAuthStore.getState()
  if (!refreshToken) {
    logout()
    return null
  }
  try {
    // Use a bare axios call (no interceptors) to avoid recursion.
    const resp = await axios.post<{
      access_token: string
      refresh_token?: string
    }>(
      `${BASE_URL}/api/v1/auth/refresh`,
      { refresh_token: refreshToken },
      { headers: { 'Content-Type': 'application/json' }, timeout: 15_000 },
    )
    const newAccess = resp.data.access_token
    const newRefresh = resp.data.refresh_token ?? refreshToken
    updateTokens(newAccess, newRefresh)
    return newAccess
  } catch {
    logout()
    return null
  }
}

api.interceptors.response.use(
  (resp) => resp,
  async (error: AxiosError) => {
    const original = error.config as (AxiosRequestConfig & { _retried?: boolean }) | undefined
    if (
      error.response?.status === 401 &&
      original &&
      !original._retried &&
      // Don't try to refresh while we're already refreshing.
      !refreshInFlight
    ) {
      original._retried = true
      refreshInFlight = attemptRefresh()
      const fresh = await refreshInFlight
      refreshInFlight = null
      if (fresh && original.headers) {
        ;(original.headers as Record<string, string>).Authorization = `Bearer ${fresh}`
        return api.request(original)
      }
    }
    return Promise.reject(error)
  },
)

// ── Auth ──────────────────────────────────────────────────────────────────────

export interface LoginPayload {
  username: string
  password: string
}

export interface TokenResponse {
  access_token: string
  refresh_token?: string
  token_type: string
  expires_in: number
}

export interface CurrentUser {
  id: string
  employee_code?: string
  username: string
  email?: string | null
  full_name: string
  role: string
  department?: string | null
  phone?: string | null
  status: string
  is_two_person_required?: boolean
  can_authorize_controlled?: boolean
  controlled_levels?: string[]
  face_template_ids?: string[]
  created_at?: string
  updated_at?: string
  last_login?: string | null
}

export const authApi = {
  login: (payload: LoginPayload) =>
    api.post<TokenResponse>('/auth/login', payload).then((r) => r.data),
  refresh: (refresh_token: string) =>
    api
      .post<TokenResponse>('/auth/refresh', { refresh_token })
      .then((r) => r.data),
  me: () => api.get<CurrentUser>('/auth/me').then((r) => r.data),
  logout: () => api.post('/auth/logout').then((r) => r.data),
}

// ── Users ─────────────────────────────────────────────────────────────────────

export interface UserBrief {
  id: string
  employee_code: string
  username: string
  full_name: string
  role: string
  department?: string | null
  status: string
}

export interface UserListResponse {
  users: UserBrief[]
  total: number
  skip: number
  limit: number
}

export const usersApi = {
  list: (params: { role?: string; status?: string; department?: string; skip?: number; limit?: number } = {}) =>
    api.get<UserListResponse>('/users/', { params }).then((r) => r.data),
  get: (id: string) => api.get<CurrentUser>(`/users/${id}`).then((r) => r.data),
  create: (payload: Record<string, unknown>) =>
    api.post<CurrentUser>('/users/', payload).then((r) => r.data),
  update: (id: string, payload: Record<string, unknown>) =>
    api.patch<CurrentUser>(`/users/${id}`, payload).then((r) => r.data),
  delete: (id: string) => api.delete(`/users/${id}`).then((r) => r.data),
}

// ── Patients ──────────────────────────────────────────────────────────────────

export interface PatientBrief {
  id: string
  mrn: string
  first_name: string
  last_name: string
  is_active: boolean
}

export interface PatientDetail {
  id: string
  mrn: string
  first_name: string
  last_name: string
  date_of_birth: string
  gender?: string | null
  address?: string | null
  phone?: string | null
  email?: string | null
  allergies?: string | null
  medical_conditions?: string | null
  is_active: boolean
  created_at?: string
  updated_at?: string
}

export interface PatientListResponse {
  patients: PatientBrief[]
  total: number
  skip: number
  limit: number
}

export interface PatientSearchResponse {
  patients: PatientDetail[]
  total: number
}

export const patientsApi = {
  list: (params: { search?: string; is_active?: boolean; skip?: number; limit?: number } = {}) =>
    api.get<PatientListResponse>('/patients/', { params }).then((r) => r.data),
  search: (q: string, params: { skip?: number; limit?: number } = {}) =>
    api.get<PatientSearchResponse>('/patients/search', { params: { q, ...params } }).then((r) => r.data),
  get: (id: string) => api.get<PatientDetail>(`/patients/${id}`).then((r) => r.data),
  create: (payload: Record<string, unknown>) =>
    api.post<PatientDetail>('/patients/', payload).then((r) => r.data),
  update: (id: string, payload: Record<string, unknown>) =>
    api.put<PatientDetail>(`/patients/${id}`, payload).then((r) => r.data),
  delete: (id: string) => api.delete(`/patients/${id}`).then((r) => r.data),
}

// ── Reports ───────────────────────────────────────────────────────────────────

export type ReportType =
  | 'dispense_summary'
  | 'dispense_detail'
  | 'dispense_by_user'
  | 'dispense_by_medication'
  | 'controlled_substance_log'
  | 'inventory_status'
  | 'inventory_valuation'
  | 'expiration_report'
  | 'low_stock_alert'
  | 'reorder_recommendation'
  | 'audit_log_report'
  | 'access_log_report'
  | 'security_incident_report'
  | 'patient_medication_history'
  | 'medication_usage_cost'
  | 'device_utilization'
  | 'user_workload'

export type ReportFormat = 'pdf' | 'xlsx' | 'csv'

export interface ReportColumn {
  key: string
  header: string
}

export interface ReportMeta {
  type: ReportType
  name: string
  description: string
  category: string
  icon: string
  supports_scheduling: boolean
  requires_permission?: string
  default_columns: ReportColumn[]
}

export interface ReportJob {
  report_id: string
  status: 'pending' | 'processing' | 'completed' | 'failed'
  download_url?: string | null
  message?: string | null
}

export interface ReportFilters {
  date_preset?: string
  start_date?: string
  end_date?: string
  user_ids?: string[]
  patient_id?: string
  medication_ids?: string[]
  device_ids?: string[]
  drug_class?: string
  limit?: number
}

export interface GenerateReportRequest {
  report_type: ReportType
  format: ReportFormat
  filters?: ReportFilters
  columns?: string[]
}

export interface ReportPreviewResponse {
  report_type: string
  total_records: number
  preview: Array<Record<string, unknown>>
  columns: ReportColumn[]
}

export const reportsApi = {
  list: () => api.get<ReportMeta[]>('/reports/').then((r) => r.data),
  generate: (payload: GenerateReportRequest) =>
    api.post<ReportJob>('/reports/generate', payload).then((r) => r.data),
  status: (id: string) =>
    api.get<ReportJob>(`/reports/status/${id}`).then((r) => r.data),
  preview: (payload: GenerateReportRequest) =>
    api.post<ReportPreviewResponse>('/reports/preview', payload).then((r) => r.data),
  // Download returns the file blob directly (the caller decides how to save it).
  download: (id: string) =>
    api
      .get<Blob>(`/reports/download/${id}`, { responseType: 'blob' })
      .then((r) => r.data),
}

// ── Helper: extract FastAPI error detail ─────────────────────────────────────

export interface ApiError {
  status: number
  message: string
}

export function extractApiError(error: unknown, fallback = 'Request failed'): ApiError {
  if (axios.isAxiosError(error)) {
    const status = error.response?.status ?? 0
    const data = error.response?.data as { detail?: string | unknown[] } | undefined
    let message: string = fallback
    if (typeof data?.detail === 'string') {
      message = data.detail
    } else if (Array.isArray(data?.detail) && data.detail.length > 0) {
      const first = data.detail[0] as { msg?: string }
      message = first?.msg || fallback
    } else if (error.message) {
      message = error.message
    }
    return { status, message }
  }
  return { status: 0, message: fallback }
}

// ── Audit ─────────────────────────────────────────────────────────────────────

export interface AuditEvent {
  id: string
  event_id: string
  event_type: string
  severity: string
  details: Record<string, unknown>
  device_id: string
  user_id?: string | null
  ip_address?: string | null
  session_id?: string | null
  timestamp: string
}

export interface AuditListResponse {
  events: AuditEvent[]
  total: number
  skip: number
  limit: number
}

export interface AuditFilters {
  device_id?: string
  user_id?: string
  event_type?: string
  severity?: string
  start_date?: string
  end_date?: string
}

export const auditApi = {
  list: (params: { skip?: number; limit?: number } & AuditFilters = {}) =>
    api.get<AuditEvent[]>('/audit/events', { params }).then((r) => r.data),
}

// ── Inventory ─────────────────────────────────────────────────────────────────

export interface InventoryItem {
  id: string
  medication_id: string
  medication_name: string | null
  device_id: string | null
  device_name: string | null
  quantity: number
  minimum_quantity: number
  maximum_quantity: number | null
  lot_number: string | null
  expiration_date: string | null
  bin_location: string | null
  unit_cost: number
  is_active: boolean
  is_reserved: boolean
  stock_status: string
  is_expiring_soon: boolean
  days_until_expiry: number | null
  created_at: string
  updated_at: string
  last_restocked_at: string | null
}

export interface InventoryListResponse {
  inventory: InventoryItem[]
  total: number
  low_stock_count: number
  expiring_count: number
}

export interface LowStockAlert {
  medication_id: string
  medication_name: string
  current_quantity: number
  minimum_quantity: number
  shortage: number
  reorder_quantity: number
  expiration_date: string | null
  device_location: string | null
}

export interface ExpirationAlert {
  medication_id: string
  medication_name: string
  lot_number: string | null
  current_quantity: number
  expiration_date: string
  days_until_expiry: number
  device_location: string | null
}

export const inventoryApi = {
  list: (params: {
    device_id?: string
    medication_id?: string
    stock_status?: string
    drug_class?: string
    include_inactive?: boolean
    skip?: number
    limit?: number
  } = {}) =>
    api.get<InventoryListResponse>('/inventory/', { params }).then((r) => r.data),
  get: (id: string) =>
    api.get<InventoryItem>(`/inventory/${id}`).then((r) => r.data),
  create: (payload: Record<string, unknown>) =>
    api.post<InventoryItem>('/inventory/', payload).then((r) => r.data),
  update: (id: string, payload: Record<string, unknown>) =>
    api.put<InventoryItem>(`/inventory/${id}`, payload).then((r) => r.data),
  adjust: (id: string, payload: { adjustment: number; reason: string; lot_number?: string; expiration_date?: string; notes?: string }) =>
    api.post<InventoryItem>(`/inventory/${id}/adjust`, payload).then((r) => r.data),
  delete: (id: string) => api.delete(`/inventory/${id}`).then((r) => r.data),
  lowStockAlerts: (device_id?: string) =>
    api.get<LowStockAlert[]>('/inventory/alerts/low-stock', {
      params: device_id ? { device_id } : {},
    }).then((r) => r.data),
  expiringAlerts: (days?: number, device_id?: string) =>
    api.get<ExpirationAlert[]>('/inventory/alerts/expiring', {
      params: { days, device_id },
    }).then((r) => r.data),
}

// ── Devices ───────────────────────────────────────────────────────────────────

export interface DeviceBrief {
  id: string
  device_name: string
  device_type: string
  firmware_version: string | null
  hardware_version: string | null
  location: string | null
  department: string | null
  capabilities: string[]
  is_registered: boolean
  is_online: boolean
  last_heartbeat: string | null
  status: string
  created_at: string | null
  updated_at: string | null
}

export const devicesApi = {
  list: (params: { status?: string; location?: string; department?: string } = {}) =>
    api.get<DeviceBrief[]>('/devices/', { params }).then((r) => r.data),
  status: (id: string) =>
    api.get<{ deviceId: string; deviceName: string; isOnline: boolean; status: string; lastHeartbeat: string | null }>(
      `/devices/${id}/status`,
    ).then((r) => r.data),
  config: (id: string) =>
    api.get<{ deviceId: string; deviceName: string; location: string | null; department: string | null; capabilities: string[] }>(
      `/devices/${id}/config`,
    ).then((r) => r.data),
  unlock: (id: string) =>
    api.post<{ status: string; message: string; command_id: string }>(`/devices/${id}/unlock`).then((r) => r.data),
}

// ── Dispense Events ───────────────────────────────────────────────────────────

export interface DispenseEvent {
  id: string
  event_id: string
  device_id: string
  user_id: string
  secondary_user_id?: string | null
  order_id?: string | null
  bin_id?: string | null
  medication_code?: string | null
  quantity: number
  success: boolean
  failure_reason?: string | null
  face_verified: boolean
  two_person_verified: boolean
  two_person_timeout: boolean
  rfid_verified: boolean
  rfid_tags: string[]
  timestamp: string
  synced_at?: string | null
}

export const dispenseApi = {
  list: (params: {
    device_id?: string
    user_id?: string
    order_id?: string
    start_date?: string
    end_date?: string
    skip?: number
    limit?: number
  } = {}) =>
    api.get<DispenseEvent[]>('/dispense-events/', { params }).then((r) => r.data),
}

// ── Orders ────────────────────────────────────────────────────────────────────

export interface OrderResponse {
  id: string
  order_number: string
  patient_id: string
  patient_name?: string | null
  prescribed_by?: string | null
  notes?: string | null
  diagnosis?: string | null
  status: string
  priority: string
  two_person_required: boolean
  start_time?: string | null
  end_time?: string | null
  order_date?: string | null
  completed_at?: string | null
  device_id?: string | null
  created_at?: string | null
  updated_at?: string | null
  dispensed_at?: string | null
  medication_code?: string | null
  drug_name?: string | null
  dosage?: string | null
  route?: string | null
  frequency?: string | null
  instructions?: string | null
  bin_id?: string | null
  quantity_ordered: number
  quantity_dispensed: number
  quantity_remaining?: number | null
  controlled_level: string
}

export const ordersApi = {
  list: (params: { status?: string; patient_id?: string; skip?: number; limit?: number } = {}) =>
    api.get<OrderResponse[]>('/orders/', { params }).then((r) => r.data),
  get: (id: string) => api.get<OrderResponse>(`/orders/${id}`).then((r) => r.data),
  update: (id: string, payload: Record<string, unknown>) =>
    api.patch<OrderResponse>(`/orders/${id}`, payload).then((r) => r.data),
}

// ── Notifications (Phase B) ──────────────────────────────────────────────────

export type NotificationCategory =
  | 'low_stock'
  | 'expiring'
  | 'dispense'
  | 'device_offline'
  | 'override'
  | 'security'
  | 'system'

export type NotificationSeverity = 'info' | 'warning' | 'error' | 'critical'

export interface Notification {
  id: string
  event_id: string
  user_id: string | null
  target_role: string | null
  category: NotificationCategory | string
  severity: NotificationSeverity | string
  title: string
  message: string
  details: Record<string, unknown>
  action_url: string | null
  resource_type: string | null
  resource_id: string | null
  is_read: boolean
  read_at: string | null
  is_dismissed: boolean
  dismissed_at: string | null
  created_at: string
  expires_at: string | null
}

export interface NotificationListResponse {
  notifications: Notification[]
  total: number
  unread_count: number
  skip: number
  limit: number
}

export interface NotificationSubscription {
  id: string
  user_id: string
  category: NotificationCategory | string
  channels: Record<string, boolean>
  min_severity: NotificationSeverity | string
  created_at: string
  updated_at: string
}

export interface SubscriptionListResponse {
  subscriptions: NotificationSubscription[]
}

export const notificationsApi = {
  list: (params: {
    skip?: number
    limit?: number
    unread_only?: boolean
    include_dismissed?: boolean
  } = {}) =>
    api
      .get<NotificationListResponse>('/notifications/', { params })
      .then((r) => r.data),
  unreadCount: () =>
    api.get<{ unread_count: number }>('/notifications/unread-count').then((r) => r.data),
  markRead: (id: string) =>
    api.patch<Notification>(`/notifications/${id}`, { is_read: true }).then((r) => r.data),
  dismiss: (id: string) =>
    api
      .post<Notification>(`/notifications/${id}/dismiss`)
      .then((r) => r.data),
  markAllRead: (older_than?: string) =>
    api
      .post<{ updated: number }>(
        '/notifications/mark-all-read',
        older_than ? { older_than } : {},
      )
      .then((r) => r.data),
  create: (payload: {
    category: NotificationCategory | string
    severity?: NotificationSeverity | string
    title: string
    message: string
    details?: Record<string, unknown>
    action_url?: string | null
    resource_type?: string | null
    resource_id?: string | null
    user_id?: string | null
    target_role?: string | null
  }) =>
    api.post<Notification>('/notifications/', payload).then((r) => r.data),
  listSubscriptions: () =>
    api
      .get<SubscriptionListResponse>('/notifications/subscriptions')
      .then((r) => r.data),
  upsertSubscription: (
    category: string,
    payload: { channels: Record<string, boolean>; min_severity: NotificationSeverity | string },
  ) =>
    api
      .put<NotificationSubscription>(
        `/notifications/subscriptions/${category}`,
        payload,
      )
      .then((r) => r.data),
}

// ── Shift Handover (Phase B / Step 2) ────────────────────────────────────────

export type HandoverStatus =
  | 'pending'
  | 'outgoing_signed'
  | 'incoming_signed'
  | 'completed'
  | 'cancelled'
  | 'expired'

export interface ChecklistItem {
  type: string
  description: string
  count: number
  severity?: 'info' | 'warning' | 'critical' | null
}

export interface HandoverResponse {
  id: string
  session_id: string
  device_id: string
  outgoing_user_id: string
  outgoing_signed_at: string | null
  incoming_user_id: string
  incoming_signed_at: string | null
  status: HandoverStatus
  checklist_completed: boolean
  checklist_items: ChecklistItem[]
  notes: string | null
  window_expires_at: string
  completed_at: string | null
  cancelled_at: string | null
  cancelled_by: string | null
  cancel_reason: string | null
  created_at: string
  updated_at: string
}

export interface HandoverInitiatePayload {
  device_id: string
  outgoing_user_id: string
  incoming_user_id: string
  window_minutes?: number
  checklist_items?: ChecklistItem[]
  notes?: string | null
}

export interface HandoverListResponse {
  handoffs: HandoverResponse[]
  total: number
  skip: number
  limit: number
}

export interface ChecklistSummary {
  items: ChecklistItem[]
  total: number
  critical_count: number
  warning_count: number
}

export interface ChecklistPreviewParams {
  device_id: string
}

export const handoverApi = {
  /** List all handover records with optional filters. */
  list: (params?: {
    device_id?: string
    status?: HandoverStatus
    user_id?: string
    skip?: number
    limit?: number
  }) =>
    api.get<HandoverListResponse>('/dual-auth/handover/', { params }).then((r) => r.data),

  /** Get a single handover record by ID. */
  get: (id: string) =>
    api.get<HandoverResponse>(`/dual-auth/handover/${id}`).then((r) => r.data),

  /** Initiate a new shift handover. */
  initiate: (payload: HandoverInitiatePayload) =>
    api
      .post<HandoverResponse>('/dual-auth/handover', payload)
      .then((r) => r.data),

  /** Record one party's signature. */
  sign: (handoverId: string, role: 'outgoing' | 'incoming') =>
    api
      .patch<HandoverResponse>(`/dual-auth/handover/${handoverId}`, { status: role })
      .then((r) => r.data),

  /** Submit the handover checklist (moves to COMPLETED if both signed). */
  completeChecklist: (
    handoverId: string,
    checklistItems: ChecklistItem[],
  ) =>
    api
      .post<HandoverResponse>(
        `/dual-auth/handover/${handoverId}/complete-checklist`,
        { checklist_items: checklistItems },
      )
      .then((r) => r.data),

  /** Cancel an open handover (admin only). */
  cancel: (handoverId: string, reason: string) =>
    api
      .post(`/dual-auth/handover/${handoverId}/cancel`, { reason })
      .then((r) => r.data),

  /** Preview the checklist snapshot for a device (before initiating). */
  checklistPreview: (deviceId: string) =>
    api
      .get<ChecklistSummary>('/dual-auth/handover/checklist-preview', {
        params: { device_id: deviceId },
      })
      .then((r) => r.data),
}

export { BASE_URL }
