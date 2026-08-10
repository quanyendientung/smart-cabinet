import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Search, ChevronDown, ChevronUp, RefreshCw, AlertCircle } from 'lucide-react'
import { auditApi, extractApiError, type AuditEvent } from '../../lib/api'

const severityColors: Record<string, string> = {
  debug: 'bg-slate-100 text-slate-800',
  info: 'bg-blue-100 text-blue-800',
  warning: 'bg-amber-100 text-amber-800',
  error: 'bg-red-100 text-red-800',
  critical: 'bg-red-600 text-white',
}

// Map backend event_type prefix to the filter groups the UI expects
const EVENT_TYPE_GROUPS: Record<string, string[]> = {
  AUTH: ['AUTH_LOGIN_SUCCESS', 'AUTH_LOGIN_FAILURE', 'AUTH_LOGOUT', 'AUTH_MFA_SUCCESS', 'AUTH_MFA_FAILURE'],
  DISPENSE: ['DISPENSE_INITIATED', 'DISPENSE_COMPLETED', 'DISPENSE_FAILED', 'DISPENSE_CANCELLED', 'DISPENSE_PARTIAL'],
  ORDER: ['ORDER_CREATED', 'ORDER_UPDATED', 'ORDER_VERIFIED', 'ORDER_DISPENSED', 'ORDER_CANCELLED'],
  USER: ['USER_CREATED', 'USER_UPDATED', 'USER_DELETED', 'USER_LOGIN', 'USER_LOGOUT'],
  DEVICE: ['DEVICE_REGISTERED', 'DEVICE_ONLINE', 'DEVICE_OFFLINE', 'DEVICE_HEARTBEAT', 'DEVICE_UNLOCK', 'device.registered', 'device.heartbeat', 'device.unlock'],
  INVENTORY: ['INVENTORY_LOW_STOCK', 'INVENTORY_ADJUSTMENT', 'INVENTORY_EXPIRED', 'INVENTORY_REORDER'],
  AUDIT: ['audit.uploaded', 'audit.batch_uploaded'],
}

const DATE_RANGE_DEFAULTS: Record<string, { start?: string; end?: string }> = {
  today: {},
  yesterday: { start: _daysAgo(1), end: _daysAgo(0) },
  week: { start: _daysAgo(7), end: _daysAgo(0) },
  month: { start: _daysAgo(30), end: _daysAgo(0) },
}

function _daysAgo(n: number): string {
  const d = new Date()
  d.setDate(d.getDate() - n)
  return d.toISOString().split('T')[0]
}

function formatTs(iso: string): string {
  try {
    return new Date(iso).toLocaleString()
  } catch {
    return iso
  }
}

function groupEventType(eventType: string): string {
  for (const [group, types] of Object.entries(EVENT_TYPE_GROUPS)) {
    if (types.some((t) => eventType.includes(t))) return group
  }
  return eventType.split('_')[0].toUpperCase()
}

