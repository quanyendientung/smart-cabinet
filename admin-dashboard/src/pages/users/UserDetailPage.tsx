import React from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  ArrowLeft,
  Mail,
  Phone,
  Calendar,
  Shield,
  Edit,
  AlertTriangle,
  AlertCircle,
  RefreshCw,
} from 'lucide-react'
import { usersApi, extractApiError } from '../../lib/api'

const pretty = (value?: string | null) =>
  value
    ? value
        .split('_')
        .map((s) => s.charAt(0).toUpperCase() + s.slice(1))
        .join(' ')
    : '—'

const formatDate = (iso?: string | null) => {
  if (!iso) return '—'
  try {
    return new Date(iso).toLocaleString()
  } catch {
    return iso
  }
}

export const UserDetailPage: React.FC = () => {
  const { id } = useParams()
  const navigate = useNavigate()

  const { data, isLoading, isError, error, refetch, isFetching } = useQuery({
    queryKey: ['users', id],
    queryFn: () => usersApi.get(id || ''),
    enabled: Boolean(id),
  })

  return (
    <div className="space-y-6 animate-fade-in">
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
            <p className="text-slate-500 mt-1">View full profile (PII visible only here)</p>
          </div>
        </div>
        <button
          onClick={() => refetch()}
          className="btn-secondary flex items-center gap-2"
          disabled={isFetching}
        >
          <RefreshCw className={`w-4 h-4 ${isFetching ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {isError && (
        <div
          role="alert"
          className="card p-4 bg-red-50 border-red-200 flex items-start gap-2 text-red-700"
        >
          <AlertCircle className="w-5 h-5 mt-0.5 flex-shrink-0" />
          <p>{extractApiError(error, 'Unable to load user').message}</p>
        </div>
      )}

      {isLoading && (
        <div className="card p-12 text-center text-slate-500">Loading user…</div>
      )}

      {data && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Main Info */}
          <div className="lg:col-span-2 space-y-6">
            <div className="card p-6">
              <div className="flex items-start gap-6">
                <div className="w-20 h-20 bg-blue-100 rounded-2xl flex items-center justify-center text-blue-600 text-3xl font-bold">
                  {data.full_name.charAt(0).toUpperCase()}
                </div>
                <div className="flex-1">
                  <div className="flex items-center gap-3">
                    <h3 className="text-xl font-bold text-slate-900">{data.full_name}</h3>
                    <span
                      className={`badge ${
                        data.status === 'active'
                          ? 'badge-success'
                          : data.status === 'inactive' || data.status === 'suspended'
                            ? 'badge-danger'
                            : 'badge-warning'
                      }`}
                    >
                      {pretty(data.status)}
                    </span>
                    {data.can_authorize_controlled && (
                      <span className="badge bg-purple-100 text-purple-800 flex items-center gap-1">
                        <Shield className="w-3 h-3" />
                        Controlled
                      </span>
                    )}
                  </div>
                  <p className="text-slate-500 mt-1">@{data.username}</p>

                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
                    <div>
                      <p className="text-sm text-slate-500">Role</p>
                      <p className="font-medium text-slate-900">{pretty(data.role)}</p>
                    </div>
                    <div>
                      <p className="text-sm text-slate-500">Department</p>
                      <p className="font-medium text-slate-900">{data.department || '—'}</p>
                    </div>
                    <div>
                      <p className="text-sm text-slate-500">Employee Code</p>
                      <p className="font-medium text-slate-900 font-mono">{data.employee_code}</p>
                    </div>
                    <div>
                      <p className="text-sm text-slate-500">Two-Person Rule</p>
                      <p className="font-medium text-slate-900">
                        {data.is_two_person_required ? 'Required' : 'Not required'}
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Contact */}
            <div className="card p-6">
              <h3 className="text-lg font-semibold text-slate-900 mb-4">
                Contact Information
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-slate-100 rounded-lg">
                    <Mail className="w-5 h-5 text-slate-600" />
                  </div>
                  <div>
                    <p className="text-sm text-slate-500">Email</p>
                    <p className="font-medium text-slate-900">{data.email || '—'}</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-slate-100 rounded-lg">
                    <Phone className="w-5 h-5 text-slate-600" />
                  </div>
                  <div>
                    <p className="text-sm text-slate-500">Phone</p>
                    <p className="font-medium text-slate-900">{data.phone || '—'}</p>
                  </div>
                </div>
              </div>
            </div>

            {/* Authorization */}
            <div className="card p-6">
              <h3 className="text-lg font-semibold text-slate-900 mb-4">
                Authorization Scope
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <p className="text-sm text-slate-500">Controlled Levels</p>
                  <div className="flex flex-wrap gap-2 mt-2">
                    {data.controlled_levels && data.controlled_levels.length > 0 ? (
                      data.controlled_levels.map((lvl) => (
                        <span
                          key={lvl}
                          className="px-2 py-0.5 bg-amber-100 text-amber-800 rounded text-xs"
                        >
                          {lvl}
                        </span>
                      ))
                    ) : (
                      <span className="text-slate-400 text-sm">None</span>
                    )}
                  </div>
                </div>
                <div>
                  <p className="text-sm text-slate-500">Face Templates</p>
                  <p className="font-medium text-slate-900">
                    {data.face_template_ids?.length ?? 0} enrolled
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            <div className="card p-6">
              <h3 className="text-lg font-semibold text-slate-900 mb-4">Timestamps</h3>
              <div className="space-y-4">
                <div>
                  <p className="text-sm text-slate-500">Created</p>
                  <p className="font-medium text-slate-900">{formatDate(data.created_at)}</p>
                </div>
                <div>
                  <p className="text-sm text-slate-500">Last Updated</p>
                  <p className="font-medium text-slate-900">{formatDate(data.updated_at)}</p>
                </div>
                <div>
                  <p className="text-sm text-slate-500">Last Login</p>
                  <p className="font-medium text-slate-900 flex items-center gap-2">
                    <Calendar className="w-4 h-4" />
                    {formatDate(data.last_login)}
                  </p>
                </div>
              </div>
            </div>

            <div className="card p-6">
              <h3 className="text-lg font-semibold text-slate-900 mb-4">Quick Actions</h3>
              <div className="space-y-2">
                <button className="btn-outline w-full justify-start text-sm" disabled>
                  <Edit className="w-4 h-4 mr-2" />
                  Edit User (admin only)
                </button>
                <Link
                  to="/audit"
                  className="btn-outline w-full justify-start text-sm"
                >
                  <Shield className="w-4 h-4 mr-2" />
                  View Audit Trail
                </Link>
                <button className="btn-outline w-full justify-start text-sm text-red-600 border-red-200 hover:bg-red-50" disabled>
                  <AlertTriangle className="w-4 h-4 mr-2" />
                  Force Logout
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
