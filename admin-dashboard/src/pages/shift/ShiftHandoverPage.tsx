/**
 * Shift Handover Page — Smart Cabinet Admin Dashboard
 *
 * Phase B / Step 2.
 *
 * Provides administrators with a full view of all shift handover records,
 * the ability to cancel open handovers, and a live compliance dashboard
 * showing handover statistics and compliance rates.
 *
 * Layout:
 *   ┌─ Header stats bar ────────────────────────────────────────┐
 *   │  Total | Active | Completed | Expired | Compliance %     │
 *   └──────────────────────────────────────────────────────────┘
 *   ┌─ Filters ────┐ ┌─ New Handover Modal ─────────────────┐
 *   │ Status       │ │ Device / Outgoing / Incoming / Notes  │
 *   │ Device       │ │ Window (minutes) / Submit             │
 *   │ Date range   │ └──────────────────────────────────────┘
 *   └──────────────┘
 *   ┌─ Handover Table ───────────────────────────────────────┐
 *   │ Session | Device | Outgoing | Incoming | Status | Δ  │
 *   └───────────────────────────────────────────────────────┘
 */

import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  ClipboardCheck,
  Plus,
  Search,
  Filter,
  X,
  RefreshCw,
  AlertCircle,
  CheckCircle2,
  Clock,
  XCircle,
  ShieldAlert,
  ChevronDown,
  ChevronUp,
} from 'lucide-react'
import {
  handoverApi,
  devicesApi,
  usersApi,
  extractApiError,
  type HandoverResponse,
  type HandoverStatus,
} from '../../lib/api'

// ── Status configuration ────────────────────────────────────────────────────

const STATUS_CONFIG: Record<
  HandoverStatus,
  { label: string; color: string; icon: React.ReactNode }
> = {
  pending: {
    label: 'Pending',
    color: 'bg-slate-100 text-slate-800',
    icon: <Clock className="w-4 h-4" />,
  },
  outgoing_signed: {
    label: 'Outgoing Signed',
    color: 'bg-blue-100 text-blue-800',
    icon: <Clock className="w-4 h-4" />,
  },
  incoming_signed: {
    label: 'Incoming Signed',
    color: 'bg-indigo-100 text-indigo-800',
    icon: <Clock className="w-4 h-4" />,
  },
  completed: {
    label: 'Completed',
    color: 'bg-emerald-100 text-emerald-800',
    icon: <CheckCircle2 className="w-4 h-4" />,
  },
  cancelled: {
    label: 'Cancelled',
    color: 'bg-amber-100 text-amber-800',
    icon: <XCircle className="w-4 h-4" />,
  },
  expired: {
    label: 'Expired',
    color: 'bg-red-100 text-red-800',
    icon: <AlertCircle className="w-4 h-4" />,
  },
}

// ── Helpers ──────────────────────────────────────────────────────────────────

function formatTs(iso: string | null): string {
  if (!iso) return '—'
  try {
    return new Date(iso).toLocaleString()
  } catch {
    return iso
  }
}

function timeRemaining(iso: string | null): string {
  if (!iso) return '—'
  const remaining = new Date(iso).getTime() - Date.now()
  if (remaining <= 0) return 'Expired'
  const mins = Math.floor(remaining / 60_000)
  const secs = Math.floor((remaining % 60_000) / 1000)
  return `${mins}m ${secs}s`
}

// ── Initiate Modal ───────────────────────────────────────────────────────────

interface InitiateModalProps {
  onClose: () => void
}

