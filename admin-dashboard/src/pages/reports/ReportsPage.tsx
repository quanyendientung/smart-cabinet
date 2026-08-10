import React, { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  FileText,
  Download,
  Calendar,
  Search,
  CheckCircle2,
  XCircle,
  Loader2,
  AlertCircle,
  RefreshCw,
  Clipboard,
  Package,
  Shield,
  User as UserIcon,
  DollarSign,
  Settings as SettingsIcon,
  BarChart3,
} from 'lucide-react'
import {
  reportsApi,
  extractApiError,
  type GenerateReportRequest,
  type ReportMeta,
  type ReportJob,
  type ReportType,
  type ReportFormat,
} from '../../lib/api'

// ── Category metadata (icons / colors only — names come from the server) ───────

const categoryIcons: Record<string, React.ElementType> = {
  Dispensing: Clipboard,
  Inventory: Package,
  Compliance: Shield,
  Patient: UserIcon,
  Financial: DollarSign,
  Administrative: SettingsIcon,
}

const categoryColors: Record<string, string> = {
  Dispensing: 'bg-blue-100 text-blue-600',
  Inventory: 'bg-emerald-100 text-emerald-600',
  Compliance: 'bg-purple-100 text-purple-600',
  Patient: 'bg-pink-100 text-pink-600',
  Financial: 'bg-amber-100 text-amber-600',
  Administrative: 'bg-slate-100 text-slate-600',
}

const DATE_PRESETS: Array<{ key: string; label: string; start: () => string; end: () => string }> = [
  {
    key: 'today',
    label: 'Today',
    start: () => new Date().toISOString().slice(0, 10),
    end: () => new Date().toISOString().slice(0, 10),
  },
  {
    key: 'last_7',
    label: 'Last 7 Days',
    start: () => {
      const d = new Date()
      d.setDate(d.getDate() - 6)
      return d.toISOString().slice(0, 10)
    },
    end: () => new Date().toISOString().slice(0, 10),
  },
  {
    key: 'last_30',
    label: 'Last 30 Days',
    start: () => {
      const d = new Date()
      d.setDate(d.getDate() - 29)
      return d.toISOString().slice(0, 10)
    },
    end: () => new Date().toISOString().slice(0, 10),
  },
  {
    key: 'this_month',
    label: 'This Month',
    start: () => {
      const d = new Date()
      return new Date(d.getFullYear(), d.getMonth(), 1).toISOString().slice(0, 10)
    },
    end: () => new Date().toISOString().slice(0, 10),
  },
  {
    key: 'this_year',
    label: 'This Year',
    start: () => `${new Date().getFullYear()}-01-01`,
    end: () => new Date().toISOString().slice(0, 10),
  },
]

interface LocalJob extends ReportJob {
  report_type: string
  format: ReportFormat
  createdAt: number
}

const formatTimestamp = (timestamp: number) => {
  const date = new Date(timestamp)
  return date.toLocaleString()
}

