import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { Plus, Search, Cpu, Wifi, WifiOff, Settings, RefreshCw } from 'lucide-react'

const mockDevices = [
  { id: '1', serial: 'SC-F3-001', type: 'Smart Cabinet', model: 'SmartCabinet Pro 5000', location: 'Floor 3 - Medical-Surgical', status: 'online', lastSync: '2 min ago', drawers: 24 },
  { id: '2', serial: 'SC-ICU-001', type: 'Smart Cabinet', model: 'SmartCabinet Pro 5000 ICU', location: 'ICU', status: 'online', lastSync: '5 min ago', drawers: 48 },
  { id: '3', serial: 'SC-ER-001', type: 'Smart Cabinet', model: 'SmartCabinet Pro 3000', location: 'Emergency Room', status: 'offline', lastSync: '2 hours ago', drawers: 16 },
  { id: '4', serial: 'DM-PHAR-001', type: 'Dispensing Machine', model: 'AutoDispense 2000', location: 'Pharmacy', status: 'online', lastSync: '1 min ago', drawers: 64 },
  { id: '5', serial: 'SC-F4-001', type: 'Smart Cabinet', model: 'SmartCabinet Pro 5000', location: 'Floor 4', status: 'maintenance', lastSync: '1 day ago', drawers: 24 },
]

export const DevicesPage: React.FC = () => {
  const [searchTerm, setSearchTerm] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')

  const filteredDevices = mockDevices.filter((device) => {
    const matchesSearch = device.serial.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         device.location.toLowerCase().includes(searchTerm.toLowerCase())
    const matchesFilter = statusFilter === 'all' || device.status === statusFilter
    return matchesSearch && matchesFilter
  })

  const statusColors = {
    online: 'bg-emerald-100 text-emerald-800',
    offline: 'bg-slate-100 text-slate-800',
    maintenance: 'bg-amber-100 text-amber-800',
    error: 'bg-red-100 text-red-800',
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Device Management</h2>
          <p className="text-slate-500 mt-1">Monitor and manage smart cabinet devices</p>
        </div>
        <div className="flex items-center gap-3">
          <button className="btn-secondary flex items-center gap-2">
            <RefreshCw className="w-4 h-4" />
            Sync All
          </button>
          <button className="btn-primary flex items-center gap-2">
            <Plus className="w-5 h-5" />
            Register Device
          </button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-blue-100 text-blue-600 rounded-xl"><Cpu className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Total Devices</p>
              <p className="text-2xl font-bold">{mockDevices.length}</p>
            </div>
          </div>
        </div>
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-emerald-100 text-emerald-600 rounded-xl"><Wifi className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Online</p>
              <p className="text-2xl font-bold">{mockDevices.filter(d => d.status === 'online').length}</p>
            </div>
          </div>
        </div>
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-slate-100 text-slate-600 rounded-xl"><WifiOff className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Offline</p>
              <p className="text-2xl font-bold">{mockDevices.filter(d => d.status === 'offline').length}</p>
            </div>
          </div>
        </div>
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-amber-100 text-amber-600 rounded-xl"><Settings className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Maintenance</p>
              <p className="text-2xl font-bold">{mockDevices.filter(d => d.status === 'maintenance').length}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col md:flex-row gap-4">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input type="text" placeholder="Search by serial number or location..." value={searchTerm} onChange={(e) => setSearchTerm(e.target.value)} className="input pl-10" />
          </div>
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="input w-full md:w-40">
            <option value="all">All Status</option>
            <option value="online">Online</option>
            <option value="offline">Offline</option>
            <option value="maintenance">Maintenance</option>
          </select>
        </div>
      </div>

      {/* Devices Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {filteredDevices.map((device) => (
          <Link key={device.id} to={`/devices/${device.id}`} className="card p-6 hover:shadow-md transition-shadow">
            <div className="flex items-start justify-between mb-4">
              <div className="flex items-center gap-4">
                <div className={`p-3 rounded-xl ${device.status === 'online' ? 'bg-emerald-100 text-emerald-600' : device.status === 'offline' ? 'bg-slate-100 text-slate-600' : 'bg-amber-100 text-amber-600'}`}>
                  <Cpu className="w-6 h-6" />
                </div>
                <div>
                  <p className="font-mono text-sm text-blue-600">{device.serial}</p>
                  <h3 className="text-lg font-semibold text-slate-900">{device.model}</h3>
                </div>
              </div>
              <span className={`badge ${statusColors[device.status as keyof typeof statusColors]}`}>
                {device.status}
              </span>
            </div>
            <div className="space-y-2 text-sm text-slate-600">
              <div className="flex justify-between">
                <span>Location</span>
                <span className="font-medium text-slate-900">{device.location}</span>
              </div>
              <div className="flex justify-between">
                <span>Drawers</span>
                <span className="font-medium text-slate-900">{device.drawers}</span>
              </div>
              <div className="flex justify-between">
                <span>Last Sync</span>
                <span className="font-medium text-slate-900">{device.lastSync}</span>
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  )
}
