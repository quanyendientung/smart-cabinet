import React, { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Bell,
  Check,
  X,
  RefreshCw,
  Search,
  Filter,
  AlertCircle,
  Settings as SettingsIcon,
} from 'lucide-react'
import {
  notificationsApi,
  extractApiError,
  type Notification,
} from '../../lib/api'

const CATEGORY_LABEL: Record<string, string> = {
  low_stock: 'Low stock',
  expiring: 'Expiring',
  dispense: 'Dispense',
  device_offline: 'Device offline',
  override: 'Emergency override',
  security: 'Security',
  system: 'System',
}

const SEVERITY_BADGE: Record<string, string> = {
  info: 'bg-blue-100 text-blue-800',
  warning: 'bg-amber-100 text-amber-800',
  error: 'bg-red-100 text-red-800',
  critical: 'bg-red-600 text-white',
}

const CATEGORY_DOT: Record<string, string> = {
  low_stock: 'bg-amber-500',
  expiring: 'bg-orange-500',
  dispense: 'bg-blue-500',
  device_offline: 'bg-red-500',
  override: 'bg-red-600',
  security: 'bg-red-700',
  system: 'bg-slate-500',
}

function formatTs(iso: string): string {
  try {
    return new Date(iso).toLocaleString()
  } catch {
    return iso
  }
}

const CATEGORY_OPTIONS = [
  'all',
  'low_stock',
  'expiring',
  'dispense',
  'device_offline',
  'override',
  'security',
  'system',
]

