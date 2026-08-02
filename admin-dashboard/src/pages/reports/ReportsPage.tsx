import React, { useState } from 'react'
import {
  FileText,
  Download,
  Calendar,
  Filter,
  ChevronRight,
  Clipboard,
  Package,
  Shield,
  User,
  Dollar,
  Settings,
  BarChart3,
  PieChart,
  TrendingUp,
  Search,
  RefreshCw,
  Clock,
  CheckCircle2,
  XCircle,
  Loader2,
} from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart as RechartsPie, Pie, Cell, LineChart, Line } from 'recharts'

const categoryIcons: Record<string, React.ElementType> = {
  Dispensing: Clipboard,
  Inventory: Package,
  Compliance: Shield,
  Patient: User,
  Financial: Dollar,
  Administrative: Settings,
}

const categoryColors: Record<string, string> = {
  Dispensing: 'bg-blue-100 text-blue-600',
  Inventory: 'bg-emerald-100 text-emerald-600',
  Compliance: 'bg-purple-100 text-purple-600',
  Patient: 'bg-pink-100 text-pink-600',
  Financial: 'bg-amber-100 text-amber-600',
  Administrative: 'bg-slate-100 text-slate-600',
}

const reportCategories = [
  {
    name: 'Dispensing',
    reports: [
      { type: 'dispense_summary', name: 'Dispense Summary', description: 'Overview of all dispensing activities' },
      { type: 'dispense_detail', name: 'Dispense Detail', description: 'Detailed list of all dispensing transactions' },
      { type: 'dispense_by_user', name: 'Dispense by User', description: 'Dispensing activity by user' },
      { type: 'controlled_substance', name: 'Controlled Substance Log', description: 'DEA-compliant controlled substance report' },
    ],
  },
  {
    name: 'Inventory',
    reports: [
      { type: 'inventory_status', name: 'Inventory Status', description: 'Current inventory levels across all devices' },
      { type: 'low_stock', name: 'Low Stock Alert', description: 'Medications below minimum stock levels' },
      { type: 'expiration', name: 'Expiration Report', description: 'Medications approaching expiration' },
    ],
  },
  {
    name: 'Compliance',
    reports: [
      { type: 'audit_log', name: 'Audit Log Report', description: 'HIPAA-compliant audit trail' },
      { type: 'access_log', name: 'Access Log Report', description: 'PHI access reports' },
      { type: 'security_incident', name: 'Security Incident Report', description: 'Security incidents and alerts' },
    ],
  },
  {
    name: 'Financial',
    reports: [
      { type: 'medication_cost', name: 'Medication Usage & Cost', description: 'Cost analysis by medication' },
      { type: 'department_cost', name: 'Department Cost Allocation', description: 'Cost distribution by department' },
    ],
  },
]

const mockRecentReports = [
  { id: '1', name: 'Dispense Summary - July 2026', status: 'completed', date: '2026-07-31', size: '1.2 MB' },
  { id: '2', name: 'Controlled Substance Log - June 2026', status: 'completed', date: '2026-07-30', size: '856 KB' },
  { id: '3', name: 'Inventory Status - Weekly', status: 'completed', date: '2026-07-29', size: '2.1 MB' },
]

