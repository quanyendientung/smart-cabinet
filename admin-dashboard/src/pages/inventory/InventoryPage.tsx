import React, { useState } from 'react'
import { Plus, Search, Package, AlertTriangle, RefreshCw } from 'lucide-react'

const mockInventory = [
  { id: '1', medication: 'Metformin 500mg', ndcCode: '0378-0228-01', quantity: 450, minQuantity: 100, maxQuantity: 1000, expirationDate: '2028-06-30', status: 'normal' },
  { id: '2', medication: 'Lisinopril 10mg', ndcCode: '0310-0105-01', quantity: 380, minQuantity: 90, maxQuantity: 900, expirationDate: '2027-12-31', status: 'normal' },
  { id: '3', medication: 'Warfarin 5mg', ndcCode: '0056-0170-70', quantity: 45, minQuantity: 50, maxQuantity: 400, expirationDate: '2027-09-30', status: 'low' },
  { id: '4', medication: 'Oxycodone 10mg', ndcCode: '0591-0388-01', quantity: 100, minQuantity: 20, maxQuantity: 200, expirationDate: '2027-03-31', status: 'normal' },
  { id: '5', medication: 'Furosemide 40mg', ndcCode: '0039-0060-10', quantity: 280, minQuantity: 50, maxQuantity: 600, expirationDate: '2028-01-31', status: 'normal' },
  { id: '6', medication: 'Insulin Glargine', ndcCode: '00024-5020-01', quantity: 15, minQuantity: 10, maxQuantity: 50, expirationDate: '2027-06-30', status: 'low' },
]

export const InventoryPage: React.FC = () => {
  const [searchTerm, setSearchTerm] = useState('')
  const [stockFilter, setStockFilter] = useState('all')

  const filteredInventory = mockInventory.filter((item) => {
    const matchesSearch = item.medication.toLowerCase().includes(searchTerm.toLowerCase()) || 
                         item.ndcCode.includes(searchTerm)
    const matchesFilter = stockFilter === 'all' || 
                         (stockFilter === 'low' && item.status === 'low') ||
                         (stockFilter === 'normal' && item.status === 'normal')
    return matchesSearch && matchesFilter
  })

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Inventory Management</h2>
          <p className="text-slate-500 mt-1">Monitor and manage medication inventory</p>
        </div>
        <div className="flex items-center gap-3">
          <button className="btn-secondary flex items-center gap-2">
            <RefreshCw className="w-4 h-4" />
            Sync Devices
          </button>
          <button className="btn-primary flex items-center gap-2">
            <Plus className="w-5 h-5" />
            Add Stock
          </button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-blue-100 text-blue-600 rounded-xl"><Package className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Total Items</p>
              <p className="text-2xl font-bold">6</p>
            </div>
          </div>
        </div>
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-emerald-100 text-emerald-600 rounded-xl"><Package className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Normal Stock</p>
              <p className="text-2xl font-bold">4</p>
            </div>
          </div>
        </div>
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-red-100 text-red-600 rounded-xl"><AlertTriangle className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Low Stock</p>
              <p className="text-2xl font-bold">2</p>
            </div>
          </div>
        </div>
        <div className="card p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-amber-100 text-amber-600 rounded-xl"><AlertTriangle className="w-6 h-6" /></div>
            <div>
              <p className="text-sm text-slate-500">Expiring Soon</p>
              <p className="text-2xl font-bold">0</p>
            </div>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col md:flex-row gap-4">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input type="text" placeholder="Search by medication name or NDC code..." value={searchTerm} onChange={(e) => setSearchTerm(e.target.value)} className="input pl-10" />
          </div>
          <select value={stockFilter} onChange={(e) => setStockFilter(e.target.value)} className="input w-full md:w-40">
            <option value="all">All Stock</option>
            <option value="normal">Normal</option>
            <option value="low">Low Stock</option>
          </select>
        </div>
      </div>

      {/* Inventory Table */}
      <div className="card overflow-hidden">
        <table className="data-table">
          <thead>
            <tr>
              <th>Medication</th>
              <th>NDC Code</th>
              <th>Current Stock</th>
              <th>Min / Max</th>
              <th>Expiration</th>
              <th>Status</th>
              <th className="text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {filteredInventory.map((item) => (
              <tr key={item.id}>
                <td className="font-medium">{item.medication}</td>
                <td className="font-mono text-sm">{item.ndcCode}</td>
                <td>
                  <div className="flex items-center gap-2">
                    <span className={item.status === 'low' ? 'text-red-600 font-medium' : ''}>{item.quantity}</span>
                    {item.status === 'low' && <AlertTriangle className="w-4 h-4 text-red-500" />}
                  </div>
                </td>
                <td>{item.minQuantity} / {item.maxQuantity}</td>
                <td>{item.expirationDate}</td>
                <td>
                  <span className={`badge ${item.status === 'normal' ? 'badge-success' : 'badge-danger'}`}>
                    {item.status === 'low' ? 'Low Stock' : 'Normal'}
                  </span>
                </td>
                <td className="text-right">
                  <button className="text-blue-600 hover:text-blue-700 text-sm font-medium">Reorder</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
