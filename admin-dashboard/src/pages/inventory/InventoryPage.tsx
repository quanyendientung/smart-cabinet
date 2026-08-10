import React, { useState, useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Plus, Search, Package, AlertTriangle, RefreshCw, AlertCircle } from 'lucide-react'
import { inventoryApi, extractApiError, type InventoryItem } from '../../lib/api'

const STOCK_LABELS: Record<string, string> = {
  out_of_stock: 'Out of Stock',
  critical: 'Critical',
  low: 'Low Stock',
  normal: 'Normal',
}

function formatDate(dateStr: string | null): string {
  if (!dateStr) return '-'
  try {
    return new Date(dateStr).toLocaleDateString()
  } catch {
    return dateStr
  }
}

export const InventoryPage: React.FC = () => {
  const [searchTerm, setSearchTerm] = useState('')
  const [stockFilter, setStockFilter] = useState('all')

  const {
    data: inventoryData,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: ['inventory-list'],
    queryFn: () => inventoryApi.list({ limit: 200 }),
  })

  const items: InventoryItem[] = inventoryData?.inventory ?? []

  const filteredItems: InventoryItem[] = useMemo(() => {
    return items.filter((item: InventoryItem) => {
      const term = searchTerm.toLowerCase()
      const matchesSearch =
        !term ||
        (item.medication_name ?? '').toLowerCase().includes(term) ||
        item.medication_id.toLowerCase().includes(term) ||
        (item.lot_number ?? '').toLowerCase().includes(term) ||
        (item.bin_location ?? '').toLowerCase().includes(term)
      const matchesFilter =
        stockFilter === 'all' ||
        item.stock_status === stockFilter ||
        (stockFilter === 'low' && (item.stock_status === 'low' || item.stock_status === 'critical')) ||
        (stockFilter === 'out_of_stock' && item.stock_status === 'out_of_stock')
      return matchesSearch && matchesFilter
    })
  }, [items, searchTerm, stockFilter])

  const apiError = error ? extractApiError(error, 'Failed to load inventory') : null

  const totalCount = inventoryData?.total ?? 0
  const lowStockCount = inventoryData?.low_stock_count ?? 0
  const expiringCount = inventoryData?.expiring_count ?? 0
  const normalCount = items.filter((i) => i.stock_status === 'normal').length

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Inventory Management</h2>
          <p className="text-slate-500 mt-1">Monitor and manage medication inventory</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            className="btn-secondary flex items-center gap-2"
            onClick={() => refetch()}
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
          <button className="btn-primary flex items-center gap-2">
            <Plus className="w-5 h-5" />
            Add Stock
          </button>
        </div>
      </div>

      {apiError && (
        <div className="flex items-center gap-3 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
          <AlertCircle className="w-5 h-5 shrink-0" />
          <span>{apiError.message}</span>
        </div>
      )}

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-blue-100 text-blue-600 rounded-xl"><Package className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Total Items</p>
              <p className="text-2xl font-bold">{isLoading ? '…' : totalCount}</p>
            </div>
          </div>
        </div>
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-emerald-100 text-emerald-600 rounded-xl"><Package className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Normal Stock</p>
              <p className="text-2xl font-bold">{isLoading ? '…' : normalCount}</p>
            </div>
          </div>
        </div>
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-red-100 text-red-600 rounded-xl"><AlertTriangle className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Low / Critical</p>
              <p className="text-2xl font-bold">{isLoading ? '…' : lowStockCount}</p>
            </div>
          </div>
        </div>
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-amber-100 text-amber-600 rounded-xl"><AlertTriangle className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Expiring Soon</p>
              <p className="text-2xl font-bold">{isLoading ? '…' : expiringCount}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col md:flex-row gap-4">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input
              type="text"
              placeholder="Search by medication name, NDC, lot, or bin..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="input pl-10"
            />
          </div>
          <select
            value={stockFilter}
            onChange={(e) => setStockFilter(e.target.value)}
            className="input w-full md:w-40"
          >
            <option value="all">All Stock</option>
            <option value="normal">Normal</option>
            <option value="low">Low Stock</option>
            <option value="out_of_stock">Out of Stock</option>
          </select>
        </div>
      </div>

      {/* Inventory Table */}
      <div className="card overflow-hidden">
        <table className="data-table">
          <thead>
            <tr>
              <th>Medication</th>
              <th>Lot / Bin</th>
              <th>Current Stock</th>
              <th>Min / Max</th>
              <th>Expiration</th>
              <th>Device</th>
              <th>Status</th>
              <th className="text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {isLoading && (
              <tr>
                <td colSpan={8} className="p-8 text-center text-slate-400">
                  Loading inventory...
                </td>
              </tr>
            )}
            {!isLoading && filteredItems.length === 0 && (
              <tr>
                <td colSpan={8} className="p-12 text-center text-slate-500">
                  No inventory items found
                </td>
              </tr>
            )}
            {filteredItems.map((item: InventoryItem) => (
              <tr key={item.id}>
                <td>
                  <p className="font-medium">{item.medication_name ?? item.medication_id}</p>
                  <p className="text-xs text-slate-400 font-mono">{item.medication_id}</p>
                </td>
                <td>
                  <p className="font-mono text-sm">{item.lot_number ?? '-'}</p>
                  <p className="text-xs text-slate-400">{item.bin_location ? `Bin ${item.bin_location}` : ''}</p>
                </td>
                <td>
                  <div className="flex items-center gap-2">
                    <span className={item.stock_status !== 'normal' ? 'text-red-600 font-medium' : ''}>
                      {item.quantity}
                    </span>
                    {item.stock_status !== 'normal' && (
                      <AlertTriangle className="w-4 h-4 text-red-500" />
                    )}
                  </div>
                </td>
                <td>
                  {item.minimum_quantity} / {item.maximum_quantity ?? '-'}
                </td>
                <td>
                  <span className={item.is_expiring_soon ? 'text-amber-600 font-medium' : ''}>
                    {formatDate(item.expiration_date)}
                    {item.days_until_expiry != null && item.days_until_expiry >= 0 && (
                      <span className="ml-1 text-xs text-slate-400">
                        ({item.days_until_expiry}d)
                      </span>
                    )}
                  </span>
                </td>
                <td className="text-sm text-slate-600">
                  {item.device_name ?? item.device_id ?? '-'}
                </td>
                <td>
                  <span
                    className={`badge ${
                      item.stock_status === 'normal'
                        ? 'bg-emerald-100 text-emerald-800'
                        : item.stock_status === 'out_of_stock'
                        ? 'bg-slate-100 text-slate-800'
                        : 'bg-red-100 text-red-800'
                    }`}
                  >
                    {STOCK_LABELS[item.stock_status] ?? item.stock_status}
                  </span>
                </td>
                <td className="text-right">
                  <button className="text-blue-600 hover:text-blue-700 text-sm font-medium">
                    Reorder
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {!isLoading && filteredItems.length > 0 && (
          <div className="px-4 py-3 border-t border-slate-100 text-sm text-slate-500 text-right">
            Showing {filteredItems.length} of {totalCount} items
            {totalCount >= 200 && (
              <span className="ml-1 text-amber-600">(server cap reached)</span>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
