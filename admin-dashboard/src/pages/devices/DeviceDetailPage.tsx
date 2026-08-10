import React, { useMemo } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, Cpu, Settings, RefreshCw, AlertCircle, CheckCircle2, XCircle } from 'lucide-react'
import { devicesApi, dispenseApi, extractApiError, type DeviceBrief, type DispenseEvent } from '../../lib/api'

const STATUS_BADGE: Record<string, { cls: string; label: string }> = {
  active:   { cls: 'badge-success',         label: 'Active'   },
  online:   { cls: 'badge-success',         label: 'Online'   },
  offline:  { cls: 'bg-slate-100 text-slate-800 badge', label: 'Offline'  },
  maintenance: { cls: 'badge-warning',      label: 'Maintenance' },
  pending:  { cls: 'bg-slate-100 text-slate-800 badge', label: 'Pending'  },
  error:    { cls: 'badge-danger',          label: 'Error'    },
}

function timeAgo(iso: string | null): string {
  if (!iso) return 'never'
  try {
    const diff = Date.now() - new Date(iso).getTime()
    const s = Math.floor(diff / 1000)
    if (s < 60) return `${s}s ago`
    const m = Math.floor(s / 60)
    if (m < 60) return `${m}m ago`
    const h = Math.floor(m / 60)
    if (h < 24) return `${h}h ago`
    return `${Math.floor(h / 24)}d ago`
  } catch {
    return iso
  }
}

// Group consecutive dispense events for sync-history display
type SyncBucket = { time: string; status: 'success' | 'partial' | 'failed'; records: number }
function buildSyncHistory(events: DispenseEvent[]): SyncBucket[] {
  if (!events.length) return []
  const buckets: SyncBucket[] = []
  // Group by 15-minute windows
  const map = new Map<number, DispenseEvent[]>()
  for (const e of events) {
    const ts = new Date(e.timestamp).getTime()
    const bucket = Math.floor(ts / (15 * 60_000))
    if (!map.has(bucket)) map.set(bucket, [])
    map.get(bucket)!.push(e)
  }
  const sorted = [...map.entries()].sort((a, b) => b[0] - a[0])
  for (const [, evts] of sorted.slice(0, 10)) {
    const success = evts.filter((e) => e.success).length
    const total = evts.length
    const pct = success / total
    buckets.push({
      time: timeAgo(evts[0].timestamp),
      status: pct === 1 ? 'success' : pct >= 0.5 ? 'partial' : 'failed',
      records: total,
    })
  }
  return buckets
}

