import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Plus,
  Search,
  Filter,
  MoreVertical,
  Mail,
  Phone,
  Shield,
  Edit,
  Trash2,
  UserX,
  UserCheck,
} from 'lucide-react'

interface User {
  id: string
  username: string
  email: string
  fullName: string
  role: 'admin' | 'pharmacist' | 'nurse' | 'technician'
  department: string
  phone: string
  isActive: boolean
  mfaEnabled: boolean
  lastLogin: string
  createdAt: string
}

const mockUsers: User[] = [
  {
    id: '1',
    username: 'admin',
    email: 'admin@smartcabinet.local',
    fullName: 'System Administrator',
    role: 'admin',
    department: 'IT',
    phone: '+1-555-0100',
    isActive: true,
    mfaEnabled: true,
    lastLogin: '2026-07-31 14:30',
    createdAt: '2025-01-15',
  },
  {
    id: '2',
    username: 'pharmacist1',
    email: 'pharmacist1@smartcabinet.local',
    fullName: 'Dr. Sarah Johnson',
    role: 'pharmacist',
    department: 'Pharmacy',
    phone: '+1-555-0101',
    isActive: true,
    mfaEnabled: true,
    lastLogin: '2026-07-31 08:15',
    createdAt: '2025-02-20',
  },
  {
    id: '3',
    username: 'pharmacist2',
    email: 'pharmacist2@smartcabinet.local',
    fullName: 'Dr. Michael Chen',
    role: 'pharmacist',
    department: 'Pharmacy',
    phone: '+1-555-0102',
    isActive: true,
    mfaEnabled: true,
    lastLogin: '2026-07-30 16:45',
    createdAt: '2025-03-10',
  },
  {
    id: '4',
    username: 'nurse1',
    email: 'nurse1@smartcabinet.local',
    fullName: 'Emily Williams',
    role: 'nurse',
    department: 'Nursing - Floor 3',
    phone: '+1-555-0103',
    isActive: true,
    mfaEnabled: true,
    lastLogin: '2026-07-31 07:00',
    createdAt: '2025-04-01',
  },
  {
    id: '5',
    username: 'nurse2',
    email: 'nurse2@smartcabinet.local',
    fullName: 'James Rodriguez',
    role: 'nurse',
    department: 'Nursing - Floor 3',
    phone: '+1-555-0104',
    isActive: true,
    mfaEnabled: true,
    lastLogin: '2026-07-30 22:30',
    createdAt: '2025-04-15',
  },
  {
    id: '6',
    username: 'nurse3',
    email: 'nurse3@smartcabinet.local',
    fullName: 'Lisa Thompson',
    role: 'nurse',
    department: 'Nursing - ICU',
    phone: '+1-555-0105',
    isActive: false,
    mfaEnabled: true,
    lastLogin: '2026-07-25 10:00',
    createdAt: '2025-05-20',
  },
  {
    id: '7',
    username: 'tech1',
    email: 'tech1@smartcabinet.local',
    fullName: 'David Kim',
    role: 'technician',
    department: 'Biomedical Engineering',
    phone: '+1-555-0106',
    isActive: true,
    mfaEnabled: true,
    lastLogin: '2026-07-29 14:00',
    createdAt: '2025-06-01',
  },
]

const roleColors: Record<string, string> = {
  admin: 'bg-purple-100 text-purple-800',
  pharmacist: 'bg-blue-100 text-blue-800',
  nurse: 'bg-emerald-100 text-emerald-800',
  technician: 'bg-amber-100 text-amber-800',
}