export const ReportsPage: React.FC = () => {
  const queryClient = useQueryClient()

  const [showGenerator, setShowGenerator] = useState(false)
  const [selectedReport, setSelectedReport] = useState<ReportMeta | null>(null)
  const [datePreset, setDatePreset] = useState<string>('last_30')
  const [format, setFormat] = useState<ReportFormat>('pdf')
  const [searchTerm, setSearchTerm] = useState('')
  const [recentJobs, setRecentJobs] = useState<LocalJob[]>([])
  const [downloadError, setDownloadError] = useState<string | null>(null)

  // ── Server data: list of available report types ────────────────────────────

  const {
    data: reportList,
    isLoading: listLoading,
    isError: listError,
    error: listErrorObj,
    refetch: refetchList,
    isFetching: listFetching,
  } = useQuery({
    queryKey: ['reports'],
    queryFn: () => reportsApi.list(),
  })

  // ── Generate mutation ─────────────────────────────────────────────────────

  const generateMutation = useMutation({
    mutationFn: (payload: GenerateReportRequest) => reportsApi.generate(payload),
    onSuccess: (job) => {
      setRecentJobs((prev) => [
        {
          ...job,
          report_type: selectedReport?.type || 'unknown',
          format,
          createdAt: Date.now(),
        },
        ...prev,
      ].slice(0, 10))
      setShowGenerator(false)
      setSelectedReport(null)
      // Begin polling the job until completion
      pollUntilDone(job.report_id)
    },
    onError: (err) => {
      setDownloadError(extractApiError(err, 'Failed to generate report').message)
    },
  })

  // ── Poll a single job until it lands in completed/failed ─────────────────

  const pollUntilDone = async (reportId: string) => {
    let cancelled = false
    for (let attempt = 0; attempt < 30; attempt++) {
      try {
        const status = await reportsApi.status(reportId)
        setRecentJobs((prev) =>
          prev.map((j) =>
            j.report_id === reportId
              ? {
                  ...j,
                  status: status.status,
                  download_url: status.download_url || j.download_url,
                  message: status.message || j.message,
                }
              : j,
          ),
        )
        if (status.status === 'completed' || status.status === 'failed') {
          cancelled = true
          break
        }
      } catch {
        // ignore polling failures
      }
      await new Promise((resolve) => setTimeout(resolve, 2000))
    }
    if (!cancelled) {
      // Surface a soft message; user can still retry by hitting Refresh.
      setDownloadError(null)
    }
  }

  // ── Manual refresh of a single job ───────────────────────────────────────

  const statusMutation = useMutation({
    mutationFn: (id: string) => reportsApi.status(id),
    onSuccess: (status, id) => {
      setRecentJobs((prev) =>
        prev.map((j) =>
          j.report_id === id
            ? {
                ...j,
                status: status.status,
                download_url: status.download_url || j.download_url,
                message: status.message || j.message,
              }
            : j,
        ),
      )
    },
  })

  // ── Download handler (direct blob fetch) ─────────────────────────────────

  const downloadMutation = useMutation({
    mutationFn: ({ id }: { id: string; fmt: ReportFormat }) =>
      reportsApi.download(id),
    onSuccess: (blob, vars) => {
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      const ext = vars.fmt === 'pdf' ? 'pdf' : vars.fmt === 'xlsx' ? 'xlsx' : 'csv'
      a.download = `${vars.id}.${ext}`
      document.body.appendChild(a)
      a.click()
      a.remove()
      window.URL.revokeObjectURL(url)
      setDownloadError(null)
    },
    onError: (err) => {
      setDownloadError(extractApiError(err, 'Download failed').message)
    },
  })

  // ── Derived data ─────────────────────────────────────────────────────────

  const grouped = useMemo(() => {
    const list = reportList ?? []
    const groups: Record<string, ReportMeta[]> = {}
    list.forEach((r) => {
      const cat = r.category || 'Other'
      if (!groups[cat]) groups[cat] = []
      groups[cat].push(r)
    })
    return groups
  }, [reportList])

  const filteredGroups = useMemo(() => {
    const term = searchTerm.trim().toLowerCase()
    const result: Record<string, ReportMeta[]> = {}
    Object.entries(grouped).forEach(([cat, items]) => {
      const matched = items.filter(
        (r) =>
          r.name.toLowerCase().includes(term) ||
          r.description.toLowerCase().includes(term) ||
          r.type.toLowerCase().includes(term),
      )
      if (matched.length > 0) result[cat] = matched
    })
    return result
  }, [grouped, searchTerm])

  const totalReports = reportList?.length ?? 0
  const completedThisRun = recentJobs.filter((j) => j.status === 'completed').length
  const pending = recentJobs.filter(
    (j) => j.status === 'pending' || j.status === 'processing',
  ).length

  const handleGenerate = () => {
    if (!selectedReport) return
    const preset = DATE_PRESETS.find((p) => p.key === datePreset)
    const payload: GenerateReportRequest = {
      report_type: selectedReport.type as ReportType,
      format,
      filters: {
        date_preset: preset?.key,
        start_date: preset?.start(),
        end_date: preset?.end(),
      },
    }
    setDownloadError(null)
    generateMutation.mutate(payload)
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Reports</h2>
          <p className="text-slate-500 mt-1">
            Generate and download system reports
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => {
              refetchList()
              queryClient.invalidateQueries({ queryKey: ['reports'] })
            }}
            className="btn-secondary flex items-center gap-2"
            disabled={listFetching}
          >
            <RefreshCw className={`w-4 h-4 ${listFetching ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <button
            onClick={() => setShowGenerator(true)}
            className="btn-primary flex items-center gap-2"
            disabled={listLoading || !reportList?.length}
          >
            <FileText className="w-5 h-5" />
            Generate Report
          </button>
        </div>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <StatCard label="Available Reports" value={String(totalReports)} icon={FileText} color="blue" />
        <StatCard label="Completed (this session)" value={String(completedThisRun)} icon={CheckCircle2} color="emerald" />
        <StatCard label="Pending" value={String(pending)} icon={Clock} color="amber" />
        <StatCard label="Categories" value={String(Object.keys(grouped).length)} icon={BarChart3} color="purple" />
      </div>

      {/* Download / mutation error banner */}
      {(listError || downloadError) && (
        <div
          role="alert"
          className="card p-4 bg-red-50 border-red-200 flex items-start gap-2 text-red-700"
        >
          <AlertCircle className="w-5 h-5 mt-0.5 flex-shrink-0" />
          <div>
            {listError && (
              <p>Failed to load report catalog: {extractApiError(listErrorObj, 'Unknown').message}</p>
            )}
            {downloadError && <p>{downloadError}</p>}
          </div>
        </div>
      )}

      {/* Recent jobs */}
      <div className="card p-6">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-lg font-semibold text-slate-900">Recent Reports</h3>
        </div>

        {recentJobs.length === 0 ? (
          <p className="text-sm text-slate-500">
            No reports generated in this session yet. Choose a report
            type below and click <em>Generate</em>.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Report</th>
                  <th>Generated</th>
                  <th>Status</th>
                  <th className="text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {recentJobs.map((job) => {
                  const meta = reportList?.find((r) => r.type === job.report_type)
                  return (
                    <tr key={job.report_id}>
                      <td>
                        <p className="font-medium">{meta?.name || job.report_type}</p>
                        <p className="text-xs text-slate-500 font-mono">{job.report_id}</p>
                      </td>
                      <td className="text-slate-500">{formatTimestamp(job.createdAt)}</td>
                      <td>
                        <StatusPill status={job.status} />
                      </td>
                      <td className="text-right">
                        <div className="flex items-center justify-end gap-2">
                          <button
                            onClick={() => statusMutation.mutate(job.report_id)}
                            className="text-slate-500 hover:text-slate-700 text-sm"
                            disabled={statusMutation.isPending}
                          >
                            <RefreshCw className={`w-4 h-4 ${statusMutation.isPending ? 'animate-spin' : ''}`} />
                          </button>
                          <button
                            onClick={() =>
                              downloadMutation.mutate({ id: job.report_id, fmt: job.format })
                            }
                            disabled={
                              job.status !== 'completed' ||
                              downloadMutation.isPending
                            }
                            className="text-blue-600 hover:text-blue-700 text-sm font-medium flex items-center gap-1 disabled:opacity-50 disabled:cursor-not-allowed"
                          >
                            <Download className="w-4 h-4" />
                            Download
                          </button>
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Catalog */}
      {listLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="card p-6 animate-pulse">
              <div className="h-5 bg-slate-200 rounded w-2/3 mb-3" />
              <div className="h-4 bg-slate-200 rounded w-full mb-2" />
              <div className="h-4 bg-slate-200 rounded w-1/2" />
            </div>
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {Object.entries(filteredGroups).map(([category, items]) => {
            const Icon = categoryIcons[category] || FileText
            return (
              <div key={category} className="card p-6">
                <div className="flex items-center gap-3 mb-4">
                  <div className={`p-3 rounded-xl ${categoryColors[category] || 'bg-slate-100 text-slate-600'}`}>
                    <Icon className="w-6 h-6" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-slate-900">{category}</h3>
                    <p className="text-sm text-slate-500">{items.length} report{items.length === 1 ? '' : 's'}</p>
                  </div>
                </div>
                <div className="space-y-2">
                  {items.slice(0, 5).map((report) => (
                    <button
                      key={report.type}
                      onClick={() => {
                        setSelectedReport(report)
                        setShowGenerator(true)
                      }}
                      className="w-full text-left p-3 bg-slate-50 hover:bg-slate-100 rounded-lg transition-colors"
                    >
                      <p className="text-sm font-medium text-slate-900">{report.name}</p>
                      <p className="text-xs text-slate-500 mt-0.5 line-clamp-2">
                        {report.description}
                      </p>
                    </button>
                  ))}
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Generator modal */}
      {showGenerator && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-4xl max-h-[90vh] overflow-hidden animate-slide-in">
            <div className="p-6 border-b border-slate-200">
              <div className="flex items-center justify-between">
                <h3 className="text-xl font-bold text-slate-900">Generate Report</h3>
                <button
                  onClick={() => setShowGenerator(false)}
                  className="p-2 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg"
                  aria-label="Close"
                >
                  <XCircle className="w-5 h-5" />
                </button>
              </div>
            </div>

            <div className="p-6 overflow-y-auto max-h-[calc(90vh-180px)]">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                <div className="space-y-4">
                  <h4 className="font-semibold text-slate-900">Select Report Type</h4>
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
                  <div className="space-y-4 max-h-96 overflow-y-auto">
                    {Object.entries(filteredGroups).map(([category, items]) => {
                      const Icon = categoryIcons[category] || FileText
                      return (
                        <div key={category}>
                          <div className="flex items-center gap-2 mb-2">
                            <div className={`p-1.5 rounded-lg ${categoryColors[category] || 'bg-slate-100 text-slate-600'}`}>
                              <Icon className="w-4 h-4" />
                            </div>
                            <span className="font-medium text-slate-700">{category}</span>
                          </div>
                          <div className="space-y-1 ml-8">
                            {items.map((report) => (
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
                                <p className="text-xs text-slate-500 mt-0.5 line-clamp-2">
                                  {report.description}
                                </p>
                              </button>
                            ))}
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </div>

                <div className="space-y-6">
                  {selectedReport ? (
                    <>
                      <div className="card p-4 bg-blue-50 border-2 border-blue-200">
                        <h4 className="font-semibold text-slate-900">{selectedReport.name}</h4>
                        <p className="text-sm text-slate-600 mt-1">
                          {selectedReport.description}
                        </p>
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-2">
                          Date Range
                        </label>
                        <select
                          value={datePreset}
                          onChange={(e) => setDatePreset(e.target.value)}
                          className="input"
                        >
                          {DATE_PRESETS.map((preset) => (
                            <option key={preset.key} value={preset.key}>
                              {preset.label}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-2">
                          Output Format
                        </label>
                        <div className="grid grid-cols-2 gap-3">
                          <FormatButton current={format} value="pdf" onSelect={setFormat} label="PDF" />
                          <FormatButton current={format} value="xlsx" onSelect={setFormat} label="Excel" />
                        </div>
                      </div>

                      <p className="text-xs text-slate-500">
                        Reports run asynchronously on the server. You can
                        leave this modal and the recent-reports table will
                        update when the job finishes.
                      </p>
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

            <div className="p-6 border-t border-slate-200 bg-slate-50">
              <div className="flex items-center justify-end gap-3">
                <button onClick={() => setShowGenerator(false)} className="btn-secondary">
                  Cancel
                </button>
                <button
                  onClick={handleGenerate}
                  disabled={!selectedReport || generateMutation.isPending}
                  className="btn-primary flex items-center gap-2"
                >
                  {generateMutation.isPending ? (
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
    </div>
  )
}

// ── Small helper components ─────────────────────────────────────────────────

const StatCard: React.FC<{
  label: string
  value: string
  icon: React.ElementType
  color: 'blue' | 'emerald' | 'amber' | 'purple'
}> = ({ label, value, icon: Icon, color }) => {
  const map = {
    blue: 'bg-blue-100 text-blue-600',
    emerald: 'bg-emerald-100 text-emerald-600',
    amber: 'bg-amber-100 text-amber-600',
    purple: 'bg-purple-100 text-purple-600',
  }
  return (
    <div className="card p-6">
      <div className="flex items-center gap-4">
        <div className={`p-3 rounded-xl ${map[color]}`}>
          <Icon className="w-6 h-6" />
        </div>
        <div>
          <p className="text-sm text-slate-500">{label}</p>
          <p className="text-2xl font-bold">{value}</p>
        </div>
      </div>
    </div>
  )
}

const StatusPill: React.FC<{ status: ReportJob['status'] }> = ({ status }) => {
  if (status === 'completed') {
    return (
      <span className="badge badge-success flex items-center gap-1 w-fit">
        <CheckCircle2 className="w-3 h-3" />
        Completed
      </span>
    )
  }
  if (status === 'failed') {
    return (
      <span className="badge badge-danger flex items-center gap-1 w-fit">
        <XCircle className="w-3 h-3" />
        Failed
      </span>
    )
  }
  return (
    <span className="badge badge-warning flex items-center gap-1 w-fit">
      <Loader2 className="w-3 h-3 animate-spin" />
      {status === 'pending' ? 'Pending' : 'Processing'}
    </span>
  )
}

const FormatButton: React.FC<{
  current: ReportFormat
  value: ReportFormat
  onSelect: (v: ReportFormat) => void
  label: string
}> = ({ current, value, onSelect, label }) => (
  <button
    onClick={() => onSelect(value)}
    className={`p-3 rounded-lg border-2 transition-colors ${
      current === value
        ? 'border-blue-500 bg-blue-50'
        : 'border-slate-200 hover:border-slate-300'
    }`}
  >
    <p className="text-sm font-medium">{label}</p>
  </button>
)

// We use Clock via lucide-react inline below so we don't need an extra import
// at the top of the file.
const Clock: React.FC<{ className?: string }> = ({ className }) => (
  <Calendar className={className} />
)
