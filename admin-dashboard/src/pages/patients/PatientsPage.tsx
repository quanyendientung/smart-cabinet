import React, { useState, useMemo } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  Plus,
  Search,
  Calendar,
  AlertCircle,
  Bed,
  Users as UsersIcon,
  RefreshCw,
} from 'lucide-react'
import { patientsApi, extractApiError, type PatientBrief } from '../../lib/api'

const computeAge = (dateOfBirth: string): number | null => {
  const dob = new Date(dateOfBirth)
  if (Number.isNaN(dob.getTime())) return null
  const diff = Date.now() - dob.getTime()
  return Math.floor(diff / (365.25 * 24 * 60 * 60 * 1000))
}

export const PatientsPage: React.FC = () => {
  const [searchTerm, setSearchTerm] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('all')

  const { data, isLoading, isError, error, refetch, isFetching } = useQuery({
    queryKey: ['patients', { statusFilter }],
    queryFn: () =>
      patientsApi.list({
        is_active: statusFilter === 'all' ? undefined : statusFilter === 'active',
      }),
  })

  const patients = data?.patients ?? []

  const filteredPatients = useMemo(() => {
    const term = searchTerm.trim().toLowerCase()
    if (!term) return patients
    return patients.filter(
      (p) =>
        p.first_name.toLowerCase().includes(term) ||
        p.last_name.toLowerCase().includes(term) ||
        p.mrn.toLowerCase().includes(term),
    )
  }, [patients, searchTerm])

  const totals = useMemo(() => {
    const total = data?.total ?? patients.length
    let active = 0
    patients.forEach((p) => {
      if (p.is_active) active += 1
    })
    return { total, active }
  }, [patients, data])

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Patient Management</h2>
          <p className="text-slate-500 mt-1">
            View and manage patient records ({totals.total} total · {totals.active} active)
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
            Add Patient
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
          <p>{extractApiError(error, 'Unable to load patients').message}</p>
        </div>
      )}

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col md:flex-row gap-4">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input
              type="text"
              placeholder="Search by name or MRN…"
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
            <option value="inactive">Discharged</option>
          </select>
        </div>
      </div>

      {/* Patients grid */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="card p-6 animate-pulse">
              <div className="h-4 bg-slate-200 rounded w-1/3 mb-3" />
              <div className="h-5 bg-slate-200 rounded w-2/3 mb-3" />
              <div className="h-4 bg-slate-200 rounded w-1/2" />
            </div>
          ))}
        </div>
      ) : filteredPatients.length === 0 ? (
        <div className="card p-12 text-center">
          <UsersIcon className="w-12 h-12 text-slate-300 mx-auto mb-4" />
          <p className="text-slate-500">No patients found matching your criteria</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredPatients.map((patient: PatientBrief) => (
            <Link
              key={patient.id}
              to={`/patients/${patient.id}`}
              className="card p-6 hover:shadow-md transition-shadow"
            >
              <div className="flex items-start justify-between mb-4">
                <div>
                  <p className="font-mono text-sm text-blue-600">{patient.mrn}</p>
                  <h3 className="text-lg font-semibold text-slate-900 mt-1">
                    {patient.first_name} {patient.last_name}
                  </h3>
                </div>
                <span
                  className={`badge ${
                    patient.is_active ? 'badge-success' : 'badge-info'
                  }`}
                >
                  {patient.is_active ? 'Active' : 'Discharged'}
                </span>
              </div>

              <div className="space-y-3 text-sm text-slate-600">
                <div className="flex items-center gap-3">
                  <Calendar className="w-4 h-4" />
                  <span>Full record available on detail page</span>
                </div>
                <div className="flex items-center gap-3">
                  <Bed className="w-4 h-4" />
                  <span>Click to view allergies, conditions, contact info</span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}

      {/* Pagination summary */}
      <div className="flex items-center justify-between text-sm text-slate-500">
        <p>
          Showing {filteredPatients.length} of {patients.length} loaded patients
          {data && data.total > patients.length ? ` (server total ${data.total})` : ''}
        </p>
        <p className="text-xs">
          Phase A / Step 6: list returns brief projections; the full PHI
          record requires a per-id call.
        </p>
      </div>
    </div>
  )
}

// Helpful for any caller wanting the helper without re-exporting.
export { computeAge }
