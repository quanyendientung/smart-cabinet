import React from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Pill, Calendar, AlertCircle } from 'lucide-react'

export const PatientDetailPage: React.FC = () => {
  const { id } = useParams()
  const navigate = useNavigate()

  const patient = {
    id: id || '1',
    patientId: 'PAT001234',
    firstName: 'Robert',
    lastName: 'Anderson',
    dateOfBirth: '1958-03-15',
    gender: 'M',
    email: 'r.anderson@email.com',
    phone: '+1-555-1001',
    address: '123 Oak Street, Springfield, IL 62701',
    emergencyContact: 'Mary Anderson',
    emergencyPhone: '+1-555-1002',
    roomNumber: '301A',
    bedNumber: '1',
    admissionDate: '2026-07-26',
    treatingPhysician: 'Dr. John Smith',
    treatingNurse: 'Emily Williams',
    allergies: ['Penicillin', 'Sulfa drugs'],
    medicalConditions: ['Type 2 Diabetes', 'Hypertension'],
    insuranceProvider: 'BlueCross BlueShield',
    insuranceNumber: 'BCB123456789',
    status: 'active',
  }

  const orders = [
    { id: 'ORD-2026-000015', medication: 'Metformin 500mg', status: 'pending', date: '2026-07-31' },
    { id: 'ORD-2026-000012', medication: 'Lisinopril 10mg', status: 'dispensed', date: '2026-07-30' },
    { id: 'ORD-2026-000008', medication: 'Warfarin 5mg', status: 'dispensed', date: '2026-07-29' },
  ]

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <button onClick={() => navigate('/patients')} className="p-2 text-slate-400 hover:text-slate-600 rounded-lg">
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h2 className="text-2xl font-bold text-slate-900">Patient Details</h2>
            <p className="text-slate-500 font-mono">{patient.patientId}</p>
          </div>
        </div>
        <button className="btn-primary">Create Order</button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <div className="card p-6">
            <h3 className="text-lg font-semibold mb-4">Current Medications</h3>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Order</th>
                  <th>Medication</th>
                  <th>Status</th>
                  <th>Date</th>
                </tr>
              </thead>
              <tbody>
                {orders.map((order) => (
                  <tr key={order.id}>
                    <td className="font-mono">{order.id}</td>
                    <td>{order.medication}</td>
                    <td>
                      <span className={`badge ${order.status === 'pending' ? 'badge-warning' : 'badge-success'}`}>
                        {order.status}
                      </span>
                    </td>
                    <td>{order.date}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="space-y-6">
          <div className="card p-6">
            <h3 className="text-lg font-semibold mb-4">Allergies</h3>
            <div className="flex flex-wrap gap-2">
              {patient.allergies.map((allergy) => (
                <span key={allergy} className="px-3 py-1 bg-red-100 text-red-800 rounded-full text-sm">
                  {allergy}
                </span>
              ))}
            </div>
          </div>

          <div className="card p-6">
            <h3 className="text-lg font-semibold mb-4">Medical Conditions</h3>
            <div className="flex flex-wrap gap-2">
              {patient.medicalConditions.map((condition) => (
                <span key={condition} className="px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm">
                  {condition}
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