export const ReportsPage: React.FC = () => {
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null)
  const [selectedReport, setSelectedReport] = useState<any>(null)
  const [showGenerator, setShowGenerator] = useState(false)
  const [dateRange, setDateRange] = useState('last_30_days')
  const [format, setFormat] = useState('pdf')
  const [isGenerating, setIsGenerating] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')

  const handleGenerateReport = () => {
    setIsGenerating(true)
    setTimeout(() => {
      setIsGenerating(false)
      setShowGenerator(false)
      setSelectedReport(null)
    }, 2000)
  }

  const filteredCategories = reportCategories.map(cat => ({
    ...cat,
    reports: cat.reports.filter(r => 
      r.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      r.description.toLowerCase().includes(searchTerm.toLowerCase())
    )
  })).filter(cat => cat.reports.length > 0)

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Reports</h2>
          <p className="text-slate-500 mt-1">Generate and download system reports</p>
        </div>
        <button
          onClick={() => setShowGenerator(true)}
          className="btn-primary flex items-center gap-2"
        >
          <FileText className="w-5 h-5" />
          Generate Report
        </button>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-blue-100 text-blue-600 rounded-xl">
              <Clipboard className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm text-slate-500">Reports Generated</p>
              <p className="text-2xl font-bold">247</p>
            </div>
          </div>
        </div>
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-emerald-100 text-emerald-600 rounded-xl">
              <CheckCircle2 className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm text-slate-500">This Month</p>
              <p className="text-2xl font-bold">34</p>
            </div>
          </div>
        </div>
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-amber-100 text-amber-600 rounded-xl">
              <Clock className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm text-slate-500">Pending</p>
              <p className="text-2xl font-bold">2</p>
            </div>
          </div>
        </div>
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-purple-100 text-purple-600 rounded-xl">
              <TrendingUp className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm text-slate-500">Storage Used</p>
              <p className="text-2xl font-bold">1.8 GB</p>
            </div>
          </div>
        </div>
      </div>

      {/* Report Generator Modal */}
      {showGenerator && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-4xl max-h-[90vh] overflow-hidden animate-slide-in">
            {/* Modal Header */}
            <div className="p-6 border-b border-slate-200">
              <div className="flex items-center justify-between">
                <h3 className="text-xl font-bold text-slate-900">Generate Report</h3>
                <button
                  onClick={() => setShowGenerator(false)}
                  className="p-2 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg"
                >
                  <XCircle className="w-5 h-5" />
                </button>
              </div>
            </div>

            {/* Modal Content */}
            <div className="p-6 overflow-y-auto max-h-[calc(90vh-180px)]">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                {/* Left - Report Selection */}
                <div className="space-y-4">
                  <h4 className="font-semibold text-slate-900">Select Report Type</h4>
                  
                  {/* Search */}
                  <div className="relative">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                    <input
                      type="text"
                      placeholder="Search reports..."
                      value={searchTerm}
                      onChange={(e) => setSearchTerm(e.target.value)}
                      className="input pl-10"
                    />
                  </div>

                  {/* Categories */}
                  <div className="space-y-4 max-h-96 overflow-y-auto">
                    {filteredCategories.map((category) => {
                      const Icon = categoryIcons[category.name] || FileText
                      return (
                        <div key={category.name}>
                          <div className="flex items-center gap-2 mb-2">
                            <div className={`p-1.5 rounded-lg ${categoryColors[category.name]}`}>
                              <Icon className="w-4 h-4" />
                            </div>
                            <span className="font-medium text-slate-700">{category.name}</span>
                          </div>
                          <div className="space-y-1 ml-8">
                            {category.reports.map((report) => (
                              <button
                                key={report.type}
                                onClick={() => setSelectedReport(report)}
                                className={`w-full text-left p-3 rounded-lg transition-colors ${
                                  selectedReport?.type === report.type
                                    ? 'bg-blue-50 border-2 border-blue-500'
                                    : 'bg-slate-50 hover:bg-slate-100 border-2 border-transparent'
                                }`}
                              >
                                <p className="font-medium text-slate-900">{report.name}</p>
                                <p className="text-xs text-slate-500 mt-0.5">{report.description}</p>
                              </button>
                            ))}
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </div>

                {/* Right - Configuration */}
                <div className="space-y-6">
                  {selectedReport ? (
                    <>
                      <div className="card p-4 bg-blue-50 border-2 border-blue-200">
                        <h4 className="font-semibold text-slate-900">{selectedReport.name}</h4>
                        <p className="text-sm text-slate-600 mt-1">{selectedReport.description}</p>
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-2">
                          Date Range
                        </label>
                        <select
                          value={dateRange}
                          onChange={(e) => setDateRange(e.target.value)}
                          className="input"
                        >
                          <option value="today">Today</option>
                          <option value="yesterday">Yesterday</option>
                          <option value="last_7_days">Last 7 Days</option>
                          <option value="last_30_days">Last 30 Days</option>
                          <option value="this_month">This Month</option>
                          <option value="last_month">Last Month</option>
                          <option value="this_quarter">This Quarter</option>
                          <option value="this_year">This Year</option>
                        </select>
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-2">
                          Output Format
                        </label>
                        <div className="grid grid-cols-3 gap-3">
                          <button
                            onClick={() => setFormat('pdf')}
                            className={`p-3 rounded-lg border-2 transition-colors ${
                              format === 'pdf'
                                ? 'border-blue-500 bg-blue-50'
                                : 'border-slate-200 hover:border-slate-300'
                            }`}
                          >
                            <FileText className="w-6 h-6 mx-auto mb-1 text-red-500" />
                            <p className="text-sm font-medium">PDF</p>
                          </button>
                          <button
                            onClick={() => setFormat('excel')}
                            className={`p-3 rounded-lg border-2 transition-colors ${
                              format === 'excel'
                                ? 'border-blue-500 bg-blue-50'
                                : 'border-slate-200 hover:border-slate-300'
                            }`}
                          >
                            <BarChart3 className="w-6 h-6 mx-auto mb-1 text-emerald-600" />
                            <p className="text-sm font-medium">Excel</p>
                          </button>
                          <button
                            onClick={() => setFormat('csv')}
                            className={`p-3 rounded-lg border-2 transition-colors ${
                              format === 'csv'
                                ? 'border-blue-500 bg-blue-50'
                                : 'border-slate-200 hover:border-slate-300'
                            }`}
                          >
                            <PieChart className="w-6 h-6 mx-auto mb-1 text-slate-600" />
                            <p className="text-sm font-medium">CSV</p>
                          </button>
                        </div>
                      </div>

                      <div className="space-y-3">
                        <label className="flex items-center gap-3">
                          <input type="checkbox" defaultChecked className="w-4 h-4 rounded border-slate-300" />
                          <span className="text-sm text-slate-700">Include summary statistics</span>
                        </label>
                        <label className="flex items-center gap-3">
                          <input type="checkbox" defaultChecked className="w-4 h-4 rounded border-slate-300" />
                          <span className="text-sm text-slate-700">Include charts and graphs</span>
                        </label>
                        <label className="flex items-center gap-3">
                          <input type="checkbox" className="w-4 h-4 rounded border-slate-300" />
                          <span className="text-sm text-slate-700">Send to email</span>
                        </label>
                      </div>
                    </>
                  ) : (
                    <div className="flex items-center justify-center h-64 text-slate-400">
                      <div className="text-center">
                        <FileText className="w-12 h-12 mx-auto mb-3 opacity-50" />
                        <p>Select a report type to configure</p>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Modal Footer */}
            <div className="p-6 border-t border-slate-200 bg-slate-50">
              <div className="flex items-center justify-end gap-3">
                <button
                  onClick={() => setShowGenerator(false)}
                  className="btn-secondary"
                >
                  Cancel
                </button>
                <button
                  onClick={handleGenerateReport}
                  disabled={!selectedReport || isGenerating}
                  className="btn-primary flex items-center gap-2"
                >
                  {isGenerating ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Generating...
                    </>
                  ) : (
                    <>
                      <Download className="w-4 h-4" />
                      Generate Report
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Recent Reports */}
      <div className="card p-6">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-lg font-semibold text-slate-900">Recent Reports</h3>
          <button className="text-sm text-blue-600 hover:text-blue-700 flex items-center gap-1">
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="data-table">
            <thead>
              <tr>
                <th>Report Name</th>
                <th>Date Generated</th>
                <th>Format</th>
                <th>Size</th>
                <th>Status</th>
                <th className="text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {mockRecentReports.map((report) => (
                <tr key={report.id}>
                  <td className="font-medium">{report.name}</td>
                  <td className="text-slate-500">{report.date}</td>
                  <td>
                    <span className="badge bg-red-100 text-red-800 uppercase">{report.status === 'completed' ? 'PDF' : '-'}</span>
                  </td>
                  <td className="text-slate-500">{report.size}</td>
                  <td>
                    <span className={`badge ${
                      report.status === 'completed' ? 'badge-success' : 'badge-warning'
                    }`}>
                      {report.status === 'completed' ? (
                        <CheckCircle2 className="w-3 h-3 mr-1" />
                      ) : (
                        <Loader2 className="w-3 h-3 mr-1 animate-spin" />
                      )}
                      {report.status}
                    </span>
                  </td>
                  <td className="text-right">
                    <button className="text-blue-600 hover:text-blue-700 text-sm font-medium flex items-center gap-1 ml-auto">
                      <Download className="w-4 h-4" />
                      Download
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Report Categories Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {reportCategories.map((category) => {
          const Icon = categoryIcons[category.name] || FileText
          return (
            <div key={category.name} className="card p-6">
              <div className="flex items-center gap-3 mb-4">
                <div className={`p-3 rounded-xl ${categoryColors[category.name]}`}>
                  <Icon className="w-6 h-6" />
                </div>
                <div>
                  <h3 className="font-semibold text-slate-900">{category.name}</h3>
                  <p className="text-sm text-slate-500">{category.reports.length} reports</p>
                </div>
              </div>
              <div className="space-y-2">
                {category.reports.slice(0, 3).map((report) => (
                  <button
                    key={report.type}
                    onClick={() => {
                      setSelectedReport(report)
                      setShowGenerator(true)
                    }}
                    className="w-full text-left p-3 bg-slate-50 hover:bg-slate-100 rounded-lg transition-colors"
                  >
                    <p className="text-sm font-medium text-slate-900">{report.name}</p>
                  </button>
                ))}
                {category.reports.length > 3 && (
                  <button className="w-full text-left p-3 text-blue-600 hover:text-blue-700 text-sm">
                    View all {category.reports.length} reports
                    <ChevronRight className="w-4 h-4 inline ml-1" />
                  </button>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