const InitiateModal: React.FC<InitiateModalProps> = ({ onClose }) => {
  const qc = useQueryClient()
  const [deviceId, setDeviceId] = useState('')
  const [outgoingId, setOutgoingId] = useState('')
  const [incomingId, setIncomingId] = useState('')
  const [windowMinutes, setWindowMinutes] = useState(15)
  const [notes, setNotes] = useState('')

  const { data: devices } = useQuery({
    queryKey: ['devices-list'],
    queryFn: () => devicesApi.list({ status: 'active' }),
    staleTime: 60_000,
  })

  const { data: users } = useQuery({
    queryKey: ['users-list'],
    queryFn: () => usersApi.list({ limit: 200 }),
    staleTime: 60_000,
  })

  const initiateMutation = useMutation({
    mutationFn: () =>
      handoverApi.initiate({
        device_id: deviceId,
        outgoing_user_id: outgoingId,
        incoming_user_id: incomingId,
        window_minutes: windowMinutes,
        notes: notes || undefined,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['handover-list'] })
      onClose()
    },
  })

  const canSubmit = deviceId && outgoingId && incomingId && outgoingId !== incomingId

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg mx-4 animate-fade-in">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-slate-200">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-blue-100 rounded-xl flex items-center justify-center">
              <ClipboardCheck className="w-5 h-5 text-blue-600" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-slate-900">
                Initiate Shift Handover
              </h2>
              <p className="text-sm text-slate-500">
                Dual-signature end-of-shift accountability
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Form */}
        <div className="p-6 space-y-5">
          {/* Device */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              Cabinet Device <span className="text-red-500">*</span>
            </label>
            <select
              value={deviceId}
              onChange={(e) => setDeviceId(e.target.value)}
              className="w-full px-4 py-2.5 bg-white border border-slate-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm"
            >
              <option value="">Select device...</option>
              {devices?.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.device_name} — {d.location ?? d.department ?? 'Unknown location'}
                </option>
              ))}
            </select>
          </div>

          {/* Outgoing + Incoming */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1.5">
                Outgoing (leaving) <span className="text-red-500">*</span>
              </label>
              <select
                value={outgoingId}
                onChange={(e) => setOutgoingId(e.target.value)}
                className="w-full px-4 py-2.5 bg-white border border-slate-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm"
              >
                <option value="">Select...</option>
                {users?.users?.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name} ({u.role})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1.5">
                Incoming (arriving) <span className="text-red-500">*</span>
              </label>
              <select
                value={incomingId}
                onChange={(e) => setIncomingId(e.target.value)}
                className="w-full px-4 py-2.5 bg-white border border-slate-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm"
              >
                <option value="">Select...</option>
                {users?.users?.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name} ({u.role})
                  </option>
                ))}
              </select>
            </div>
          </div>

          {outgoingId && incomingId && outgoingId === incomingId && (
            <div className="flex items-center gap-2 text-sm text-red-600 bg-red-50 border border-red-200 rounded-xl p-3">
              <ShieldAlert className="w-4 h-4 flex-shrink-0" />
              Outgoing and incoming must be different people.
            </div>
          )}

          {/* Window */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              Signing Window (minutes)
            </label>
            <div className="flex gap-2">
              {[5, 10, 15, 30, 60].map((mins) => (
                <button
                  key={mins}
                  onClick={() => setWindowMinutes(mins)}
                  className={`px-3 py-1.5 text-sm rounded-lg border transition-colors ${
                    windowMinutes === mins
                      ? 'bg-blue-600 text-white border-blue-600'
                      : 'bg-white text-slate-700 border-slate-300 hover:border-blue-400'
                  }`}
                >
                  {mins}m
                </button>
              ))}
            </div>
          </div>

          {/* Notes */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              Notes (optional)
            </label>
            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Any handover notes, concerns, or flagged items..."
              rows={3}
              maxLength={1000}
              className="w-full px-4 py-2.5 bg-white border border-slate-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm resize-none"
            />
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 p-6 border-t border-slate-200">
          <button
            onClick={onClose}
            className="px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 rounded-lg transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={() => initiateMutation.mutate()}
            disabled={!canSubmit || initiateMutation.isPending}
            className="flex items-center gap-2 px-5 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {initiateMutation.isPending ? (
              <RefreshCw className="w-4 h-4 animate-spin" />
            ) : (
              <ClipboardCheck className="w-4 h-4" />
            )}
            {initiateMutation.isPending ? 'Initiating...' : 'Initiate Handover'}
          </button>
        </div>

        {initiateMutation.isError && (
          <div className="mx-6 mb-4 p-3 bg-red-50 border border-red-200 rounded-xl text-sm text-red-700">
            {extractApiError(initiateMutation.error).message}
          </div>
        )}
      </div>
    </div>
  )
}

// ── Main Page ────────────────────────────────────────────────────────────────

