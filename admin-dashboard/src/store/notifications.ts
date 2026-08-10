import { create } from 'zustand'
import {
  notificationsApi,
  type Notification,
} from '../lib/api'

interface NotificationState {
  notifications: Notification[]
  unreadCount: number
  total: number
  isLoading: boolean
  error: string | null

  fetch: (opts?: { unreadOnly?: boolean }) => Promise<void>
  fetchUnreadCount: () => Promise<void>
  receive: (n: Notification) => void
  markRead: (id: string) => Promise<void>
  dismiss: (id: string) => Promise<void>
  markAllRead: () => Promise<void>
  reset: () => void
}

export const useNotificationStore = create<NotificationState>((set, get) => ({
  notifications: [],
  unreadCount: 0,
  total: 0,
  isLoading: false,
  error: null,

  fetch: async (opts) => {
    set({ isLoading: true, error: null })
    try {
      const resp = await notificationsApi.list({
        limit: 50,
        unread_only: opts?.unreadOnly ?? false,
      })
      set({
        notifications: resp.notifications,
        unreadCount: resp.unread_count,
        total: resp.total,
        isLoading: false,
      })
    } catch (err) {
      set({ error: err instanceof Error ? err.message : 'Failed to load notifications', isLoading: false })
    }
  },

  fetchUnreadCount: async () => {
    try {
      const resp = await notificationsApi.unreadCount()
      set({ unreadCount: resp.unread_count })
    } catch {
      /* best-effort */
    }
  },

  receive: (n) => {
    // WebSocket pushed a fresh notification. Dedup + prepend.
    const existing = get().notifications
    const idx = existing.findIndex((row) => row.id === n.id)
    let next: Notification[]
    if (idx >= 0) {
      next = [...existing]
      next[idx] = n
    } else {
      next = [n, ...existing]
    }
    set({
      notifications: next,
      unreadCount: get().unreadCount + (n.is_read ? 0 : 1),
      total: get().total + (idx >= 0 ? 0 : 1),
    })
  },

  markRead: async (id) => {
    // Optimistic.
    const existing = get().notifications
    const next = existing.map((row) =>
      row.id === id ? { ...row, is_read: true, read_at: new Date().toISOString() } : row,
    )
    const wasUnread = existing.find((r) => r.id === id)?.is_read === false
    set({
      notifications: next,
      unreadCount: Math.max(0, get().unreadCount - (wasUnread ? 1 : 0)),
    })
    try {
      await notificationsApi.markRead(id)
    } catch {
      /* best-effort - revert on next refetch */
    }
  },

  dismiss: async (id) => {
    const existing = get().notifications
    const row = existing.find((r) => r.id === id)
    const wasUnread = row?.is_read === false
    set({
      notifications: existing.filter((r) => r.id !== id),
      unreadCount: Math.max(0, get().unreadCount - (wasUnread ? 1 : 0)),
      total: Math.max(0, get().total - 1),
    })
    try {
      await notificationsApi.dismiss(id)
    } catch {
      /* best-effort */
    }
  },

  markAllRead: async () => {
    const existing = get().notifications
    set({
      notifications: existing.map((row) =>
        row.is_read ? row : { ...row, is_read: true, read_at: new Date().toISOString() },
      ),
      unreadCount: 0,
    })
    try {
      await notificationsApi.markAllRead()
    } catch {
      /* best-effort */
    }
  },

  reset: () => set({ notifications: [], unreadCount: 0, total: 0, error: null }),
}))