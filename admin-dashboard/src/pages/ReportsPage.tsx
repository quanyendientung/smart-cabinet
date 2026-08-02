import React from 'react'
import { BarChart3, Download, Calendar, FileText } from 'lucide-react'

const reports = [
  { id: '1', name: 'Dispense Summary', description: 'Daily dispense activity report', frequency: 'Daily' },
  { id: '2', name: 'Inventory Status', description: 'Current inventory levels and alerts', frequency: 'Weekly' },
  { id: '3', name: 'User Activity', description: 'User login and action audit', frequency: 'Monthly' },
  { id: '4', name: 'Controlled Substances', description: 'Schedule II-V medication tracking', frequency: 'Monthly' },
  { id: '5', name: 'Compliance Report', description: 'HIPAA compliance metrics', frequency: 'Quarterly' },
]

export const ReportsPage: React.FC = () => {
  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Reports</h2>
          <p className="text-slate-500 mt-1">Generate and download system reports</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {reports.map((report) => (
          <div key={report.id} className="card p-6 hover:shadow-md transition-shadow">
            <div className="flex items-start justify-between mb-4">
              <div className="p-3 bg-blue-100 text-blue-600 rounded-xl">
                <FileText className="w-6 h-6" />
              </div>
              <span className="badge badge-info">{report.frequency}</span>
            </div>
            <h3 className="text-lg font-semibold text-slate-900">{report.name}</h3>
            <p className="text-sm text-slate-500 mt-1">{report.description}</p>
            <button className="btn-outline w-full mt-4 flex items-center justify-center gap-2">
              <Download className="w-4 h-4" />
              Generate Report
            </button>
          </div>
        ))}
      </div>
    </div>
  )
}
