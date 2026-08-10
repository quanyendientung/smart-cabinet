import { useEffect, useRef, useState, useCallback } from 'react'
import { useAuthStore } from '../store/auth'
import { BASE_URL } from '../lib/api'

/**
 * useWebSocket
 *
 * Thin React wrapper around the backend's WebSocket endpoint
 * (``/api/v1/ws?token=<jwt>``). Reconnects with exponential backoff
 * when the connection drops, and exposes a ``subscribe`` callback
 * so callers can register handlers for specific message types.
 *
 * Phase B / Step 1: used by the notification bell to subscribe to
 * the ``notifications`` room.
 */
export type WsHandler = (msg: { type: string; action?: string; data: unknown }) => void

export interface UseWebSocketResult {
  connected: boolean
  subscribe: (handler: WsHandler) => () => void
  send: (msg: Record<string, unknown>) => void
}

const MAX_BACKOFF_MS = 30_000

export function useWebSocket(rooms: string[] = ['notifications']): UseWebSocketResult {
  const accessToken = useAuthStore((s) => s.accessToken)
  const [connected, setConnected] = useState(false)
  const handlersRef = useRef<Set<WsHandler>>(new Set())
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimerRef = useRef<number | null>(null)
  const backoffRef = useRef<number>(1000)
  const roomsRef = useRef<string[]>(rooms)
  const manuallyClosedRef = useRef<boolean>(false)

  useEffect(() => {
    roomsRef.current = rooms
  }, [rooms])

  const subscribe = useCallback((handler: WsHandler) => {
    handlersRef.current.add(handler)
    return () => {
      handlersRef.current.delete(handler)
    }
  }, [])

  const send = useCallback((msg: Record<string, unknown>) => {
    const ws = wsRef.current
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(msg))
    }
  }, [])

  useEffect(() => {
    if (!accessToken) {
      // No token -> skip connecting.
      return
    }

    manuallyClosedRef.current = false
    let mounted = true

    const connect = () => {
      if (!mounted) return
      const wsUrl = BASE_URL
        .replace(/^http/, 'ws')
        .replace(/\/$/, '')
      const url = `${wsUrl}/api/v1/ws?token=${encodeURIComponent(accessToken)}`
      const ws = new WebSocket(url)
      wsRef.current = ws

      ws.onopen = () => {
        if (!mounted) return
        setConnected(true)
        backoffRef.current = 1000
        // Subscribe to the rooms the caller asked for.
        for (const room of roomsRef.current) {
          ws.send(JSON.stringify({ action: 'subscribe', room }))
        }
      }

      ws.onmessage = (event) => {
        if (!mounted) return
        let parsed: { type?: string; action?: string; data?: unknown } | null = null
        try {
          parsed = JSON.parse(event.data)
        } catch {
          return
        }
        if (!parsed || typeof parsed !== 'object') return
        const msg = {
          type: parsed.type ?? 'unknown',
          action: parsed.action,
          data: parsed.data,
        }
        for (const handler of handlersRef.current) {
          try {
            handler(msg)
          } catch {
            /* swallow - a single handler must not break the others */
          }
        }
      }

      ws.onclose = () => {
        if (!mounted) return
        setConnected(false)
        wsRef.current = null
        if (manuallyClosedRef.current) return
        // Reconnect with backoff.
        const delay = Math.min(backoffRef.current, MAX_BACKOFF_MS)
        reconnectTimerRef.current = window.setTimeout(() => {
          backoffRef.current = Math.min(backoffRef.current * 2, MAX_BACKOFF_MS)
          connect()
        }, delay)
      }

      ws.onerror = () => {
        // Browsers fire error events before close; we let onclose
        // do the reconnect so we don't double-up.
      }
    }

    connect()

    return () => {
      mounted = false
      manuallyClosedRef.current = true
      if (reconnectTimerRef.current !== null) {
        window.clearTimeout(reconnectTimerRef.current)
        reconnectTimerRef.current = null
      }
      if (wsRef.current) {
        wsRef.current.close()
        wsRef.current = null
      }
    }
  }, [accessToken])

  return { connected, subscribe, send }
}