export const DeviceDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  // Fetch device list so we can look up the current one
  const { data: devices = [], isLoading: devLoading, error: devError } = useQuery({
    queryKey: ['devices-list'],
    queryFn: () => devicesApi.list({}),
  })

  // Dispense events for this device (last 200)
  const { data: dispenseEvents, isLoading: dispLoading } = useQuery({
    queryKey: ['dispense-events', id],
    queryFn: () => dispenseApi.list({ device_id: id, limit: 200 }),
    enabled: !!id,
  })

  const device: DeviceBrief | undefined = useMemo(
    () => devices?.find((d) => d.id === id),
    [devices, id],
  )

  const syncHistory: SyncBucket[] = useMemo(
    () => buildSyncHistory(dispenseEvents ?? []),
    [dispenseEvents],
  )

  const devApiError = devError ? extractApiError(devError, 'Failed to load device') : null

  const statusKey = (device?.status ?? 'offline') as keyof typeof STATUS_BADGE
  const badge = STATUS_BADGE[statusKey] ?? STATUS_BADGE.offline

  return (
    <div className="space-y-6 animate-fade-in">
      {/* ── Header ── */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <button
            onClick={() => navigate('/devices')}
            className="p-2 text-slate-400 hover:text-slate-600 rounded-lg"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h2 className="text-2xl font-bold text-slate-900">Device Details</h2>
            {id && <p className="text-slate-500 font-mono text-sm">{id}</p>}
          </div>
        </div>
        <div className="flex items-center gap-3">
          <button className="btn-secondary flex items-center gap-2">
            <Settings className="w-4 h-4" />
            Configure
          </button>
          <button className="btn-primary flex items-center gap-2">
            <RefreshCw className="w-4 h-4" />
            Sync Now
          </button>
        </div>
      </div>

      {devApiError && (
        <div className="flex items-center gap-3 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
          <AlertCircle className="w-5 h-5 shrink-0" />
          <span>{devApiError.message}</span>
        </div>
      )}

      {devLoading && (
        <div className="card p-12 text-center text-slate-400">Loading device…</div>
      )}

      {!devLoading && !device && (
        <div className="card p-12 text-center text-slate-500">Device not found</div>
      )}

      {device && (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* ── Device info card ── */}
            <div className="lg:col-span-2 space-y-6">
              <div className="card p-6">
                <div className="flex items-start gap-6">
                  <div className={`p-4 rounded-2xl ${
                    device.is_online || device.status === 'active'
                      ? 'bg-emerald-100 text-emerald-600'
                      : 'bg-slate-100 text-slate-500'
                  }`}>
                    <Cpu className="w-10 h-10" />
                  </div>
                  <div className="flex-1">
                    <div className="flex items-center gap-3 flex-wrap">
                      <h3 className="text-xl font-bold">{device.device_name}</h3>
                      <span className={`badge ${badge.cls}`}>{badge.label}</span>
                    </div>
                    <p className="text-slate-500 mt-1">{device.device_type}</p>
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
                      <div>
                        <p className="text-sm text-slate-500">Firmware</p>
                        <p className="font-medium font-mono">{device.firmware_version ?? '-'}</p>
                      </div>
                      <div>
                        <p className="text-sm text-slate-500">Hardware</p>
                        <p className="font-medium font-mono">{device.hardware_version ?? '-'}</p>
                      </div>
                      <div>
                        <p className="text-sm text-slate-500">Last Heartbeat</p>
                        <p className="font-medium">{timeAgo(device.last_heartbeat)}</p>
                      </div>
                      <div>
                        <p className="text-sm text-slate-500">Location</p>
                        <p className="font-medium">{device.location ?? '-'}</p>
                      </div>
                      <div>
                        <p className="text-sm text-slate-500">Department</p>
                        <p className="font-medium">{device.department ?? '-'}</p>
                      </div>
                      <div>
                        <p className="text-sm text-slate-500">Capabilities</p>
                        <p className="font-medium text-sm">
                          {device.capabilities?.length
                            ? device.capabilities.join(', ')
                            : '-'}
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              {/* ── Sync History ── */}
              <div className="card p-6">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-semibold">Recent Dispense Activity</h3>
                  <span className="text-xs text-slate-400">
                    {dispLoading ? 'loading…' : `${dispenseEvents?.length ?? 0} events`}
                  </span>
                </div>
                {dispLoading && <p className="text-slate-400 text-sm">Loading events…</p>}
                {!dispLoading && syncHistory.length === 0 && (
                  <p className="text-slate-400 text-sm">No dispense events found for this device</p>
                )}
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Time</th>
                      <th>Status</th>
                      <th>Events</th>
                    </tr>
                  </thead>
                  <tbody>
                    {syncHistory.map((row, i) => (
                      <tr key={i}>
                        <td className="text-sm text-slate-600">{row.time}</td>
                        <td>
                          <span className={`badge ${
                            row.status === 'success' ? 'badge-success' :
                            row.status === 'partial'  ? 'badge-warning' : 'badge-danger'
                          }`}>
                            {row.status}
                          </span>
                        </td>
                        <td>{row.records}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* ── Right sidebar ── */}
            <div className="space-y-6">
              <div className="card p-6">
                <h3 className="text-lg font-semibold mb-4">Features</h3>
                <div className="space-y-3">
                  {device.capabilities?.map((cap) => (
                    <div key={cap} className="flex items-center justify-between">
                      <span className="text-slate-600 capitalize">{cap.replace(/_/g, ' ')}</span>
                      <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                    </div>
                  ))}
                  {(!device.capabilities || device.capabilities.length === 0) && (
                    <p className="text-sm text-slate-400">No capabilities recorded</p>
                  )}
                </div>
              </div>

              <div className="card p-6">
                <h3 className="text-lg font-semibold mb-4">Connection</h3>
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-slate-600">Status</span>
                    <div className="flex items-center gap-1.5">
                      <div className={`w-2 h-2 rounded-full ${
                        device.is_online || device.status === 'active'
                          ? 'bg-emerald-500 animate-pulse'
                          : 'bg-slate-400'
                      }`} />
                      <span className="text-sm font-medium">
                        {device.is_online || device.status === 'active' ? 'Online' : 'Offline'}
                      </span>
                    </div>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-600">Last Seen</span>
                    <span className="text-sm font-medium">{timeAgo(device.last_heartbeat)}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-600">Registered</span>
                    <span className="text-sm font-medium">
                      {device.is_registered ? 'Yes' : 'No'}
                    </span>
                  </div>
                </div>
              </div>

              <div className="card p-6">
                <h3 className="text-lg font-semibold mb-4">Recent Events</h3>
                <div className="space-y-3">
                  {(dispenseEvents ?? []).slice(0, 5).map((evt: DispenseEvent) => (
                    <div key={evt.id} className="flex items-start gap-2">
                      {evt.success
                        ? <CheckCircle2 className="w-4 h-4 text-emerald-500 mt-0.5 shrink-0" />
                        : <XCircle className="w-4 h-4 text-red-500 mt-0.5 shrink-0" />}
                      <div className="min-w-0">
                        <p className="text-sm font-medium truncate">
                          {evt.medication_code ?? 'Unknown'} ×{evt.quantity}
                        </p>
                        <p className="text-xs text-slate-400">{timeAgo(evt.timestamp)}</p>
                      </div>
                    </div>
                  ))}
                  {(!dispenseEvents || dispenseEvents.length === 0) && (
                    <p className="text-sm text-slate-400">No recent events</p>
                  )}
                </div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
