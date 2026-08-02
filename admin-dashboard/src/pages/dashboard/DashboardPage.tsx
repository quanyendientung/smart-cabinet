import React from 'react'
import {
  Users,
  Pill,
  Package,
  Cpu,
  AlertTriangle,
  TrendingUp,
  TrendingDown,
  Clock,
  CheckCircle2,
  XCircle,
  ArrowRight,
  Activity,
} from 'lucide-react'
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts'

// Mock data for dashboard
const stats = [
  {
    name: 'Active Patients',
    value: '47',
    change: '+3',
    changeType: 'increase',
    icon: Users,
    color: 'blue',
  },
  {
    name: 'Pending Orders',
    value: '12',
    change: '-2',
    changeType: 'decrease',
    icon: Pill,
    color: 'amber',
  },
  {
    name: 'Low Stock Items',
    value: '5',
    change: '+2',
    changeType: 'increase',
    icon: AlertTriangle,
    color: 'red',
  },
  {
    name: 'Online Devices',
    value: '8/10',
    change: '0',
    changeType: 'neutral',
    icon: Cpu,
    color: 'emerald',
  },
]

const dispenseData = [
  { date: 'Mon', dispensed: 45, returned: 3 },
  { date: 'Tue', dispensed: 52, returned: 5 },
  { date: 'Wed', dispensed: 48, returned: 2 },
  { date: 'Thu', dispensed: 61, returned: 4 },
  { date: 'Fri', dispensed: 55, returned: 6 },
  { date: 'Sat', dispensed: 32, returned: 1 },
  { date: 'Sun', dispensed: 28, returned: 2 },
]

const inventoryData = [
  { name: 'Metformin', stock: 450, min: 100 },
  { name: 'Lisinopril', stock: 380, min: 90 },
  { name: 'Warfarin', stock: 45, min: 50 },
  { name: 'Furosemide', stock: 280, min: 50 },
  { name: 'Insulin', stock: 25, min: 10 },
]

const recentActivity = [
  {
    id: '1',
    action: 'Dispense completed',
    description: 'Order ORD-2026-000012 dispensed to Robert Anderson',
    user: 'Emily Williams',
    time: '5 minutes ago',
    type: 'success',
  },
  {
    id: '2',
    action: 'Order verified',
    description: 'Order ORD-2026-000015 verified by Dr. Sarah Johnson',
    user: 'Dr. Sarah Johnson',
    time: '12 minutes ago',
    type: 'info',
  },
  {
    id: '3',
    action: 'Low stock alert',
    description: 'Warfarin 5mg below minimum threshold',
    user: 'System',
    time: '25 minutes ago',
    type: 'warning',
  },
  {
    id: '4',
    action: 'Device sync',
    description: 'Smart Cabinet SC-ICU-001 synced successfully',
    user: 'System',
    time: '30 minutes ago',
    type: 'success',
  },
  {
    id: '5',
    action: 'User login',
    description: 'Admin logged in from 192.168.1.100',
    user: 'admin',
    time: '1 hour ago',
    type: 'info',
  },
]

const pendingOrders = [
  {
    id: 'ORD-2026-000015',
    patient: 'Jennifer Martinez',
    medication: 'Metformin 500mg',
    quantity: 30,
    priority: 'normal',
    time: '15 min ago',
  },
  {
    id: 'ORD-2026-000016',
    patient: 'William Davis',
    medication: 'Furosemide 40mg',
    quantity: 30,
    priority: 'urgent',
    time: '22 min ago',
  },
  {
    id: 'ORD-2026-000017',
    patient: 'Maria Garcia',
    medication: 'Albuterol Inhaler',
    quantity: 1,
    priority: 'stat',
    time: '28 min ago',
  },
]

