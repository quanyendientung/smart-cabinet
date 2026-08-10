import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import {
  Users,
  UserPlus,
  Pill,
  Package,
  Cpu,
  ClipboardList,
  Activity,
  AlertTriangle,
  AlertCircle,
  TrendingUp,
  ShieldCheck,
} from 'lucide-react'
import {
  auditApi,
  devicesApi,
  extractApiError,
  inventoryApi,
  ordersApi,
  usersApi,
} from '../../lib/api'
import { useAuthStore } from '../../store/auth'

interface StatCardProps {
  label: string
  value: number | string
  icon: React.ComponentType<{ className?: string }>
  tone: 'blue' | 'emerald' | 'red' | 'amber' | 'slate' | 'violet'
  to?: string
  loading?: boolean
}

const TONE_CLASSES: Record<StatCardProps['tone'], { bg: string; text: string }> = {
  blue: { bg: 'bg-blue-100', text: 'text-blue-600' },
  emerald: { bg: 'bg-emerald-100', text: 'text-emerald-600' },
  red: { bg: 'bg-red-100', text: 'text-red-600' },
  amber: { bg: 'bg-amber-100', text: 'text-amber-600' },
  slate: { bg: 'bg-slate-100', text: 'text-slate-600' },
  violet: { bg: 'bg-violet-100', text: 'text-violet-600' },
}

const StatCard: React.FC<StatCardProps> = ({ label, value, icon: Icon, tone, to, loading }) => {
  const classes = TONE_CLASSES[tone]
  const body = (
    <div className="card p-6 hover:shadow-md transition-shadow">
      <div className="flex items-center gap-4">
        <div className={`p-3 ${classes.bg} ${classes.text} rounded-xl`}>
          <Icon className="w-6 h-6" />
        </div>
        <div>
          <p className="text-sm text-slate-500">{label}</p>
          <p className="text-2xl font-bold">{loading ? '&' : value}</p>
        </div>
      </div>
    </div>
  )
  return to ? <Link to={to}>{body}</Link> : body
}

