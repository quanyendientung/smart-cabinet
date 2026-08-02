import React from 'react'
import { Settings, User, Bell, Shield, Database, Palette, Key, Users } from 'lucide-react'

export const SettingsPage: React.FC = () => {
  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Settings</h2>
        <p className="text-slate-500 mt-1">Configure system settings and preferences</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Sidebar */}
        <div className="lg:col-span-1">
          <div className="card p-4 space-y-1">
            <button className="w-full flex items-center gap-3 p-3 text-left rounded-lg bg-blue-50 text-blue-700">
              <User className="w-5 h-5" />
              <span className="font-medium">Profile</span>
            </button>
            <button className="w-full flex items-center gap-3 p-3 text-left rounded-lg hover:bg-slate-50 text-slate-600">
              <Bell className="w-5 h-5" />
              <span>Notifications</span>
            </button>
            <button className="w-full flex items-center gap-3 p-3 text-left rounded-lg hover:bg-slate-50 text-slate-600">
              <Shield className="w-5 h-5" />
              <span>Security</span>
            </button>
            <button className="w-full flex items-center gap-3 p-3 text-left rounded-lg hover:bg-slate-50 text-slate-600">
              <Users className="w-5 h-5" />
              <span>Team</span>
            </button>
            <button className="w-full flex items-center gap-3 p-3 text-left rounded-lg hover:bg-slate-50 text-slate-600">
              <Database className="w-5 h-5" />
              <span>Data & Privacy</span>
            </button>
            <button className="w-full flex items-center gap-3 p-3 text-left rounded-lg hover:bg-slate-50 text-slate-600">
              <Palette className="w-5 h-5" />
              <span>Appearance</span>
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="lg:col-span-3 space-y-6">
          {/* Profile Settings */}
          <div className="card p-6">
            <h3 className="text-lg font-semibold text-slate-900 mb-6">Profile Settings</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">Full Name</label>
                <input type="text" defaultValue="System Administrator" className="input" />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">Email</label>
                <input type="email" defaultValue="admin@smartcabinet.local" className="input" />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">Department</label>
                <input type="text" defaultValue="IT" className="input" />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">Phone</label>
                <input type="tel" defaultValue="+1-555-0100" className="input" />
              </div>
            </div>
            <div className="mt-6">
              <button className="btn-primary">Save Changes</button>
            </div>
          </div>

          {/* Security Settings */}
          <div className="card p-6">
            <h3 className="text-lg font-semibold text-slate-900 mb-6">Security Settings</h3>
            <div className="space-y-4">
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div className="flex items-center gap-3">
                  <Key className="w-5 h-5 text-slate-600" />
                  <div>
                    <p className="font-medium text-slate-900">Two-Factor Authentication</p>
                    <p className="text-sm text-slate-500">Add an extra layer of security</p>
                  </div>
                </div>
                <span className="badge badge-success">Enabled</span>
              </div>
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div className="flex items-center gap-3">
                  <Shield className="w-5 h-5 text-slate-600" />
                  <div>
                    <p className="font-medium text-slate-900">Session Timeout</p>
                    <p className="text-sm text-slate-500">Auto logout after inactivity</p>
                  </div>
                </div>
                <select className="input w-32">
                  <option>30 minutes</option>
                  <option>1 hour</option>
                  <option>2 hours</option>
                </select>
              </div>
            </div>
          </div>

          {/* Notification Preferences */}
          <div className="card p-6">
            <h3 className="text-lg font-semibold text-slate-900 mb-6">Notification Preferences</h3>
            <div className="space-y-4">
              <label className="flex items-center justify-between p-4 bg-slate-50 rounded-lg cursor-pointer">
                <div>
                  <p className="font-medium text-slate-900">Email Notifications</p>
                  <p className="text-sm text-slate-500">Receive reports via email</p>
                </div>
                <input type="checkbox" defaultChecked className="w-5 h-5" />
              </label>
              <label className="flex items-center justify-between p-4 bg-slate-50 rounded-lg cursor-pointer">
                <div>
                  <p className="font-medium text-slate-900">Low Stock Alerts</p>
                  <p className="text-sm text-slate-500">Get notified when inventory is low</p>
                </div>
                <input type="checkbox" defaultChecked className="w-5 h-5" />
              </label>
              <label className="flex items-center justify-between p-4 bg-slate-50 rounded-lg cursor-pointer">
                <div>
                  <p className="font-medium text-slate-900">Security Alerts</p>
                  <p className="text-sm text-slate-500">Important security notifications</p>
                </div>
                <input type="checkbox" defaultChecked className="w-5 h-5" />
              </label>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
