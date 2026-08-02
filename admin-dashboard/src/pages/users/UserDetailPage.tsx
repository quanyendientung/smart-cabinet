import React from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import {
  ArrowLeft,
  Mail,
  Phone,
  MapPin,
  Calendar,
  Shield,
  Edit,
  UserX,
  UserCheck,
  History,
  AlertTriangle,
  Pill,
} from 'lucide-react'

export const UserDetailPage: React.FC = () => {
  const { id } = useParams()
  const navigate = useNavigate()

  // Mock user data
  const user = {
    id: id || '1',
    username: 'pharmacist1',
    email: 'pharmacist1@smartcabinet.local',
    fullName: 'Dr. Sarah Johnson',
    role: 'pharmacist',
    department: 'Pharmacy',
    phone: '+1-555-0101',
    employeeId: 'EMP002',
    isActive: true,
    mfaEnabled: true,
    isVerified: true,
    lastLogin: '2026-07-31 08:15',
    createdAt: '2025-02-20',
    failedLoginAttempts: 0,
    passwordChangedAt: '2026-06-15',
  }

  const activityLog = [
    { action: 'Dispense approved', order: 'ORD-2026-000012', time: '2 hours ago' },
    { action: 'Order verified', order: 'ORD-2026-000011', time: '4 hours ago' },
    { action: 'Login', order: '-', time: '8 hours ago' },
    { action: 'Logout', order: '-', time: '12 hours ago' },
    { action: 'Login', order: '-', time: '1 day ago' },
  ]

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <button
            onClick={() => navigate('/users')}
            className="p-2 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h2 className="text-2xl font-bold text-slate-900">User Details</h2>
            <p className="text-slate-500 mt-1">View and manage user account</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <button className="btn-secondary flex items-center gap-2">
            <Edit className="w-4 h-4" />
            Edit User
          </button>
          <button
            className={`btn flex items-center gap-2 ${
              user.isActive
                ? 'bg-amber-100 text-amber-700 hover:bg-amber-200'
                : 'bg-emerald-100 text-emerald-700 hover:bg-emerald-200'
            }`}
          >
            {user.isActive ? (
              <>
                <UserX className="w-4 h-4" />
                Deactivate
              </>
            ) : (
              <>
                <UserCheck className="w-4 h-4" />
                Activate
              </>
            )}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main Info */}
        <div className="lg:col-span-2 space-y-6">
          {/* Profile Card */}
          <div className="card p-6">
            <div className="flex items-start gap-6">
              <div className="w-20 h-20 bg-blue-100 rounded-2xl flex items-center justify-center text-blue-600 text-3xl font-bold">
                {user.fullName.charAt(0)}
              </div>
              <div className="flex-1">
                <div className="flex items-center gap-3">
                  <h3 className="text-xl font-bold text-slate-900">{user.fullName}</h3>
                  {user.isActive ? (
                    <span className="badge badge-success">Active</span>
                  ) : (
                    <span className="badge badge-danger">Inactive</span>
                  )}
                  {user.mfaEnabled && (
                    <span className="badge bg-purple-100 text-purple-800 flex items-center gap-1">
                      <Shield className="w-3 h-3" />
                      MFA
                    </span>
                  )}
                </div>
                <p className="text-slate-500 mt-1">@{user.username}</p>
                
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
                  <div>
                    <p className="text-sm text-slate-500">Role</p>
                    <p className="font-medium text-slate-900 capitalize">{user.role}</p>
                  </div>
                  <div>
                    <p className="text-sm text-slate-500">Department</p>
                    <p className="font-medium text-slate-900">{user.department}</p>
                  </div>
                  <div>
                    <p className="text-sm text-slate-500">Employee ID</p>
                    <p className="font-medium text-slate-900 font-mono">{user.employeeId}</p>
                  </div>
                  <div>
                    <p className="text-sm text-slate-500">Verified</p>
                    <p className="font-medium text-slate-900">{user.isVerified ? 'Yes' : 'No'}</p>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Contact Information */}
          <div className="card p-6">
            <h3 className="text-lg font-semibold text-slate-900 mb-4">Contact Information</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-slate-100 rounded-lg">
                  <Mail className="w-5 h-5 text-slate-600" />
                </div>
                <div>
                  <p className="text-sm text-slate-500">Email</p>
                  <p className="font-medium text-slate-900">{user.email}</p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <div className="p-2 bg-slate-100 rounded-lg">
                  <Phone className="w-5 h-5 text-slate-600" />
                </div>
                <div>
                  <p className="text-sm text-slate-500">Phone</p>
                  <p className="font-medium text-slate-900">{user.phone}</p>
                </div>
              </div>
            </div>
          </div>

          {/* Activity Log */}
          <div className="card p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-slate-900">Recent Activity</h3>
              <Link to="/audit" className="text-sm text-blue-600 hover:text-blue-700">
                View all
              </Link>
            </div>
            <div className="space-y-4">
              {activityLog.map((item, index) => (
                <div key={index} className="flex items-center gap-4 pb-4 border-b border-slate-100 last:border-0 last:pb-0">
                  <div className="p-2 bg-blue-50 rounded-lg">
                    <History className="w-4 h-4 text-blue-600" />
                  </div>
                  <div className="flex-1">
                    <p className="font-medium text-slate-900">{item.action}</p>
                    <p className="text-sm text-slate-500">
                      {item.order !== '-' && (
                        <span className="font-mono">{item.order}</span>
                      )}
                    </p>
                  </div>
                  <p className="text-sm text-slate-400">{item.time}</p>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Security */}
          <div className="card p-6">
            <h3 className="text-lg font-semibold text-slate-900 mb-4">Security</h3>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-slate-600">MFA Status</span>
                <span className={`badge ${user.mfaEnabled ? 'badge-success' : 'badge-warning'}`}>
                  {user.mfaEnabled ? 'Enabled' : 'Disabled'}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-600">Failed Login Attempts</span>
                <span className={`font-medium ${user.failedLoginAttempts > 3 ? 'text-red-600' : 'text-slate-900'}`}>
                  {user.failedLoginAttempts}
                </span>
              </div>
              <div>
                <p className="text-slate-600 mb-2">Password Last Changed</p>
                <p className="font-medium text-slate-900 flex items-center gap-2">
                  <Calendar className="w-4 h-4" />
                  {user.passwordChangedAt}
                </p>
              </div>
              <button className="btn-outline w-full text-sm">
                Reset Password
              </button>
            </div>
          </div>

          {/* Timestamps */}
          <div className="card p-6">
            <h3 className="text-lg font-semibold text-slate-900 mb-4">Timestamps</h3>
            <div className="space-y-4">
              <div>
                <p className="text-sm text-slate-500">Created</p>
                <p className="font-medium text-slate-900">{user.createdAt}</p>
              </div>
              <div>
                <p className="text-sm text-slate-500">Last Login</p>
                <p className="font-medium text-slate-900">{user.lastLogin}</p>
              </div>
            </div>
          </div>

          {/* Quick Actions */}
          <div className="card p-6">
            <h3 className="text-lg font-semibold text-slate-900 mb-4">Quick Actions</h3>
            <div className="space-y-2">
              <button className="btn-outline w-full justify-start text-sm">
                <History className="w-4 h-4 mr-2" />
                View Audit Trail
              </button>
              <button className="btn-outline w-full justify-start text-sm">
                <Shield className="w-4 h-4 mr-2" />
                Manage Permissions
              </button>
              <button className="btn-outline w-full justify-start text-sm text-red-600 border-red-200 hover:bg-red-50">
                <AlertTriangle className="w-4 h-4 mr-2" />
                Force Logout
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