export const NotificationsPage: React.FC = () => {
  const navigate = useNavigate()
  const qc = useQueryClient()
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('all')
  const [severity, setSeverity] = useState('all')
  const [unreadOnly, setUnreadOnly] = useState(false)

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['notifications', unreadOnly],
    queryFn: () =>
      notificationsApi.list({
        limit: 200,
        unread_only: unreadOnly,
        include_dismissed: false,
      }),
  })

  const dismiss = useMutation({
    mutationFn: (id: string) => notificationsApi.dismiss(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notifications'] }),
  })
  const markRead = useMutation({
    mutationFn: (id: string) => notificationsApi.markRead(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notifications'] }),
  })
  const markAllRead = useMutation({
    mutationFn: () => notificationsApi.markAllRead(),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notifications'] }),
  })

  const rows: Notification[] = useMemo(() => {
    const list = data?.notifications ?? []
    return list.filter((n) => {
      if (category !== 'all' && n.category !== category) return false
      if (severity !== 'all' && n.severity !== severity) return false
      if (search) {
        const hay = `${n.title} ${n.message} ${n.category}`.toLowerCase()
        if (!hay.includes(search.toLowerCase())) return false
      }
      return true
    })
  }, [data, search, category, severity])

  const apiError = error ? extractApiError(error, 'Failed to load notifications') : null
  const unreadCount = data?.unread_count ?? 0

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
            <Bell className="w-6 h-6" />
            Notifications
          </h2>
          <p className="text-slate-500 mt-1">
            {unreadCount > 0 ? (
              <span className="text-amber-600">{unreadCount} unread</span>
            ) : (
              <span className="text-slate-400">All caught up</span>
            )}
            {data && (
              <span className="ml-2 text-xs bg-slate-100 px-2 py-0.5 rounded">
                {data.total} total
              </span>
            )}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {unreadCount > 0 && (
            <button
              onClick={() => markAllRead.mutate()}
              className="btn-secondary flex items-center gap-2"
              disabled={markAllRead.isPending}
            >
              <Check className="w-4 h-4" />
              Mark all read
            </button>
          )}
          <button
            onClick={() => refetch()}
            className="btn-secondary flex items-center gap-2"
          >
            <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <button
            onClick={() => navigate('/settings')}
            className="btn-secondary flex items-center gap-2"
            title="Manage notification subscriptions"
          >
            <SettingsIcon className="w-4 h-4" />
            Settings
          </button>
        </div>
      </div>

      {apiError && (
        <div className="flex items-center gap-3 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
          <AlertCircle className="w-5 h-5 shrink-0" />
          <span>{apiError.message}</span>
        </div>
      )}

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col md:flex-row gap-4 flex-wrap">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input
              type="text"
              placeholder="Search notifications..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="input pl-10"
            />
          </div>
          <div className="flex items-center gap-2">
            <Filter className="w-4 h-4 text-slate-400" />
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="input w-full md:w-48"
            >
              {CATEGORY_OPTIONS.map((c) => (
                <option key={c} value={c}>
                  {c === 'all' ? 'All categories' : CATEGORY_LABEL[c] ?? c}
                </option>
              ))}
            </select>
            <select
              value={severity}
              onChange={(e) => setSeverity(e.target.value)}
              className="input w-full md:w-36"
            >
              <option value="all">All severity</option>
              <option value="info">Info</option>
              <option value="warning">Warning</option>
              <option value="error">Error</option>
              <option value="critical">Critical</option>
            </select>
            <label className="flex items-center gap-2 text-sm text-slate-600 ml-2">
              <input
                type="checkbox"
                checked={unreadOnly}
                onChange={(e) => setUnreadOnly(e.target.checked)}
                className="rounded border-slate-300"
              />
              Unread only
            </label>
          </div>
        </div>
      </div>

      {/* List */}
      <div className="card overflow-hidden">
        {isLoading && rows.length === 0 && (
          <div className="p-12 text-center text-slate-400">Loading notifications…</div>
        )}
        {!isLoading && rows.length === 0 && (
          <div className="p-12 text-center text-slate-500">
            No notifications match your filters.
          </div>
        )}
        {rows.map((n) => {
          const dot = CATEGORY_DOT[n.category] ?? 'bg-slate-400'
          const sevClass = SEVERITY_BADGE[n.severity] ?? 'bg-slate-100 text-slate-800'
          return (
            <div
              key={n.id}
              className={`flex items-start gap-4 px-4 py-3 border-b border-slate-100 hover:bg-slate-50 ${
                n.is_read ? '' : 'bg-blue-50/40'
              }`}
            >
              <span className={`mt-2 w-2.5 h-2.5 rounded-full shrink-0 ${dot}`} />
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <p className="text-sm font-medium text-slate-900">{n.title}</p>
                  <span className={`badge text-[10px] ${sevClass}`}>
                    {n.severity}
                  </span>
                  <span className="text-[10px] uppercase tracking-wide text-slate-500">
                    {CATEGORY_LABEL[n.category] ?? n.category}
                  </span>
                  {!n.is_read && (
                    <span className="badge text-[10px] bg-blue-100 text-blue-700">
                      unread
                    </span>
                  )}
                </div>
                <p className="text-sm text-slate-700 mt-1 break-words">{n.message}</p>
                <p className="text-xs text-slate-400 mt-1">
                  {formatTs(n.created_at)}
                  {n.target_role ? ` · target: ${n.target_role}` : ''}
                </p>
                {n.action_url && (
                  <button
                    onClick={async () => {
                      if (!n.is_read) await markRead.mutateAsync(n.id)
                      navigate(n.action_url!)
                    }}
                    className="text-xs text-blue-600 hover:underline mt-1"
                  >
                    Open related item →
                  </button>
                )}
              </div>
              <div className="flex flex-col gap-1 shrink-0">
                {!n.is_read && (
                  <button
                    onClick={() => markRead.mutate(n.id)}
                    title="Mark read"
                    className="p-1.5 text-slate-400 hover:text-blue-600 rounded"
                  >
                    <Check className="w-4 h-4" />
                  </button>
                )}
                <button
                  onClick={() => dismiss.mutate(n.id)}
                  title="Dismiss"
                  className="p-1.5 text-slate-400 hover:text-red-600 rounded"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}