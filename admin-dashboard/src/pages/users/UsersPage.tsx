import React, { useState, useMemo } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  Plus,
  Search,
  Shield,
  Edit,
  UserX,
  UserCheck,
  Users as UsersIcon,
  AlertCircle,
  RefreshCw,
} from 'lucide-react'
import { usersApi, extractApiError, type UserBrief } from '../../lib/api'

const roleColors: Record<string, string> = {
  administrator: 'bg-purple-100 text-purple-800',
  pharmacist: 'bg-blue-100 text-blue-800',
  nurse: 'bg-emerald-100 text-emerald-800',
  doctor: 'bg-cyan-100 text-cyan-800',
  biomedical_engineer: 'bg-amber-100 text-amber-800',
  maintenance: 'bg-slate-100 text-slate-800',
}

const prettyRole = (role: string) =>
  role
    .split('_')
    .map((s) => s.charAt(0).toUpperCase() + s.slice(1))
    .join(' ')

const statusVariant = (status: string): 'success' | 'danger' | 'warning' => {
  const v = status.toLowerCase()
  if (v === 'active') return 'success'
  if (v === 'inactive' || v === 'suspended') return 'danger'
  return 'warning'
}

export const UsersPage: React.FC = () => {
  const [searchTerm, setSearchTerm] = useState('')
  const [roleFilter, setRoleFilter] = useState<string>('all')
  const [statusFilter, setStatusFilter] = useState<string>('all')

  const { data, isLoading, isError, error, refetch, isFetching } = useQuery({
    queryKey: ['users', { roleFilter, statusFilter }],
    queryFn: () =>
      usersApi.list({
        role: roleFilter === 'all' ? undefined : roleFilter,
        status: statusFilter === 'all' ? undefined : statusFilter,
      }),
  })

  const users = data?.users ?? []

  const filteredUsers = useMemo(() => {
    const term = searchTerm.trim().toLowerCase()
    if (!term) return users
    return users.filter(
      (u) =>
        u.full_name.toLowerCase().includes(term) ||
        u.username.toLowerCase().includes(term) ||
        u.employee_code.toLowerCase().includes(term),
    )
  }, [users, searchTerm])

  const totals = useMemo(() => {
    const total = data?.total ?? users.length
    let active = 0
    users.forEach((u) => {
      if (u.status.toLowerCase() === 'active') active += 1
    })
    return { total, active }
  }, [users, data])

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">User Management</h2>
          <p className="text-slate-500 mt-1">
            Manage user accounts and permissions ({totals.total} total · {totals.active} active)
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => refetch()}
            className="btn-secondary flex items-center gap-2"
            disabled={isFetching}
          >
            <RefreshCw className={`w-4 h-4 ${isFetching ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <button className="btn-primary flex items-center gap-2" disabled>
            <Plus className="w-5 h-5" />
            Add User
          </button>
        </div>
      </div>

      {/* Error banner */}
      {isError && (
        <div
          role="alert"
          className="card p-4 bg-red-50 border-red-200 flex items-start gap-2 text-red-700"
        >
          <AlertCircle className="w-5 h-5 mt-0.5 flex-shrink-0" />
          <div>
            <p className="font-medium">Failed to load users</p>
            <p className="text-sm">{extractApiError(error, 'Unable to load users').message}</p>
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col md:flex-row gap-4">
          {/* Search */}
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input
              type="text"
              placeholder="Search by name, username, or employee code..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="input pl-10"
            />
          </div>

          {/* Role filter */}
          <select
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="input w-full md:w-48"
          >
            <option value="all">All Roles</option>
            <option value="administrator">Administrator</option>
            <option value="pharmacist">Pharmacist</option>
            <option value="nurse">Nurse</option>
            <option value="doctor">Doctor</option>
            <option value="biomedical_engineer">Biomedical Engineer</option>
            <option value="maintenance">Maintenance</option>
          </select>

          {/* Status filter */}
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="input w-full md:w-40"
          >
            <option value="all">All Status</option>
            <option value="active">Active</option>
            <option value="inactive">Inactive</option>
            <option value="suspended">Suspended</option>
            <option value="pending">Pending</option>
          </select>
        </div>
      </div>

      {/* Users Table */}
      <div className="card overflow-hidden">
        <table className="data-table">
          <thead>
            <tr>
              <th>User</th>
              <th>Employee Code</th>
              <th>Role</th>
              <th>Department</th>
              <th>Status</th>
              <th className="text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {isLoading ? (
              Array.from({ length: 5 }).map((_, i) => (
                <tr key={`skel-${i}`}>
                  <td colSpan={6} className="py-4">
                    <div className="h-4 bg-slate-100 rounded animate-pulse" />
                  </td>
                </tr>
              ))
            ) : filteredUsers.length === 0 ? (
              <tr>
                <td colSpan={6}>
                  <div className="p-12 text-center">
                    <UsersIcon className="w-12 h-12 text-slate-300 mx-auto mb-4" />
                    <p className="text-slate-500">
                      {users.length === 0
                        ? 'No users match your filters yet.'
                        : 'No users found for the current search.'}
                    </p>
                  </div>
                </td>
              </tr>
            ) : (
              filteredUsers.map((user: UserBrief) => {
                const statusKey = statusVariant(user.status)
                const badge =
                  statusKey === 'success'
                    ? 'badge-success'
                    : statusKey === 'danger'
                      ? 'badge-danger'
                      : 'badge-warning'
                return (
                  <tr key={user.id}>
                    <td>
                      <Link
                        to={`/users/${user.id}`}
                        className="flex items-center gap-3 hover:text-blue-600"
                      >
                        <div className="w-10 h-10 bg-slate-200 rounded-full flex items-center justify-center text-slate-600 font-medium">
                          {user.full_name.charAt(0).toUpperCase()}
                        </div>
                        <div>
                          <p className="font-medium text-slate-900">{user.full_name}</p>
                          <p className="text-sm text-slate-500">@{user.username}</p>
                        </div>
                      </Link>
                    </td>
                    <td className="font-mono text-sm text-slate-600">{user.employee_code}</td>
                    <td>
                      <span className={`badge ${roleColors[user.role] || 'bg-slate-100 text-slate-800'}`}>
                        <Shield className="w-3 h-3 mr-1" />
                        {prettyRole(user.role)}
                      </span>
                    </td>
                    <td className="text-slate-600">{user.department || '—'}</td>
                    <td>
                      <span className={`badge ${badge} flex items-center gap-1 w-fit`}>
                        {statusKey === 'success' ? (
                          <UserCheck className="w-3 h-3" />
                        ) : (
                          <UserX className="w-3 h-3" />
                        )}
                        {prettyRole(user.status)}
                      </span>
                    </td>
                    <td className="text-right">
                      <div className="flex items-center justify-end gap-2">
                        <Link
                          to={`/users/${user.id}`}
                          className="p-2 text-slate-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-colors"
                          aria-label="Edit user"
                        >
                          <Edit className="w-4 h-4" />
                        </Link>
                      </div>
                    </td>
                  </tr>
                )
              })
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination summary */}
      <div className="flex items-center justify-between text-sm text-slate-500">
        <p>
          Showing {filteredUsers.length} of {users.length} loaded users
          {data && data.total > users.length ? ` (server total ${data.total})` : ''}
        </p>
      </div>
    </div>
  )
}