export const DashboardPage: React.FC = () => {
  const user = useAuthStore((s) => s.user)

  const {
    data: usersData,
    isLoading: usersLoading,
    error: usersError,
  } = useQuery({
    queryKey: ['dashboard-users'],
    queryFn: () => usersApi.list({ limit: 200 }),
  })

  const {
    data: inventoryData,
    isLoading: inventoryLoading,
    error: inventoryError,
  } = useQuery({
    queryKey: ['dashboard-inventory'],
    queryFn: () => inventoryApi.list({ limit: 200 }),
  })

  const {
    data: devices,
    isLoading: devicesLoading,
    error: devicesError,
  } = useQuery({
    queryKey: ['dashboard-devices'],
    queryFn: () => devicesApi.list(),
  })

  const {
    data: orders,
    isLoading: ordersLoading,
    error: ordersError,
  } = useQuery({
    queryKey: ['dashboard-orders'],
    queryFn: () => ordersApi.list({ limit: 200 }),
  })

  const {
    data: auditEvents,
    isLoading: auditLoading,
    error: auditError,
  } = useQuery({
    queryKey: ['dashboard-audit'],
    queryFn: () => auditApi.list({ limit: 10 }),
  })

  const apiError = extractApiError(
    usersError ?? inventoryError ?? devicesError ?? ordersError ?? auditError,
    'Failed to load dashboard data',
  )

  const totalUsers = usersData?.total ?? 0
  const inventoryItems = inventoryData?.inventory ?? []
  const lowStockCount = inventoryData?.low_stock_count ?? 0
  const expiringCount = inventoryData?.expiring_count ?? 0
  const deviceList = devices ?? []
  const onlineDevices = deviceList.filter((d) => d.is_online).length
  const offlineDevices = deviceList.length - onlineDevices
  const activeOrders = (orders ?? []).filter(
    (o) => o.status === 'pending' || o.status === 'in_progress',
  ).length
  const completedOrders = (orders ?? []).filter((o) => o.status === 'completed').length

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Greeting / header */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            Welcome back, {user?.full_name ?? 'Administrator'}
          </h2>
          <p className="text-slate-500 mt-1">
            Here's what's happening across the cabinet fleet today.
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-500">
          <ShieldCheck className="w-4 h-4 text-emerald-500" />
          HIPAA-compliant session
        </div>
      </div>

      {apiError && (
        <div className="flex items-center gap-3 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
          <AlertCircle className="w-5 h-5 shrink-0" />
          <span>{apiError.message}</span>
        </div>
      )}

      {/* Top stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard
          label="Active Users"
          value={totalUsers}
          icon={Users}
          tone="blue"
          to="/users"
          loading={usersLoading}
        />
        <StatCard
          label="Inventory Items"
          value={inventoryData?.total ?? 0}
          icon={Package}
          tone="emerald"
          to="/inventory"
          loading={inventoryLoading}
        />
        <StatCard
          label="Devices Online"
          value={`${onlineDevices} / ${deviceList.length}`}
          icon={Cpu}
          tone="violet"
          to="/devices"
          loading={devicesLoading}
        />
        <StatCard
          label="Active Orders"
          value={activeOrders}
          icon={ClipboardList}
          tone="amber"
          loading={ordersLoading}
        />
      </div>

      {/* Alert stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <StatCard
          label="Low / Critical Stock"
          value={lowStockCount}
          icon={AlertTriangle}
          tone="red"
          to="/inventory"
          loading={inventoryLoading}
        />
        <StatCard
          label="Expiring Soon"
          value={expiringCount}
          icon={AlertTriangle}
          tone="amber"
          to="/inventory"
          loading={inventoryLoading}
        />
        <StatCard
          label="Devices Offline"
          value={offlineDevices}
          icon={Activity}
          tone="slate"
          to="/devices"
          loading={devicesLoading}
        />
      </div>

      {/* Two-column section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent audit events */}
        <div className="card p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-lg font-semibold text-slate-900">Recent Audit Events</h3>
              <p className="text-sm text-slate-500">Latest system activity</p>
            </div>
            <Link
              to="/audit"
              className="text-sm text-blue-600 hover:text-blue-700 font-medium"
            >
              View all ?
            </Link>
          </div>

          {auditLoading && (
            <p className="text-sm text-slate-400 py-8 text-center">Loading events&</p>
          )}

          {!auditLoading && (auditEvents?.length ?? 0) === 0 && (
            <p className="text-sm text-slate-500 py-8 text-center">
              No recent events
            </p>
          )}

          <ul className="divide-y divide-slate-100">
            {(auditEvents ?? []).slice(0, 8).map((evt) => (
              <li key={evt.id} className="py-3 flex items-start gap-3">
                <div className="mt-1">
                  <span
                    className={`inline-block w-2 h-2 rounded-full ${
                      evt.severity === 'critical' || evt.severity === 'error'
                        ? 'bg-red-500'
                        : evt.severity === 'warning'
                          ? 'bg-amber-500'
                          : 'bg-blue-500'
                    }`}
                  />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-mono text-slate-700 truncate">
                    {evt.event_type}
                  </p>
                  <p className="text-xs text-slate-400">
                    {new Date(evt.timestamp).toLocaleString()} ?{' '}
                    {evt.user_id ?? 'system'}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </div>

        {/* Quick actions / completion summary */}
        <div className="card p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-lg font-semibold text-slate-900">Operations Summary</h3>
              <p className="text-sm text-slate-500">Today's dispense activity</p>
            </div>
            <TrendingUp className="w-5 h-5 text-emerald-500" />
          </div>

          <div className="space-y-4">
            <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-blue-100 text-blue-600 rounded-lg">
                  <ClipboardList className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-sm font-medium text-slate-700">Active Orders</p>
                  <p className="text-xs text-slate-500">Pending or in progress</p>
                </div>
              </div>
              <p className="text-xl font-bold">{ordersLoading ? '&' : activeOrders}</p>
            </div>

            <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-emerald-100 text-emerald-600 rounded-lg">
                  <Pill className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-sm font-medium text-slate-700">Completed Orders</p>
                  <p className="text-xs text-slate-500">Successfully dispensed</p>
                </div>
              </div>
              <p className="text-xl font-bold">{ordersLoading ? '&' : completedOrders}</p>
            </div>

            <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-violet-100 text-violet-600 rounded-lg">
                  <UserPlus className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-sm font-medium text-slate-700">Patients on File</p>
                  <p className="text-xs text-slate-500">Active records</p>
                </div>
              </div>
              <p className="text-xl font-bold">{totalUsers}</p>
            </div>
          </div>

          <div className="mt-6 flex flex-wrap gap-2">
            <Link to="/users" className="btn-primary text-sm">
              Manage Users
            </Link>
            <Link to="/inventory" className="btn-secondary text-sm">
              View Inventory
            </Link>
            <Link to="/reports" className="btn-secondary text-sm">
              Generate Report
            </Link>
          </div>
        </div>
      </div>

      {/* Device fleet snapshot */}
      <div className="card p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-lg font-semibold text-slate-900">Device Fleet</h3>
            <p className="text-sm text-slate-500">Status of all registered cabinets</p>
          </div>
          <Link
            to="/devices"
            className="text-sm text-blue-600 hover:text-blue-700 font-medium"
          >
            Manage devices ?
          </Link>
        </div>

        {devicesLoading && (
          <p className="text-sm text-slate-400 py-8 text-center">Loading devices&</p>
        )}

        {!devicesLoading && deviceList.length === 0 && (
          <div className="py-12 text-center text-slate-500">
            <Cpu className="w-10 h-10 mx-auto mb-2 text-slate-300" />
            <p>No devices registered yet</p>
          </div>
        )}

        {deviceList.length > 0 && (
          <div className="overflow-x-auto">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Device</th>
                  <th>Location</th>
                  <th>Status</th>
                  <th>Last Heartbeat</th>
                </tr>
              </thead>
              <tbody>
                {deviceList.slice(0, 8).map((d) => (
                  <tr key={d.id}>
                    <td>
                      <Link
                        to={`/devices/${d.id}`}
                        className="font-medium text-slate-900 hover:text-blue-600"
                      >
                        {d.device_name}
                      </Link>
                      <p className="text-xs text-slate-400 font-mono">{d.id.slice(0, 8)}&</p>
                    </td>
                    <td className="text-sm text-slate-600">
                      {d.location ?? d.department ?? ''}
                    </td>
                    <td>
                      <span
                        className={`badge ${
                          d.is_online
                            ? 'bg-emerald-100 text-emerald-800'
                            : 'bg-slate-100 text-slate-800'
                        }`}
                      >
                        {d.is_online ? 'Online' : 'Offline'}
                      </span>
                    </td>
                    <td className="text-sm text-slate-500">
                      {d.last_heartbeat
                        ? new Date(d.last_heartbeat).toLocaleString()
                        : ''}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Inventory snapshot */}
      <div className="card p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-lg font-semibold text-slate-900">Inventory Alerts</h3>
            <p className="text-sm text-slate-500">Items needing attention</p>
          </div>
          <Link
            to="/inventory"
            className="text-sm text-blue-600 hover:text-blue-700 font-medium"
          >
            Full inventory ?
          </Link>
        </div>

        {inventoryLoading && (
          <p className="text-sm text-slate-400 py-8 text-center">Loading inventory&</p>
        )}

        {!inventoryLoading && inventoryItems.filter((i) => i.stock_status !== 'normal').length === 0 && (
          <div className="py-12 text-center text-slate-500">
            <Package className="w-10 h-10 mx-auto mb-2 text-emerald-400" />
            <p className="text-emerald-600 font-medium">All inventory levels are healthy</p>
          </div>
        )}

        {inventoryItems.filter((i) => i.stock_status !== 'normal').length > 0 && (
          <div className="overflow-x-auto">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Medication</th>
                  <th>Lot</th>
                  <th>Quantity</th>
                  <th>Status</th>
                  <th>Expiration</th>
                </tr>
              </thead>
              <tbody>
                {inventoryItems
                  .filter((i) => i.stock_status !== 'normal')
                  .slice(0, 8)
                  .map((item) => (
                    <tr key={item.id}>
                      <td>
                        <p className="font-medium">{item.medication_name ?? item.medication_id}</p>
                        <p className="text-xs text-slate-400 font-mono">{item.medication_id}</p>
                      </td>
                      <td className="font-mono text-sm">{item.lot_number ?? ''}</td>
                      <td>
                        <span className="text-red-600 font-medium">{item.quantity}</span>
                        <span className="text-xs text-slate-400 ml-1">
                          / min {item.minimum_quantity}
                        </span>
                      </td>
                      <td>
                        <span
                          className={`badge ${
                            item.stock_status === 'out_of_stock'
                              ? 'bg-slate-100 text-slate-800'
                              : 'bg-red-100 text-red-800'
                          }`}
                        >
                          {item.stock_status.replace('_', ' ')}
                        </span>
                      </td>
                      <td className="text-sm">
                        {item.expiration_date
                          ? new Date(item.expiration_date).toLocaleDateString()
                          : ''}
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