export const AuditLogsPage: React.FC = () => {
  const [searchTerm, setSearchTerm] = useState('')
  const [severityFilter, setSeverityFilter] = useState('all')
  const [eventTypeFilter, setEventTypeFilter] = useState('all')
  const [expandedRow, setExpandedRow] = useState<string | null>(null)
  const [dateRange, setDateRange] = useState('today')

  const dateParams = DATE_RANGE_DEFAULTS[dateRange] ?? {}

  const { data: events, isLoading, error, refetch } = useQuery({
    queryKey: ['audit-events', dateParams],
    queryFn: () =>
      auditApi.list({
        start_date: dateParams.start,
        end_date: dateParams.end,
        limit: 200,
      }),
  })

  const filteredEvents: AuditEvent[] = (events ?? []).filter((evt: AuditEvent) => {
    const combined = `${evt.event_type} ${evt.user_id ?? ''} ${evt.ip_address ?? ''} ${JSON.stringify(evt.details)}`
    const matchesSearch =
      searchTerm === '' ||
      combined.toLowerCase().includes(searchTerm.toLowerCase())
    const matchesSeverity =
      severityFilter === 'all' || evt.severity.toLowerCase() === severityFilter
    const matchesEventType =
      eventTypeFilter === 'all' ||
      groupEventType(evt.event_type) === eventTypeFilter
    return matchesSearch && matchesSeverity && matchesEventType
  })

  const apiError = error ? extractApiError(error, 'Failed to load audit events') : null

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Audit Logs</h2>
          <p className="text-slate-500 mt-1">
            HIPAA-compliant audit trail — admin only
            {events && (
              <span className="ml-2 text-xs bg-slate-100 px-2 py-0.5 rounded">
                {events.length} rows returned (server cap)
              </span>
            )}
          </p>
        </div>
        <button
          className="btn-secondary flex items-center gap-2"
          onClick={() => refetch()}
        >
          <RefreshCw className="w-4 h-4" />
          Refresh
        </button>
      </div>

      {/* Error banner */}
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
              placeholder="Search by event type, user, or IP..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="input pl-10"
            />
          </div>
          <select
            value={dateRange}
            onChange={(e) => setDateRange(e.target.value)}
            className="input w-full md:w-40"
          >
            <option value="today">Today</option>
            <option value="yesterday">Yesterday</option>
            <option value="week">Last 7 days</option>
            <option value="month">Last 30 days</option>
          </select>
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="input w-full md:w-36"
          >
            <option value="all">All Severity</option>
            <option value="debug">Debug</option>
            <option value="info">Info</option>
            <option value="warning">Warning</option>
            <option value="error">Error</option>
            <option value="critical">Critical</option>
          </select>
          <select
            value={eventTypeFilter}
            onChange={(e) => setEventTypeFilter(e.target.value)}
            className="input w-full md:w-48"
          >
            <option value="all">All Events</option>
            <option value="AUTH">Authentication</option>
            <option value="DISPENSE">Dispense</option>
            <option value="ORDER">Orders</option>
            <option value="USER">User</option>
            <option value="DEVICE">Device</option>
            <option value="INVENTORY">Inventory</option>
            <option value="AUDIT">Audit</option>
          </select>
        </div>
      </div>

      {/* Logs Table */}
      <div className="card overflow-hidden">
        <table className="data-table">
          <thead>
            <tr>
              <th>Timestamp</th>
              <th>Severity</th>
              <th>Event Type</th>
              <th>User</th>
              <th>IP Address</th>
              <th>Device</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {isLoading && (
              <tr>
                <td colSpan={7} className="p-8 text-center text-slate-400">
                  Loading audit events...
                </td>
              </tr>
            )}
            {!isLoading && filteredEvents.length === 0 && (
              <tr>
                <td colSpan={7} className="p-12 text-center text-slate-500">
                  No audit events found matching your criteria
                </td>
              </tr>
            )}
            {filteredEvents.map((evt: AuditEvent) => (
              <React.Fragment key={evt.id}>
                <tr
                  className="cursor-pointer"
                  onClick={() =>
                    setExpandedRow(expandedRow === evt.id ? null : evt.id)
                  }
                >
                  <td className="font-mono text-sm whitespace-nowrap">
                    {formatTs(evt.timestamp)}
                  </td>
                  <td>
                    <span
                      className={`badge ${severityColors[evt.severity.toLowerCase()] ?? 'bg-slate-100 text-slate-800'}`}
                    >
                      {evt.severity.toLowerCase()}
                    </span>
                  </td>
                  <td className="font-mono text-sm">{evt.event_type}</td>
                  <td className="text-sm">{evt.user_id ?? <span className="text-slate-400">system</span>}</td>
                  <td className="font-mono text-sm text-slate-500">
                    {evt.ip_address ?? '-'}
                  </td>
                  <td className="font-mono text-sm text-slate-500">
                    {evt.device_id
                      ? `${evt.device_id.slice(0, 8)}...`
                      : '-'}
                  </td>
                  <td>
                    <button className="p-1 text-slate-400 hover:text-slate-600">
                      {expandedRow === evt.id ? (
                        <ChevronUp className="w-4 h-4" />
                      ) : (
                        <ChevronDown className="w-4 h-4" />
                      )}
                    </button>
                  </td>
                </tr>
                {expandedRow === evt.id && (
                  <tr>
                    <td colSpan={7} className="bg-slate-50 p-4">
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                        <div>
                          <p className="text-xs text-slate-500 uppercase">Device ID</p>
                          <p className="font-mono text-sm">{evt.device_id ?? 'N/A'}</p>
                        </div>
                        <div>
                          <p className="text-xs text-slate-500 uppercase">Session ID</p>
                          <p className="font-mono text-sm">{evt.session_id ?? 'N/A'}</p>
                        </div>
                        <div>
                          <p className="text-xs text-slate-500 uppercase">Event ID</p>
                          <p className="font-mono text-sm">{evt.event_id}</p>
                        </div>
                        <div>
                          <p className="text-xs text-slate-500 uppercase">Severity</p>
                          <p className="font-medium">{evt.severity}</p>
                        </div>
                        <div className="col-span-2 md:col-span-4">
                          <p className="text-xs text-slate-500 uppercase">Details</p>
                          <pre className="mt-1 p-2 bg-slate-100 rounded text-xs overflow-x-auto max-h-48">
                            {JSON.stringify(evt.details, null, 2)}
                          </pre>
                        </div>
                      </div>
                    </td>
                  </tr>
                )}
              </React.Fragment>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination info */}
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-500">
          Showing {filteredEvents.length} of {events?.length ?? 0} entries
          {events && events.length >= 200 && (
            <span className="ml-1 text-amber-600">(server cap reached)</span>
          )}
        </p>
      </div>
    </div>
  )
}
