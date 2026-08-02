import React from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Cpu, Wifi, Settings, RefreshCw, Calendar, Activity } from 'lucide-react'

export const DeviceDetailPage: React.FC = () => {
  const { id } = useParams()
  const navigate = useNavigate()

  const device = {
    id: id || '1',
    serial: 'SC-F3-001',
    type: 'Smart Cabinet',
    model: 'SmartCabinet Pro 5000',
    manufacturer: 'SmartCabinet Inc.',
    firmwareVersion: '3.2.1',
    hardwareVersion: 'Rev C',
    location: 'Floor 3 - Medical-Surgical',
    department: 'Medical-Surgical',
    status: 'online',
    lastSeen: '2 minutes ago',
    lastSync: '2 minutes ago',
    totalDrawers: 24,
    usedDrawers: 18,
    temperatureMonitoring: true,
    controlledAccess: true,
  }

  const syncHistory = [
    { time: '2 min ago', status: 'success', records: 15 },
    { time: '32 min ago', status: 'success', records: 8 },
    { time: '1 hour ago', status: 'success', records: 22 },
    { time: '2 hours ago', status: 'partial', records: 12 },
  ]

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <button onClick={() => navigate('/devices')} className="p-2 text-slate-400 hover:text-slate-600 rounded-lg">
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h2 className="text-2xl font-bold text-slate-900">Device Details</h2>
            <p className="text-slate-500 font-mono">{device.serial}</p>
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

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <div className="card p-6">
            <div className="flex items-start gap-6">
              <div className="p-4 bg-emerald-100 text-emerald-600 rounded-2xl">
                <Cpu className="w-10 h-10" />
              </div>
              <div className="flex-1">
                <div className="flex items-center gap-3">
                  <h3 className="text-xl font-bold">{device.model}</h3>
                  <span className="badge badge-success">Online</span>
                </div>
                <p className="text-slate-500 mt-1">{device.manufacturer}</p>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
                  <div>
                    <p className="text-sm text-slate-500">Firmware</p>
                    <p className="font-medium font-mono">{device.firmwareVersion}</p>
                  </div>
                  <div>
                    <p className="text-sm text-slate-500">Hardware</p>
                    <p className="font-medium font-mono">{device.hardwareVersion}</p>
                  </div>
                  <div>
                    <p className="text-sm text-slate-500">Drawers</p>
                    <p className="font-medium">{device.usedDrawers} / {device.totalDrawers}</p>
                  </div>
                  <div>
                    <p className="text-sm text-slate-500">Location</p>
                    <p className="font-medium">{device.location}</p>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="card p-6">
            <h3 className="text-lg font-semibold mb-4">Sync History</h3>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Time</th>
                  <th>Status</th>
                  <th>Records</th>
                </tr>
              </thead>
              <tbody>
                {syncHistory.map((item, i) => (
                  <tr key={i}>
                    <td>{item.time}</td>
                    <td>
                      <span className={`badge ${item.status === 'success' ? 'badge-success' : 'badge-warning'}`}>
                        {item.status}
                      </span>
                    </td>
                    <td>{item.records}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="space-y-6">
          <div className="card p-6">
            <h3 className="text-lg font-semibold mb-4">Features</h3>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-slate-600">Temperature Monitoring</span>
                <span className="text-emerald-600">Enabled</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-600">Controlled Access</span>
                <span className="text-emerald-600">Enabled</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
