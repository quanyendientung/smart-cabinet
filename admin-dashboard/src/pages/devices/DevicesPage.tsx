import React, { useState, useMemo } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Plus, Search, Cpu, Wifi, WifiOff, Settings, RefreshCw, AlertCircle } from 'lucide-react'
import { devicesApi, extractApiError, type DeviceBrief } from '../../lib/api'

const STATUS_COLORS: Record<string, string> = {
  active: 'bg-emerald-100 text-emerald-800',
  online: 'bg-emerald-100 text-emerald-800',
  offline: 'bg-slate-100 text-slate-800',
  maintenance: 'bg-amber-100 text-amber-800',
  pending: 'bg-slate-100 text-slate-800',
  error: 'bg-red-100 text-red-800',
}

function timeAgo(iso: string | null): string {
  if (!iso) return 'never'
  try {
    const diff = Date.now() - new Date(iso).getTime()
    const mins = Math.floor(diff / 60000)
    if (mins < 1) return 'just now'
    if (mins < 60) return `${mins}m ago`
    const hrs = Math.floor(mins / 60)
    if (hrs < 24) return `${hrs}h ago`
    return `${Math.floor(hrs / 24)}d ago`
  } catch {
    return iso
  }
}

export const DevicesPage: React.FC = () => {
  const [searchTerm, setSearchTerm] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')

  const { data: devices, isLoading, error, refetch } = useQuery({
    queryKey: ['devices-list'],
    queryFn: () => devicesApi.list(),
  })

  const filteredDevices: DeviceBrief[] = useMemo(() => {
    return (devices ?? []).filter((d: DeviceBrief) => {
      const term = searchTerm.toLowerCase()
      const matchesSearch =
        !term ||
        (d.device_name ?? '').toLowerCase().includes(term) ||
        (d.location ?? '').toLowerCase().includes(term) ||
        (d.department ?? '').toLowerCase().includes(term) ||
        d.id.toLowerCase().includes(term)
      const matchesFilter =
        statusFilter === 'all' ||
        d.status === statusFilter ||
        (statusFilter === 'online' && d.is_online)
      return matchesSearch && matchesFilter
    })
  }, [devices, searchTerm, statusFilter])

  const apiError = error ? extractApiError(error, 'Failed to load devices') : null

  const allDevices: DeviceBrief[] = devices ?? []
  const onlineCount = allDevices.filter((d) => d.is_online || d.status === 'active').length
  const offlineCount = allDevices.filter((d) => !d.is_online && d.status === 'offline').length
  const maintenanceCount = allDevices.filter((d) => d.status === 'maintenance').length

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Device Management</h2>
          <p className="text-slate-500 mt-1">Monitor and manage smart cabinet devices</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            className="btn-secondary flex items-center gap-2"
            onClick={() => refetch()}
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
          <button className="btn-primary flex items-center gap-2">
            <Plus className="w-5 h-5" />
            Register Device
          </button>
        </div>
      </div>

      {apiError && (
        <div className="flex items-center gap-3 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
          <AlertCircle className="w-5 h-5 shrink-0" />
          <span>{apiError.message}</span>
        </div>
      )}

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-blue-100 text-blue-600 rounded-xl"><Cpu className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Total Devices</p>
              <p className="text-2xl font-bold">{isLoading ? '…' : allDevices.length}</p>
            </div>
          </div>
        </div>
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-emerald-100 text-emerald-600 rounded-xl"><Wifi className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Online</p>
              <p className="text-2xl font-bold">{isLoading ? '…' : onlineCount}</p>
            </div>
          </div>
        </div>
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-slate-100 text-slate-600 rounded-xl"><WifiOff className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Offline</p>
              <p className="text-2xl font-bold">{isLoading ? '…' : offlineCount}</p>
            </div>
          </div>
        </div>
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-amber-100 text-amber-600 rounded-xl"><Settings className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Maintenance</p>
              <p className="text-2xl font-bold">{isLoading ? '…' : maintenanceCount}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col md:flex-row gap-4">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input
              type="text"
              placeholder="Search by device name, location, or ID..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="input pl-10"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="input w-full md:w-40"
          >
            <option value="all">All Status</option>
            <option value="active">Active</option>
            <option value="online">Online</option>
            <option value="offline">Offline</option>
            <option value="maintenance">Maintenance</option>
          </select>
        </div>
      </div>

      {/* Devices Grid */}
      {isLoading && (
        <div className="card p-12 text-center text-slate-400">Loading devices...</div>
      )}
      {!isLoading && filteredDevices.length === 0 && (
        <div className="card p-12 text-center text-slate-500">No devices found</div>
      )}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {filteredDevices.map((device: DeviceBrief) => (
          <Link
            key={device.id}
            to={`/devices/${device.id}`}
            className="card p-6 hover:shadow-md transition-shadow"
          >
            <div className="flex items-start justify-between mb-4">
              <div className="flex items-center gap-4">
                <div
                  className={`p-3 rounded-xl ${
                    device.is_online || device.status === 'active'
                      ? 'bg-emerald-100 text-emerald-600'
                      : device.status === 'offline'
                      ? 'bg-slate-100 text-slate-600'
                      : 'bg-amber-100 text-amber-600'
                  }`}
                >
                  <Cpu className="w-6 h-6" />
                </div>
                <div>
                  <p className="font-mono text-sm text-blue-600">{device.id.slice(0, 18)}…</p>
                  <h3 className="text-lg font-semibold text-slate-900">{device.device_name}</h3>
                  <p className="text-sm text-slate-500">{device.device_type}</p>
                </div>
              </div>
              <span
                className={`badge ${STATUS_COLORS[device.status] ?? 'bg-slate-100 text-slate-800'}`}
              >
                {device.status}
              </span>
            </div>
            <div className="space-y-2 text-sm text-slate-600">
              <div className="flex justify-between">
                <span>Location</span>
                <span className="font-medium text-slate-900">{device.location ?? '-'}</span>
              </div>
              <div className="flex justify-between">
                <span>Department</span>
                <span className="font-medium text-slate-900">{device.department ?? '-'}</span>
              </div>
              <div className="flex justify-between">
                <span>Firmware</span>
                <span className="font-mono text-slate-900">{device.firmware_version ?? '-'}</span>
              </div>
              <div className="flex justify-between">
                <span>Last Heartbeat</span>
                <span className="font-medium text-slate-900">
                  {timeAgo(device.last_heartbeat)}
                </span>
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  )
}
