import React, { useState } from 'react'
import { Search, Filter, Download, ChevronDown, ChevronUp } from 'lucide-react'

const mockAuditLogs = [
  { id: '1', timestamp: '2026-07-31 14:30:15', eventType: 'AUTH_LOGIN_SUCCESS', severity: 'info', user: 'admin', ipAddress: '192.168.1.100', resourceType: 'session', resourceId: 'sess_abc123', details: { method: 'password', mfaUsed: true } },
  { id: '2', timestamp: '2026-07-31 14:25:42', eventType: 'DISPENSE_COMPLETED', severity: 'info', user: 'nurse1', ipAddress: '192.168.1.101', resourceType: 'dispense', resourceId: 'disp_xyz789', details: { orderId: 'ORD-2026-000012', medication: 'Metformin 500mg', quantity: 30 } },
  { id: '3', timestamp: '2026-07-31 14:20:33', eventType: 'ORDER_VERIFIED', severity: 'info', user: 'pharmacist1', ipAddress: '192.168.1.102', resourceType: 'order', resourceId: 'ord_uvw456', details: { orderId: 'ORD-2026-000015' } },
  { id: '4', timestamp: '2026-07-31 14:15:08', eventType: 'AUTH_LOGIN_FAILURE', severity: 'warning', user: 'unknown', ipAddress: '10.0.0.55', resourceType: 'session', resourceId: null, details: { reason: 'invalid_password' } },
  { id: '5', timestamp: '2026-07-31 14:10:22', eventType: 'INVENTORY_LOW_STOCK', severity: 'warning', user: 'system', ipAddress: null, resourceType: 'inventory', resourceId: 'inv_war001', details: { medication: 'Warfarin 5mg', quantity: 45, minimum: 50 } },
  { id: '6', timestamp: '2026-07-31 14:05:17', eventType: 'USER_UPDATED', severity: 'info', user: 'admin', ipAddress: '192.168.1.100', resourceType: 'user', resourceId: 'usr_123', details: { field: 'phone', previousValue: '+1-555-0103', newValue: '+1-555-0104' } },
  { id: '7', timestamp: '2026-07-31 13:55:44', eventType: 'DEVICE_ONLINE', severity: 'info', user: 'system', ipAddress: null, resourceType: 'device', resourceId: 'dev_001', details: { deviceSerial: 'SC-F3-001' } },
  { id: '8', timestamp: '2026-07-31 13:45:30', eventType: 'PATIENT_DATA_ACCESSED', severity: 'info', user: 'nurse2', ipAddress: '192.168.1.103', resourceType: 'patient', resourceId: 'pat_456', details: { patientId: 'PAT001234', accessType: 'view' } },
]

const severityColors = {
  debug: 'bg-slate-100 text-slate-800',
  info: 'bg-blue-100 text-blue-800',
  warning: 'bg-amber-100 text-amber-800',
  error: 'bg-red-100 text-red-800',
  critical: 'bg-red-600 text-white',
}

export const AuditLogsPage: React.FC = () => {
  const [searchTerm, setSearchTerm] = useState('')
  const [severityFilter, setSeverityFilter] = useState('all')
  const [eventTypeFilter, setEventTypeFilter] = useState('all')
  const [expandedRow, setExpandedRow] = useState<string | null>(null)
  const [dateRange, setDateRange] = useState('today')

  const filteredLogs = mockAuditLogs.filter((log) => {
    const matchesSearch = 
      log.user.toLowerCase().includes(searchTerm.toLowerCase()) ||
      log.eventType.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (log.resourceId && log.resourceId.toLowerCase().includes(searchTerm.toLowerCase()))
    const matchesSeverity = severityFilter === 'all' || log.severity === severityFilter
    const matchesEventType = eventTypeFilter === 'all' || log.eventType.includes(eventTypeFilter)
    return matchesSearch && matchesSeverity && matchesEventType
  })

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Audit Logs</h2>
          <p className="text-slate-500 mt-1">HIPAA-compliant audit trail for all system activities</p>
        </div>
        <button className="btn-secondary flex items-center gap-2">
          <Download className="w-4 h-4" />
          Export Logs
        </button>
      </div>

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col md:flex-row gap-4 flex-wrap">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input
              type="text"
              placeholder="Search by user, event type, or resource ID..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="input pl-10"
            />
          </div>
          <select value={dateRange} onChange={(e) => setDateRange(e.target.value)} className="input w-full md:w-40">
            <option value="today">Today</option>
            <option value="yesterday">Yesterday</option>
            <option value="week">Last 7 days</option>
            <option value="month">Last 30 days</option>
            <option value="custom">Custom range</option>
          </select>
          <select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)} className="input w-full md:w-36">
            <option value="all">All Severity</option>
            <option value="info">Info</option>
            <option value="warning">Warning</option>
            <option value="error">Error</option>
            <option value="critical">Critical</option>
          </select>
          <select value={eventTypeFilter} onChange={(e) => setEventTypeFilter(e.target.value)} className="input w-full md:w-48">
            <option value="all">All Events</option>
            <option value="AUTH">Authentication</option>
            <option value="DISPENSE">Dispense</option>
            <option value="ORDER">Orders</option>
            <option value="USER">User</option>
            <option value="DEVICE">Device</option>
            <option value="INVENTORY">Inventory</option>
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
              <th>Resource</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {filteredLogs.map((log) => (
              <React.Fragment key={log.id}>
                <tr className="cursor-pointer" onClick={() => setExpandedRow(expandedRow === log.id ? null : log.id)}>
                  <td className="font-mono text-sm">{log.timestamp}</td>
                  <td>
                    <span className={`badge ${severityColors[log.severity as keyof typeof severityColors]}`}>
                      {log.severity}
                    </span>
                  </td>
                  <td className="font-mono text-sm">{log.eventType}</td>
                  <td>{log.user}</td>
                  <td className="font-mono text-sm text-slate-500">{log.ipAddress || '-'}</td>
                  <td className="font-mono text-sm">
                    {log.resourceType}:{log.resourceId?.slice(0, 8) || '-'}...
                  </td>
                  <td>
                    <button className="p-1 text-slate-400 hover:text-slate-600">
                      {expandedRow === log.id ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                    </button>
                  </td>
                </tr>
                {expandedRow === log.id && (
                  <tr>
                    <td colSpan={7} className="bg-slate-50 p-4">
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                        <div>
                          <p className="text-xs text-slate-500 uppercase">Resource Type</p>
                          <p className="font-medium">{log.resourceType}</p>
                        </div>
                        <div>
                          <p className="text-xs text-slate-500 uppercase">Resource ID</p>
                          <p className="font-mono text-sm">{log.resourceId || 'N/A'}</p>
                        </div>
                        <div className="col-span-2">
                          <p className="text-xs text-slate-500 uppercase">Details</p>
                          <pre className="mt-1 p-2 bg-slate-100 rounded text-xs overflow-x-auto">
                            {JSON.stringify(log.details, null, 2)}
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

        {filteredLogs.length === 0 && (
          <div className="p-12 text-center">
            <p className="text-slate-500">No audit logs found matching your criteria</p>
          </div>
        )}
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-500">Showing {filteredLogs.length} of {mockAuditLogs.length} entries</p>
        <div className="flex items-center gap-2">
          <button className="btn-secondary px-3 py-1.5" disabled>Previous</button>
          <button className="px-3 py-1.5 bg-blue-600 text-white rounded-lg text-sm font-medium">1</button>
          <button className="btn-secondary px-3 py-1.5" disabled>Next</button>
        </div>
      </div>
    </div>
  )
}
