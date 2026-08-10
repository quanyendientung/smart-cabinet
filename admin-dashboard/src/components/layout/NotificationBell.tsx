import React, { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Bell, Check, X, RefreshCw } from 'lucide-react'
import { useNotificationStore } from '../../store/notifications'
import { useAuthStore } from '../../store/auth'
import { useWebSocket } from '../../hooks/useWebSocket'
import type { Notification } from '../../lib/api'

const CATEGORY_DOT: Record<string, string> = {
  low_stock: 'bg-amber-500',
  expiring: 'bg-orange-500',
  dispense: 'bg-blue-500',
  device_offline: 'bg-red-500',
  override: 'bg-red-600',
  security: 'bg-red-700',
  system: 'bg-slate-500',
}

const SEVERITY_RING: Record<string, string> = {
  info: 'ring-blue-200',
  warning: 'ring-amber-200',
  error: 'ring-red-200',
  critical: 'ring-red-400',
}

function timeAgo(iso: string): string {
  const then = new Date(iso).getTime()
  if (Number.isNaN(then)) return ''
  const diff = (Date.now() - then) / 1000
  if (diff < 60) return `${Math.max(1, Math.floor(diff))}s ago`
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`
  return `${Math.floor(diff / 86400)}d ago`
}

export const NotificationBell: React.FC = () => {
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const containerRef = useRef<HTMLDivElement>(null)
  const {
    notifications,
    unreadCount,
    isLoading,
    error,
    fetch,
    fetchUnreadCount,
    receive,
    markRead,
    dismiss,
    markAllRead,
    reset,
  } = useNotificationStore()
  useAuthedReset(reset)

  const { subscribe, connected } = useWebSocket(['notifications'])

  // Subscribe to the notifications room and push into the store.
  useEffect(() => {
    const off = subscribe((msg) => {
      if (msg.type === 'notification' && msg.data && typeof msg.data === 'object') {
        receive(msg.data as Notification)
      }
    })
    return off
  }, [subscribe, receive])

  // Bootstrap: fetch unread count on mount, then poll every 30s as a
  // safety net for the WebSocket reconnect path.
  useEffect(() => {
    fetchUnreadCount()
    const id = window.setInterval(() => {
      fetchUnreadCount()
    }, 30_000)
    return () => window.clearInterval(id)
  }, [fetchUnreadCount])

  // Lazy-fetch the list when the dropdown opens.
  useEffect(() => {
    if (open) {
      fetch({ unreadOnly: false })
    }
  }, [open, fetch])

  // Close on outside click.
  useEffect(() => {
    if (!open) return
    const onClick = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false)
      }
    }
    document.addEventListener('mousedown', onClick)
    return () => document.removeEventListener('mousedown', onClick)
  }, [open])

  const sortedNotifications = useMemo(() => {
    return [...notifications].sort(
      (a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime(),
    )
  }, [notifications])

  const visibleUnreadCount = unreadCount

  return (
    <div ref={containerRef} className="relative">
      <button
        onClick={() => setOpen((v) => !v)}
        aria-label="Notifications"
        aria-haspopup="true"
        aria-expanded={open}
        className="relative p-2 text-slate-500 hover:bg-slate-100 rounded-lg transition-colors"
      >
        <Bell className="w-5 h-5" />
        {visibleUnreadCount > 0 && (
          <span
            aria-label={`${visibleUnreadCount} unread`}
            className="absolute -top-0.5 -right-0.5 min-w-[1rem] h-4 px-1 rounded-full bg-red-500 text-[10px] font-semibold text-white flex items-center justify-center"
          >
            {visibleUnreadCount > 99 ? '99+' : visibleUnreadCount}
          </span>
        )}
        {/* Connection indicator (subtle dot) */}
        <span
          aria-hidden
          title={connected ? 'Realtime connected' : 'Realtime offline'}
          className={`absolute bottom-1 right-1 w-1.5 h-1.5 rounded-full ${
            connected ? 'bg-emerald-400' : 'bg-slate-300'
          }`}
        />
      </button>

      {open && (
        <div className="absolute right-0 mt-2 w-96 bg-white rounded-xl border border-slate-200 shadow-lg overflow-hidden animate-fade-in z-40">
          <div className="p-4 border-b border-slate-100 flex items-center justify-between">
            <div>
              <h3 className="font-semibold text-slate-900">Notifications</h3>
              <p className="text-xs text-slate-500">
                {visibleUnreadCount > 0
                  ? `${visibleUnreadCount} unread`
                  : 'All caught up'}
              </p>
            </div>
            <div className="flex items-center gap-1">
              {visibleUnreadCount > 0 && (
                <button
                  onClick={() => markAllRead()}
                  className="text-xs px-2 py-1 text-blue-600 hover:bg-blue-50 rounded transition-colors"
                >
                  Mark all read
                </button>
              )}
              <button
                onClick={() => fetch()}
                className="p-1 text-slate-400 hover:text-slate-600"
                aria-label="Refresh"
              >
                <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
              </button>
            </div>
          </div>

          <div className="max-h-[28rem] overflow-y-auto">
            {error && (
              <div className="p-4 text-sm text-red-600 bg-red-50">{error}</div>
            )}
            {!error && sortedNotifications.length === 0 && !isLoading && (
              <div className="p-8 text-center text-sm text-slate-400">
                No notifications yet
              </div>
            )}
            {isLoading && sortedNotifications.length === 0 && (
              <div className="p-8 text-center text-sm text-slate-400">Loading…</div>
            )}
            {sortedNotifications.map((n) => {
              const dot = CATEGORY_DOT[n.category] ?? 'bg-slate-400'
              const ring = SEVERITY_RING[n.severity] ?? ''
              return (
                <div
                  key={n.id}
                  className={`group flex items-start gap-3 px-4 py-3 border-b border-slate-50 hover:bg-slate-50 ${
                    n.is_read ? '' : 'bg-blue-50/40'
                  }`}
                >
                  <span className={`mt-2 w-2 h-2 rounded-full shrink-0 ${dot} ring-4 ${ring}`} />
                  <div className="flex-1 min-w-0">
                    <button
                      className="w-full text-left"
                      onClick={async () => {
                        if (!n.is_read) {
                          await markRead(n.id)
                        }
                        if (n.action_url) {
                          setOpen(false)
                          navigate(n.action_url)
                        }
                      }}
                    >
                      <div className="flex items-center gap-2">
                        <p className="text-sm font-medium text-slate-900 truncate">
                          {n.title}
                        </p>
                        {!n.is_read && (
                          <span className="w-1.5 h-1.5 rounded-full bg-blue-500" aria-label="Unread" />
                        )}
                      </div>
                      <p className="text-xs text-slate-500 mt-0.5 line-clamp-2">
                        {n.message}
                      </p>
                      <p className="text-[10px] text-slate-400 mt-1 uppercase tracking-wide">
                        {n.category} · {n.severity} · {timeAgo(n.created_at)}
                      </p>
                    </button>
                  </div>
                  <div className="flex flex-col gap-1 shrink-0">
                    {!n.is_read && (
                      <button
                        onClick={() => markRead(n.id)}
                        title="Mark read"
                        className="p-1 text-slate-400 hover:text-blue-600 rounded"
                      >
                        <Check className="w-4 h-4" />
                      </button>
                    )}
                    <button
                      onClick={() => dismiss(n.id)}
                      title="Dismiss"
                      className="p-1 text-slate-400 hover:text-red-600 rounded"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              )
            })}
          </div>

          <div className="p-3 bg-slate-50 text-center">
            <button
              onClick={() => {
                setOpen(false)
                navigate('/notifications')
              }}
              className="text-sm text-blue-600 hover:text-blue-700 font-medium"
            >
              View all notifications
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

// Tiny helper that resets the store on logout. Hides a dependency
// cycle (the auth store + the notification store live in different
// files; importing each other directly couples them).
function useAuthedReset(reset: () => void): void {
  const accessToken = useAuthStore((s) => s.accessToken)
  const prev = useRef<string | null>(null)
  useEffect(() => {
    if (prev.current && !accessToken) {
      reset()
    }
    prev.current = accessToken
  }, [accessToken, reset])
}