export const ShiftHandoverPage: React.FC = () => {
  const qc = useQueryClient()
  const [statusFilter, setStatusFilter] = useState<HandoverStatus | 'all'>('all')
  const [deviceFilter] = useState('')
  const [searchTerm, setSearchTerm] = useState('')
  const [expandedId, setExpandedId] = useState<string | null>(null)
  const [showInitiate, setShowInitiate] = useState(false)
  const [cancelModal, setCancelModal] = useState<{ id: string; sessionId: string } | null>(null)
  const [cancelReason, setCancelReason] = useState('')

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['handover-list', statusFilter, deviceFilter],
    queryFn: () =>
      handoverApi.list({
        status: statusFilter === 'all' ? undefined : statusFilter,
        device_id: deviceFilter || undefined,
        limit: 100,
      }),
  })

  const cancelMutation = useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) =>
      handoverApi.cancel(id, reason),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['handover-list'] })
      setCancelModal(null)
      setCancelReason('')
    },
  })

  const handoffs: HandoverResponse[] = data?.handoffs ?? []

  const stats = {
    total: handoffs.length,
    active: handoffs.filter((h) =>
      ['pending', 'outgoing_signed', 'incoming_signed'].includes(h.status)
    ).length,
    completed: handoffs.filter((h) => h.status === 'completed').length,
    expired: handoffs.filter((h) => h.status === 'expired').length,
    cancelled: handoffs.filter((h) => h.status === 'cancelled').length,
    compliance:
      handoffs.length > 0
        ? Math.round(
            (handoffs.filter((h) => h.status === 'completed').length / handoffs.length) * 100
          )
        : 100,
  }

  const filtered = handoffs.filter((h) => {
    if (searchTerm) {
      const q = searchTerm.toLowerCase()
      if (
        !h.session_id.toLowerCase().includes(q) &&
        !h.device_id.toLowerCase().includes(q)
      )
        return false
    }
    return true
  })

  return (
    <div className="p-6 space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Shift Handover</h2>
          <p className="text-sm text-slate-500">
            Dual-signature end-of-shift accountability across all cabinets
          </p>
        </div>
        <button
          onClick={() => setShowInitiate(true)}
          className="flex items-center gap-2 px-4 py-2.5 bg-blue-600 text-white text-sm font-medium rounded-xl hover:bg-blue-700 transition-colors"
        >
          <Plus className="w-4 h-4" />
          Initiate Handover
        </button>
      </div>

      {/* Stats bar */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        {[
          { label: 'Total', value: stats.total, color: 'text-slate-700' },
          { label: 'Active', value: stats.active, color: 'text-amber-600' },
          { label: 'Completed', value: stats.completed, color: 'text-emerald-600' },
          { label: 'Expired / Cancelled', value: stats.expired + stats.cancelled, color: 'text-red-600' },
          { label: 'Compliance', value: `${stats.compliance}%`, color: stats.compliance >= 90 ? 'text-emerald-600' : 'text-red-600' },
        ].map((stat) => (
          <div
            key={stat.label}
            className="bg-white border border-slate-200 rounded-xl p-4"
          >
            <p className="text-sm text-slate-500">{stat.label}</p>
            <p className={`text-2xl font-bold mt-1 ${stat.color}`}>{stat.value}</p>
          </div>
        ))}
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 items-center bg-white border border-slate-200 rounded-xl p-4">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <input
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search session ID, device..."
            className="w-full pl-10 pr-4 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          />
        </div>

        <div className="flex items-center gap-2">
          <Filter className="w-4 h-4 text-slate-400" />
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as HandoverStatus | 'all')}
            className="px-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500"
          >
            <option value="all">All Statuses</option>
            <option value="pending">Pending</option>
            <option value="outgoing_signed">Outgoing Signed</option>
            <option value="incoming_signed">Incoming Signed</option>
            <option value="completed">Completed</option>
            <option value="cancelled">Cancelled</option>
            <option value="expired">Expired</option>
          </select>
        </div>

        <button
          onClick={() => refetch()}
          className="flex items-center gap-2 px-3 py-2 text-sm text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
        >
          <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {/* Error state */}
      {error && (
        <div className="flex items-center gap-3 p-4 bg-red-50 border border-red-200 rounded-xl text-red-700">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <div>
            <p className="font-medium">Failed to load handover records</p>
            <p className="text-sm">{extractApiError(error).message}</p>
          </div>
        </div>
      )}

      {/* Table */}
      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
        {isLoading ? (
          <div className="flex items-center justify-center py-16 text-slate-400">
            <RefreshCw className="w-5 h-5 animate-spin mr-2" />
            Loading...
          </div>
        ) : filtered.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 text-slate-400">
            <ClipboardCheck className="w-10 h-10 mb-3" />
            <p className="font-medium">No handover records</p>
            <p className="text-sm mt-1">
              {searchTerm || statusFilter !== 'all'
                ? 'Try adjusting your filters'
                : 'No shift handovers have been recorded yet'}
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50">
                  <th className="text-left px-4 py-3 font-medium text-slate-600 whitespace-nowrap">
                    Session
                  </th>
                  <th className="text-left px-4 py-3 font-medium text-slate-600 whitespace-nowrap">
                    Device
                  </th>
                  <th className="text-left px-4 py-3 font-medium text-slate-600 whitespace-nowrap">
                    Outgoing
                  </th>
                  <th className="text-left px-4 py-3 font-medium text-slate-600 whitespace-nowrap">
                    Incoming
                  </th>
                  <th className="text-left px-4 py-3 font-medium text-slate-600 whitespace-nowrap">
                    Status
                  </th>
                  <th className="text-left px-4 py-3 font-medium text-slate-600 whitespace-nowrap">
                    Window Expires
                  </th>
                  <th className="text-right px-4 py-3 font-medium text-slate-600">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filtered.map((h) => {
                  const cfg = STATUS_CONFIG[h.status] ?? STATUS_CONFIG.pending
                  const isExpanded = expandedId === h.id
                  const isActive = ['pending', 'outgoing_signed', 'incoming_signed'].includes(
                    h.status
                  )
                  return (
                    <React.Fragment key={h.id}>
                      <tr className="hover:bg-slate-50 transition-colors">
                        <td className="px-4 py-3 font-mono text-xs text-slate-700">
                          {h.session_id}
                        </td>
                        <td className="px-4 py-3 text-slate-700">{h.device_id}</td>
                        <td className="px-4 py-3 text-slate-700">
                          {h.outgoing_user_id}
                          {h.outgoing_signed_at && (
                            <span className="ml-1 text-emerald-500">✓</span>
                          )}
                        </td>
                        <td className="px-4 py-3 text-slate-700">
                          {h.incoming_user_id}
                          {h.incoming_signed_at && (
                            <span className="ml-1 text-emerald-500">✓</span>
                          )}
                        </td>
                        <td className="px-4 py-3">
                          <span
                            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${cfg.color}`}
                          >
                            {cfg.icon}
                            {cfg.label}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-slate-500">
                          {isActive ? (
                            <span className="text-amber-600 font-medium">
                              {timeRemaining(h.window_expires_at)}
                            </span>
                          ) : (
                            <span className="text-slate-400">{formatTs(h.window_expires_at)}</span>
                          )}
                        </td>
                        <td className="px-4 py-3 text-right">
                          <div className="flex items-center justify-end gap-2">
                            {isActive && (
                              <button
                                onClick={() =>
                                  setCancelModal({ id: h.id, sessionId: h.session_id })
                                }
                                className="px-3 py-1.5 text-xs font-medium text-amber-700 bg-amber-50 hover:bg-amber-100 rounded-lg transition-colors"
                              >
                                Cancel
                              </button>
                            )}
                            <button
                              onClick={() =>
                                setExpandedId(isExpanded ? null : h.id)
                              }
                              className="flex items-center gap-1 px-3 py-1.5 text-xs text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
                            >
                              {isExpanded ? (
                                <>
                                  <ChevronUp className="w-3.5 h-3.5" />
                                  Collapse
                                </>
                              ) : (
                                <>
                                  <ChevronDown className="w-3.5 h-3.5" />
                                  Details
                                </>
                              )}
                            </button>
                          </div>
                        </td>
                      </tr>

                      {/* Expanded detail row */}
                      {isExpanded && (
                        <tr>
                          <td colSpan={7} className="bg-slate-50 px-6 py-4">
                            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                              <div>
                                <p className="text-slate-500 text-xs uppercase tracking-wide">Created</p>
                                <p className="font-medium text-slate-800">{formatTs(h.created_at)}</p>
                              </div>
                              <div>
                                <p className="text-slate-500 text-xs uppercase tracking-wide">
                                  Completed At
                                </p>
                                <p className="font-medium text-slate-800">
                                  {h.completed_at ? formatTs(h.completed_at) : '—'}
                                </p>
                              </div>
                              <div>
                                <p className="text-slate-500 text-xs uppercase tracking-wide">Checklist</p>
                                <p className="font-medium text-slate-800">
                                  {h.checklist_completed ? (
                                    <span className="text-emerald-600">Completed</span>
                                  ) : (
                                    <span className="text-amber-600">Pending</span>
                                  )}
                                  {h.checklist_items?.length > 0 && (
                                    <span className="ml-1 text-slate-400">
                                      ({h.checklist_items.length} items)
                                    </span>
                                  )}
                                </p>
                              </div>
                              <div>
                                <p className="text-slate-500 text-xs uppercase tracking-wide">Notes</p>
                                <p className="text-slate-800">
                                  {h.notes ? (
                                    <span className="italic">{h.notes}</span>
                                  ) : (
                                    <span className="text-slate-400">None</span>
                                  )}
                                </p>
                              </div>
                              {h.cancelled_at && (
                                <div className="col-span-2">
                                  <p className="text-slate-500 text-xs uppercase tracking-wide">
                                    Cancelled
                                  </p>
                                  <p className="font-medium text-red-700">
                                    {h.cancel_reason}
                                  </p>
                                </div>
                              )}
                            </div>

                            {/* Checklist items */}
                            {h.checklist_items && h.checklist_items.length > 0 && (
                              <div className="mt-4">
                                <p className="text-xs text-slate-500 uppercase tracking-wide mb-2">
                                  Checklist Items
                                </p>
                                <div className="space-y-1">
                                  {h.checklist_items.map((item, i) => (
                                    <div
                                      key={i}
                                      className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm ${
                                        item.severity === 'critical'
                                          ? 'bg-red-50 text-red-800 border border-red-200'
                                          : item.severity === 'warning'
                                          ? 'bg-amber-50 text-amber-800 border border-amber-200'
                                          : 'bg-slate-100 text-slate-700'
                                      }`}
                                    >
                                      <span
                                        className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${
                                          item.severity === 'critical'
                                            ? 'bg-red-500'
                                            : item.severity === 'warning'
                                            ? 'bg-amber-500'
                                            : 'bg-slate-400'
                                        }`}
                                      />
                                      <span className="font-medium text-xs uppercase">
                                        [{item.type}]
                                      </span>
                                      <span>{item.description}</span>
                                    </div>
                                  ))}
                                </div>
                              </div>
                            )}
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Initiate modal */}
      {showInitiate && <InitiateModal onClose={() => setShowInitiate(false)} />}

      {/* Cancel confirmation modal */}
      {cancelModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md mx-4 p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 bg-amber-100 rounded-xl flex items-center justify-center">
                <ShieldAlert className="w-5 h-5 text-amber-600" />
              </div>
              <div>
                <h3 className="font-semibold text-slate-900">Cancel Handover</h3>
                <p className="text-sm text-slate-500 font-mono">{cancelModal.sessionId}</p>
              </div>
            </div>

            <p className="text-sm text-slate-600 mb-4">
              This will immediately close the handover session. Both parties will need
              to start a new handover. The cabinet will remain locked.
            </p>

            <textarea
              value={cancelReason}
              onChange={(e) => setCancelReason(e.target.value)}
              placeholder="Reason for cancellation (required)..."
              rows={3}
              className="w-full px-4 py-2.5 border border-slate-300 rounded-xl text-sm focus:ring-2 focus:ring-amber-500 focus:border-amber-500 resize-none mb-4"
            />

            <div className="flex items-center justify-end gap-3">
              <button
                onClick={() => {
                  setCancelModal(null)
                  setCancelReason('')
                }}
                className="px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 rounded-lg transition-colors"
              >
                Keep Open
              </button>
              <button
                onClick={() =>
                  cancelMutation.mutate({ id: cancelModal.id, reason: cancelReason })
                }
                disabled={!cancelReason.trim() || cancelMutation.isPending}
                className="px-5 py-2 bg-amber-600 text-white text-sm font-medium rounded-lg hover:bg-amber-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                {cancelMutation.isPending ? 'Cancelling...' : 'Cancel Handover'}
              </button>
            </div>

            {cancelMutation.isError && (
              <p className="mt-3 text-sm text-red-600">
                {extractApiError(cancelMutation.error).message}
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