export const UsersPage: React.FC = () => {
  const [searchTerm, setSearchTerm] = useState('')
  const [roleFilter, setRoleFilter] = useState<string>('all')
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const [showAddModal, setShowAddModal] = useState(false)

  const filteredUsers = mockUsers.filter((user) => {
    const matchesSearch =
      user.fullName.toLowerCase().includes(searchTerm.toLowerCase()) ||
      user.username.toLowerCase().includes(searchTerm.toLowerCase()) ||
      user.email.toLowerCase().includes(searchTerm.toLowerCase())
    const matchesRole = roleFilter === 'all' || user.role === roleFilter
    const matchesStatus =
      statusFilter === 'all' ||
      (statusFilter === 'active' && user.isActive) ||
      (statusFilter === 'inactive' && !user.isActive)
    return matchesSearch && matchesRole && matchesStatus
  })

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">User Management</h2>
          <p className="text-slate-500 mt-1">Manage user accounts and permissions</p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="btn-primary flex items-center gap-2"
        >
          <Plus className="w-5 h-5" />
          Add User
        </button>
      </div>

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col md:flex-row gap-4">
          {/* Search */}
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input
              type="text"
              placeholder="Search by name, username, or email..."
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
            <option value="admin">Admin</option>
            <option value="pharmacist">Pharmacist</option>
            <option value="nurse">Nurse</option>
            <option value="technician">Technician</option>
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
          </select>
        </div>
      </div>

      {/* Users Table */}
      <div className="card overflow-hidden">
        <table className="data-table">
          <thead>
            <tr>
              <th>User</th>
              <th>Role</th>
              <th>Department</th>
              <th>Contact</th>
              <th>Status</th>
              <th>MFA</th>
              <th>Last Login</th>
              <th className="text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {filteredUsers.map((user) => (
              <tr key={user.id}>
                <td>
                  <Link
                    to={`/users/${user.id}`}
                    className="flex items-center gap-3 hover:text-blue-600"
                  >
                    <div className="w-10 h-10 bg-slate-200 rounded-full flex items-center justify-center text-slate-600 font-medium">
                      {user.fullName.charAt(0)}
                    </div>
                    <div>
                      <p className="font-medium text-slate-900">{user.fullName}</p>
                      <p className="text-sm text-slate-500">@{user.username}</p>
                    </div>
                  </Link>
                </td>
                <td>
                  <span className={`badge ${roleColors[user.role]}`}>
                    <Shield className="w-3 h-3 mr-1" />
                    {user.role.charAt(0).toUpperCase() + user.role.slice(1)}
                  </span>
                </td>
                <td className="text-slate-600">{user.department}</td>
                <td>
                  <div className="flex flex-col gap-1">
                    <span className="text-sm text-slate-600 flex items-center gap-1">
                      <Mail className="w-3 h-3" />
                      {user.email}
                    </span>
                    <span className="text-sm text-slate-500 flex items-center gap-1">
                      <Phone className="w-3 h-3" />
                      {user.phone}
                    </span>
                  </div>
                </td>
                <td>
                  {user.isActive ? (
                    <span className="badge badge-success flex items-center gap-1 w-fit">
                      <UserCheck className="w-3 h-3" />
                      Active
                    </span>
                  ) : (
                    <span className="badge badge-danger flex items-center gap-1 w-fit">
                      <UserX className="w-3 h-3" />
                      Inactive
                    </span>
                  )}
                </td>
                <td>
                  {user.mfaEnabled ? (
                    <span className="badge badge-success">Enabled</span>
                  ) : (
                    <span className="badge badge-warning">Disabled</span>
                  )}
                </td>
                <td className="text-slate-500">{user.lastLogin}</td>
                <td className="text-right">
                  <div className="flex items-center justify-end gap-2">
                    <Link
                      to={`/users/${user.id}`}
                      className="p-2 text-slate-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-colors"
                    >
                      <Edit className="w-4 h-4" />
                    </Link>
                    <button className="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors">
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {filteredUsers.length === 0 && (
          <div className="p-12 text-center">
            <Users className="w-12 h-12 text-slate-300 mx-auto mb-4" />
            <p className="text-slate-500">No users found matching your criteria</p>
          </div>
        )}
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-500">
          Showing {filteredUsers.length} of {mockUsers.length} users
        </p>
        <div className="flex items-center gap-2">
          <button className="btn-secondary px-3 py-1.5" disabled>
            Previous
          </button>
          <button className="px-3 py-1.5 bg-blue-600 text-white rounded-lg text-sm font-medium">
            1
          </button>
          <button className="btn-secondary px-3 py-1.5" disabled>
            Next
          </button>
        </div>
      </div>
    </div>
  )
}