export const DashboardPage: React.FC = () => {
  return (
    <div className="space-y-6 animate-fade-in">
      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {stats.map ((stat) => {
          const Icon = stat.icon
          const colorClasses: Record<string, string> = {
            blue: 'bg-blue-100 text-blue-600',
            amber: 'bg-amber-100 text-amber-600',
            red: 'bg-red-100 text-red-600',
            emerald: 'bg-emerald-100 text-emerald-600',
          }
          return (
            <div key={stat.name} className="card p-6">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-sm font-medium text-slate-500">{stat.name}</p>
                  <p className="text-3xl font-bold text-slate-900 mt-2">{stat.value}</p>
                </div>
                <div className={`p-3 rounded-xl ${colorClasses[stat.color]}`}>
                  <Icon className="w-6 h-6" />
                </div>
              </div>
              <div className="flex items-center gap-1 mt-4">
                {stat.changeType === 'increase' && (
                  <TrendingUp className="w-4 h-4 text-emerald-600" />
                )}
                {stat.changeType === 'decrease' && (
                  <TrendingDown className="w-4 h-4 text-red-600" />
                )}
                <span
                  className={`text-sm font-medium ${
                    stat.changeType === 'increase'
                      ? 'text-emerald-600'
                      : stat.changeType === 'decrease'
                      ? 'text-red-600'
                      : 'text-slate-500'
                  }`}
                >
                  {stat.change}
                </span>
                <span className="text-sm text-slate-500">from last week</span>
              </div>
            </div>
          )
        })}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Dispense Trend */}
        <div className="card p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-lg font-semibold text-slate-900">Dispense Activity</h2>
            <select className="text-sm border border-slate-200 rounded-lg px-3 py-1.5">
              <option>Last 7 days</option>
              <option>Last 30 days</option>
              <option>Last 90 days</option>
            </select>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={dispenseData}>
                <defs>
                  <linearGradient id="colorDispensed" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="colorReturned" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" stroke="#64748b" fontSize={12} />
                <YAxis stroke="#64748b" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#fff',
                    border: '1px solid #e2e8f0',
                    borderRadius: '8px',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="dispensed"
                  stroke="#3b82f6"
                  strokeWidth={2}
                  fill="url(#colorDispensed)"
                  name="Dispensed"
                />
                <Area
                  type="monotone"
                  dataKey="returned"
                  stroke="#ef4444"
                  strokeWidth={2}
                  fill="url(#colorReturned)"
                  name="Returned"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Inventory Levels */}
        <div className="card p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-lg font-semibold text-slate-900">Inventory Levels</h2>
            <a href="/inventory" className="text-sm text-blue-600 hover:text-blue-700 flex items-center gap-1">
              View all <ArrowRight className="w-4 h-4" />
            </a>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={inventoryData} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" stroke="#64748b" fontSize={12} />
                <YAxis dataKey="name" type="category" stroke="#64748b" fontSize={12} width={80} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#fff',
                    border: '1px solid #e2e8f0',
                    borderRadius: '8px',
                  }}
                />
                <Bar dataKey="stock" fill="#3b82f6" name="Current Stock" radius={[0, 4, 4, 0]} />
                <Bar dataKey="min" fill="#ef4444" name="Minimum" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Bottom Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Activity */}
        <div className="lg:col-span-1 card p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-lg font-semibold text-slate-900">Recent Activity</h2>
            <a href="/audit" className="text-sm text-blue-600 hover:text-blue-700">
              View all
            </a>
          </div>
          <div className="space-y-4">
            {recentActivity.map((activity) => (
              <div key={activity.id} className="flex items-start gap-3">
                <div
                  className={`mt-1 p-1.5 rounded-lg ${
                    activity.type === 'success'
                      ? 'bg-emerald-100 text-emerald-600'
                      : activity.type === 'warning'
                      ? 'bg-amber-100 text-amber-600'
                      : 'bg-blue-100 text-blue-600'
                  }`}
                >
                  {activity.type === 'success' ? (
                    <CheckCircle2 className="w-4 h-4" />
                  ) : activity.type === 'warning' ? (
                    <AlertTriangle className="w-4 h-4" />
                  ) : (
                    <Activity className="w-4 h-4" />
                  )}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-slate-900">{activity.action}</p>
                  <p className="text-xs text-slate-500 truncate">{activity.description}</p>
                  <div className="flex items-center gap-2 mt-1">
                    <span className="text-xs text-slate-400">{activity.user}</span>
                    <span className="text-xs text-slate-300">•</span>
                    <span className="text-xs text-slate-400 flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      {activity.time}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Pending Orders */}
        <div className="lg:col-span-2 card p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-lg font-semibold text-slate-900">Pending Orders</h2>
            <a href="#" className="text-sm text-blue-600 hover:text-blue-700 flex items-center gap-1">
              View all <ArrowRight className="w-4 h-4" />
            </a>
          </div>
          <div className="overflow-x-auto">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Order ID</th>
                  <th>Patient</th>
                  <th>Medication</th>
                  <th>Qty</th>
                  <th>Priority</th>
                  <th>Time</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {pendingOrders.map((order) => (
                  <tr key={order.id}>
                    <td className="font-mono text-sm">{order.id}</td>
                    <td>{order.patient}</td>
                    <td>{order.medication}</td>
                    <td>{order.quantity}</td>
                    <td>
                      <span
                        className={`badge ${
                          order.priority === 'stat'
                            ? 'bg-red-100 text-red-800'
                            : order.priority === 'urgent'
                            ? 'bg-amber-100 text-amber-800'
                            : 'bg-slate-100 text-slate-800'
                        }`}
                      >
                        {order.priority}
                      </span>
                    </td>
                    <td className="text-slate-500">{order.time}</td>
                    <td>
                      <button className="text-blue-600 hover:text-blue-700 text-sm font-medium">
                        Process
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  )
}
