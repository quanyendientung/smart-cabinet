import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { Plus, Search, Filter, Calendar, AlertCircle, Bed } from 'lucide-react'

interface Patient {
  id: string
  patientId: string
  firstName: string
  lastName: string
  dateOfBirth: string
  gender: string
  roomNumber: string
  bedNumber: string
  admissionDate: string
  treatingPhysician: string
  allergies: string[]
  status: 'active' | 'discharged'
}

const mockPatients: Patient[] = [
  {
    id: '1',
    patientId: 'PAT001234',
    firstName: 'Robert',
    lastName: 'Anderson',
    dateOfBirth: '1958-03-15',
    gender: 'M',
    roomNumber: '301A',
    bedNumber: '1',
    admissionDate: '2026-07-26',
    treatingPhysician: 'Dr. John Smith',
    allergies: ['Penicillin', 'Sulfa drugs'],
    status: 'active',
  },
  {
    id: '2',
    patientId: 'PAT001235',
    firstName: 'Jennifer',
    lastName: 'Martinez',
    dateOfBirth: '1975-08-22',
    gender: 'F',
    roomNumber: '302B',
    bedNumber: '2',
    admissionDate: '2026-07-29',
    treatingPhysician: 'Dr. Sarah Lee',
    allergies: [],
    status: 'active',
  },
  {
    id: '3',
    patientId: 'PAT001236',
    firstName: 'William',
    lastName: 'Davis',
    dateOfBirth: '1942-11-03',
    gender: 'M',
    roomNumber: 'ICU-01',
    bedNumber: '1',
    admissionDate: '2026-07-30',
    treatingPhysician: 'Dr. Michael Brown',
    allergies: ['Aspirin', 'Ibuprofen'],
    status: 'active',
  },
  {
    id: '4',
    patientId: 'PAT001237',
    firstName: 'Maria',
    lastName: 'Garcia',
    dateOfBirth: '1990-05-28',
    gender: 'F',
    roomNumber: '305A',
    bedNumber: '1',
    admissionDate: '2026-07-28',
    treatingPhysician: 'Dr. Emily Wilson',
    allergies: ['Latex'],
    status: 'active',
  },
]

export const PatientsPage: React.FC = () => {
  const [searchTerm, setSearchTerm] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('all')

  const filteredPatients = mockPatients.filter((patient) => {
    const matchesSearch =
      patient.firstName.toLowerCase().includes(searchTerm.toLowerCase()) ||
      patient.lastName.toLowerCase().includes(searchTerm.toLowerCase()) ||
      patient.patientId.toLowerCase().includes(searchTerm.toLowerCase())
    const matchesStatus = statusFilter === 'all' || patient.status === statusFilter
    return matchesSearch && matchesStatus
  })

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Patient Management</h2>
          <p className="text-slate-500 mt-1">View and manage patient records</p>
        </div>
        <button className="btn-primary flex items-center gap-2">
          <Plus className="w-5 h-5" />
          Add Patient
        </button>
      </div>

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col md:flex-row gap-4">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input
              type="text"
              placeholder="Search by name or patient ID..."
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
            <option value="discharged">Discharged</option>
          </select>
        </div>
      </div>

      {/* Patients Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {filteredPatients.map((patient) => (
          <Link
            key={patient.id}
            to={`/patients/${patient.id}`}
            className="card p-6 hover:shadow-md transition-shadow"
          >
            <div className="flex items-start justify-between mb-4">
              <div>
                <p className="font-mono text-sm text-blue-600">{patient.patientId}</p>
                <h3 className="text-lg font-semibold text-slate-900 mt-1">
                  {patient.firstName} {patient.lastName}
                </h3>
              </div>
              <span
                className={`badge ${
                  patient.status === 'active' ? 'badge-success' : 'badge-info'
                }`}
              >
                {patient.status}
              </span>
            </div>

            <div className="space-y-3">
              <div className="flex items-center gap-3 text-sm text-slate-600">
                <Bed className="w-4 h-4" />
                <span>Room {patient.roomNumber}, Bed {patient.bedNumber}</span>
              </div>
              <div className="flex items-center gap-3 text-sm text-slate-600">
                <Calendar className="w-4 h-4" />
                <span>Admitted: {patient.admissionDate}</span>
              </div>
              <div className="text-sm text-slate-600">
                <p className="font-medium">Allergies:</p>
                {patient.allergies.length > 0 ? (
                  <div className="flex flex-wrap gap-1 mt-1">
                    {patient.allergies.map((allergy) => (
                      <span
                        key={allergy}
                        className="px-2 py-0.5 bg-red-100 text-red-800 rounded text-xs"
                      >
                        {allergy}
                      </span>
                    ))}
                  </div>
                ) : (
                  <span className="text-emerald-600 mt-1">No known allergies</span>
                )}
              </div>
            </div>
          </Link>
        ))}
      </div>

      {filteredPatients.length === 0 && (
        <div className="card p-12 text-center">
          <AlertCircle className="w-12 h-12 text-slate-300 mx-auto mb-4" />
          <p className="text-slate-500">No patients found matching your criteria</p>
        </div>
      )}
    </div>
  )
}
