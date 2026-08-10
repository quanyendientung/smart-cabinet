import React from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  ArrowLeft,
  Pill,
  Calendar,
  AlertCircle,
  RefreshCw,
  Mail,
  Phone,
  MapPin,
  Shield,
  HeartPulse,
} from 'lucide-react'
import { patientsApi, extractApiError } from '../../lib/api'

const parseJsonList = (raw?: string | null): string[] => {
  if (!raw) return []
  try {
    const parsed = JSON.parse(raw)
    if (Array.isArray(parsed)) return parsed.map(String)
    return []
  } catch {
    // If it's not JSON, fall back to splitting by comma.
    return raw.split(',').map((s) => s.trim()).filter(Boolean)
  }
}

const computeAge = (dateOfBirth: string): number | null => {
  const dob = new Date(dateOfBirth)
  if (Number.isNaN(dob.getTime())) return null
  const diff = Date.now() - dob.getTime()
  return Math.floor(diff / (365.25 * 24 * 60 * 60 * 1000))
}

const formatDate = (iso?: string | null) => {
  if (!iso) return '—'
  try {
    return new Date(iso).toLocaleString()
  } catch {
    return iso
  }
}

export const PatientDetailPage: React.FC = () => {
  const { id } = useParams()
  const navigate = useNavigate()

  const { data, isLoading, isError, error, refetch, isFetching } = useQuery({
    queryKey: ['patient', id],
    queryFn: () => patientsApi.get(id || ''),
    enabled: Boolean(id),
  })

  const allergies = parseJsonList(data?.allergies)
  const conditions = parseJsonList(data?.medical_conditions)

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <button
            onClick={() => navigate('/patients')}
            className="p-2 text-slate-400 hover:text-slate-600 rounded-lg"
            aria-label="Back to patients"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h2 className="text-2xl font-bold text-slate-900">Patient Details</h2>
            <p className="text-slate-500 font-mono">{data?.mrn || '—'}</p>
          </div>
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
          <button className="btn-primary" disabled>
            Create Order
          </button>
        </div>
      </div>

      {isError && (
        <div
          role="alert"
          className="card p-4 bg-red-50 border-red-200 flex items-start gap-2 text-red-700"
        >
          <AlertCircle className="w-5 h-5 mt-0.5 flex-shrink-0" />
          <p>{extractApiError(error, 'Unable to load patient').message}</p>
        </div>
      )}

      {isLoading && <div className="card p-12 text-center text-slate-500">Loading patient…</div>}

      {data && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-6">
            {/* Demographics */}
            <div className="card p-6">
              <div className="flex items-start gap-6">
                <div className="w-20 h-20 bg-emerald-100 rounded-2xl flex items-center justify-center text-emerald-600 text-3xl font-bold">
                  {data.first_name.charAt(0).toUpperCase()}
                </div>
                <div className="flex-1">
                  <div className="flex items-center gap-3">
                    <h3 className="text-xl font-bold text-slate-900">
                      {data.first_name} {data.last_name}
                    </h3>
                    <span
                      className={`badge ${
                        data.is_active ? 'badge-success' : 'badge-info'
                      }`}
                    >
                      {data.is_active ? 'Active' : 'Discharged'}
                    </span>
                  </div>
                  <p className="text-slate-500 mt-1 font-mono">{data.mrn}</p>

                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
                    <div>
                      <p className="text-sm text-slate-500">Date of Birth</p>
                      <p className="font-medium text-slate-900">{data.date_of_birth}</p>
                    </div>
                    <div>
                      <p className="text-sm text-slate-500">Age</p>
                      <p className="font-medium text-slate-900">
                        {(() => {
                          const age = computeAge(data.date_of_birth)
                          return age != null ? `${age} yrs` : '—'
                        })()}
                      </p>
                    </div>
                    <div>
                      <p className="text-sm text-slate-500">Gender</p>
                      <p className="font-medium text-slate-900">{data.gender || '—'}</p>
                    </div>
                    <div>
                      <p className="text-sm text-slate-500">Updated</p>
                      <p className="font-medium text-slate-900">{formatDate(data.updated_at)}</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Orders placeholder */}
            <div className="card p-6">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                <Pill className="w-5 h-5 text-slate-600" />
                Current Medications
              </h3>
              <p className="text-sm text-slate-500">
                Use the <a className="text-blue-600 hover:underline" href="/orders">orders</a> page
                to view active prescriptions for this patient (Phase A / Step 6 keeps this
                placeholder simple).
              </p>
            </div>

            {/* Contact */}
            <div className="card p-6">
              <h3 className="text-lg font-semibold mb-4">Contact Information</h3>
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
                <div className="flex items-start gap-3 md:col-span-2">
                  <div className="p-2 bg-slate-100 rounded-lg">
                    <MapPin className="w-5 h-5 text-slate-600" />
                  </div>
                  <div>
                    <p className="text-sm text-slate-500">Address</p>
                    <p className="font-medium text-slate-900">{data.address || '—'}</p>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Sidebar: allergies + conditions + timestamps */}
          <div className="space-y-6">
            <div className="card p-6">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                <Shield className="w-5 h-5 text-red-500" />
                Allergies
              </h3>
              {allergies.length > 0 ? (
                <div className="flex flex-wrap gap-2">
                  {allergies.map((allergy) => (
                    <span
                      key={allergy}
                      className="px-3 py-1 bg-red-100 text-red-800 rounded-full text-sm"
                    >
                      {allergy}
                    </span>
                  ))}
                </div>
              ) : (
                <span className="text-emerald-600 text-sm">No known allergies</span>
              )}
            </div>

            <div className="card p-6">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                <HeartPulse className="w-5 h-5 text-blue-500" />
                Medical Conditions
              </h3>
              {conditions.length > 0 ? (
                <div className="flex flex-wrap gap-2">
                  {conditions.map((condition) => (
                    <span
                      key={condition}
                      className="px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm"
                    >
                      {condition}
                    </span>
                  ))}
                </div>
              ) : (
                <span className="text-slate-400 text-sm">None recorded</span>
              )}
            </div>

            <div className="card p-6">
              <h3 className="text-lg font-semibold mb-4">Timestamps</h3>
              <div className="space-y-3">
                <div>
                  <p className="text-sm text-slate-500">Created</p>
                  <p className="font-medium text-slate-900">{formatDate(data.created_at)}</p>
                </div>
                <div>
                  <p className="text-sm text-slate-500">Updated</p>
                  <p className="font-medium text-slate-900">{formatDate(data.updated_at)}</p>
                </div>
                <div>
                  <p className="text-sm text-slate-500">Calendar</p>
                  <p className="font-medium text-slate-900 flex items-center gap-2">
                    <Calendar className="w-4 h-4" />
                    {data.is_active ? 'Active encounter' : 'Discharged'}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
